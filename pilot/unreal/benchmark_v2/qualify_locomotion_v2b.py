"""Qualify locomotion on NullRHI and compare stationary traces with Core v2a."""

import argparse
from contextlib import contextmanager
from hashlib import file_digest
import json
import os
import runpy
from unittest.mock import patch

import numpy as np

from ..benchmark import environment as native
from . import environment
from .catalog import ASSETS, PROJECT, resolve
from .expert import Expert
from .qualify import run, same_trajectory
from .qualify_core_v2a import (
    ASSET_SPLITS,
    BINARY,
    SCENARIOS,
    EXPECTED_BINARY,
    write_json,
)

OUT = PROJECT / "results/v2b_locomotion"
BASELINE = OUT / "runtime/baseline/pilot/unreal"
LOCOMOTION = ("crawl/reach", "crawl/lift", "walk/reach", "walk/lift")
SEEDS = range(64500, 64600)
REPLAYS = SEEDS[:5]


def binary_sha(project):
    with (project / BINARY).open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


@contextmanager
def world(label, *, baseline=False, render=False, flags=()):
    runtime = OUT / "runtime" / f"{os.environ['SLURM_JOB_ID']}-{label}"
    home = runtime / "home"
    config = home / ".config"
    cache = OUT / "runtime" / f"{os.environ['SLURM_JOB_ID']}-ddc"
    config.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    local = {
        "HOME": str(home),
        "XDG_CONFIG_HOME": str(config),
    }
    project = BASELINE if baseline else PROJECT
    with (
        patch.object(native, "PROJECT", project / "ChildReach.uproject"),
        patch.dict(os.environ, local),
    ):
        sim = environment.ChildPlay(
            render=render,
            log=runtime / "unreal.log",
            extra_flags=(
                "-Multiprocess",
                "-ddc=InstalledNoZenLocalFallback",
                f"-LocalDataCachePath={cache}",
                "-SharedDataCachePath=None",
                f"-UserDir={runtime}",
                f"-ShaderWorkingDir={runtime / 'shaders'}",
                f"-ReachOutput={runtime / 'Reach'}",
                *flags,
            ),
        )
    if baseline:
        # Reset against the frozen catalog on the same matched seeds.
        old_resolve = runpy.run_path(str(BASELINE / "benchmark_v2/catalog.py"))[
            "resolve"
        ]
        reset = sim.reset

        def frozen_reset(*args, **kwargs):
            with patch.object(environment, "resolve", old_resolve):
                return reset(*args, **kwargs)

        sim.reset = frozen_reset
    with sim:
        yield sim


def positive(sim, scenario, split, seed):
    states, actions, _ = run(sim, scenario, seed, split=split)
    start, end = states[0], states[-1]
    travel = round(end["base"][0] - start["base"][0], 3)
    drive_steps = sum(action[7] > 0 for action in actions)
    steer_steps = sum(abs(action[8]) > 0.01 for action in actions)
    peak_yaw = max(abs(state["base_yaw"] - start["base_yaw"]) for state in states)
    row = dict(
        seed=seed,
        asset=sim.spec["asset"],
        success=bool(end["success"]),
        wrong_target=bool(end["wrong_target"]),
        arrived=bool(end["arrived"]),
        contact_tick=end["contact_tick"],
        terminal_step=end["step"],
        travel_cm=travel,
        drive_steps=drive_steps,
        steer_steps=steer_steps,
        peak_yaw_deg=round(peak_yaw, 3),
        genuine_approach=bool(
            travel >= 30
            and drive_steps >= 10
            and steer_steps >= 3
            and peak_yaw >= 3
            and not start["arrived"]
            and end["arrived"]
        ),
    )
    if seed in REPLAYS:
        replay, sent, _ = run(sim, scenario, seed, split=split, actions=actions)
        row["exact_state_replay"] = states == replay
        row["same_trajectory"] = bool(
            sent == actions
            and same_trajectory(states, replay)
            and [s["base_yaw"] for s in states] == [s["base_yaw"] for s in replay]
        )
    return row


def negative(sim, scenario, split, seed, control):
    sim.reset(scenario, seed, "none", split=split)
    expert = Expert(sim.spec)
    if control == "wrong_target":
        foil = sim.spec["foil"]
        expert.s = dict(sim.spec, asset=foil, bounds=ASSETS[foil]["bounds"])
    elif control == "no_locomotion":
        expert.s = dict(sim.spec, route="")
    idle = np.array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0])
    while not sim.ended:
        state = sim.audit
        if control == "idle":
            action = idle
        elif control == "wrong_target":
            action = expert.action(
                dict(
                    state,
                    object=state["foil_position"],
                    object_rotation=state["foil_rotation"],
                )
            )
        else:
            action = expert.action(state)
            if control == "open_grip":
                action[6] = 1.0
            elif control == "no_locomotion":
                action = np.r_[action, 0.0, 0.0]
        sim.step(action)
    return dict(
        seed=seed,
        control=control,
        success=bool(sim.audit["success"]),
        wrong_target=bool(sim.audit["wrong_target"]),
        timeout=bool(sim.audit["timeout"]),
    )


def qualify_split(split):
    pairs, stationary = [], []
    frozen_pairs = json.loads(
        (
            PROJECT / "results/core_v2a_freeze" / f"qualification_{split}.json"
        ).read_text()
    )["pairs"]
    with (
        world(f"{split}-after") as sim,
        world(f"{split}-before", baseline=True) as frozen,
    ):
        for scenario in LOCOMOTION:
            rows = [positive(sim, scenario, split, seed) for seed in SEEDS]
            controls = ["idle", "no_locomotion", "wrong_target"]
            if scenario.endswith("/lift"):
                controls.append("open_grip")
            negatives = [
                negative(sim, scenario, split, seed, mode)
                for mode in controls
                for seed in REPLAYS
            ]
            result = dict(
                scenario=scenario,
                attempts=len(rows),
                successes=sum(row["success"] for row in rows),
                genuine_approaches=sum(row["genuine_approach"] for row in rows),
                replays=sum(row.get("same_trajectory", False) for row in rows),
                false_positives=sum(row["success"] for row in negatives),
                rows=rows,
                negative_controls=negatives,
            )
            pairs.append(result)
            print(
                split,
                scenario,
                {k: v for k, v in result.items() if isinstance(v, int)},
                flush=True,
            )
            save_shard(split, pairs, stationary)
        for scenario in SCENARIOS:
            eligible = sorted(
                row["asset"]
                for row in frozen_pairs
                if row["scenario"] == scenario and row["expert_gate"]
            )
            for seed in SEEDS[:10]:
                selected = resolve(scenario, seed, split=split)["asset"]
                if selected not in eligible:
                    selected = eligible[(seed - SEEDS.start) % len(eligible)]
                kwargs = dict(split=split, asset=selected)
                before, actions, _ = run(frozen, scenario, seed, **kwargs)
                after, new_actions, _ = run(sim, scenario, seed, **kwargs)
                identical = before == after and actions == new_actions
                stationary.append(
                    dict(
                        scenario=scenario,
                        seed=seed,
                        asset=sim.spec["asset"],
                        baseline_success=bool(before[-1]["success"]),
                        success=bool(after[-1]["success"]),
                        exact_trace_and_commands=identical,
                        regression=not identical,
                    )
                )
            save_shard(split, pairs, stationary)


def save_shard(split, pairs, stationary):
    write_json(
        OUT / "runtime" / f"qualification-{split}.json",
        dict(
            split=split,
            slurm_job_id=os.environ["SLURM_JOB_ID"],
            candidate_sha256=binary_sha(PROJECT),
            baseline_sha256=binary_sha(BASELINE),
            locomotion=pairs,
            stationary=stationary,
        ),
    )


def assemble():
    shards = [
        json.loads((OUT / "runtime" / f"qualification-{split}.json").read_text())
        for split in ASSET_SPLITS
    ]
    if any(
        len(row["locomotion"]) != len(LOCOMOTION)
        or len(row["stationary"]) != 10 * len(SCENARIOS)
        or row["candidate_sha256"] != binary_sha(PROJECT)
        or row["baseline_sha256"] != EXPECTED_BINARY
        for row in shards
    ):
        raise RuntimeError("Incomplete or incompatible qualification shards")
    pairs = [pair for row in shards for pair in row["locomotion"]]
    stationary = [case for row in shards for case in row["stationary"]]
    totals = dict(
        expert_attempts=sum(p["attempts"] for p in pairs),
        expert_successes=sum(p["successes"] for p in pairs),
        genuine_approaches=sum(p["genuine_approaches"] for p in pairs),
        replay_attempts=len(pairs) * len(REPLAYS),
        replay_passes=sum(p["replays"] for p in pairs),
        exact_state_replays=sum(
            row.get("exact_state_replay", False)
            for pair in pairs
            for row in pair["rows"]
        ),
        negative_attempts=sum(len(p["negative_controls"]) for p in pairs),
        false_positives=sum(p["false_positives"] for p in pairs),
        stationary_attempts=len(stationary),
        stationary_successes=sum(r["success"] for r in stationary),
        stationary_regressions=sum(r["regression"] for r in stationary),
    )
    passed = all(
        p["successes"] >= 95
        and p["replays"] == len(REPLAYS)
        and p["false_positives"] == 0
        and all(row["genuine_approach"] for row in p["rows"] if row["success"])
        for p in pairs
    )
    write_json(
        OUT / "qualification.json",
        dict(
            passed=passed
            and totals["stationary_regressions"] == 0
            and totals["stationary_successes"] == totals["stationary_attempts"],
            seed_range=[SEEDS.start, SEEDS.stop - 1],
            replay_seeds=list(REPLAYS),
            minimum_successes_per_pair=95,
            totals=totals,
            splits=shards,
        ),
    )
    print(totals, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=(*ASSET_SPLITS, "assemble"))
    args = parser.parse_args()
    if args.split == "assemble":
        assemble()
    elif binary_sha(BASELINE) == EXPECTED_BINARY:
        qualify_split(args.split)
    else:
        raise RuntimeError("Frozen Core v2a editor binary has changed")


if __name__ == "__main__":
    main()
