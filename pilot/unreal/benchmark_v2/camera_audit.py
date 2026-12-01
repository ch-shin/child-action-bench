"""Measure target and goal pixel coverage at policy resolution with Unreal depth passes."""

import argparse
import json
from pathlib import Path
import numpy as np
from .catalog import BIMANUAL_SCENARIOS, scenario_ids
from .environment import ChildPlay
from .expert import Expert


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--seed", type=int, default=64000)
    a = p.parse_args()
    report = []
    with ChildPlay(extra_flags=("-BenchVisibility",)) as world:
        for scenario in scenario_ids():
            split = "train" if scenario in BIMANUAL_SCENARIOS else "dev"
            obs = world.reset(scenario, a.seed, "both", split=split)
            expert = Expert(world.spec)
            events = {}
            while True:
                state = world.audit
                event = (
                    "start"
                    if state["step"] == 0
                    else "contact"
                    if "contact" not in events
                    and (state["hits"] or state["grip"] or state["contact_tick"] >= 0)
                    else None
                )
                if world.ended:
                    event = "terminal"
                if event:
                    events[event] = {}
                    for view in ("head", "fixed"):
                        masks = state[view + "_pixels"]
                        rgb = obs[view] / 255.0
                        lum = rgb @ [0.2126, 0.7152, 0.0722]
                        labels = (
                            ["target", "goal", "foil"]
                            if len(masks) == 3
                            else ["target", "foil"]
                        )
                        events[event][view] = {
                            k: {"projected_pixels": p, "visible_pixels": v}
                            for k, (p, v) in zip(labels, masks)
                        }
                        events[event][view]["median_luma"] = float(np.median(lum))
                if world.ended:
                    break
                obs, *_ = world.step(expert.action(state))
            report.append(dict(scenario=scenario, seed=a.seed, events=events))
            a.output.write_text(json.dumps(report, indent=2) + "\n")
            print(scenario, flush=True)


if __name__ == "__main__":
    main()
