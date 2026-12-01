"""Compare anonymous aggregate photometry and hand detections on seated-play references and renders."""

import argparse
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path

import mediapipe as mp
import numpy as np
from PIL import Image


def priority(value):
    return hashlib.sha256(("childreach-view-v1/" + value).encode()).hexdigest()


def select_frames(labels, images):
    import pyarrow.parquet as pq

    columns = [
        "child_id",
        "video_stem",
        "t_start",
        "touch",
        "checkbox_q2",
        "checkbox_q3",
        "checkbox_q4",
        "scene_description",
    ]
    seated = re.compile(
        r"\b(?:baby|toddler|child|wearer|infant)\b[^.!?]{0,26}\b(?:seated|sitting|sits)\b",
        re.I,
    )
    records = defaultdict(dict)
    shards = sorted(labels.glob("prod_*.parquet"), key=lambda p: priority(p.name))[:8]
    for shard in shards:
        for batch in pq.ParquetFile(shard).iter_batches(
            batch_size=8192, columns=columns
        ):
            for r in batch.to_pylist():
                if not r["touch"] or not seated.search(r["scene_description"] or ""):
                    continue
                if not any("hand" in v.lower() for v in (r["checkbox_q4"] or [])):
                    continue
                if not {"holding/manipulating", "grasping", "grabbing", "poking"} & {
                    v.lower() for v in (r["checkbox_q2"] or [])
                }:
                    continue
                if not {"toy", "book", "bowl"} & {
                    v.lower() for v in (r["checkbox_q3"] or [])
                }:
                    continue
                child, stem = r["child_id"], r["video_stem"]
                filename = f"{stem}_t{round((r['t_start'] + 1) * 1000):012d}ms.jpg"
                rank = priority(filename)
                if rank < records[child].get(stem, ("z",))[0]:
                    records[child][stem] = (rank, images / child / filename)
    groups = {"development": {}, "reserved": {}}
    for i, child in enumerate(sorted(records, key=priority)):
        candidates = [p for _, p in sorted(records[child].values()) if p.is_file()][:8]
        if len(candidates) >= 2:
            groups["reserved" if i % 3 == 0 else "development"][child] = candidates
    return groups


def measure(frame, detector):
    rgb = np.asarray(frame.convert("RGB").resize((320, 240), Image.Resampling.BILINEAR))
    y = (rgb @ np.array([0.2126, 0.7152, 0.0722])) / 255.0
    p10, median, p90 = np.quantile(y, [0.1, 0.5, 0.9])
    metrics = {
        "median_luma": median,
        "contrast_p90_p10": p90 - p10,
        "near_white_fraction": np.mean(y > 0.97),
        "near_black_fraction": np.mean(y < 0.03),
    }
    result = detector.process(rgb)
    hands = []
    for hand in result.multi_hand_landmarks or []:
        xy = np.clip([[point.x, point.y] for point in hand.landmark], 0, 1)
        size = np.ptp(xy, axis=0)
        hands.append((float(np.prod(size)), float(xy[:, 1].mean())))
    metrics["hand_detected"] = float(bool(hands))
    if hands:
        metrics["largest_hand_box_area"], metrics["hand_vertical_center"] = max(hands)
    return metrics


def summarize(groups, detector):
    summary = {}
    for split, members in groups.items():
        per_group = defaultdict(list)
        for paths in members.values():
            by_metric = defaultdict(list)
            for path in paths:
                with Image.open(path) as im:
                    row = measure(im, detector)
                for k, v in row.items():
                    by_metric[k].append(v)
            for k, values in by_metric.items():
                per_group[k].append(float(np.mean(values)))
        summary[split] = {
            "groups": len(members),
            "frames": sum(map(len, members.values())),
            "metrics": {},
        }
        for k, v in per_group.items():
            summary[split]["metrics"][k] = {
                "mean": float(np.mean(v)),
                "q10": float(np.quantile(v, 0.1)),
                "q90": float(np.quantile(v, 0.9)),
                "groups": len(v),
            }
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--real", action="store_true")
    parser.add_argument("--real-root", type=Path)
    parser.add_argument("--renders", type=Path)
    args = parser.parse_args()
    if args.real:
        if args.real_root is None:
            parser.error("--real requires --real-root")
        base = args.real_root
        groups = select_frames(
            base / "BabyViewAnnotations/HydrogenTouchSocial", base / "BabyViewImages/BV"
        )
    else:
        if not args.renders:
            parser.error("provide --real or --renders")
        groups = {
            view: {
                p.name: sorted(p.glob(f"*_{view}.png"))
                for p in args.renders.iterdir()
                if p.is_dir()
                and p.name.endswith("_0")
                and list(p.glob(f"*_{view}.png"))
            }
            for view in ("head", "fixed")
        }
    with mp.solutions.hands.Hands(
        static_image_mode=True,
        max_num_hands=2,
        model_complexity=1,
        min_detection_confidence=0.45,
    ) as detector:
        summary = summarize(groups, detector)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(summary, indent=2) + "\n")
    print({k: (v["groups"], v["frames"]) for k, v in summary.items()})


if __name__ == "__main__":
    main()
