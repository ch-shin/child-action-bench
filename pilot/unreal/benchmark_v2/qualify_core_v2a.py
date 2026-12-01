"""Qualify Stationary Core v2a on Della, merge shards, and emit eligibility files."""

import argparse
from collections import defaultdict
from hashlib import file_digest
import json
import os
from pathlib import Path
import socket
import tempfile


from .catalog import ASSETS, PROJECT, SPLITS, eligible_categories
from .environment import ChildPlay
from .qualify import run, same_trajectory

OUT = PROJECT / "results/core_v2a_freeze"
POSITIONS = ("floor", "highchair")
SCENARIOS = tuple(
    f"{pose}/{skill}"
    for pose in POSITIONS
    for skill in ("reach", "lift", "push", "open")
)
ASSET_SPLITS = ("train", "dev", "instance_test", "category_test")
SEEDS = range(64500, 64600)
REPLAY_SEEDS = range(64500, 64505)
MIN_SUCCESS = 95
BINARY = "Binaries/Linux/libUnrealEditor-ChildReach.so"
EXPECTED_BINARY = "9e6a158f3738c2028219f4c7103bb33b70e748e2bc553bee5381e15de968afde"
FROZEN_INPUTS = (
    BINARY,
    "Config/DefaultEngine.ini",
    "benchmark/environment.py",
    "benchmark_v2/environment.py",
    "benchmark_v2/scenery.py",
    "benchmark_v2/catalog.py",
    "benchmark_v2/expert.py",
    "benchmark_v2/qualify.py",
    "benchmark_v2/negative_controls.py",
    "benchmark_v2/qualify_core_v2a.py",
    "Content/PlayV2/assets.json",
    "Content/PlayV2/floor.bin",
    "Content/PlayV2/chair.bin",
    "Content/PlayV2/arm_skin.bin",
)
END_FIELDS = (
    "success",
    "wrong_target",
    "timeout",
    "step",
    "contact_tick",
    "hits",
    "grip",
    "lifted",
    "progress",
    "dwell",
)


def fingerprint():
    digests = {}
    for relative in FROZEN_INPUTS:
        with (PROJECT / relative).open("rb") as stream:
            digests[relative] = file_digest(stream, "sha256").hexdigest()
    if digests[BINARY] != EXPECTED_BINARY:
        raise RuntimeError(f"Unexpected Unreal binary SHA-256: {digests[BINARY]}")
    return digests


def cases():
    for split in ASSET_SPLITS:
        for scenario in SCENARIOS:
            pose, skill = scenario.split("/")
            for category in eligible_categories(pose, skill, split):
                for variant in SPLITS[split]:
                    yield split, scenario, f"{category}_{variant}"


def pair_path(output, split, scenario, asset):
    return (
        output
        / "runtime/pairs"
        / split
        / scenario.replace("/", "_")
        / (asset + ".json")
    )


def write_json(path, data, *, compact=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as stream:
        json.dump(data, stream, indent=None if compact else 2, allow_nan=False)
        stream.write("\n")
    Path(stream.name).replace(path)


def outcome(states, skill):
    end = states[-1]
    if end["success"]:
        return "success"
    if end["wrong_target"]:
        return "wrong_target"
    if not end["timeout"]:
        raise RuntimeError("nonterminal trajectory")
    held = any(state["grip"] for state in states)
    if skill == "lift" and held and not end["grip"]:
        return "timeout_grasp_lost"
    if end["contact_tick"] < 0 and end["hits"] == 0:
        return "timeout_no_recorded_target_contact"
    if skill == "lift" and not held:
        return "timeout_contact_without_opposed_grasp"
    if skill == "lift" and not end["lifted"]:
        return "timeout_grasp_below_lift_threshold"
    if skill == "push" and end["progress"] < 1:
        return "timeout_insufficient_final_directed_progress"
    if skill == "open" and max(state["progress"] for state in states) < 60:
        return "timeout_hinge_below_open_threshold"
    return "timeout_after_contact_without_required_scoring_dwell"


def priority_diagnostic(scenario, asset):
    return (
        scenario in ("floor/reach", "floor/lift") and asset in ("rattle_0", "rattle_1")
    ) or (
        scenario == "highchair/push" and ASSETS[asset]["category"] in ("plate", "bowl")
    )


def diagnose(world, split, scenario, asset, rows):
    failed = [row["seed"] for row in rows if not row["success"]]
    failing_replays = [row["seed"] for row in rows if row.get("replay_ok") is False]
    sample = dict.fromkeys(
        [*REPLAY_SEEDS]
        if priority_diagnostic(scenario, asset)
        else [*failing_replays, *failed, *SEEDS]
    )
    probes = []
    for seed in list(sample)[:5]:
        states, commands, _ = run(world, scenario, seed, split=split, asset=asset)
        probes.append(
            dict(
                seed=seed,
                slot=world.spec["slot"],
                foil=world.spec["foil"],
                target_bounds_local_cm=world.spec["bounds"],
                outcome=outcome(states, scenario.split("/")[1]),
                states=states,
                actions=commands,
            )
        )
    return probes


def qualify_pair(world, split, scenario, asset):
    rows = []
    skill = scenario.split("/")[1]
    for seed in SEEDS:
        states, actions, _ = run(world, scenario, seed, split=split, asset=asset)
        if world.spec["asset"] != asset:
            raise RuntimeError(f"Unexpected target {world.spec['asset']}")
        row = {key: states[-1][key] for key in END_FIELDS}
        row.update(seed=seed, outcome=outcome(states, skill))
        if seed in REPLAY_SEEDS:
            replay, sent, _ = run(
                world, scenario, seed, split=split, asset=asset, actions=actions
            )
            row["replay_ok"] = bool(sent == actions and same_trajectory(states, replay))
        rows.append(row)
    successes = sum(row["success"] for row in rows)
    replay_passes = sum(row.get("replay_ok", False) for row in rows)
    item = dict(
        scenario=scenario,
        asset=asset,
        split=split,
        successes=successes,
        attempts=len(rows),
        replay_passes=replay_passes,
        replay_ok=replay_passes == len(REPLAY_SEEDS),
        expert_gate=successes >= MIN_SUCCESS and replay_passes == len(REPLAY_SEEDS),
        rows=rows,
    )
    if not item["expert_gate"] or priority_diagnostic(scenario, asset):
        item["diagnostic"] = diagnose(world, split, scenario, asset, rows)
    return item


def worker(output, rank, shards):
    inputs = fingerprint()
    assigned = []
    for split, scenario, asset in list(cases())[rank::shards]:
        path = pair_path(output, split, scenario, asset)
        if path.exists():
            validate(path, split, scenario, asset, inputs)
        else:
            assigned.append((split, scenario, asset, path))
    if not assigned:
        return
    worker_id = f"{os.environ['SLURM_JOB_ID']}-{rank}"
    host = socket.gethostname()
    with ChildPlay(render=False, log=output / "logs" / f"ue-{worker_id}.log") as world:
        for split, scenario, asset, path in assigned:
            pair = qualify_pair(world, split, scenario, asset)
            pair.update(frozen_inputs_sha256=inputs, host=host, worker_id=worker_id)
            write_json(path, pair, compact=True)
            print(
                split,
                scenario,
                asset,
                f"{pair['successes']}/{pair['attempts']}",
                f"{pair['replay_passes']}/{len(REPLAY_SEEDS)} replays",
                flush=True,
            )
    if fingerprint() != inputs:
        raise RuntimeError("Frozen inputs changed during qualification")


def validate(path, split, scenario, asset, inputs):
    pair = json.loads(path.read_text())
    rows = pair["rows"]
    if (
        (pair["split"], pair["scenario"], pair["asset"]) != (split, scenario, asset)
        or pair["frozen_inputs_sha256"] != inputs
        or pair["attempts"] != len(SEEDS)
        or [row["seed"] for row in rows] != list(SEEDS)
        or [row["seed"] for row in rows if "replay_ok" in row] != list(REPLAY_SEEDS)
        or sum(row["success"] for row in rows) != pair["successes"]
        or sum(row.get("replay_ok", False) for row in rows) != pair["replay_passes"]
        or pair["replay_ok"] != (pair["replay_passes"] == len(REPLAY_SEEDS))
        or pair["expert_gate"]
        != (pair["successes"] >= MIN_SUCCESS and pair["replay_ok"])
    ):
        raise ValueError(f"Invalid or incompatible evidence: {path}")
    return pair


def summarize(output):
    inputs = fingerprint()
    summaries = defaultdict(list)
    diagnostics = []
    for split, scenario, asset in cases():
        path = pair_path(output, split, scenario, asset)
        pair = validate(path, split, scenario, asset, inputs)
        relative = str(path.relative_to(output))
        summary = {
            k: pair[k]
            for k in (
                "scenario",
                "asset",
                "successes",
                "attempts",
                "replay_passes",
                "replay_ok",
                "expert_gate",
            )
        }
        summary["evidence"] = relative
        summaries[split].append(summary)
        if "diagnostic" in pair:
            probes = []
            for probe in pair["diagnostic"]:
                states = probe["states"]
                start, end = states[0], states[-1]
                probes.append(
                    dict(
                        seed=probe["seed"],
                        slot=probe["slot"],
                        foil=probe["foil"],
                        outcome=probe["outcome"],
                        initial_object_cm=start["object"],
                        initial_object_rotation_deg=start["object_rotation"],
                        terminal={
                            key: end[key]
                            for key in (
                                *END_FIELDS,
                                "tick",
                                "tip",
                                "palm",
                                "object",
                                "goal",
                                "object_rotation",
                            )
                        },
                        max_progress=max(state["progress"] for state in states),
                        max_dwell_ticks=max(state["dwell"] for state in states),
                        max_object_rise_cm=max(state["object"][2] for state in states)
                        - start["object"][2],
                        min_aperture_cm=min(state["hand_state"][9] for state in states),
                        ever_gripped=any(state["grip"] for state in states),
                    )
                )
            diagnostics.append(
                dict(
                    split=split,
                    **summary,
                    probes=probes,
                    all_qualification_outcomes={
                        label: sum(row["outcome"] == label for row in pair["rows"])
                        for label in sorted({row["outcome"] for row in pair["rows"]})
                    },
                )
            )
    for split, pairs in summaries.items():
        write_json(
            output / f"qualification_{split}.json",
            dict(
                split=split,
                starts=[SEEDS.start, SEEDS.stop - 1],
                replay_seeds=list(REPLAY_SEEDS),
                checked=len(pairs),
                expected=len(pairs),
                passed=sum(row["expert_gate"] for row in pairs),
                pairs=pairs,
            ),
        )
    write_json(
        output / "failure_diagnosis.json",
        dict(
            binary_sha256=inputs[BINARY],
            method="Five fresh resets per targeted or excluded pair; evidence links contain full actions and native state traces.",
            pairs=diagnostics,
        ),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("worker", "summarize"))
    parser.add_argument("--rank", type=int, default=0)
    parser.add_argument("--shards", type=int, default=1)
    args = parser.parse_args()
    if not 0 <= args.rank < args.shards:
        parser.error("expected 0 <= rank < shards")
    if args.stage == "worker":
        worker(OUT, args.rank, args.shards)
    else:
        summarize(OUT)


if __name__ == "__main__":
    main()
