"""Record the actual initial UE state and matched camera extrinsics for each split."""

import argparse
import json
from pathlib import Path

import numpy as np

from environment import ChildReach


def initial(env, split, seed, task, asset):
    env.reset(seed, task, finish="plain", asset=asset, views="none")
    a = env.audit
    direction = np.asarray(a["goal"][:2]) - np.asarray(a["block"][:2])
    axis = int(np.argmax(abs(direction)))
    goal_direction = ("x" if axis == 0 else "y") + ("+" if direction[axis] > 0 else "-")
    return dict(
        split=split,
        seed=seed,
        task=task,
        asset=asset,
        goal_direction=goal_direction if task == "push" else None,
        **{
            k: a[k]
            for k in (
                "block",
                "goal",
                "tip",
                "command",
                "half_cm",
                "head_xyz_cm",
                "head_forward",
                "fixed_xyz_cm",
                "fixed_forward",
                "hfov_deg",
            )
        },
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    groups = [
        ("demonstrations", range(54), ["cube"]),
        ("policy_development", range(30000, 30032), ["cube"]),
        ("primary", range(100000, 100100), ["cube"]),
        ("shift", range(120000, 120050), ["cube"]),
        (
            "geometry_transfer",
            range(110000, 110100),
            ["baby_car", "bunny_racer", "crayon_box"],
        ),
    ]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    tmp = args.output.with_suffix(".partial")
    with ChildReach(render=True) as env, tmp.open("w") as out:
        for split, seeds, assets in groups:
            for asset in assets:
                for task in ("reach", "push"):
                    if (split == "shift" and task == "push") or (
                        split == "geometry_transfer"
                        and task == "push"
                        and asset != "baby_car"
                    ):
                        continue
                    for seed in seeds:
                        out.write(
                            json.dumps(initial(env, split, seed, task, asset)) + "\n"
                        )
                out.flush()
    tmp.replace(args.output)


if __name__ == "__main__":
    main()
