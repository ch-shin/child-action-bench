"""Render two head-camera observations of a reach using the egogen floor fixture."""

import argparse
import json
import subprocess
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

import mujoco
import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation
from childviewsim.development.env import CaregiverEnv

WIDTH, HEIGHT, FPS, STEPS = 512, 384, 20, 104
ROTATION = Rotation.from_euler("y", -90, degrees=True).as_matrix()


def initial_state(env):
    env.reset(seed=0)
    for toy in (0, 2):
        env.data.qpos[env.toy_qids[toy]] += 1.7
    env.model.geom_rgba[env.toy_gids[1]] = [.80, .18, .08, 1.]
    mujoco.mj_forward(env.model, env.data)
    camera = env.model.camera("ego").id
    back = env.data.camera("ego").xpos - np.array([.065, .258, .027])
    back /= np.linalg.norm(back)
    right = np.array([1., 0., 0.]) - back[0] * back
    right /= np.linalg.norm(right)
    axes = np.column_stack((right, np.cross(back, right), back))
    parent_axes = env.data.xmat[env.model.cam_bodyid[camera]].reshape(3, 3)
    env.model.cam_quat[camera] = Rotation.from_matrix(parent_axes.T @ axes).as_quat()[[3, 0, 1, 2]]
    env.model.cam_fovy[camera] = 53
    mujoco.mj_forward(env.model, env.data)


def action_for(env, step, sweep_height):
    if step < 10:
        goal = [.128, .253, .110]
    elif step < 26:
        goal = [.130, .262, sweep_height]
    elif step < 78:
        goal = [-.040, .263, sweep_height]
    else:
        goal = [.035, .212, .135]
    action = np.zeros(9, np.float32)
    action[2:5] = np.clip((goal - env.target_pos) / .012, -1, 1)
    error = Rotation.from_matrix(ROTATION @ env.target_rot.T).as_rotvec()
    action[5:8] = np.clip(error / .05, -1, 1)
    return action


def video_writer(ffmpeg, path):
    # Lossless depth prevents future branch motion from changing earlier decoded controls.
    return subprocess.Popen([ffmpeg, "-loglevel", "error", "-y", "-f", "rawvideo",
                             "-pix_fmt", "rgb24", "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS),
                             "-i", "-", "-c:v", "libx264", "-threads", "2", "-crf", "0",
                             "-pix_fmt", "yuv420p", str(path)], stdin=subprocess.PIPE)


def camera_pixel(env, pos):
    cam = env.data.camera("ego")
    local = cam.xmat.reshape(3, 3).T @ (pos - cam.xpos)
    focal = .5 * HEIGHT / np.tan(np.deg2rad(53 / 2))
    return [WIDTH / 2 - focal * local[0] / local[2], HEIGHT / 2 + focal * local[1] / local[2]]


def run(scene, output, ffmpeg, name, sweep_height):
    with CaregiverEnv(condition="silent", model_path=scene, images=False, width=WIDTH,
                      height=HEIGHT) as env, ExitStack() as stack:
        initial_state(env)
        target = env.toy_gids[1]
        start = env.data.body("toy_1").xpos.copy()
        contacts, frames = [], []
        # The environment advances 25 MuJoCo steps per action. Read the contacts
        # inside each step, including brief taps between two video frames.
        advance = mujoco.mj_step

        def step_and_record(model, data):
            advance(model, data)
            for c in data.contact:
                if target not in (c.geom1, c.geom2) or c.dist > 0:
                    continue
                geom = c.geom2 if c.geom1 == target else c.geom1
                other = model.geom(geom).name
                if other.startswith(("collision_", "body_collision_child")):
                    contacts.append((round(float(data.time), 6), other))
        stack.enter_context(patch.object(mujoco, "mj_step", step_and_record))
        writers = [stack.enter_context(video_writer(ffmpeg, output / f"{name}_{kind}.mp4"))
                   for kind in ("sim", "depth")]
        for tick in range(STEPS + 1):
            action = action_for(env, tick, sweep_height) if tick < STEPS else None
            rgb = env.render()
            if name == "touch" and tick == 0:
                Image.fromarray(rgb).save(output / "initial.png")
            env.renderer.enable_depth_rendering()
            depth = env.renderer.render()
            env.renderer.disable_depth_rendering()
            # Inverse camera depth with a single fixed mapping across both videos.
            intensity = (1/depth.clip(.18, .46) - 1/.46) / (1/.18 - 1/.46)
            grey = np.uint8(np.clip(intensity, 0, 1) * 255)
            writers[0].stdin.write(rgb.tobytes())
            writers[1].stdin.write(grey.repeat(3, axis=1).tobytes())
            pos = env.data.body("toy_1").xpos.copy()
            thumb = env.data.geom("collision_finger1-3.R").xpos
            frames.append(dict(distal_thumb_xy_px=camera_pixel(env, thumb), tick=tick, time_s=tick/FPS, block_m=pos.tolist(),
                               block_xy_px=camera_pixel(env, pos), palm_m=env.data.site("palm").xpos.tolist(),
                               travel_mm=float(np.linalg.norm(pos[:2]-start[:2])*1000),
                               action=action.tolist() if action is not None else None))
            if action is not None:
                env.step(action)
        for writer in writers:
            writer.stdin.close()
            if writer.wait() != 0:
                raise RuntimeError("ffmpeg encoding failed")
        result = dict(physics_dt_s=env.model.opt.timestep, fps=FPS, sweep_height_m=sweep_height,
                      contacts=contacts, frames=frames)
        (output / f"{name}_truth.json").write_text(json.dumps(result, indent=1))
        print(name, "contacts", len(contacts), "first", contacts[:1], "peak/end motion (mm)",
              round(max(f["travel_mm"] for f in frames), 2), round(frames[-1]["travel_mm"], 2), flush=True)
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    touch = run(args.scene, args.output, args.ffmpeg, "touch", .120)
    miss = run(args.scene, args.output, args.ffmpeg, "miss", .140)
    assert touch["contacts"] and touch["contacts"][0][1].startswith("collision_finger")
    assert touch["frames"][-1]["travel_mm"] > 20
    assert not miss["contacts"] and max(f["travel_mm"] for f in miss["frames"]) < 1
