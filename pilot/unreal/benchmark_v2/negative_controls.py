"""Exercise scoring failures with ordinary bounded actions and evaluator-only target locations."""

import argparse, json
from pathlib import Path
import numpy as np
from .environment import ChildPlay
from .expert import Expert
from .catalog import SKILLS, CORE


def one(world, sit, skill, seed, control):
    world.reset(f"{sit}/{skill}", seed, "none", split="dev")
    expert = Expert(world.spec)
    while not world.ended:
        state = world.audit
        action = np.array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0])
        if control == "wrong_first":
            # Present the expert an alternative target and geometry; only simulator state scores the trial.
            from .catalog import ASSETS

            other = world.spec["foil"]
            spec = dict(
                world.spec, asset=other, bounds=ASSETS[other]["bounds"], skill="reach"
            )
            expert.s = spec
            action = expert.action(dict(state, object=state["foil_position"]))
        elif control == "open_grip":
            action = expert.action(state)
            action[6] = 1.0
        elif control == "hold_over_basket":
            action = expert.action(state)
            if expert.phase >= 4:
                action[2] = max(0.0, action[2])
                action[6] = 0.0
        elif control == "wrong_way":
            alternate = 2 * np.asarray(state["object"]) - state["goal"]
            action = expert.action(dict(state, goal=alternate))
        world.step(action)
    return {
        k: world.audit[k]
        for k in (
            "success",
            "timeout",
            "wrong_target",
            "step",
            "lifted",
            "hits",
            "progress",
        )
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--count", type=int, default=3)
    a = p.parse_args()
    rows = []
    with ChildPlay(render=False) as world:
        for sit in CORE:
            for skill in SKILLS:
                tests = ["no_action", "wrong_first"] + {
                    "place": ["hold_over_basket"],
                    "lift": ["open_grip"],
                    "push": ["wrong_way"],
                }.get(skill, [])
                for control in tests:
                    for seed in range(65400, 65400 + a.count):
                        rows.append(
                            dict(
                                scenario=f"{sit}/{skill}",
                                asset_seed=seed,
                                control=control,
                                **one(world, sit, skill, seed, control),
                            )
                        )
    a.output.parent.mkdir(exist_ok=True, parents=True)
    a.output.write_text(json.dumps(rows, indent=2) + "\n")
    print(f"{len(rows)} controls, {sum(r['success'] for r in rows)} positive scores")


if __name__ == "__main__":
    main()
