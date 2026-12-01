"""Qualify the v2b skills in native Chaos against the frozen Core v2a binary."""

import argparse
from hashlib import file_digest
import json
import os
from pathlib import Path
from unittest.mock import patch

from ..benchmark import environment as native
from .catalog import NEW_SCENARIOS, PROJECT
from .environment import ChildPlay
from .negative_controls import NEW_CONTROLS, one
from .qualify import run, same_trajectory
from .qualify_core_v2a import (
    BINARY,
    EXPECTED_BINARY,
    SCENARIOS as CORE_SCENARIOS,
    write_json,
)

SCENARIOS = tuple(
    f"{sit}/{skill}" for sit, skills in NEW_SCENARIOS.items() for skill in skills
)
SEEDS = range(64500, 64600)
REPLAY_SEEDS = range(64500, 64505)
CONTROL_SEEDS = range(65400, 65410)
CORE_SEEDS = range(64500, 64510)


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def same_replay(first, second, sent, actions):
    return (
        sent == actions
        and same_trajectory(first, second)
        and all(
            a.get(key) == b.get(key)
            for a, b in zip(first, second)
            for key in ("carried_over_goal", "fixture_contact")
        )
    )


def start_conditions(seed):
    return {"split": ("train", "dev", "instance_test")[seed % 3]}


def smoke(out):
    with ChildPlay(render=False) as world:
        for name in SCENARIOS:
            for seed in REPLAY_SEEDS:
                states, commands, _ = run(world, name, seed, **start_conditions(seed))
                write_json(
                    out / "runtime" / "smoke" / f"{name.replace('/', '-')}-{seed}.json",
                    dict(spec=world.spec, states=states, actions=commands),
                )
                print(
                    name,
                    seed,
                    *[
                        states[-1][k]
                        for k in (
                            "success",
                            "grip",
                            "lifted",
                            "wrong_target",
                            "progress",
                            "dwell",
                            "step",
                        )
                    ],
                    max(s["object"][2] for s in states),
                    flush=True,
                )


def qualify(world, name, out):
    rows = []
    controls = []
    slug = name.replace("/", "-")
    for seed in SEEDS:
        conditions = start_conditions(seed)
        states, actions, _ = run(world, name, seed, **conditions)
        row = dict(seed=seed, asset=world.spec["asset"], **conditions, **states[-1])
        if seed in REPLAY_SEEDS:
            replay, sent, _ = run(world, name, seed, actions=actions, **conditions)
            row["same_trajectory"] = same_replay(states, replay, sent, actions)
        if seed in REPLAY_SEEDS or not row["success"]:
            write_json(
                out / "runtime" / "qualification" / f"{slug}-{seed}.json",
                dict(spec=world.spec, states=states, actions=actions),
            )
        rows.append(row)
    for control in NEW_CONTROLS:
        for seed in CONTROL_SEEDS:
            state = one(
                world, *name.split("/"), seed, control, **start_conditions(seed)
            )
            controls.append(dict(seed=seed, control=control, **state))
    return dict(
        scenario=name,
        successes=sum(row["success"] for row in rows),
        attempts=len(rows),
        replay_passes=sum(bool(row.get("same_trajectory")) for row in rows),
        replay_attempts=len(REPLAY_SEEDS),
        false_positives=sum(row["success"] for row in controls),
        controls_run=len(controls),
        push_contacts=sum(
            row["hits"] > 0 for row in controls if row["control"] == "push_only"
        ),
        wrong_first_detected=sum(
            row["wrong_target"] for row in controls if row["control"] == "wrong_first"
        ),
        trials=rows,
        controls=controls,
    )


def regression(world, frozen):
    reference = json.loads(
        (PROJECT / "results/core_v2a_freeze/qualification_dev.json").read_text()
    )
    for name in CORE_SCENARIOS:
        assets = [
            p["asset"]
            for p in reference["pairs"]
            if p["scenario"] == name and p["expert_gate"] and p["successes"] == 100
        ]
        rows = []
        for index, seed in enumerate(CORE_SEEDS):
            asset = assets[index % len(assets)]
            states, actions, _ = run(frozen, name, seed, asset=asset)
            fresh, fresh_actions, _ = run(world, name, seed, asset=asset)
            replay, sent, _ = run(world, name, seed, asset=asset, actions=actions)
            rows.append(
                dict(
                    seed=seed,
                    asset=asset,
                    baseline_success=states[-1]["success"],
                    success=fresh[-1]["success"],
                    same_expert_actions=fresh_actions == actions,
                    same_trajectory=same_replay(states, replay, sent, actions),
                )
            )
        yield dict(
            scenario=name,
            baseline_successes=sum(row["baseline_success"] for row in rows),
            successes=sum(row["success"] for row in rows),
            attempts=len(rows),
            trajectory_matches=sum(row["same_trajectory"] for row in rows),
            expert_action_matches=sum(row["same_expert_actions"] for row in rows),
            trials=rows,
        )


def passed(report):
    return (
        len(report["qualification"]) == len(SCENARIOS)
        and all(
            row["attempts"] == 100
            and row["successes"] >= 95
            and row["replay_passes"] == row["replay_attempts"] == 5
            and row["false_positives"] == 0
            and row["controls_run"] == len(NEW_CONTROLS) * len(CONTROL_SEEDS)
            and row["wrong_first_detected"]
            == row["push_contacts"]
            == len(CONTROL_SEEDS)
            for row in report["qualification"]
        )
        and len(report["core_regression"]) == len(CORE_SCENARIOS)
        and all(
            row["baseline_successes"] == row["successes"] == row["attempts"] == 10
            and row["trajectory_matches"] == row["expert_action_matches"] == 10
            for row in report["core_regression"]
        )
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    out = args.output
    if args.smoke:
        smoke(out)
        return
    if (
        args.baseline is None
        or digest(args.baseline.parent / BINARY) != EXPECTED_BINARY
    ):
        parser.error(
            "provide a project with the frozen Core v2a editor binary via --baseline"
        )
    report = dict(
        build_sha256=digest(PROJECT / BINARY),
        baseline_sha256=EXPECTED_BINARY,
        nullrhi_job=os.environ.get("SLURM_JOB_ID"),
        qualification=[],
        core_regression=[],
    )
    with ChildPlay(render=False) as world:

        def save(row, group):
            report[group].append(row)
            write_json(out / "qualification.json", report)
            print(
                {k: v for k, v in row.items() if k not in ("trials", "controls")},
                flush=True,
            )

        for name in SCENARIOS:
            save(qualify(world, name, out), "qualification")
        with patch.object(native, "PROJECT", args.baseline.resolve()):
            frozen = ChildPlay(render=False)
        with frozen:
            for row in regression(world, frozen):
                save(row, "core_regression")
    report["nullrhi_passed"] = passed(report)
    write_json(out / "qualification.json", report)
    if not report["nullrhi_passed"]:
        raise SystemExit("One or more native qualification gates failed")


if __name__ == "__main__":
    main()
