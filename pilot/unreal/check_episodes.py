"""Score matched native Unreal episodes using the runtime telemetry."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image


def score(path):
    steps = np.genfromtxt(path / "steps.csv", delimiter=",", names=True)
    if steps.size != 96 or not np.array_equal(steps["step"], np.arange(96)):
        raise ValueError(f"Incomplete episode at {path}")
    with (path / "contacts.csv").open() as f:
        hits = list(csv.DictReader(f))
    eligible = [r for r in hits if 40 <= int(r["step"]) <= 85 and int(r["eligible"])]
    finger = [r for r in eligible if r["component"] == "RightFinger2"]
    first = int(finger[0]["step"]) if finger else None
    travel = steps["block_x"] - steps["block_x"][36]
    return dict(
        index_contact=bool(finger),
        first_any_step=min((int(r["step"]) for r in hits), default=None),
        index_impulse=float(sum(float(r["impulse"]) for r in finger)),
        minimum_corner_height_cm=float(np.min(steps["lowest_corner_cm"])),
        max_visual_index_error_cm=float(np.max(steps["visual_index_error_cm"])),
        median_capture_ms=float(np.median(steps["capture_ms"])),
        maximum_xy_travel_cm=float(
            np.max(np.hypot(travel[36:], steps["block_y"][36:] - steps["block_y"][36]))
        ),
        first_index_step=first,
        other_contacts=sorted({r["component"] for r in eligible if r not in finger}),
        forward_cm=float(travel[-1]),
        max_abs_forward_cm=float(np.max(np.abs(travel[36:]))),
        forward_before_index_cm=float(
            max(0.0, np.max(travel[36 : max(37, first or 96)]))
        ),
        seen_after_shift=bool(np.any(steps["observed_step"][37:55] >= 37)),
        shift_cm=float(steps["block_y"][36] - steps["block_y"][35]),
        aim_change_cm=float(steps["aim_y_cm"][54] - steps["aim_y_cm"][34]),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    names = ("static", "adaptive", "replay", "high")
    runs = {m: score(args.path / m) for m in names}
    sources = {(args.path / m / "observation.txt").read_text().strip() for m in names}
    if len(sources) != 1:
        raise ValueError("Mixed observation sources")
    source = sources.pop()
    if source not in {"head RGB", "known target"}:
        raise ValueError(f"Unrecognized observation source: {source}")
    prefix_diff = {}
    criteria = {
        "matched_intervention": all(
            abs(runs[m]["shift_cm"] + 6.5) < 0.1 for m in names[1:]
        ),
        "static_target": abs(runs["static"]["shift_cm"]) < 0.1,
        "lateral_correction": runs["adaptive"]["seen_after_shift"]
        and runs["adaptive"]["aim_change_cm"] < -4.0,
        "replay_holds_direction": abs(runs["replay"]["aim_change_cm"]) < 0.1,
    }
    if source == "head RGB":
        frames = {
            m: np.asarray(Image.open(args.path / m / "rgb_024.ppm"), dtype=float)
            for m in names
        }
        prefix_diff = {
            m: float(np.abs(im - frames["static"]).mean()) for m, im in frames.items()
        }
        criteria["matched_initial_rgb"] = max(prefix_diff.values()) < 3.0
    for m in names:
        criteria[m + "_corner_within_2mm_of_mat"] = (
            runs[m]["minimum_corner_height_cm"] >= -0.2
        )
        criteria[m + "_index_collider_within_2mm_of_rig"] = (
            runs[m]["max_visual_index_error_cm"] <= 0.2
        )
    for m in ("static", "adaptive"):
        r = runs[m]
        criteria[m + "_index_push"] = (
            r["index_contact"]
            and r["index_impulse"] > 0
            and not r["other_contacts"]
            and r["first_any_step"] == r["first_index_step"]
            and r["forward_before_index_cm"] < 0.3
            and r["forward_cm"] > 1.0
        )
    for m in ("replay", "high"):
        r = runs[m]
        criteria[m + "_miss"] = (
            r["first_any_step"] is None and r["maximum_xy_travel_cm"] < 0.3
        )
    summary = dict(
        controller=source,
        episodes=runs,
        initial_rgb_mae=prefix_diff,
        criteria=criteria,
        passed=all(criteria.values()),
    )
    (args.path / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    raise SystemExit(0 if summary["passed"] else 1)


if __name__ == "__main__":
    main()
