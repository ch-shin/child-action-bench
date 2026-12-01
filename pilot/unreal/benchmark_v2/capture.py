"""Capture the Unreal camera pair and native event log for every scenario."""

import argparse, html, json, os, shutil, subprocess
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from .catalog import scenario_ids
from .environment import ChildPlay
from .qualify import run


def pair(obs):
    return Image.fromarray(np.concatenate([obs["head"], obs["fixed"]], axis=1))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--scenario", nargs="+", default=list(scenario_ids()))
    p.add_argument("--seed", type=int, default=64000)
    args = p.parse_args()
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    ff = os.environ.get("FFMPEG") or shutil.which("ffmpeg")
    if not ff:
        from imageio_ffmpeg import get_ffmpeg_exe

        ff = get_ffmpeg_exe()
    font = ImageFont.truetype("DejaVuSans.ttf", 16)
    with ChildPlay() as w:
        for name in args.scenario:
            folder = out / name.replace("/", "_")
            folder.mkdir(exist_ok=True)
            states, commands, frames = run(w, name, args.seed, camera="both")
            pics = [pair(f) for f in frames]
            first = next(
                (i for i, s in enumerate(states) if s["hits"] or s["grip"]), None
            )
            sheet = Image.new("RGB", (768, 3 * 316), "#1d2932")
            draw = ImageDraw.Draw(sheet)
            for j, (idx, label) in enumerate(
                [
                    (0, "Start"),
                    (
                        first if first is not None else len(pics) // 2,
                        "First contact" if first is not None else "Midpoint",
                    ),
                    (len(pics) - 1, "Terminal"),
                ]
            ):
                sheet.paste(pics[idx], (0, j * 316 + 28))
                draw.text(
                    (8, j * 316 + 4),
                    f"{label}   ·   head camera                                      fixed camera   ·   decision {idx}",
                    font=font,
                    fill="white",
                )
            sheet.save(folder / "sequence.jpg", quality=89)
            pics[0].save(folder / "start.jpg", quality=93)
            Image.fromarray(frames[0]["goal_rgb"]).save(folder / "cue.png")
            subprocess.run(
                [
                    ff,
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-y",
                    "-f",
                    "rawvideo",
                    "-pix_fmt",
                    "rgb24",
                    "-s",
                    "768x288",
                    "-r",
                    "10",
                    "-i",
                    "pipe:0",
                    "-vcodec",
                    "libx264",
                    "-threads",
                    "2",
                    "-pix_fmt",
                    "yuv420p",
                    "-movflags",
                    "+faststart",
                    str(folder / "replay.mp4"),
                ],
                input=b"".join(im.tobytes() for im in pics),
                check=True,
            )
            (folder / "episode.json").write_text(
                json.dumps(
                    dict(
                        config={k: v for k, v in w.spec.items() if k != "pieces"},
                        states=states,
                        actions=commands,
                    )
                )
            )
            print(name, states[-1]["success"], flush=True)
    gallery(out)


def gallery(out):
    summary = out / "qualification_summary.json"
    gates = (
        {
            (r["scenario"], r["asset"]): r
            for r in json.loads(summary.read_text())["pairs"]
        }
        if summary.is_file()
        else {}
    )
    rows = []
    for ep in sorted(out.glob("*/episode.json")):
        d = json.loads(ep.read_text())
        row = d["config"]
        f = d["states"][-1]
        prefix = ep.parent.name
        name = html.escape(row["scenario"].replace("/", " · ").replace("_", " "))
        gate = gates.get((row["scenario"], row["asset"]))
        qa = (
            ""
            if not gate
            else f"<p>Development expert {gate['successes']}/{gate['attempts']}. Independent replay {'passed' if gate['replay_ok'] else 'differed'}.</p>"
        )
        rows.append(
            f'<article><h2>{name}</h2><video controls preload="none" poster="{prefix}/start.jpg" src="{prefix}/replay.mp4"></video><p><img class="cue" src="{prefix}/cue.png" alt="Target cue"> {row["asset"]} · {"Success" if f["success"] else "Wrong target" if f["wrong_target"] else "Timeout"} · {f["step"]} decisions · seed {row["seed"]}</p>{qa}<a href="{prefix}/sequence.jpg">Start, contact and terminal views</a> · <a href="{prefix}/episode.json">Episode</a></article>'
        )
    pose_links = ""
    if (out / "limb_review.mp4").is_file() and (out / "limb_comparison.jpg").is_file():
        pose_links = '<p><a href="limb_review.mp4">Body motion from four situations</a> · <a href="limb_comparison.jpg">Floor-lift rig comparison</a></p>'
    (out / "index.html").write_text(
        '<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>ChildPlay scenario captures</title><style>body{max-width:1120px;margin:32px auto;padding:0 20px;font:16px system-ui;color:#172921;background:#f7f6f0}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,460px),1fr));gap:24px}video{width:100%}.cue{width:48px;vertical-align:middle;margin-right:8px}a{color:#195641}h2{font-size:19px;text-transform:capitalize}</style><h1>ChildPlay scenario captures</h1><p>Each recording pairs the child’s camera on the left with a fixed camera on the right. Both show the same physics ticks. The thumbnail identifies the target.</p><p><a href="overview.jpg">Situation overview</a> · <a href="controlled/floor_lift.jpg">Matched finishes, rooms and cameras</a> · <a href="qualification.html">Per-asset expert audit</a></p>'
        + pose_links
        + "<main>"
        + "".join(rows)
        + "</main>"
    )
    situations = [
        ("floor", "Floor play"),
        ("highchair", "High chair"),
        ("table", "Low table"),
        ("shelf", "Shelf"),
        ("book_nook", "Book nook"),
        ("patio", "Patio"),
        ("stroller", "Stroller"),
        ("crawl", "Crawling approach"),
        ("walk", "Walking approach"),
    ]
    overview = Image.new("RGB", (3 * 512, 3 * 229), "#f4f3ee")
    labels = ImageDraw.Draw(overview)
    font = ImageFont.truetype("DejaVuSans.ttf", 18)
    for i, (key, label) in enumerate(situations):
        source = out / (key + "_reach") / "start.jpg"
        if not source.is_file():
            continue
        left = i % 3 * 512
        top = i // 3 * 229
        with Image.open(source) as im:
            overview.paste(
                im.resize((512, 192), Image.Resampling.LANCZOS), (left, top + 32)
            )
        labels.text((left + 8, top + 4), label, font=font, fill="#19332b")
    overview.save(out / "overview.jpg", quality=93)


if __name__ == "__main__":
    main()
