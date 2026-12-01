"""Exercise the live Python policy interface and write one row per attempted episode."""

import argparse
import json
import time
from pathlib import Path

import numpy as np
from PIL import Image

from environment import ChildReach
from expert import Expert


def trial(env, task, seed, finish, views, controller, save=None, asset="cube"):
    obs = env.reset(seed, task, finish, views, asset)
    initial = dict(env.audit)
    expert_start = initial
    if controller == "wrong_goal":
        expert_start = dict(initial)
        expert_start["goal"] = (
            2 * np.asarray(initial["block"]) - np.asarray(initial["goal"])
        ).tolist()
    policy = Expert(task, expert_start)
    trajectory = []
    images = {}
    while True:
        if save and (env.audit["step"] == 0 or env.audit["step"] % 4 == 0):
            for view in ("head", "fixed"):
                if view in obs:
                    images[(env.audit["step"], view)] = obs[view]
        action = (
            np.array([0.0, 0.0, 1.0])
            if controller == "miss"
            else policy.action(env.audit)
        )
        if save:
            trajectory.append({"state": env.audit, "action": action.tolist()})
        obs, reward, terminated, truncated = env.step(action)
        if terminated or truncated:
            break
    if save:
        save.mkdir(parents=True, exist_ok=True)
        for view in ("head", "fixed"):
            if view in obs:
                images[(env.audit["step"], view)] = obs[view]
        for (t, view), img in images.items():
            Image.fromarray(img).save(save / f"{t:02d}_{view}.png")
        (save / "trajectory.json").write_text(
            json.dumps({"transitions": trajectory, "final": env.audit})
        )
    return {
        "task": task,
        "seed": seed,
        "finish": finish,
        "asset": asset,
        "controller": controller,
        "initial": initial,
        "final": env.audit,
        "success": int(reward),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--count", type=int, default=8)
    parser.add_argument("--start", type=int, default=1000)
    parser.add_argument("--rgb", action="store_true")
    parser.add_argument("--asset", default="cube")
    parser.add_argument("--branch", action="store_true")
    parser.add_argument(
        "--examples",
        type=int,
        default=1,
        help="Number of initial seeds per cell to save as illustrated trajectories",
    )
    parser.add_argument(
        "--tasks", nargs="+", choices=["reach", "push"], default=["reach", "push"]
    )
    parser.add_argument(
        "--finishes",
        nargs="+",
        choices=["plain", "banded", "toy", "photo", "neutral"],
        default=["plain"],
    )
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    with (
        ChildReach(render=args.rgb, log=args.output / "engine.log") as env,
        (args.output / "episodes.jsonl").open("w") as f,
    ):
        for task in args.tasks:
            for finish in args.finishes:
                scores = []
                for seed in range(args.start, args.start + args.count):
                    views = "both" if args.rgb else "none"
                    controllers = (
                        ["expert", "miss", "expert"]
                        if args.branch and seed == args.start
                        else ["expert"]
                    )
                    if args.branch and seed == args.start and task == "push":
                        controllers.append("wrong_goal")
                    for j, controller in enumerate(controllers):
                        folder = (
                            args.output / f"{task}_{finish}_{seed}_{j}"
                            if seed < args.start + args.examples
                            or (not args.rgb and seed < args.start + 4)
                            else None
                        )
                        row = trial(
                            env,
                            task,
                            seed,
                            finish,
                            views,
                            controller,
                            folder,
                            args.asset,
                        )
                        f.write(json.dumps(row) + "\n")
                        f.flush()
                        if j == 0:
                            scores.append(row["success"])
                print(task, finish, sum(scores), "/", len(scores), flush=True)
    print(f"Elapsed {time.monotonic() - start:.2f} s", flush=True)


if __name__ == "__main__":
    main()
