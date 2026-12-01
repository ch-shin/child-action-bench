"""Exercise same-start false positives and the two mid-reach target shifts in Chaos."""

import argparse
import json
from pathlib import Path

from environment import ChildReach
from expert import Expert
from validate import trial


def shifted_episode(env, seed, side):
    env.reset(seed, "reach", shift=side)
    policy = Expert("reach", env.audit)
    start_block = env.audit["block"]
    second_step = None
    while not env.ended:
        env.step(policy.action(env.audit))
        if env.audit["step"] == 2:
            second_step = env.audit["block"]
            assert abs(second_step[1] - start_block[1] - 5 * side) < 0.015
            assert env.audit["index_hits"] == 0
    assert second_step and env.audit["imposed_y_cm"] == 5 * side
    return dict(
        seed=seed,
        task="reach",
        controller="expert",
        shift=side,
        success=env.audit["success"],
        index_hits=env.audit["index_hits"],
        shifted_y_cm=second_step[1] - start_block[1],
        steps=env.audit["step"],
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--start", type=int, default=24000)
    p.add_argument("--count", type=int, default=100)
    a = p.parse_args()
    a.output.mkdir(parents=True, exist_ok=True)
    tmp = a.output / "episodes.partial"
    with (
        ChildReach(render=False, log=a.output / "engine.log") as env,
        tmp.open("w") as f,
    ):
        for seed in range(a.start, a.start + a.count):
            for side in (-1, 1):
                row = shifted_episode(env, seed, side)
                f.write(json.dumps(row) + "\n")
            for task, controller in [
                ("reach", "miss"),
                ("push", "miss"),
                ("push", "wrong_goal"),
            ]:
                result = trial(env, task, seed, "plain", "none", controller)
                row = dict(
                    seed=seed,
                    task=task,
                    controller=controller,
                    shift=0,
                    success=result["success"],
                    index_hits=result["final"]["index_hits"],
                    steps=result["final"]["step"],
                )
                f.write(json.dumps(row) + "\n")
            f.flush()
    tmp.replace(a.output / "episodes.jsonl")


if __name__ == "__main__":
    main()
