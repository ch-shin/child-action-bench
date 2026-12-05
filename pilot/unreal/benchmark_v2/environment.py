"""Interactive v2 simulator. Commands are in the child's body frame."""

import json
import time
import numpy as np
from PIL import Image
from ..benchmark.environment import ChildReach, VIEWS
from .catalog import PROJECT, resolve
from .goals import GOAL_MODES, in_scene_goal, instructions
from .scenery import drawer_frame, furnish
from .visual_randomization import jitter_camera, parameters, randomize_pieces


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
        goal_mode="studio",
        domain_rand_seed=None,
        visual_preset=None,
        bimanual=None,
    ):
        spec = resolve(
            scenario_id, seed, room, finish, split, asset, geometry, slot, swap_cue
        )
        if bimanual is not None:
            if not bimanual and spec.get("bimanual"):
                raise ValueError("scenario requires bimanual control")
            spec["bimanual"] = bool(bimanual)
        if not self.render and camera != "none":
            raise ValueError("camera requires rendering")
        if goal_mode not in GOAL_MODES:
            raise ValueError(f"goal_mode must be one of {GOAL_MODES}")
        config = parameters(domain_rand_seed, visual_preset)
        spec["views"] = VIEWS[camera]
        spec["pieces"] = randomize_pieces(
            spec, furnish(spec, photoreal=photoreal), config
        )
        jitter_camera(spec, config)
        if spec["skill"] == "pull_drawer":
            spec["fixture"] = drawer_frame(spec)
        if match_rooms:
            if room not in ("plain", "playroom"):
                raise ValueError("matched capture uses the plain and playroom settings")
            spec["other_room"] = "plain" if room == "playroom" else "playroom"
            alternate = dict(spec, room=spec["other_room"])
            spec["other_pieces"] = randomize_pieces(
                alternate, furnish(alternate, photoreal=photoreal), config
            )
        goals = self._load_goals(spec, finish)
        self.spec = spec
        self.goal_mode = goal_mode
        self.visual_config = config
        self._set_goals(goals, finish)
        command = json.dumps(spec, separators=(",", ":"), allow_nan=False)
        obs = self._exchange(command)
        if camera != "none" and not self._warm_rgb:
            # Wait once per worker for async Vulkan PropColor shader compilation so episode #1 has full materials.
            time.sleep(1.5)
            obs = self.observe(room, finish, camera)
            self._warm_rgb = True
            return obs
        return self._with_goals(obs)

    @staticmethod
    def _load_goals(spec, finish):
        with Image.open(
            PROJECT / "Content/PlayV2/cues" / f"{spec['asset']}_{finish}.png"
        ) as im:
            studio = np.asarray(im.convert("RGB")).copy()
        scene, provenance = in_scene_goal(spec, finish, studio=studio)
        return studio, scene, provenance, instructions(spec, finish)

    def _set_goals(self, goals, finish):
        self.cue, self._scene_cue, self.cue_provenance, self._language = goals
        self.goal_finish = finish

    def _with_goals(self, obs):
        obs["goal_rgb"] = self.cue.copy()
        obs["studio_cue"] = self.cue.copy()
        obs["in_scene_cue"] = self._scene_cue.copy()
        obs["instruction"], obs["instructions_paraphrases"] = self._language
        self._add_proprio(obs)
        return obs

    @property
    def goal(self):
        """Selected goal payload. The observations always carry all modalities."""
        choices = {
            "studio": ("studio_cue",),
            "in_scene": ("in_scene_cue",),
            "language": ("instruction", "instructions_paraphrases"),
            "all": (
                "studio_cue",
                "in_scene_cue",
                "instruction",
                "instructions_paraphrases",
            ),
        }
        payload = self._with_goals({})
        return {key: payload[key] for key in choices[self.goal_mode]}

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
        self._set_goals(self._load_goals(self.spec, finish), finish)
        return self._with_goals(obs)

    def _add_proprio(self, obs):
        if self.audit.get("bimanual"):
            obs["left_proprio"] = np.asarray(
                self.audit["left_palm_cm"]
                + self.audit["left_tip_cm"]
                + [self.audit["left_aperture_cm"]],
                dtype=np.float32,
            )

    def step(self, action, *, left_action=None):
        if self.ended:
            raise RuntimeError("reset before stepping")
        a = np.asarray(action, dtype=np.float64)
        n = 9 if self.spec["route"] else 7
        if left_action is not None:
            left = np.asarray(left_action, dtype=np.float64)
            if a.shape != (4,) or left.shape != (4,):
                raise ValueError("separate hand actions each require four values")
            a = np.r_[a, left]
        if a.shape not in ((4,), (8,), (n,)) or not np.isfinite(a).all():
            raise ValueError(f"expected 4, 8 or {n} finite action values")
        if a.size in (4, 8):
            command = json.dumps(
                {"action": np.round(a, 8).tolist()}, separators=(",", ":")
            )
        else:
            command = "step " + " ".join(f"{v:.8f}" for v in a)
        obs = self._exchange(command)
        self.ended |= bool(self.audit.get("wrong_target"))
        return (
            self._with_goals(obs),
            float(self.audit["success"]),
            bool(self.audit["success"] or self.audit.get("wrong_target")),
            bool(self.audit["timeout"]),
        )
