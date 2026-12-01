"""State-informed development expert. All motions use the same bounded relative action API."""

import numpy as np

if __package__:
    from .environment import ACTION_CM
else:
    from environment import ACTION_CM


class Expert:
    def __init__(self, task, initial):
        self.task = task
        self.start = np.asarray(initial["block"], np.float64)
        self.goal = np.asarray(initial["goal"], np.float64)
        axis = self.goal[:2] - self.start[:2]
        self.axis = axis / np.linalg.norm(axis)
        self.asset = initial.get("asset", 0)
        self.scan = bool(self.asset)
        self.half = np.asarray(initial.get("half_cm", [2.0, 2.0, 2.0]))
        self.phase = 0

    def action(self, audit):
        tip = np.asarray(audit["tip"])
        command = np.asarray(audit["command"])
        block = np.asarray(audit["block"])
        if self.task == "reach":
            target = block.copy()
            hover = max(6.0, block[2] + self.half[2] + 1.0)
            target[2] = (
                hover
                if self.phase == 0
                else (min(2.8, block[2] + 0.25) if self.scan else 2.8)
            )
            if np.linalg.norm(tip[:2] - block[:2]) < 0.7:
                self.phase = 1
        else:
            # Move above the starting contact, lower the index, push, then lift.
            clearance, z, side = 3.7, 1.75, np.zeros(2)
            if self.scan:
                clearance = 4.5 if self.asset == 3 else 2.8
                z = 2.0 if self.asset == 2 and self.axis[1] > -0.5 else 1.1
                if self.asset == 3 and self.axis[0] > 0.5:
                    side = -1.4 * np.array([-self.axis[1], self.axis[0]])
            behind = self.start[:2] - clearance * self.axis + side
            if self.phase == 0 and np.linalg.norm(tip[:2] - behind) < (
                0.8 if self.scan else 0.65
            ):
                self.phase = 1
            if self.phase == 1 and (
                abs(tip[2] - z) < (0.65 if self.scan else 0.48)
                or (self.scan and audit["index_hits"])
            ):
                self.phase = 2
            threshold = 1.0 if self.scan else 1.2
            if (
                self.phase == 2
                and np.dot(self.goal[:2] - block[:2], self.axis) < threshold
            ):
                self.release = command[:2].copy()
                self.phase = 3
            if self.phase == 0:
                target = np.r_[behind, 8.0]
            elif self.phase == 1:
                target = np.r_[behind, z]
            elif self.phase == 2:
                advance = 0.4 if self.scan else -0.5
                target = np.r_[self.goal[:2] + advance * self.axis + side, z]
            else:
                target = np.r_[self.release, 9.0]
        delta = target - command
        limit = 1.0 if self.task == "push" and self.phase == 2 else ACTION_CM
        return delta * min(1.0, limit / max(np.linalg.norm(delta), 1.0e-8))
