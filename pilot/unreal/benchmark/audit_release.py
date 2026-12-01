"""Verify pairings, camera branches, physics labels, and the exact inputs of this benchmark."""

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image


def check(condition, message):
    if not condition:
        raise ValueError(message)


def rows(path):
    return [json.loads(line) for line in path.open() if line.strip()]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def demonstrations(data):
    summary = {}
    files = {}
    for task in ("reach", "push"):
        root = data / "demonstrations" / task
        durations = []
        for finish in ("plain", "toy"):
            ids = [int(p.stem) for p in sorted((root / finish).glob("*.npz"))]
            attempts = rows(root / finish / "attempts.jsonl")
            check(ids == list(range(54)), f"Incomplete {task} {finish} demo set")
            check(
                {r["seed"] for r in attempts if r["accepted"]} == set(ids),
                "Replay record missing",
            )
            summary[task + "_" + finish] = {
                "attempted": len(attempts),
                "accepted": sum(r["accepted"] for r in attempts),
            }
        for i in ids:
            paths = [root / finish / f"{i:06}.npz" for finish in ("plain", "toy")]
            files.update({str(path.relative_to(data)): digest(path) for path in paths})
            with np.load(paths[0]) as a, np.load(paths[1]) as b:
                n = len(a["action"])
                check(
                    0 < n <= 36 and int(a["seed"]) == int(b["seed"]) == i,
                    "Invalid trajectory ID",
                )
                for key, dim in (("action", 3), ("state", 6), ("proprio", 9)):
                    check(
                        a[key].shape == (n, dim) and np.isfinite(a[key]).all(),
                        "Invalid state stream",
                    )
                    check(
                        np.array_equal(a[key], b[key]),
                        "Reskin changed underlying trajectory",
                    )
                check(
                    np.linalg.norm(a["action"], axis=1).max() < 1.801,
                    "Out-of-bounds demonstration",
                )
                for record in (a, b):
                    for view in ("head", "fixed"):
                        stream = record[view]
                        check(
                            stream.shape == (n, 168, 224, 3)
                            and stream.dtype == np.uint8,
                            "Invalid camera stream",
                        )
                durations.append(n)
        summary[task + "_paired"] = {
            "unique_physical_trajectories": len(ids),
            "decisions": sum(durations),
            "min_decisions": min(durations),
            "max_decisions": max(durations),
        }
    return summary, files


def oracle_gate(path):
    groups = defaultdict(dict)
    penetration = defaultdict(list)
    alignment = defaultdict(list)
    for row in rows(path / "episodes.jsonl"):
        a = row["final"]
        key = (row["task"], row["finish"])
        if row["controller"] != "expert":
            check(not row["success"], "A known negative passed")
            continue
        old = groups[key].get(row["seed"])
        check(
            old is None or old == row["success"],
            "Repeated expert returned a different score",
        )
        groups[key][row["seed"]] = row["success"]
        if row["success"]:
            check(
                a["index_hits"] > 0
                and a["first_index_tick"] > 0
                and a["index_impulse"] > 0.01,
                "Invalid positive contact",
            )
            if row["task"] == "push":
                check(
                    a["qualifying_travel_cm"] >= 0.99999 and a["qualifying_dwell"] >= 5,
                    "Invalid push success",
                )
        penetration[key].append(max(0, -10 * a["min_corner_cm"]))
        alignment[key].append(10 * a["rig_error_cm"])
    return {
        "_".join(k): {
            "successes": sum(v.values()),
            "unique_starts": len(v),
            "max_support_penetration_mm": max(penetration[k]),
            "max_index_offset_mm": max(alignment[k]),
        }
        for k, v in sorted(groups.items())
    }


def camera(path):
    visibility = defaultdict(list)
    for d in sorted(path.glob("*_0")):
        log = json.loads((d / "trajectory.json").read_text())
        for state in [r["state"] for r in log["transitions"]] + [log["final"]]:
            for view in ("head", "fixed"):
                for part, counts in zip(
                    ("object", "goal"), state["visibility_" + view]
                ):
                    visibility[(view, part)].append(counts)
    measures = {}
    for key, values in visibility.items():
        projected, visible = np.array(values).T
        measures["_".join(key)] = {
            "frames": len(values),
            "median_visible_pixels": float(np.median(visible)),
            "min_visible_pixels": int(visible.min()),
            "fully_hidden": int((visible == 0).sum()),
            "median_projected_pixels": float(np.median(projected)),
        }
    branches = {}
    for task, step in (("reach", 4), ("push", 16)):
        for view in ("head", "fixed"):
            branches[task + "_" + view] = {}
            for t in (0, step):
                ims = []
                for j in (0, 1, 2):
                    with Image.open(
                        path / f"{task}_plain_21000_{j}" / f"{t:02}_{view}.png"
                    ) as img:
                        ims.append(np.asarray(img, dtype=float))
                branches[task + "_" + view][t] = dict(
                    changed_mean_abs_rgb=float(np.abs(ims[0] - ims[1]).mean()),
                    repeat_mean_abs_rgb=float(np.abs(ims[0] - ims[2]).mean()),
                )
                check(
                    np.abs(ims[0] - ims[2]).mean() < 1,
                    "Repeated start is visually unstable",
                )
                if t:
                    check(
                        np.abs(ims[0] - ims[1]).mean() > 1,
                        "Camera failed changed-command check",
                    )
    return {"visibility": measures, "paired_branches": branches}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("results", type=Path)
    p.add_argument("data", type=Path)
    args = p.parse_args()
    root = Path(__file__).resolve().parents[1]
    demos, files = demonstrations(args.data)
    source_files = [
        *sorted((root / "Source").rglob("*.cpp")),
        *sorted((root / "Source").rglob("*.h")),
        *sorted((root / "Source").rglob("*.cs")),
        *sorted((root / "Config").glob("*.ini")),
        *sorted((root / "benchmark").glob("*.py")),
        *sorted(root.glob("make_*.py")),
        *sorted(root.glob("prepare_*.py")),
        *sorted((root / "Content").rglob("*.uasset")),
        *sorted((root / "Content").rglob("*.bin")),
        root / "ChildReach.uproject",
        root / "Art/Scans.json",
        root / "benchmark/protocol.json",
    ]
    manifest = {
        "project_files": {str(f.relative_to(root)): digest(f) for f in source_files},
        "data_files": files,
        "trained_policy_heads": {
            str(f.relative_to(args.data)): digest(f)
            for f in sorted((args.data / "models").rglob("*.pt"))
        },
    }
    (args.results / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    interventions = defaultdict(list)
    for r in rows(args.results / "intervention_gate/episodes.jsonl"):
        interventions[f"{r['task']}_{r['controller']}_{r['shift']:+d}"].append(
            r["success"]
        )
    for k, v in interventions.items():
        check(
            len(v) == 100 and (sum(v) >= 95 if "expert" in k else sum(v) == 0),
            f"Intervention gate failed for {k}",
        )
    gate = oracle_gate(args.results / "expert_gate")
    check(
        all(v["unique_starts"] == 100 and v["successes"] >= 95 for v in gate.values()),
        "Core physics gate failed",
    )
    rgb_gate = oracle_gate(args.results / "rgb_expert_gate")
    check(
        {k: (v["successes"], v["unique_starts"]) for k, v in rgb_gate.items()}
        == {k: (v["successes"], v["unique_starts"]) for k, v in gate.items()},
        "RGB and physics-only solver scores differ",
    )
    reset_rows = rows(args.results / "resets.jsonl")
    keys = {(r["split"], r["seed"], r["task"], r["asset"]) for r in reset_rows}
    check(len(keys) == len(reset_rows) == 822, "Missing or duplicate native reset")
    primary = [r for r in reset_rows if r["split"] == "primary"]
    for task in ("reach", "push"):
        check(
            sorted(r["seed"] for r in primary if r["task"] == task)
            == list(range(100000, 100100)),
            "Missing primary starts",
        )
    counts = {
        name: sum(r["goal_direction"] == name for r in primary)
        for name in ("x+", "x-", "y+", "y-")
    }
    check(all(v == 25 for v in counts.values()), "Core goals unbalanced")
    check(
        all(
            r["hfov_deg"] == 90 and abs(np.linalg.norm(r["head_forward"]) - 1) < 1e-5
            for r in reset_rows
        ),
        "Invalid camera pose",
    )
    report = {
        "demonstrations": demos,
        "cube_expert": gate,
        "cube_rgb_expert": rgb_gate,
        "reset_manifest": {
            "unique_resets": len(keys),
            "primary_push_goal_directions": counts,
        },
        "cameras": camera(args.results / "rgb_checks"),
        "interventions": {
            k: dict(successes=sum(v), trials=len(v)) for k, v in interventions.items()
        },
        "scan_expert": {
            a: oracle_gate(args.results / "scan_gate" / a)
            for a in ("baby_car", "bunny_racer", "crayon_box")
        },
    }
    (args.results / "audit.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
