#!/usr/bin/env python3
"""Programmatic + visual quality audit of generated ChildPlay v3 dataset against V3_QUALITY_CHECKLIST.md."""

import argparse
from collections import defaultdict
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .catalog import scenario_ids


def load_font(size):
    for p in (
        "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        if Path(p).is_file():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def rgb_saturation(frame: np.ndarray) -> float:
    f = frame.astype(np.float32)
    mx = f.max(axis=-1)
    mn = f.min(axis=-1)
    return float(np.mean((mx - mn) / np.maximum(mx, 1.0)))


def audit_split(root: Path, split: str, expected_per_sc: int):
    scenarios = list(scenario_ids())
    missing = []
    stats = defaultdict(list)
    gray_suspects = []
    corrupt = []
    long_eps = []
    roll_outliers = []
    sample_paths = {}

    for sc in scenarios:
        sc_dir = root / split / sc
        for ep in range(expected_per_sc):
            ep_dir = sc_dir / f"ep_{ep:04d}"
            meta_p = ep_dir / "episode.json"
            if not meta_p.is_file():
                missing.append((sc, ep))
                continue
            try:
                meta = json.loads(meta_p.read_text())
                n = int(meta["n"])
                stats[sc].append((n, meta["asset"], meta["env_id"], ep_dir))
                if sc not in sample_paths:
                    sample_paths[sc] = ep_dir
            except Exception as e:
                corrupt.append((str(ep_dir), repr(e)))
                continue

        # Deep check controls + frames on 10 sampled episodes per scenario (incl. ep_0000 and shard boundaries)
        check_eps = sorted({0, 1, 2, 3, 4, 5, 6, 7, expected_per_sc // 2, expected_per_sc - 1})
        for ep in check_eps:
            ep_dir = sc_dir / f"ep_{ep:04d}"
            if not (ep_dir / "episode.json").is_file():
                continue
            try:
                ctrl = np.load(ep_dir / "controls.npz")
                fr = np.load(ep_dir / "frames.npz")
                act = ctrl["action"]
                head = fr["head"]
                fixed = fr["fixed"]
                if not np.isfinite(act).all() or len(head) != len(act) or len(fixed) != len(act):
                    corrupt.append((str(ep_dir), f"shape/nan mismatch act={act.shape} head={head.shape}"))
                    continue
                if head.mean() < 15 or fixed.mean() < 15:
                    corrupt.append((str(ep_dir), f"dark/black mean={head.mean():.1f}/{fixed.mean():.1f}"))
                sat0 = rgb_saturation(head[0])
                sat1 = rgb_saturation(head[-1])
                if sat0 < 0.08 or (sat1 > 0.14 and sat0 < sat1 * 0.55):
                    gray_suspects.append((sc, ep, round(sat0, 3), round(sat1, 3), str(ep_dir)))
                if act.shape[1] >= 6:
                    cum_rot = np.abs(act[:, 3:6].sum(axis=0))
                    max_rot = float(cum_rot.max())
                    if max_rot > 120.0:
                        roll_outliers.append((sc, ep, round(max_rot, 1), str(ep_dir)))
                if len(act) >= 75 and not sc.startswith(("crawl/", "walk/")):
                    long_eps.append((sc, ep, len(act), str(ep_dir)))
            except Exception as e:
                corrupt.append((str(ep_dir), repr(e)))

    return {
        "split": split,
        "expected": len(scenarios) * expected_per_sc,
        "found": sum(len(v) for v in stats.values()),
        "missing": missing,
        "corrupt": corrupt,
        "gray_suspects": sorted(gray_suspects, key=lambda x: x[2])[:20],
        "roll_outliers": sorted(roll_outliers, key=lambda x: -x[2])[:20],
        "long_eps": sorted(long_eps, key=lambda x: -x[2])[:20],
        "per_scenario": {
            sc: {
                "count": len(v),
                "mean_steps": round(float(np.mean([x[0] for x in v])), 1) if v else 0,
                "max_steps": max([x[0] for x in v]) if v else 0,
                "unique_assets": len({x[1] for x in v}),
                "unique_homes": len({x[2] for x in v}),
            }
            for sc, v in stats.items()
        },
        "sample_paths": sample_paths,
    }


def make_scenario_sheets(sample_paths: dict[str, Path], out_dir: Path, prefix: str = "all46"):
    out_dir.mkdir(parents=True, exist_ok=True)
    font = load_font(15)
    font_sm = load_font(12)
    scenarios = list(scenario_ids())
    # 12 scenarios per sheet (4 rows x 3 cols); each cell has Fixed(mid), Head(mid), Fixed(peak), Head(peak) in 2x2!
    per_sheet = 12
    cw, ch = 160, 120
    pad = 8
    header_h = 26
    cell_w = cw * 2 + 4
    cell_h = header_h + ch * 2 + 4
    cols_n = 3
    rows_n = 4
    saved = []

    for sheet_idx in range(0, len(scenarios), per_sheet):
        chunk = scenarios[sheet_idx : sheet_idx + per_sheet]
        W = cols_n * cell_w + (cols_n + 1) * pad
        H = rows_n * cell_h + (rows_n + 1) * pad + 32
        canvas = Image.new("RGB", (W, H), (15, 23, 36))
        draw = ImageDraw.Draw(canvas)
        s_num = sheet_idx // per_sheet + 1
        draw.text(
            (pad, 6),
            f"ChildPlay v3 Dataset Visual Audit — Sheet {s_num}/{(len(scenarios)+per_sheet-1)//per_sheet} "
            f"(Each cell: Top=Mid Fixed|Head, Bottom=Peak Fixed|Head)",
            fill=(241, 245, 249),
            font=font,
        )
        for k, sc in enumerate(chunk):
            r, c = divmod(k, cols_n)
            x0 = pad + c * (cell_w + pad)
            y0 = 32 + pad + r * (cell_h + pad)
            draw.rectangle([x0 - 1, y0 - 1, x0 + cell_w + 1, y0 + cell_h + 1], fill=(24, 35, 54), outline=(56, 80, 110))
            ep_dir = sample_paths.get(sc)
            if not ep_dir:
                draw.text((x0 + 6, y0 + 5), f"{sc} [MISSING]", fill=(248, 113, 113), font=font_sm)
                continue
            meta = json.loads((ep_dir / "episode.json").read_text())
            fr = np.load(ep_dir / "frames.npz")
            hd, fx = fr["head"], fr["fixed"]
            mid = max(0, int(len(hd) * 0.55))
            peak = len(hd) - 1
            title = f"{sc} | {meta['asset']} ({meta['n']}s)"
            draw.text((x0 + 6, y0 + 5), title, fill=(125, 211, 252), font=font_sm)
            imgs = [
                (fx[mid], 0, 0),
                (hd[mid], cw + 4, 0),
                (fx[peak], 0, ch + 4),
                (hd[peak], cw + 4, ch + 4),
            ]
            for arr, dx, dy in imgs:
                im = Image.fromarray(arr).resize((cw, ch), Image.Resampling.BILINEAR)
                canvas.paste(im, (x0 + dx, y0 + header_h + dy))
        out_path = out_dir / f"{prefix}_sheet_{s_num}.png"
        canvas.save(out_path)
        saved.append(str(out_path))
    return saved


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()

    train_res = audit_split(args.root, "train", 100)
    dev_res = audit_split(args.root, "dev", 20)
    sheets = make_scenario_sheets(train_res["sample_paths"], args.out, "train_all46")
    dev_sheets = make_scenario_sheets(dev_res["sample_paths"], args.out, "dev_all46")

    report = {
        "train": {k: v for k, v in train_res.items() if k != "sample_paths"},
        "dev": {k: v for k, v in dev_res.items() if k != "sample_paths"},
        "train_sheets": sheets,
        "dev_sheets": dev_sheets,
    }
    args.out.mkdir(parents=True, exist_ok=True)
    rep_path = args.out / "v3_dataset_audit.json"
    rep_path.write_text(json.dumps(report, indent=2) + "\n")

    print(f"=== TRAIN: {train_res['found']}/{train_res['expected']} ===")
    print("  missing:", train_res["missing"])
    print("  corrupt:", len(train_res["corrupt"]), train_res["corrupt"][:5])
    print("  gray_suspects:", len(train_res["gray_suspects"]), train_res["gray_suspects"][:5])
    print("  roll_outliers:", len(train_res["roll_outliers"]), train_res["roll_outliers"][:10])
    print("  long_eps:", len(train_res["long_eps"]), train_res["long_eps"][:10])
    print(f"=== DEV: {dev_res['found']}/{dev_res['expected']} ===")
    print("  missing:", dev_res["missing"])
    print("  corrupt:", len(dev_res["corrupt"]), dev_res["corrupt"][:5])
    print("  gray_suspects:", len(dev_res["gray_suspects"]), dev_res["gray_suspects"][:5])
    print("  roll_outliers:", len(dev_res["roll_outliers"]), dev_res["roll_outliers"][:10])
    print("Sheets:", sheets)
    print("Report:", rep_path)


if __name__ == "__main__":
    main()
