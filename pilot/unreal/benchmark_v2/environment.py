"""Interactive v2 simulator. Commands are in the child's body frame."""

import json
import numpy as np
from PIL import Image
from ..benchmark.environment import ChildReach, VIEWS
from .catalog import PROJECT, resolve
from .scenery import furnish


class ChildPlay(ChildReach):
    game_mode = "ChildPlayMode"

    def __init__(self, **kwargs):
        self._warm_rgb = False
        flags = kwargs.pop("extra_flags", ())
        if "-PlayAuditMasks" in flags:
            self.observation_header_limit = 96_000
        super().__init__(
            extra_flags=("-BenchEV=-0.7", "-BenchGain=0.57", *flags), **kwargs
        )

    def reset(
        self,
        scenario_id,
        seed,
        camera="head",
        *,
        room="everyday",
        finish="familiar",
        split="train",
        asset=None,
        geometry="catalog",
        slot=None,
        swap_cue=False,
        match_rooms=False,
        photoreal=False,
    ):
        spec = resolve(
            scenario_id, seed, room, finish, split, asset, geometry, slot, swap_cue
        )
        if not self.render and camera != "none":
            raise ValueError("camera requires rendering")
        spec["views"] = VIEWS[camera]
        spec["pieces"] = furnish(spec, photoreal=photoreal)
        if match_rooms:
            if room not in ("plain", "playroom"):
                raise ValueError("matched capture uses the plain and playroom settings")
            spec["other_room"] = "plain" if room == "playroom" else "playroom"
            spec["other_pieces"] = furnish(
                dict(spec, room=spec["other_room"]), photoreal=photoreal
            )
        self.spec = spec
        with Image.open(
            PROJECT / "Content/PlayV2/cues" / f"{spec['asset']}_{finish}.png"
        ) as im:
            self.cue = np.asarray(im.convert("RGB")).copy()
        command = json.dumps(spec, separators=(",", ":"), allow_nan=False)
        obs = self._exchange(command)
        if camera != "none" and not self._warm_rgb:
            # Prime the first capture without resetting or advancing the episode.
            obs = self.observe(room, finish, camera)
            self._warm_rgb = True
            return obs
        obs["goal_rgb"] = self.cue.copy()
        return obs

    def observe(self, room, finish, camera="both"):
        if room not in (
            self.spec["room"],
            self.spec.get("other_room"),
        ) or finish not in ("neutral", "familiar"):
            raise ValueError("choose a room included at reset and a supported finish")
        if not self.render and camera != "none":
            raise ValueError("rendering is disabled")
        before = self.audit["tick"]
        obs = self._exchange(f"view {room} {finish} {VIEWS[camera]}")
        if self.audit["tick"] != before:
            raise RuntimeError("physics advanced during restyling")
        self.ended |= bool(self.audit["wrong_target"])
        with Image.open(
            PROJECT / "Content/PlayV2/cues" / f"{self.spec['asset']}_{finish}.png"
        ) as im:
            self.cue = np.asarray(im.convert("RGB")).copy()
        obs["goal_rgb"] = self.cue.copy()
        return obs

    def step(self, action):
        if self.ended:
            raise RuntimeError("reset before stepping")
        a = np.asarray(action, dtype=np.float64)
        n = 9 if self.spec["route"] else 7
        if a.shape != (n,) or not np.isfinite(a).all():
            raise ValueError(f"expected {n} finite action values")
        obs = self._exchange("step " + " ".join(f"{v:.8f}" for v in a))
        self.ended |= bool(self.audit.get("wrong_target"))
        obs["goal_rgb"] = self.cue.copy()
        return (
            obs,
            float(self.audit["success"]),
            bool(self.audit["success"] or self.audit.get("wrong_target")),
            bool(self.audit["timeout"]),
        )
