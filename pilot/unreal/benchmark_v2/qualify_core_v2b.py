"""Qualify the full stationary catalog and record per-start evidence."""

import argparse
import json
from collections import Counter
from functools import lru_cache
from hashlib import file_digest, sha256
from pathlib import Path

from .catalog import CLASSIC_SKILLS, PROJECT, SITUATIONS, resolve
from .environment import ChildPlay
from .negative_controls import control_plan, run_controls
from .qualify import run, same_trajectory
from .qualify_core_v2a import (
    ASSET_SPLITS,
    BINARY,
    END_FIELDS,
    MIN_SUCCESS,
    REPLAY_SEEDS,
    SEEDS,
    outcome,
    write_json,
)
from .qualify_core_v2a import (
    SCENARIOS as V2A,
)

OUT = PROJECT / "results/core_v2b_stationary_28"
SCENARIOS = tuple(
    f"{sit}/{skill}"
    for sit, (_, skills, *_) in SITUATIONS.items()
    for skill in skills
    if skill in CLASSIC_SKILLS
)
NEW = tuple(scenario for scenario in SCENARIOS if scenario not in V2A)
CASES = tuple((split, scenario) for split in ASSET_SPLITS for scenario in SCENARIOS)
V2A_OUT = PROJECT / "results/core_v2a_freeze"
CONTROL_STARTS = 3


def fingerprint():
    inputs = [PROJECT / BINARY, PROJECT / "ChildReach.uproject"]
    for root, pattern in (
        ("Config", "*.ini"),
        ("benchmark_v2", "*"),
        ("benchmark", "environment.py"),
        ("results/core_v2a_freeze", "qualification_*.json"),
    ):
        inputs.extend(
            path
            for path in (PROJECT / root).glob(pattern)
            if path.is_file() and path.suffix in {".ini", ".py", ".sbatch", ".json"}
        )
    for root in ("Source", "Content/PlayV2", "Content/Reach"):
        inputs.extend(path for path in (PROJECT / root).rglob("*") if path.is_file())
    digests = {}
    for path in sorted(inputs):
        with path.open("rb") as stream:
            digests[str(path.relative_to(PROJECT))] = file_digest(
                stream, "sha256"
            ).hexdigest()
    return digests


@lru_cache
def frozen_assets(split, scenario):
    evidence = json.loads((V2A_OUT / f"qualification_{split}.json").read_text())
    return tuple(
        row["asset"]
        for row in evidence["pairs"]
        if row["scenario"] == scenario and row["expert_gate"]
    )


def target_for(scenario, split, seed):
    asset = resolve(scenario, seed, split=split)["asset"]
    if scenario in V2A:
        allowed = frozen_assets(split, scenario)
        if asset not in allowed:
            asset = allowed[(seed - SEEDS.start) % len(allowed)]
    return asset


def qualify(world, split, scenario):
    rows = []
    skill = scenario.split("/")[1]
    for seed in SEEDS:
        asset = target_for(scenario, split, seed)
        states, actions, _ = run(world, scenario, seed, split=split, asset=asset)
        row = {key: states[-1][key] for key in END_FIELDS}
        row.update(
            seed=seed,
            asset=world.spec["asset"],
            slot=world.spec["slot"],
            outcome=outcome(states, skill),
        )
        if seed in REPLAY_SEEDS:
            replay, sent, _ = run(
                world, scenario, seed, split=split, asset=asset, actions=actions
            )
            row["replay_ok"] = sent == actions and same_trajectory(states, replay)
            row["action_sha256"] = sha256(
                json.dumps(actions, separators=(",", ":")).encode()
            ).hexdigest()
        rows.append(row)
    successes = sum(row["success"] for row in rows)
    replay_passes = sum(row.get("replay_ok", False) for row in rows)
    return dict(
        scenario=scenario,
        split=split,
        attempts=len(rows),
        successes=successes,
        replay_passes=replay_passes,
        expert_gate=successes >= MIN_SUCCESS and replay_passes == len(REPLAY_SEEDS),
        rows=rows,
        outcomes=dict(Counter(row["outcome"] for row in rows)),
    )


def worker(output, rank, label):
    inputs = fingerprint()
    with ChildPlay(render=False, log=output / "logs" / f"null-{label}.log") as world:
        for split, scenario in CASES[rank::8]:
            path = case_path(output, split, scenario)
            if path.exists():
                shard = json.loads(path.read_text())
                if shard["inputs"] == inputs:
                    continue
            item = qualify(world, split, scenario)
            print(split, scenario, item["successes"], item["replay_passes"], flush=True)
            controls = [
                dict(split=split, **row)
                for row in run_controls(world, [scenario], CONTROL_STARTS, split=split)
            ]
            if fingerprint() != inputs:
                raise RuntimeError("Inputs changed during the worker run")
            write_json(
                path,
                dict(inputs=inputs, case=item, controls=controls, job_id=label),
                compact=True,
            )


def case_path(output, split, scenario):
    return (
        output
        / "runtime/qualification"
        / split
        / (scenario.replace("/", "_") + ".json")
    )


def summarize(output):
    inputs = fingerprint()
    controls = []
    items = []
    for split, scenario in CASES:
        path = case_path(output, split, scenario)
        shard = json.loads(path.read_text())
        item = shard["case"]
        successes = sum(row["success"] for row in item["rows"])
        replay_passes = sum(row.get("replay_ok", False) for row in item["rows"])
        expected_controls = [
            (split, *control) for control in control_plan([scenario], CONTROL_STARTS)
        ]
        actual_controls = [
            (row["split"], row["scenario"], row["asset_seed"], row["control"])
            for row in shard["controls"]
        ]
        if (
            shard["inputs"] != inputs
            or (item["split"], item["scenario"]) != (split, scenario)
            or [row["seed"] for row in item["rows"]] != list(SEEDS)
            or [row["seed"] for row in item["rows"] if "replay_ok" in row]
            != list(REPLAY_SEEDS)
            or any(
                row["asset"] != target_for(scenario, split, row["seed"])
                for row in item["rows"]
            )
            or (item["attempts"], item["successes"], item["replay_passes"])
            != (len(SEEDS), successes, replay_passes)
            or item["expert_gate"]
            != (successes >= MIN_SUCCESS and replay_passes == len(REPLAY_SEEDS))
            or actual_controls != expected_controls
        ):
            raise ValueError(f"Incompatible worker evidence at {path}")
        items.append(dict(item, job_id=shard["job_id"]))
        controls.extend(shard["controls"])
    for split in ASSET_SPLITS:
        rows = [row for row in items if row["split"] == split]
        write_json(
            output / f"qualification_{split}.json",
            dict(
                split=split,
                passed=sum(row["expert_gate"] for row in rows),
                minimum_successes=MIN_SUCCESS,
                seeds=[SEEDS.start, SEEDS.stop - 1],
                replay_seeds=list(REPLAY_SEEDS),
                binary_sha256=inputs[BINARY],
                checked=len(rows),
                scenarios=rows,
            ),
        )
    write_json(
        output / "negative_controls.json",
        dict(
            checked=len(controls),
            false_positives=sum(row["success"] for row in controls),
            binary_sha256=inputs[BINARY],
            rows=controls,
        ),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "stage", choices=("worker", "summarize", "visibility", "freeze")
    )
    parser.add_argument("--rank", type=int, choices=range(8), default=0)
    parser.add_argument("--label", default="local")
    parser.add_argument("--output", type=Path, default=OUT)
    args = parser.parse_args()
    if args.stage == "worker":
        worker(args.output, args.rank, args.label)
    elif args.stage == "summarize":
        summarize(args.output)
    else:
        from . import audit_core_v2b

        getattr(audit_core_v2b, args.stage)(args.output, args.label)


if __name__ == "__main__":
    main()
