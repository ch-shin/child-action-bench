"""Replay bounded expert commands and audit native outcomes on development starts."""

import argparse
import json
from pathlib import Path
import numpy as np
from .catalog import (
    BIMANUAL_SCENARIOS,
    scenario_ids,
    eligible_categories,
    ROUTES,
    SPLITS,
)
from .environment import ChildPlay
from .expert import Expert


def run(
    world, name, seed, camera="none", split=None, actions=None, asset=None, **visual
):
    split = split or ("train" if name in BIMANUAL_SCENARIOS else "dev")
    obs = world.reset(name, seed, camera, split=split, asset=asset, **visual)
    expert = Expert(world.spec)
    states = [dict(world.audit)]
    commands = []
    frames = [obs] if camera != "none" else []
    while not world.ended:
        if actions is not None and len(commands) >= len(actions):
            break
        a = expert.action(world.audit) if actions is None else actions[len(commands)]
        commands.append(np.asarray(a).tolist())
        obs, *_ = world.step(a)
        states.append(dict(world.audit))
        if camera != "none":
            frames.append(obs)
    return states, commands, frames


def same_trajectory(first, second):
    if len(first) != len(second):
        return False
    events = (
        "tick",
        "success",
        "timeout",
        "arrived",
        "grip",
        "lifted",
        "contact_tick",
        "hits",
        "wrong_target",
        "dwell",
    )
    coords = ("object", "foil_position", "tip", "palm", "base", "goal")
    angles = ("object_rotation", "foil_rotation", "lid_rotation")
    for x, y in zip(first, second):
        if any(x[k] != y[k] for k in events):
            return False
        if any(not np.allclose(x[k], y[k], rtol=0, atol=0.02) for k in coords):
            return False
        if any(
            max(abs((np.asarray(x[k]) - y[k] + 180) % 360 - 180)) > 0.15 for k in angles
        ):
            return False
        if abs(x["progress"] - y["progress"]) > 0.05:
            return False
    return True


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--count", type=int, default=100)
    p.add_argument("--start", type=int, default=64000)
    p.add_argument(
        "--scenario",
        nargs="+",
        choices=list(scenario_ids()),
        default=list(scenario_ids()),
    )
    p.add_argument("--asset")
    p.add_argument("--all-assets", action="store_true")
    p.add_argument("--split", choices=list(SPLITS))
    p.add_argument("--replay", action="store_true")
    args = p.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with ChildPlay(render=False) as world, args.output.open("x") as out:
        for s in args.scenario:
            route, skill = s.split("/")
            split = args.split or ("train" if s in BIMANUAL_SCENARIOS else "dev")
            targets = [args.asset]
            if (
                not eligible_categories(ROUTES.get(route, route), skill, split)
                and s in BIMANUAL_SCENARIOS
            ):
                continue
            if args.all_assets:
                targets = [
                    f"{cat}_{v}"
                    for cat in eligible_categories(
                        ROUTES.get(route, route), skill, split
                    )
                    for v in SPLITS[split]
                ]
            for target in targets:
                successes = 0
                for seed in range(args.start, args.start + args.count):
                    states, actions, _ = run(world, s, seed, asset=target, split=split)
                    row = dict(
                        scenario=s, seed=seed, asset=world.spec["asset"], **states[-1]
                    )
                    if args.replay:
                        replay, _, _ = run(
                            world,
                            s,
                            seed,
                            actions=actions,
                            asset=target,
                            split=split,
                        )
                        row["replay_ok"] = same_trajectory(states, replay)
                    out.write(json.dumps(row) + "\n")
                    out.flush()
                    successes += row["success"]
                print(s, target, successes, "/", args.count, flush=True)


if __name__ == "__main__":
    main()
