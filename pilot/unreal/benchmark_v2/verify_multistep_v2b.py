"""Scripted actions and live qualification for the continuous benchmark."""

import argparse
import hashlib
import os
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial.transform import Rotation

from .catalog import ASSETS
from .expert import Expert
from .multistep import MultiStep, SCENARIOS, body

IDLE = np.array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0])
CONTROLS = ("idle", "stage1_only", "stage2_only_wrong_order")
SHOWCASE = ("floor/lift_then_push", "highchair/push_then_lift", "floor/lift_then_reach")


def move(audit, target, roll=0, pitch=0, yaw=0, grip=1):
    delta = np.asarray(target) - np.asarray(audit["hand_state"][3:6]) - audit["base"]
    delta *= min(1.0, 1.5 / max(1e-8, np.linalg.norm(delta)))
    return np.r_[delta, roll, pitch, yaw, grip]


class Script:
    def __init__(self, world, mode):
        self.world = world
        self.mode = mode
        self.first = world.sequence.first
        self.controllers = {}
        self.lift_palm = None
        self.released = False
        self.transition = False
        self.ready = False

    def expert(self, skill, asset, audit):
        if skill not in self.controllers:
            spec = dict(
                self.world.spec,
                skill=skill,
                asset=asset,
                bounds=ASSETS[asset]["bounds"],
            )
            self.controllers[skill] = Expert(spec)
        return self.controllers[skill].action(audit)

    def reach(self, audit):
        pos, _ = body(audit, True)
        tip_goal = pos + [0, 0, 3.0]
        tip = np.asarray(audit["tip"])
        palm = np.asarray(audit["palm"])
        if np.linalg.norm(tip[:2] - tip_goal[:2]) > 0.75:
            tip_goal[2] += 5
        return move(audit, tip_goal - (tip - palm))

    def first_action(self, audit):
        if self.first == "push":
            if not self.ready:
                if audit["contact_tick"] < 0:
                    return self.expert("lift", self.world.assets[1], audit)
                if audit["grip"]:
                    return move(audit, audit["palm"])
                self.ready = True
                self.controllers.pop("lift", None)
            return self.expert(
                "push", self.world.assets[0], dict(audit, object=audit["foil_position"])
            )
        if audit["grip"] and self.lift_palm is None:
            self.lift_palm = np.asarray(audit["palm"])
        if self.world.sequence.lift_confirmed:
            if self.released or np.linalg.norm(audit["palm"] - self.lift_palm) <= 0.4:
                self.released = True
                return move(audit, self.lift_palm + [0, 0, 3])
            return move(audit, self.lift_palm, grip=0)
        return self.expert("lift", self.world.assets[0], audit)

    def second_action(self, audit):
        if self.world.sequence.second == "reach":
            return self.reach(audit)
        if self.world.sequence.second == "push":
            return self.expert(
                "push", self.world.assets[1], dict(audit, object=audit["foil_position"])
            )
        palm = np.asarray(audit["palm"])
        angles = np.asarray(audit["hand_state"][6:9]) * [-1, -1, 1]
        rotation = (
            Rotation.from_euler("xyz", angles, degrees=True)
            .inv()
            .as_rotvec(degrees=True)
        )
        if not self.transition and (np.linalg.norm(rotation) > 0.5 or palm[2] < 7):
            rotation *= min(1.0, 10.0 / max(0.01, np.linalg.norm(rotation)))
            target = palm.copy()
            target[2] = max(palm[2], 7.5)
            return move(audit, target, *rotation)
        self.transition = True
        return self.expert("lift", self.world.assets[1], audit)

    def action(self):
        audit = self.world.audit
        if self.mode == "idle":
            return IDLE
        if self.mode == "stage2_only_wrong_order":
            if self.world.sequence.second == "push" and audit["contact_tick"] < 0:
                # Establish native contact with A without lifting it.
                return self.expert("lift", self.world.assets[0], audit)
            return self.second_action(audit)
        if self.world.sequence.stage == 0:
            return self.first_action(audit)
        if self.mode == "stage1_only":
            return IDLE
        return self.second_action(audit)


def run_episode(
    world, scenario, seed, mode="expert", replay=None, capture=None, **reset
):
    obs = world.reset(scenario, seed, **reset)
    if capture:
        capture(obs, world.sequence)
    script = Script(world, mode)
    actions = []
    states = []
    while True:
        states.append(
            {key: value for key, value in world.audit.items() if key != "views"}
        )
        if world.ended:
            break
        if replay is None:
            action = script.action()
        else:
            action = replay[len(actions)] if len(actions) < len(replay) else IDLE
        actions.append([float(f"{value:.8f}") for value in action])
        obs, *_ = world.step(actions[-1])
        if capture:
            capture(obs, world.sequence)
    digest = hashlib.sha256(json.dumps(states, sort_keys=True).encode()).hexdigest()
    return {
        "scenario": scenario,
        "seed": seed,
        **world.sequence.metrics(),
        "native_success": bool(world.audit["success"]),
        "native_timeout": bool(world.audit["timeout"]),
        "last_step": world.audit["step"],
        "physics_sha256": digest,
    }, actions


def qualify(directory, scenarios, count):
    results = {}
    with MultiStep(render=False, log=directory / "nullrhi.log") as world:
        for scenario in scenarios:
            episodes, replays = [], []
            controls = {mode: [] for mode in CONTROLS}
            for seed in range(count):
                episode, actions = run_episode(world, scenario, seed)
                episodes.append(episode)
                if seed < 5:
                    repeated, _ = run_episode(world, scenario, seed, replay=actions)
                    replays.append(
                        episode == repeated and len(actions) == repeated["last_step"]
                    )
                    for mode in CONTROLS:
                        control, _ = run_episode(world, scenario, seed, mode)
                        controls[mode].append(control)
            results[scenario] = dict(
                episodes=episodes, exact_replays=replays, controls=controls
            )
            print(
                scenario,
                sum(ep["full_sequence_success"] for ep in episodes),
                "/",
                count,
                flush=True,
            )
    return results


def video_frame(obs, sequence):
    image = Image.new("RGB", (768, 320), "#17252b")
    image.paste(Image.fromarray(obs["head"]), (0, 32))
    image.paste(Image.fromarray(obs["fixed"]), (384, 32))
    draw = ImageDraw.Draw(image)
    draw.text((9, 10), "Head", fill="white")
    draw.text((393, 10), "Fixed", fill="white")
    badge = (
        "Full success"
        if sequence.complete
        else f"Stage {sequence.stage + 1}   {obs['stage_instruction']}"
    )
    if draw.textlength(badge) > 302:
        while draw.textlength(badge + "...") > 302:
            badge = badge[:-1]
        badge = badge.rstrip() + "..."
    draw.text((73, 10), badge, fill="#bcebd6")
    return image


def showcase(directory, render_flags):
    import imageio.v2 as imageio

    base_flags = os.environ["CHILD_BENCH_FLAGS"]
    reference = {}
    with MultiStep(render=False, log=directory / "nullrhi.log") as world:
        for scenario in SHOWCASE:
            reference[scenario] = run_episode(world, scenario, 0)
    os.environ["CHILD_BENCH_FLAGS"] = f"{base_flags} {render_flags}"
    evidence = {}
    grid = Image.new("RGB", (4 * 384, 3 * 322), "#17252b")
    draw = ImageDraw.Draw(grid)
    with (
        MultiStep(render=True, log=directory / "vulkan.log") as world,
        imageio.get_writer(
            directory / "multistep_demo.mp4",
            fps=10,
            mode="I",
            codec="libx264",
            pixelformat="yuv420p",
            ffmpeg_params=["-movflags", "+faststart"],
        ) as writer,
    ):
        for row, scenario in enumerate(SHOWCASE):
            frames = []

            def capture(obs, sequence):
                frames.append(video_frame(obs, sequence))

            expected, actions = reference[scenario]
            rendered, executed = run_episode(
                world, scenario, 0, replay=actions, capture=capture
            )
            evidence[scenario] = {
                "exact_parity": expected == rendered and actions == executed,
                "nullrhi": expected,
                "vulkan": rendered,
            }
            frames[0] = frames[0].copy()
            ImageDraw.Draw(frames[0]).text((10, 298), scenario, fill="white")
            moments = (
                ("Start", 0),
                ("Stage 1 Done", rendered["stage1_step"]),
                ("Stage 2 Contact", rendered["stage2_contact_step"]),
                ("Full Success", rendered["full_step"]),
            )
            for column, (label, index) in enumerate(moments):
                x, y = column * 384, row * 322
                if index is not None:
                    grid.paste(frames[index].crop((384, 32, 768, 320)), (x, y + 34))
                draw.text((x + 8, y + 3), scenario, fill="white")
                draw.text((x + 8, y + 18), label, fill="#bcebd6")
                if index is None:
                    draw.text((x + 12, y + 58), "Milestone not reached", fill="white")
            evidence[scenario]["frames"] = len(frames)
            for frame in frames:
                writer.append_data(np.asarray(frame))
    grid.save(directory / "multistep_keymoments.png")
    return evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--count", type=int, default=100)
    parser.add_argument("--scenario", action="append", choices=SCENARIOS)
    parser.add_argument("--vulkan-flags")
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.vulkan_flags is None:
        results = qualify(args.output.parent, args.scenario or SCENARIOS, args.count)
    else:
        results = showcase(args.output.parent, args.vulkan_flags)
    args.output.write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
