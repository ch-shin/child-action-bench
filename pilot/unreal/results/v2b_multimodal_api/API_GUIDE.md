# ChildPlay multimodal API

Run from the repository root with an installed Unreal Engine 5.8.3 and the matching ChildReach binary. Set `UE_ROOT` to the engine directory. The Gymnasium wrapper additionally requires `gymnasium`.

```python
from pilot.unreal.benchmark_v2.gym_wrapper import ChildPlayGymEnv
env = ChildPlayGymEnv("floor/push", render_mode="rgb_array", reset_options={"goal_mode": "all"})
obs, info = env.reset(seed=23)
obs, reward, terminated, truncated, info_step = env.step(env.action_space.sample())
env.close()
```

Use `camera="none"` with the default `render_mode=None` for NullRHI. Use `camera="fixed"` or `camera="both"` for an external view. The wrapper fixes the scenario and camera at construction so the spaces stay stable across resets. Pass native reset overrides through `reset(options=...)`. The action space uses the native body-frame units, with three translation components in centimetres, three rotation components in degrees, and a gripper value in [0, 1]. Crawl and walk add normalized forward and turn commands. The simulator caps translation and rotation by vector magnitude.

## Goal observations

The native API remains available through `pilot.unreal.benchmark_v2.environment.ChildPlay`. A call to `world.reset("floor/push", 23, camera="head", goal_mode="all")` returns camera frames and proprioception alongside these fields.

| Field | Type | Meaning |
| --- | --- | --- |
| `goal_rgb` | uint8 RGB, 112 × 112 × 3 | Original studio thumbnail |
| `studio_cue` | uint8 RGB, 112 × 112 × 3 | Same pixels as `goal_rgb` |
| `in_scene_cue` | uint8 RGB, 112 × 112 × 3 | Egocentric crop from a dedicated reference reset |
| `instruction` | string | Command grounded in the resolved skill, asset appearance, slot, support surface and destination where applicable |
| `instructions_paraphrases` | tuple of three strings | Deterministic alternatives with the same task and referents |

`goal_mode` supports `studio` (default), `in_scene`, `language`, and `all`. Use `world.goal` for the selected subset. Every mode returns the fields above in observations. `swap_cue` changes the target asset and spatial wording on supported reach and lift resets. `world.observe(...)` updates the cue and language when switching finish without advancing physics.

The bundled bank contains 396 native Vulkan crops keyed by support situation, exact asset and finish. Each comes from frame zero of a separately authored `cue_reference` reset in a plain room with fixed reference placement. Reference resets have no benchmark seed. Query seed, slot, room, split, live frame, and evaluation rollouts do not enter crop selection. The reference bank depicts the held-out asset when the task supplies that asset as its goal. The index records hashes for the source reset, full RGB frame and returned crop, plus the crop bounds and archive checksum. Use `world.cue_provenance` to inspect the selected record.

## Visual randomization

```python
obs = world.reset(
    "floor/push", 23, camera="head", goal_mode="all", domain_rand_seed=100,
    visual_preset={"clutter": "high", "camera": "child_nod_jitter"},
)
```

Omit both randomization arguments for the Core v2a scenery and camera. Providing a seed or preset enables palette variation. Providing only a preset uses seed zero. Clutter accepts `none`, `low`, `medium`, and `high` for 0, 4, 8, and 16 **added** props. The underlying scenery still includes the selected room's furnishings. Preset strings can be used as shorthand for one setting. Camera accepts `standard` and `child_nod_jitter`, which adds deterministic pitch and yaw offsets to the head camera.

Palette changes use noncolliding surface caps and recolored noncolliding walls. The contrast guard enforces a 30-point absolute difference in Rec. 709 luma on the 0–255 material-albedo scale. It compares every sampled surface color with the target's representative mesh color and neutral material color. Rendered pixel luma also depends on light, shadows, exposure and tonemapping. Added props have `collide=0` and their bounding boxes lie outside the manipulation clearance volume.

## RLDS and LeRobot

`info["episode_metadata"]` on Gym reset contains the same JSON-serializable record as `export_episode_metadata(env.world)`. It includes task text, paraphrases, split, target identity and slot, cue provenance, visual settings, horizon and native action field names. The exporter emits episode metadata. A recorder supplies synchronized observation and action data.

For RLDS, store the record as episode metadata and write the camera, cue, proprioception and action tensors to the step dataset. Map Gym resets to `is_first`, the final recorded observation to `is_last`, and Gym `terminated` to `is_terminal`. For LeRobot, register `metadata["task"]` as the task string, map image arrays to `observation.images.*` and proprioception to `observation.state`, and retain the metadata as an episode sidecar.

## Verification

Run `python -m pytest -q pilot/unreal/benchmark_v2/test_multimodal_api.py` with `UE_ROOT` set to include the native tests. See [verification.json](verification.json) for the exact replay results and [the Vulkan showcase](multimodal_goal_and_dr_showcase.png) for aligned captures. The head camera's field of view can crop background props out of the showcase.
