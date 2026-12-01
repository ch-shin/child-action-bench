"""Collect complete, action-replayed paired demonstrations after protocol approval."""

import argparse
import hashlib
import json
import os
from collections import Counter
from contextlib import nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image
from ..benchmark.collect import policy_frame
from .catalog import CORE, CLASSIC_SKILLS, resolve, scenario_ids
from .environment import ChildPlay
from .qualify import run, same_trajectory
from .expert import Expert

CONDITIONS = [
    ("plain", "neutral"),
    ("plain", "familiar"),
    ("playroom", "neutral"),
    ("playroom", "familiar"),
]


def cue_frame(rgb):
    im = Image.fromarray(rgb).resize((168, 168), Image.Resampling.BILINEAR)
    canvas = Image.new("RGB", (224, 168), (225, 224, 218))
    canvas.paste(im, (28, 0))
    return np.asarray(canvas)


def privileged(state):
    return np.asarray(
        state["object"]
        + state["object_rotation"]
        + state["goal"]
        + state["foil_position"]
        + state["base"]
        + [state["base_yaw"], state["grip"]]
        + state["lid_rotation"]
        + [state["lifted"]],
        np.float32,
    )


def paired_episode(world, scenario, seed, split):
    world.reset(
        scenario,
        seed,
        "both" if world.render else "none",
        room="plain",
        finish="neutral",
        split=split,
        match_rooms=world.render,
    )
    expert = Expert(world.spec)
    states = []
    commands = []
    images = {c: [] for c in CONDITIONS} if world.render else {}
    while True:
        state = dict(world.audit)
        states.append(state)
        if world.ended:
            break
        for room, finish in images:
            obs = world.observe(room, finish)
            if any(
                value != world.audit[key]
                for key, value in state.items()
                if key != "views"
            ):
                raise RuntimeError("visual comparison changed native physics")
            obs["tick"] = world.audit["tick"]
            images[(room, finish)].append(obs)
        action = np.asarray(expert.action(state), dtype=np.float32)
        commands.append(action)
        if world.render:
            world.observe("playroom", "familiar", camera="none")
        world.step(action)
    return states, commands, images


def collect(world, root, scenario, seed, *, audit=None):
    dest = root / scenario / str(seed)

    def record(outcome):
        if audit is not None:
            audit.write(
                json.dumps(dict(scenario=scenario, seed=seed, outcome=outcome)) + "\n"
            )
            audit.flush()
        return outcome in ("verified", "existing")

    if (dest / "episode.json").is_file():
        return record("existing")
    dest.parent.mkdir(parents=True, exist_ok=True)
    states, commands, images = paired_episode(world, scenario, seed, "train")
    if not states[-1]["success"]:
        return record("expert_failure")
    replay, sent, _ = run(
        world,
        scenario,
        seed,
        split="train",
        room="plain",
        finish="neutral",
        actions=commands,
    )
    if not (np.array_equal(sent, commands) and same_trajectory(states, replay)):
        return record("replay_failure")
    with TemporaryDirectory(dir=dest.parent, prefix=".collect-") as work:
        temp = Path(work) / "episode"
        temp.mkdir()
        for (room, finish), frames in images.items():
            np.savez_compressed(
                temp / f"{room}-{finish}.npz",
                **{
                    view: np.stack([policy_frame(f[view]) for f in frames])
                    for view in ("head", "fixed")
                },
                cue=cue_frame(frames[0]["goal_rgb"]),
                tick=np.asarray([f["tick"] for f in frames], dtype=np.int64),
            )
        actions = np.asarray(commands, dtype=np.float32)
        np.savez(
            temp / "controls.npz",
            action=actions,
            proprio=np.asarray([s["hand_state"] for s in states[:-1]], np.float32),
            state=np.stack([privileged(s) for s in states[:-1]]),
            tick=np.asarray([s["tick"] for s in states[:-1]], dtype=np.int64),
        )
        manifest = dict(
            scenario=scenario,
            seed=seed,
            asset=world.spec["asset"],
            layout=world.spec["layout"],
            target_slot=world.spec["slot"],
            action_sha256=hashlib.sha256(actions.tobytes()).hexdigest(),
            replay_verified=True,
            terminal_tick=states[-1]["tick"],
            n=len(actions),
        )
        (temp / "episode.json").write_text(json.dumps(manifest) + "\n")
        try:
            os.rename(temp, dest)
        except OSError:
            if not (dest / "episode.json").is_file():
                raise
    return record("verified")


def collect_balanced(world, root, scenario, eligible, count, *, start=0, audit=None):
    assets = sorted(asset for sc, asset in eligible if sc == scenario)
    if not assets:
        raise ValueError(f"No qualified training assets for {scenario}")
    quotas = Counter(assets[i % len(assets)] for i in range(count))
    seeds = {asset: [] for asset in quotas}
    existing = set()
    for path in (root / scenario).glob("*/episode.json"):
        seed = int(path.parent.name)
        asset = resolve(scenario, seed, split="train")["asset"]
        if seed < start or asset not in quotas or len(seeds[asset]) == quotas[asset]:
            raise ValueError(
                f"Existing episode falls outside the requested quotas: {path}"
            )
        collect(world, root, scenario, seed, audit=audit)
        seeds[asset].append(seed)
        existing.add(seed)
    if len(existing) == count:
        return sorted(existing)
    remaining = count - len(existing)
    for seed in range(start, 50000):
        if seed in existing:
            continue
        asset = resolve(scenario, seed, split="train")["asset"]
        if asset in quotas and len(seeds[asset]) < quotas[asset]:
            if collect(world, root, scenario, seed, audit=audit):
                seeds[asset].append(seed)
                remaining -= 1
                if remaining == 0:
                    return sorted(seed for group in seeds.values() for seed in group)
    raise RuntimeError(f"{scenario} could not fill its replay-verified asset quotas")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument(
        "--scenarios",
        nargs="+",
        choices=list(scenario_ids()),
        default=[f"{sit}/{skill}" for sit in CORE for skill in CLASSIC_SKILLS],
    )
    p.add_argument("--per-scenario", type=int, default=100)
    p.add_argument("--start", type=int, default=0)
    p.add_argument(
        "--audit", type=Path, help="append an outcome for each attempted seed"
    )
    p.add_argument("--log", type=Path, help="Unreal log path")
    p.add_argument("--balance-assets", action="store_true")
    p.add_argument(
        "--eligibility",
        type=Path,
        help="collect only asset–scenario pairs passing the supplied training-split qualification",
    )
    a = p.parse_args()
    eligible = (
        {
            (r["scenario"], r["asset"])
            for r in json.loads(a.eligibility.read_text())["pairs"]
            if r["expert_gate"]
        }
        if a.eligibility
        else set()
    )
    if not 0 <= a.start < 50000:
        p.error("training seeds are 0–49999")
    if a.per_scenario < 1:
        p.error("--per-scenario must be positive")
    if a.balance_assets and not a.eligibility:
        p.error("--balance-assets requires --eligibility")
    audit_file = a.audit.open("a") if a.audit else nullcontext()
    with ChildPlay(log=a.log) as world, audit_file as audit:
        for name in a.scenarios:
            if a.balance_assets:
                seeds = collect_balanced(
                    world,
                    a.output,
                    name,
                    eligible,
                    a.per_scenario,
                    start=a.start,
                    audit=audit,
                )
                print(
                    f"{name} collected {len(seeds)} replay-verified demonstrations",
                    flush=True,
                )
                continue
            accepted = 0
            for seed in range(a.start, min(50000, a.start + 10 * a.per_scenario)):
                if (
                    a.eligibility
                    and (name, resolve(name, seed, split="train")["asset"])
                    not in eligible
                ):
                    continue
                accepted += collect(world, a.output, name, seed, audit=audit)
                if accepted == a.per_scenario:
                    break
            if accepted < a.per_scenario:
                raise RuntimeError(
                    f"{name} supplied only {accepted} replay-verified demonstrations"
                )
            print(
                f"{name} collected {accepted} replay-verified demonstrations",
                flush=True,
            )


if __name__ == "__main__":
    main()
