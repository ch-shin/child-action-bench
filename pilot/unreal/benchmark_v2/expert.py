"""State-informed replay controller; every movement goes through the policy API."""

import numpy as np
from scipy.spatial.transform import Rotation


class Expert:
    def __init__(self, spec):
        self.s = spec
        self.phase = 0
        self.initial = None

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
        hand = np.asarray(a["hand_state"])[3:6]
        cmd = rot @ hand + base
        grip = 1.0
        turn = 0.0
        roll = 0.0
        yaw = 0.0
        target = palm.copy()
        if s["route"] and base[0] < -0.5:
            return np.r_[
                np.zeros(6),
                1,
                np.clip(-base[0] / (1.8 if s["route"] == "crawl" else 3.2), 0, 1),
                0,
            ]
        axis = (goal - obj)[:2]
        if self.initial is None:
            self.initial = obj.copy()
            self.axis = axis / max(1e-6, np.linalg.norm(axis))
            self.release = goal.copy()
        if skill == "reach":
            offset = np.array([0, 3, 0])
            p = obj.copy()
            p[2] += bounds[1, 2] - 0.12
            if s["asset"].startswith(("ring_", "bowl_", "plate_", "cup_")):
                p[0] += 0.78 * bounds[1, 0]
            target = p - offset
            if self.phase == 0:
                target[2] += 4
                if np.linalg.norm(palm[:2] - target[:2]) < 0.4:
                    self.phase = 1
        elif skill == "push":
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
            height = max(0.52, min(1.15, bounds[1, 2] * 0.32))
            desired = np.r_[behind, height]
            if self.phase == 0:
                desired[2] = bounds[1, 2] + 4.0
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
                desired[:2] = tip[:2] + self.axis * np.clip(0.7 * remaining, 0.12, 1.2)
                if remaining < 1.5:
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
            if skill == "open":
                pinch = obj + np.array([bounds[0, 0] - 0.48, 0, bounds[1, 2] + 0.55])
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
            elif skill == "open":
                grip = 0.0
                pivot = obj + np.asarray(s["pivot"])
                angle = np.radians(min(82, max(0, a["progress"]) + 6))
                lever = self.pick - pivot
                target = pivot + np.array(
                    [
                        np.cos(angle) * lever[0] + np.sin(angle) * lever[2],
                        lever[1],
                        -np.sin(angle) * lever[0] + np.cos(angle) * lever[2],
                    ]
                )
                turn = min(6, max(0, 82 - a["progress"]))
            elif self.phase == 3:
                grip = 0.0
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
        if s["pose"] == "floor" and skill not in ("open", "push"):
            turn = np.clip(22.0 + a["hand_state"][7], -9.0, 9.0)
        delta = rot.T @ (target - cmd)
        speed = 0.32 if skill == "push" and self.phase == 2 else 1.8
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
                    self.lift_target = min(10.5, self.lift_target + 0.75)
                    targets[:, 2] += self.lift_target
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
