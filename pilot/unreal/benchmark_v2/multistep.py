"""Ordered task evaluation at the frozen ChildPlay decision rate (10 Hz)."""

from functools import lru_cache
import json
from itertools import product
from struct import unpack_from

import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation

from ..benchmark.environment import VIEWS
from .babyview_envs import LIGHT_PRESETS, compile_scene, load_program
from .catalog import ASSETS, PROJECT, resolve
from .environment import ChildPlay
from .scenery import furnish

TASKS = ("lift_then_push", "push_then_lift", "lift_then_reach")
SCENARIOS = tuple(f"{room}/{task}" for room in ("floor", "highchair") for task in TASKS)
HORIZON = 200
GOAL_HALF = 4.8


@lru_cache(maxsize=32)
def cue(asset, finish):
    with Image.open(PROJECT / "Content/PlayV2/cues" / f"{asset}_{finish}.png") as im:
        return np.asarray(im.convert("RGB")).copy()


def scene(scenario, seed, room="everyday", finish="familiar", light_preset=None):
    if scenario not in SCENARIOS:
        raise ValueError(f"unknown scenario {scenario}")
    situation, task = scenario.split("/")
    first, second = task.split("_then_")
    object_a, object_b = {
        "push": ("cuboid_0", "block_0"),
        "lift": ("block_0", "cuboid_0"),
    }[first]
    second_is_native = first == "push"
    home = load_program(room) if room.startswith("bv_") else None
    spec = resolve(f"{situation}/lift", seed, "plain" if home else room, finish)
    if home:
        preset = light_preset or home.get("light_preset")
        if preset and preset not in LIGHT_PRESETS:
            raise ValueError("Unknown light preset")
        spec.update(room=room, light_preset=preset)
    rng = np.random.default_rng(seed)
    x, y = rng.uniform(-0.35, 0.35, 2)
    a_at = [22.5 + x, 1.8 + y, 0.06]
    b_at = [24.0 + x, 11.5 + y, 0.06]
    goal = [a_at[0] + 7.8, a_at[1], 0.02]
    if second == "push":
        goal = [b_at[0] + 8.5, b_at[1], 0.02]
    primary, foil = (object_b, object_a) if second_is_native else (object_a, object_b)
    spec.update(
        scenario=scenario,
        skill="composition",
        asset=primary,
        bounds=ASSETS[primary]["bounds"],
        pivot=ASSETS[primary].get("pivot", [0, 0, 0]),
        foil=foil,
        foil_pivot=[],
        start=b_at if second_is_native else a_at,
        foil_at=a_at if second_is_native else b_at,
        goal=goal,
        horizon=HORIZON,
    )
    spec["pieces"] = compile_scene(home, spec) if home else furnish(spec)
    if first == "push":
        for axis, sign in product(range(2), (-1, 1)):
            at = list(goal)
            at[axis] += sign * GOAL_HALF
            scale = [2 * GOAL_HALF, 2 * GOAL_HALF, 0.08]
            scale[axis] = 0.35
            spec["pieces"].append(["cube", *at, *scale, 0.08, 0.65, 0.4, 0, 0, 0, 0])
    return spec, (first, second), (object_a, object_b)


def body(audit, foil):
    if foil:
        return np.asarray(audit["foil_position"]), audit["foil_rotation"]
    return np.asarray(audit["object"]), audit["object_rotation"]


@lru_cache(maxsize=16)
def hull_vertices(asset):
    """Read the same convex vertex sets that the frozen native loader uses."""
    data = (PROJECT / "Content/PlayV2" / f"{asset}.mesh").read_bytes()
    magic, vertices, indices, hulls = unpack_from("<4I", data)
    if magic != 0x32565043 or not hulls:
        raise ValueError(f"missing ChildPlay collision hulls for {asset}")
    offset = 16 + 36 * vertices + 4 * indices
    points = []
    for _ in range(hulls):
        (count,) = unpack_from("<I", data, offset)
        offset += 4
        points.append(
            np.frombuffer(data, dtype="<f4", count=3 * count, offset=offset).reshape(
                -1, 3
            )
        )
        offset += 12 * count
    return np.concatenate(points)


def rotation(angles):
    # Unreal's Euler roll and pitch have the opposite sign to SciPy's.
    return Rotation.from_euler("xyz", np.asarray(angles) * [-1, -1, 1], degrees=True)


def bounds(asset, position, angles):
    points = rotation(angles).apply(hull_vertices(asset))
    return position + points.min(axis=0), position + points.max(axis=0)


def contact_distance(asset, position, angles, tip):
    local = rotation(angles).inv().apply(tip - position)
    low, high = ASSETS[asset]["bounds"]
    return float(np.linalg.norm(local - np.clip(local, low, high)))


class Sequence:
    def __init__(self, skills, assets, audit):
        self.first, self.second = skills
        self.assets = assets
        self.previous = audit
        self.stage1_step = None
        self.full_step = None
        self.order_violation = False
        self.preservation_failed = False
        self.dwell = 0
        self.lift_confirmed = False
        self.stage2_contact_step = None
        first_is_foil = self.first == "push"
        self.rest_a = bounds(assets[0], *body(audit, first_is_foil))[0][2]
        self.start_b, _ = body(audit, not first_is_foil)
        self.placed_a = None
        if self.second == "push":
            direction = np.asarray(audit["goal"])[:2] - self.start_b[:2]
            self.push_axis = direction / np.linalg.norm(direction)
        self.rest_b = bounds(assets[1], *body(audit, not first_is_foil))[0][2]

    @property
    def stage(self):
        return int(self.stage1_step is not None)

    @property
    def complete(self):
        return self.full_step is not None

    def update(self, audit):
        if audit["step"] != self.previous["step"] + 1:
            raise RuntimeError("expected consecutive Unreal decisions")
        if audit["tick"] - self.previous["tick"] not in (1, 2, 3):
            raise RuntimeError("unexpected Unreal tick increment")
        first_is_foil = self.first == "push"
        pos_a, angles_a = body(audit, first_is_foil)
        pos_b, angles_b = body(audit, not first_is_foil)
        low_a, high_a = bounds(self.assets[0], pos_a, angles_a)
        low_b, _ = bounds(self.assets[1], pos_b, angles_b)
        tip = np.asarray(audit["tip"])
        near_b = contact_distance(self.assets[1], pos_b, angles_b, tip)
        if self.second == "lift":
            stage2_active = low_b[2] >= self.rest_b + 8
            stage2_pass = stage2_active and bool(audit["grip"])
            stage2_contact = bool(audit["grip"])
        elif self.second == "push":
            old_b, _ = body(self.previous, True)
            displacement = (pos_b - self.start_b)[:2] @ self.push_axis
            stage2_active = abs(displacement) >= 6 or bool(audit["wrong_target"])
            stage2_pass = (
                displacement >= 6
                and abs(low_b[2] - self.rest_b) <= 0.35
                and np.linalg.norm(pos_b - old_b) <= 0.1
                and not audit["grip"]
            )
            stage2_contact = near_b <= 2.5 and np.linalg.norm(pos_b - old_b) > 0.1
        else:
            stage2_active = near_b <= 2.5
            stage2_pass = stage2_active and not audit["grip"]
            stage2_contact = stage2_pass

        release = not audit["grip"] and abs(low_a[2] - self.rest_a) <= 0.35
        if first_is_foil:
            goal = np.asarray(audit["goal"])[:2]
            maintained = bool(
                np.all(low_a[:2] >= goal - GOAL_HALF)
                and np.all(high_a[:2] <= goal + GOAL_HALF)
                and abs(low_a[2] - self.rest_a) <= 0.35
            )
            old_a, _ = body(self.previous, True)
            eligible = maintained and np.linalg.norm(pos_a - old_a) <= 0.1
            hold = 2
        else:
            maintained = release
            eligible = (
                release
                if self.lift_confirmed
                else bool(audit["grip"]) and low_a[2] >= self.rest_a + 8
            )
            hold = 3

        if self.stage == 0:
            self.order_violation |= bool(stage2_active)
            self.dwell = self.dwell + 1 if eligible else 0
            if self.dwell >= hold:
                self.dwell = 0
                if self.first == "lift" and not self.lift_confirmed:
                    self.lift_confirmed = True
                else:
                    self.stage1_step = audit["step"]
                    self.placed_a = pos_a
        else:
            if self.second == "push":
                maintained &= np.linalg.norm(pos_a - self.placed_a) < 4
            self.preservation_failed |= not maintained
            if stage2_contact and self.stage2_contact_step is None:
                self.stage2_contact_step = audit["step"]
            self.dwell = self.dwell + 1 if stage2_pass else 0
            if (
                self.dwell >= (2 if self.second == "push" else 3)
                and not self.order_violation
                and not self.preservation_failed
                and not audit["wrong_target"]
            ):
                self.full_step = audit["step"]
        self.previous = audit

    def metrics(self):
        return {
            "stage1_success": self.stage == 1,
            "stage2_success": self.complete,
            "full_sequence_success": self.complete,
            "stage1_step": self.stage1_step,
            "stage2_contact_step": self.stage2_contact_step,
            "full_step": self.full_step,
            "order_violation": self.order_violation,
            "preservation_failed": self.preservation_failed,
            "native_wrong_target": bool(self.previous["wrong_target"]),
        }


class MultiStep(ChildPlay):
    """ChildPlay observations with instructions and a stage-specific image cue.

    Read `metrics` for scoring and `audit` for the raw native state.
    """

    def reset(
        self,
        scenario,
        seed,
        camera=None,
        *,
        room="everyday",
        finish="familiar",
        light_preset=None,
    ):
        if camera is None:
            camera = "both" if self.render else "none"
        if camera not in VIEWS or (not self.render and camera != "none"):
            raise ValueError("requested camera is unavailable")
        self.spec, skills, self.assets = scene(
            scenario, seed, room, finish, light_preset
        )
        self.spec["views"] = VIEWS[camera]
        obs = self._exchange(
            json.dumps(self.spec, separators=(",", ":"), allow_nan=False)
        )
        if camera != "none" and not self._warm_rgb:
            obs = self._exchange(f"view {room} {finish} {VIEWS[camera]}")
            self._warm_rgb = True
        self.sequence = Sequence(skills, self.assets, self.audit)
        self.instructions = (
            {
                "push": "Push the rectangular block into the marked goal",
                "lift": "Lift the block and set it back down",
            }[skills[0]],
            {
                "push": "Push the rectangular block forward",
                "lift": "Lift the block. Keep the other block in goal",
                "reach": "Reach to the rectangular block",
            }[skills[1]],
        )
        return self._observation(obs)

    def _observation(self, obs):
        stage = self.sequence.stage
        obs.update(
            instruction=f"First, {self.instructions[0].lower()}. Then, {self.instructions[1].lower()}.",
            stage_instruction=self.instructions[stage] + ".",
            stage=stage,
            goal_rgb=cue(self.assets[stage], self.spec["finish"]).copy(),
        )
        return obs

    def observe(self, room, finish, camera="both"):
        ended = self.ended
        if room != self.spec["room"] or finish not in ("neutral", "familiar"):
            raise ValueError("choose the active room and a supported finish")
        if not self.render and camera != "none":
            raise ValueError("rendering is disabled")
        before = self.audit["tick"]
        obs = self._exchange(f"view {room} {finish} {VIEWS[camera]}")
        if self.audit["tick"] != before:
            raise RuntimeError("physics advanced during restyling")
        self.ended |= bool(self.audit["wrong_target"])
        self.ended |= ended
        self.spec["finish"] = finish
        return self._observation(obs)

    @property
    def metrics(self):
        return self.sequence.metrics()

    def step(self, action):
        if self.ended:
            raise RuntimeError("reset before stepping")
        action = np.asarray(action, dtype=np.float64)
        if action.shape != (7,) or not np.isfinite(action).all():
            raise ValueError("expected seven finite action values")
        obs = self._exchange("step " + " ".join(f"{value:.8f}" for value in action))
        self.sequence.update(self.audit)
        complete = self.sequence.complete
        terminated = bool(
            complete or self.audit["success"] or self.audit["wrong_target"]
        )
        truncated = bool(self.audit["timeout"] and not terminated)
        self.ended = terminated or truncated
        return self._observation(obs), float(complete), terminated, truncated
