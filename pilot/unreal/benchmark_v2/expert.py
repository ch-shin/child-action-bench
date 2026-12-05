"""State-informed replay controller; every movement goes through the policy API."""

from functools import lru_cache
from struct import unpack_from

import numpy as np
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation

from .catalog import ASSETS, NEW_SKILLS, PROJECT


@lru_cache(maxsize=None)
def collision_hulls(asset):
    blob = (PROJECT / "Content/PlayV2" / f"{asset}.mesh").read_bytes()
    _, vertices, indices, pieces = unpack_from("<4sIII", blob)
    offset = 16 + 36 * vertices + 4 * indices
    hulls = []
    for _ in range(pieces):
        (size,) = unpack_from("<I", blob, offset)
        points = np.frombuffer(blob, "<f4", size * 3, offset + 4).reshape(-1, 3)
        hulls.append((points, ConvexHull(points).equations))
        offset += 4 + 12 * size
    return hulls


def opposed_grasp(hulls, orientation, facing):
    # Intersect parallel lines with each convex piece in the hand's frame.
    # The middle of a supported cross section places both pads on real faces.
    frame = facing.T @ orientation
    ranked = []
    for points, planes in hulls:
        points = points @ frame.T
        normals = planes[:, :3] @ frame.T
        low, high = points.min(axis=0), points.max(axis=0)
        x, z = np.meshgrid(
            np.linspace(low[0], high[0], 13)[1:-1],
            np.linspace(low[2], high[2], 13)[1:-1],
        )
        x, z = x.ravel(), z.ravel()
        distance = (
            normals[:, 0, None] * x + normals[:, 2, None] * z + planes[:, 3, None]
        )
        axis = normals[:, 1]
        top, bottom = axis > 1e-6, axis < -1e-6
        up = (-distance[top] / axis[top, None]).min(axis=0)
        down = (-distance[bottom] / axis[bottom, None]).max(axis=0)
        width = up - down
        valid = (width >= 1.0) & (width <= 4.5)
        valid &= (distance[~(top | bottom)] <= 1e-6).all(axis=0)
        if np.any(valid):
            y = (up + down) / 2
            score = abs(width - 2.7) + 0.22 * abs(x) + 0.10 * abs(y) - 0.2 * z
            i = np.argmin(np.where(valid, score, np.inf))
            ranked.append((score[i], frame.T @ np.array([x[i], y[i], z[i]])))
    return min(ranked, key=lambda entry: entry[0])[1] if ranked else None


# Local collision-hull contacts in centimeters for scans whose bounding-box
# center misses the solid geometry after the object settles.
REACH_POINTS = {
    "rattle_0": (-0.2901, 1.9186, 3.3412),
    "rattle_1": (-0.4415, 1.5561, 4.5274),
}
PINCH_POINTS = {"rattle_0": (-0.1240, 0.2838, 1.8645)}


def object_point(state, origin, local):
    angles = np.asarray(state["object_rotation"]) * [-1, -1, 1]
    return origin + Rotation.from_euler("xyz", angles, degrees=True).apply(local)


class Expert:
    def __init__(self, spec):
        self.scan_contacts = not spec["route"]
        self.s = spec
        self.phase = 0
        self.initial = None
        self.grasp_point = None
        self.book_roll = 0.0
        self.lid_turn = 0.0

    def action(self, a):
        s = self.s
        skill = s["skill"]
        if skill in ("bimanual_lift", "hold_and_open"):
            return self.bimanual_action(a)
        palm = np.asarray(a["palm"])
        obj = np.asarray(a["object"])
        goal = np.asarray(a["goal"])
        bounds = np.asarray(s["bounds"])
        base = np.asarray(a["base"])
        # The crawl support pitches the body; transform world desired displacement back to local.
        pitch = np.radians(-25 if s["pose"] == "crawl" else 0)
        rot = np.array(
            [
                [np.cos(pitch), 0, -np.sin(pitch)],
                [0, 1, 0],
                [np.sin(pitch), 0, np.cos(pitch)],
            ]
        )
        if s["route"]:
            facing = Rotation.from_euler("z", a["base_yaw"], degrees=True).as_matrix()
            rot = facing @ rot
        hand = np.asarray(a["hand_state"])[3:6]
        cmd = rot @ hand + base
        grip = 1.0
        turn = 0.0
        roll = 0.0
        yaw = 0.0
        target = palm.copy()
        if s["route"] and base[0] < -0.5:
            # Close the lateral offset early, then face the workspace squarely.
            remaining = -base[0]
            aim = np.degrees(np.arctan2(-base[1], max(remaining - 9, 6)))
            aim *= np.clip(remaining / 9, 0, 1)
            turn_base = np.clip((aim - a["base_yaw"]) / 6.5, -1, 1)
            speed = 1.8 if s["route"] == "crawl" else 3.2
            return np.r_[np.zeros(6), 1, np.clip(remaining / speed, 0, 1), turn_base]
        axis = (goal - obj)[:2]
        if self.initial is None:
            self.initial = obj.copy()
            self.axis = axis / max(1e-6, np.linalg.norm(axis))
            self.release = goal.copy()
        scanned_approach = (
            s["route"]
            and "texture_sha256" in ASSETS[s["asset"]]
            and s["asset"].startswith(("rattle_",))
        )
        if scanned_approach:
            hulls = collision_hulls(s["asset"])
            orientation = Rotation.from_euler(
                "xyz", np.asarray(a["object_rotation"]) * [-1, -1, 1], degrees=True
            ).as_matrix()
        if skill == "reach":
            offset = np.array([0, 3, 0])
            local = REACH_POINTS.get(s["asset"]) if self.scan_contacts else None
            if local is not None:
                p = object_point(a, obj, local)
            else:
                p = obj.copy()
                p[2] += bounds[1, 2] - 0.12
                if s["asset"].startswith(("ring_", "bowl_", "plate_", "cup_")):
                    p[0] += 0.78 * bounds[1, 0]
            if scanned_approach:
                vertices = np.concatenate([hull for hull, _ in hulls]) @ orientation.T
                p = obj + vertices[np.argmax(vertices[:, 2])] - [0, 0, 0.12]
            if s["route"]:
                offset = rot @ offset
            target = p - offset
            if self.phase == 0:
                target[2] += 4
                if np.linalg.norm(palm[:2] - target[:2]) < 0.4:
                    self.phase = 1
        elif skill in ("push", "roll"):
            clearance = np.abs(self.axis) @ np.max(abs(bounds[:, :2]), axis=0) + 1.15
            behind = self.initial[:2] - self.axis * clearance
            grip = 0.80
            angles = np.asarray(a["hand_state"][6:9]) * [-1, -1, 1]
            current = Rotation.from_euler("xyz", angles, degrees=True)
            pointing = Rotation.from_euler(
                "xyz", [-74, 32 if s["pose"] == "floor" else 12, 0], degrees=True
            )
            delta_rotation = (pointing * current.inv()).as_rotvec(degrees=True)
            roll, turn, yaw = delta_rotation * min(
                1.0, 10.0 / max(np.linalg.norm(delta_rotation), 0.001)
            )
            tip = np.asarray(a["tip"])
            height = s.get(
                "push_contact_height", max(0.52, min(1.15, bounds[1, 2] * 0.32))
            )
            desired = np.r_[behind, height]
            if self.phase == 0:
                desired[2] = max(bounds[1, 2] + 5.6, 8.2)
                if (
                    np.linalg.norm(delta_rotation) < 1.0
                    and np.linalg.norm(tip[:2] - behind) < 0.65
                ):
                    self.phase = 1
            elif self.phase == 1:
                if abs(tip[2] - height) < 0.55:
                    self.phase = 2
            elif self.phase == 2:
                remaining = np.dot(goal[:2] - obj[:2], self.axis)
                travel = np.dot(obj[:2] - self.initial[:2], self.axis)
                step_push = 1.6 if skill == "roll" else np.clip(0.7 * remaining, 0.12, 1.2)
                desired[:2] = tip[:2] + self.axis * step_push
                if (skill == "roll" and travel >= 8.4) or (skill == "push" and remaining < 0.45):
                    self.phase = 3
                    self.release = tip.copy()
            else:
                desired = self.release + [0, 0, 6.0]
            target = desired - (tip - palm)
        else:
            pinch = (
                obj
                + np.r_[
                    (bounds[0, :2] + bounds[1, :2]) / 2, max(0.68, bounds[1, 2] * 0.54)
                ]
            )
            if s["asset"].startswith("ring_"):
                pinch[0] += 0.75 * bounds[1, 0]
            if s["asset"].startswith("spoon_"):
                pinch[0] += 1.5
            if self.scan_contacts and self.phase < 3 and s["asset"] in PINCH_POINTS:
                pinch = object_point(a, obj, PINCH_POINTS[s["asset"]])
            if skill == "pull_drawer":
                pinch = obj + [-6.25, 0, 2.6]
            if scanned_approach:
                if self.grasp_point is None:
                    self.grasp_point = opposed_grasp(hulls, orientation, facing)
                if self.grasp_point is not None:
                    pinch = obj + orientation @ self.grasp_point
            if skill == "open":
                pinch = obj + np.array([bounds[0, 0] - 0.48, 0, bounds[1, 2] + 0.55])
            if skill == "open_book":
                pinch = obj + np.array([0.0, bounds[1, 1] - 0.35, bounds[1, 2] + 0.58])
            if skill == "pour":
                # Hold cup / mug / sippy / bottle around its lower body/bottom (never sticking fingers into the open top!)
                pinch = obj + np.array([0.0, 0.0, max(0.85, bounds[1, 2] * 0.34)])
            if self.phase == 0:
                target = pinch + [0, 0, 5]
                if np.linalg.norm(palm - target) < 0.45:
                    self.phase = 1
            elif self.phase == 1:
                target = pinch
                if np.linalg.norm(palm - target) < 0.72:
                    self.phase = 2
            elif self.phase == 2:
                target = pinch
                grip = max(0, (a["hand_state"][9] - 0.52 - 1.05) / 4.95)
                if a["grip"]:
                    self.phase = 3
                    self.pick = palm.copy()
                    self.pick_offset = palm - obj
            elif skill == "open":
                grip = 0.0
                pivot = obj + np.asarray(s["pivot"])
                angle = np.radians(min(82, max(0, a["progress"]) + 10))
                lever = self.pick - pivot
                target = pivot + np.array(
                    [
                        np.cos(angle) * lever[0] + np.sin(angle) * lever[2],
                        lever[1],
                        -np.sin(angle) * lever[0] + np.cos(angle) * lever[2],
                    ]
                )
                # Bounded gentle wrist pitch (+0 -> +32 deg) while the lid pivots freely between fingertips!
                desired_turn = min(32.0, max(0.0, a["progress"]) * 0.40)
                turn = float(np.clip(desired_turn - self.lid_turn, -5.0, 5.0))
                self.lid_turn += turn
            elif skill == "open_book":
                # Flip front cover smoothly RIGHT-TO-LEFT around the left spine (X-axis hinge!)
                grip = 0.0
                pivot = obj + np.asarray(s["pivot"])
                angle = np.radians(min(120, max(0, a["progress"]) + 14))
                lever = self.pick - pivot
                target = pivot + np.array(
                    [
                        lever[0],
                        np.cos(angle) * lever[1] - np.sin(angle) * lever[2],
                        np.sin(angle) * lever[1] + np.cos(angle) * lever[2],
                    ]
                )
                # Gentle bounded POSITIVE X-roll (+0 -> +36 deg) follows right-to-left page turn naturally
                # while the cover pivots smoothly between thumb & index finger!
                desired_roll = min(36.0, max(0.0, a["progress"]) * 0.34)
                roll = float(np.clip(desired_roll - self.book_roll, -5.0, 5.0))
                self.book_roll += roll
            elif skill == "pour":
                grip = 0.0
                pour_z = 5.8 if s["pose"] != "floor" else 8.4
                pour_xy = np.array([goal[0], goal[1] + 2.0])
                if self.phase == 3:
                    target = self.pick + [max(0.0, goal[0] - self.pick[0]) * 0.5, 0, pour_z]
                    if palm[2] > self.pick[2] + pour_z - 0.8:
                        self.phase = 4
                elif self.phase == 4:
                    target = np.r_[pour_xy, self.pick[2] + pour_z]
                    if np.linalg.norm(target[:2] - palm[:2]) < 0.6:
                        self.phase = 5
                else:
                    target = np.r_[pour_xy, self.pick[2] + pour_z - 0.2]
                    # Positive X-roll in Unreal's left-handed frame tilts +Z toward -Y (LEFT, away from the right hand into the bowl!)
                    roll = min(10.0, max(0.0, 72.0 - a["progress"]))
            elif skill in ("stack", "insert", "pull_drawer"):
                grip = 0.0
                if skill == "pull_drawer":
                    target = self.initial + self.pick_offset - [10.7, 0, 0]
                elif self.phase == 3:
                    target = self.initial + self.pick_offset + [0, 0, 8.4]
                    if obj[2] >= 7.8:
                        self.phase = 4
                elif self.phase == 4:
                    target = np.r_[goal[:2], self.initial[2] + 8.4] + self.pick_offset
                    if (
                        a["carried_over_goal"]
                        and np.linalg.norm(obj[:2] - goal[:2]) < 0.16
                    ):
                        self.phase = 5
                elif self.phase == 5:
                    target = goal + self.pick_offset + [0, 0, 0.15]
                    if abs(obj[2] - goal[2]) < 0.23:
                        self.phase = 6
                        self.release = palm.copy()
                else:
                    grip = 1.0
                    target = self.release + [0, 0, 5.0]
            elif self.phase == 3:
                grip = 0.0
                if skill == "lift" and s["pose"] != "floor":
                    # Natural comfortable lift in front of chest (centered in head cam, never hits chin)
                    fwd = max(0.0, 27.5 - self.pick[0])
                    target = self.pick + [fwd, 0, 6.8]
                else:
                    target = self.pick + [0, 0, 10.0]
                if skill == "place" and palm[2] > self.pick[2] + 9:
                    self.phase = 4
            elif self.phase == 4:
                grip = 0.0
                target = np.r_[goal[:2], self.pick[2] + 10]
                if np.linalg.norm(target[:2] - palm[:2]) < 0.5:
                    self.phase = 5
            elif self.phase == 5:
                grip = 0.0
                target = np.r_[goal[:2], self.pick[2] + 1.5]
                if (
                    abs(palm[2] - target[2]) < 0.5
                    or obj[2] + bounds[1, 2] < s["interior"][3] - 0.2
                ):
                    self.phase = 6
            else:
                target = np.r_[goal[:2], self.pick[2] + 10]
        if s["pose"] == "floor" and (
            skill not in ("open", "open_book", "push", "roll", "pour")
            or (skill == "open_book" and self.phase < 3)
        ):
            turn = np.clip(22.0 + a["hand_state"][7], -9.0, 9.0)
        delta = rot.T @ (target - cmd)
        speed = 0.32 if skill == "push" and self.phase == 2 else (1.15 if skill == "roll" and self.phase == 2 else 1.8)
        if skill in ("stack", "insert") and self.phase >= 3:
            speed = 0.52 if self.phase <= 5 else 1.0
        if skill == "pull_drawer" and self.phase >= 3:
            speed = 0.68
        delta *= min(1, speed / max(np.linalg.norm(delta), 1e-8))
        return np.r_[delta, roll, turn, yaw, grip, ([0, 0] if s["route"] else [])]

    def bimanual_action(self, a):
        s = self.s
        lift = s["skill"] == "bimanual_lift"
        palms = np.array([a["right_palm_cm"], a["left_palm_cm"]])
        obj = np.asarray(a["object"])
        zones = np.asarray(s["hand_zones"])
        if self.initial is None:
            self.initial = obj.copy()
        right_origin = obj if lift else np.asarray(a["lid_position_cm"])
        targets = zones + [right_origin, obj]
        grip = np.ones(2)
        if self.phase == 0:
            targets[:, 2] += 3.0
            if np.max(np.linalg.norm(targets - palms, axis=1)) < 0.55:
                self.phase = 1
        elif self.phase == 1:
            if np.max(np.linalg.norm(targets - palms, axis=1)) < 0.50:
                self.phase = 2
        else:
            grip[:] = [0.0 if lift else 0.32, 0.0]
            if self.phase == 2 and a["left_grip"] and a["right_grip"]:
                self.phase = 3
                self.pick = palms.copy()
                self.lift_target = 0.0
            if self.phase == 3:
                targets = self.pick.copy()
                if lift:
                    max_lift = 9.5 if s["pose"] == "floor" else 6.8
                    self.lift_target = min(max_lift, self.lift_target + 0.65)
                    targets[:, 2] += self.lift_target
                    # Move lifted basket/bin gently forward so both hands & basket sit centered in head cam!
                    fwd = (4.5 if s["pose"] == "floor" else 3.5) * (self.lift_target / max_lift)
                    targets[:, 0] += fwd
                else:
                    self.lift_target = min(82.0, self.lift_target + 3.0)
                    pivot = self.initial + s["pivot"]
                    rotation = Rotation.from_rotvec(
                        [0, self.lift_target, 0], degrees=True
                    )
                    targets[0] = pivot + rotation.apply(self.pick[0] - pivot)
        delta = targets - palms
        delta *= np.minimum(1, 1.4 / np.maximum(np.linalg.norm(delta, axis=1), 1e-8))[
            :, None
        ]
        return np.r_[delta[0], grip[0], delta[1], grip[1]]
