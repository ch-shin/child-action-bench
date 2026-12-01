"""Gymnasium interface and serializable VLA episode metadata."""

from copy import deepcopy
from numbers import Integral
from string import printable

import numpy as np

from .catalog import BIMANUAL_SCENARIOS, ROUTES


def export_episode_metadata(world):
    """Return episode-level fields for an RLDS episode or a LeRobot sidecar."""
    spec = world.spec
    seed, clutter, camera = world.visual_config or (None, "none", "standard")
    finish = world.goal_finish
    instruction, paraphrases = world._language
    action_fields = ["dx_cm", "dy_cm", "dz_cm", "rx_deg", "ry_deg", "rz_deg", "grip"]
    if spec["scenario"] in BIMANUAL_SCENARIOS:
        action_fields = [
            f"{side}_{field}"
            for side in ("right", "left")
            for field in ("dx_cm", "dy_cm", "dz_cm", "grip")
        ]
    elif spec["route"]:
        action_fields.extend(("forward", "turn"))
    return {
        "schema_version": 1,
        "episode_id": (
            f"{spec['scenario']}:{spec['split']}:{spec['seed']}:{spec['asset']}:"
            f"{spec['room']}:{finish}:{spec['slot']}:{world.goal_mode}:"
            f"{seed}:{clutter}:{camera}"
        ),
        "scenario": spec["scenario"],
        "skill": spec["skill"],
        "situation": spec["situation"],
        "split": spec["split"],
        "seed": spec["seed"],
        "asset": spec["asset"],
        "target_slot": spec["slot"],
        "swapped_cue": spec["swapped_cue"],
        "room": spec["room"],
        "finish": finish,
        "goal_mode": world.goal_mode,
        "task": instruction,
        "language_instruction": instruction,
        "instructions_paraphrases": list(paraphrases),
        "cue_provenance": deepcopy(world.cue_provenance),
        "domain_randomization": {"seed": seed, "clutter": clutter, "camera": camera},
        "horizon": spec["horizon"],
        "action_fields": action_fields,
    }


try:
    import gymnasium as gym
except ModuleNotFoundError as exc:
    if exc.name != "gymnasium":
        raise
    gym = None


class ChildPlayGymEnv(gym.Env if gym is not None else object):
    """A fixed-scenario Gymnasium environment with raw native action units."""

    metadata = {"render_modes": ["rgb_array"]}

    def __init__(
        self,
        scenario_id="floor/reach",
        *,
        camera=None,
        render_mode=None,
        reset_options=None,
        **world_options,
    ):
        if gym is None:
            raise ImportError("ChildPlayGymEnv requires gymnasium")
        from .catalog import scenario_ids
        from .environment import ChildPlay

        if scenario_id not in set(scenario_ids()):
            raise ValueError(f"unknown scenario {scenario_id}")
        if render_mode not in (None, "rgb_array"):
            raise ValueError("render_mode must be None or rgb_array")
        if camera is None:
            camera = "head" if render_mode == "rgb_array" else "none"
        if camera not in ("none", "head", "fixed", "both"):
            raise ValueError("unknown camera")
        if render_mode == "rgb_array" and camera == "none":
            raise ValueError("rgb_array requires a camera")
        self.scenario_id = scenario_id
        self.camera = camera
        self.render_mode = render_mode
        self.reset_options = dict(reset_options or {})
        low = [-1.8] * 3 + [-12] * 3 + [0]
        high = [1.8] * 3 + [12] * 3 + [1]
        if scenario_id in BIMANUAL_SCENARIOS:
            low = ([-1.8] * 3 + [0]) * 2
            high = ([1.8] * 3 + [1]) * 2
        elif scenario_id.split("/")[0] in ROUTES:
            low.extend([-1, -1])
            high.extend([1, 1])
        self.action_space = gym.spaces.Box(
            np.array(low, dtype=np.float32), np.array(high, dtype=np.float32)
        )
        text = gym.spaces.Text(512, charset=printable)
        spaces = {
            "proprio": gym.spaces.Box(-np.inf, np.inf, (12,), np.float32),
            "instruction": text,
            "instructions_paraphrases": gym.spaces.Tuple((text,) * 3),
        }
        if scenario_id in BIMANUAL_SCENARIOS or self.reset_options.get("bimanual"):
            spaces["left_proprio"] = gym.spaces.Box(-np.inf, np.inf, (7,), np.float32)
        for key in ("goal_rgb", "studio_cue", "in_scene_cue"):
            spaces[key] = gym.spaces.Box(0, 255, (112, 112, 3), np.uint8)
        for view in ("head", "fixed"):
            if camera in (view, "both"):
                spaces[view] = gym.spaces.Box(0, 255, (288, 384, 3), np.uint8)
        self.observation_space = gym.spaces.Dict(spaces)
        self.world = ChildPlay(render=camera != "none", **world_options)
        self._last = None

    def reset(self, *, seed=None, options=None):
        if seed is not None and (
            not isinstance(seed, Integral) or not 0 <= seed < 2**31
        ):
            raise ValueError("seed outside int32")
        super().reset(seed=seed)
        start = int(self.np_random.integers(2**31)) if seed is None else int(seed)
        self._last = self.world.reset(
            self.scenario_id,
            start,
            self.camera,
            **(self.reset_options | (options or {})),
        )
        return self._last, {"episode_metadata": export_episode_metadata(self.world)}

    def step(self, action):
        action = np.asarray(action, np.float32)
        if not self.action_space.contains(action):
            raise ValueError("action is outside the native action space")
        obs, reward, terminated, truncated = self.world.step(action)
        self._last = obs
        return obs, reward, terminated, truncated, {}

    def render(self):
        if self._last is not None and self.render_mode == "rgb_array":
            return self._last["fixed" if self.camera == "fixed" else "head"].copy()
        return None

    def close(self):
        self.world.close()
