"""Collect replay-verified pre-action observations from exactly paired expert demonstrations."""

import argparse
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image

if __package__:
    from .environment import ChildReach
    from .expert import Expert
else:
    from environment import ChildReach
    from expert import Expert


def policy_frame(rgb):
    # Preserve the native 4:3 frame. The feature extractor letterboxes to 224 square.
    if rgb.shape == (168, 224, 3):
        return rgb
    return np.asarray(
        Image.fromarray(rgb).resize(
            (224, 168), getattr(Image, "Resampling", Image).BILINEAR
        )
    )


def state_input(audit):
    return np.array(audit["block"] + audit["goal"], np.float32)


def record(env, task, finish, seed, render):
    obs = env.reset(seed, task, finish, "both" if render else "none")
    initial = dict(env.audit)
    expert = Expert(task, initial)
    rows = {k: [] for k in ["proprio", "state", "action"]}
    if render:
        rows.update(head=[], fixed=[])
    while not env.ended:
        action = expert.action(env.audit)
        rows["proprio"].append(obs["proprio"])
        rows["state"].append(state_input(env.audit))
        rows["action"].append(action)
        if render:
            for view in ("head", "fixed"):
                rows[view].append(policy_frame(obs[view]))
        obs, _, _, _ = env.step(action)
    final = env.audit
    ok = bool(final["success"])
    if ok:
        env.reset(seed, task, finish, "none")
        for action in rows["action"]:
            if env.ended:
                break
            env.step(action)
        keys = ["success", "step", "index_hits", "other_hits"]
        ok = all(final[key] == env.audit[key] for key in keys) and np.allclose(
            final["block"], env.audit["block"], atol=0.02
        )
    report = {
        "seed": seed,
        "task": task,
        "finish": finish,
        "accepted": bool(ok),
        "steps": final["step"],
        "start": initial["block"],
        "goal": initial["goal"],
        "min_corner_cm": final["min_corner_cm"],
    }
    return report, {
        k: np.asarray(v, dtype=np.uint8 if k in ("head", "fixed") else np.float32)
        for k, v in rows.items()
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--count", type=int, default=50)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--render", action="store_true")
    p.add_argument("--tasks", nargs="+", default=["reach", "push"])
    p.add_argument("--finishes", nargs="+", default=["plain", "toy"])
    args = p.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with ChildReach(render=args.render, log=args.output / "engine.log") as env:
        for task in args.tasks:
            for finish in args.finishes:
                dst = args.output / task / finish
                dst.mkdir(parents=True, exist_ok=True)
                for seed in range(args.seed, args.seed + args.count):
                    path = dst / f"{seed:06d}.npz"
                    if path.exists():
                        continue
                    report, arrays = record(env, task, finish, seed, args.render)
                    if report["accepted"]:
                        tmp = path.with_suffix(".tmp")
                        with tmp.open("wb") as f:
                            np.savez_compressed(f, **arrays, seed=seed)
                        os.replace(tmp, path)
                    with (dst / "attempts.jsonl").open("a") as f:
                        f.write(json.dumps(report) + "\n")
                print(
                    task, finish, len(list(dst.glob("*.npz"))), "accepted", flush=True
                )


if __name__ == "__main__":
    main()
