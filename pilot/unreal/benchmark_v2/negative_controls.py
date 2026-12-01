"""Exercise scoring failures with ordinary bounded actions and evaluator-only target locations."""

import argparse
import json
from pathlib import Path

import numpy as np

from .catalog import ASSETS, CORE, SITUATIONS, SKILLS
from .environment import ChildPlay
from .expert import Expert


def one(world, sit, skill, seed, control, *, split="dev"):
    world.reset(f"{sit}/{skill}", seed, "none", split=split)
    expert = Expert(world.spec)
    while not world.ended:
        state = world.audit
        action = np.array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0])
        if control == "wrong_first":
            # Present the expert an alternative target and geometry; only simulator state scores the trial.
            other = world.spec["foil"]
            bounds = np.asarray(ASSETS[other]["bounds"])
            spec = dict(world.spec, asset=other, bounds=bounds, skill="reach")
            expert.s = spec
            aim = np.array(state["foil_position"])
            if skill == "open":
                # Approach the outside of the foil lid so the other fingers do
                # not brush the target lid while crossing the gap.
                side = np.sign(aim[1] - state["object"][1])
                edge = bounds[1, 1] if side > 0 else bounds[0, 1]
                aim[1] += 0.75 * edge
            action = expert.action(
                dict(state, object=aim, object_rotation=state["foil_rotation"])
            )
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


def control_plan(scenarios, count):
    for scenario in scenarios:
        skill = scenario.split("/")[1]
        tests = ["no_action", "wrong_first"] + {
            "place": ["hold_over_basket"],
            "lift": ["open_grip"],
            "push": ["wrong_way"],
        }.get(skill, [])
        for control in tests:
            for seed in range(65400, 65400 + count):
                yield scenario, seed, control


def run_controls(world, scenarios, count, *, split="dev"):
    return [
        dict(
            scenario=scenario,
            asset_seed=seed,
            control=control,
            **one(world, *scenario.split("/"), seed, control, split=split),
        )
        for scenario, seed, control in control_plan(scenarios, count)
    ]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--count", type=int, default=3)
    p.add_argument("--stationary", action="store_true")
    a = p.parse_args()
    scenarios = (
        [
            f"{sit}/{skill}"
            for sit, (_, skills, *_) in SITUATIONS.items()
            for skill in skills
        ]
        if a.stationary
        else [f"{sit}/{skill}" for sit in CORE for skill in SKILLS]
    )
    with ChildPlay(render=False) as world:
        rows = run_controls(world, scenarios, a.count)
    a.output.parent.mkdir(exist_ok=True, parents=True)
    a.output.write_text(json.dumps(rows, indent=2) + "\n")
    positives = sum(r["success"] for r in rows)
    print(f"{len(rows)} controls, {positives} positive scores")
    if a.stationary and positives:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
