"""Compare matched neck actions in the neighboring egogen seated floor-play fixture."""

import argparse
import json
from pathlib import Path

import mujoco
import numpy as np
from PIL import Image, ImageDraw
from childviewsim.development.env import CaregiverEnv


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene_xml", type=Path)
    parser.add_argument("--figure", type=Path)
    args = parser.parse_args()
    env = CaregiverEnv(condition="silent", model_path=args.scene_xml, images=False,
                       width=180, height=320, vertical_fov=100)
    frames = []
    axes = []
    try:
        camera_id = env.model.camera("ego").id
        body_id = env.model.cam_bodyid[camera_id]
        parent = mujoco.mj_id2name(env.model, mujoco.mjtObj.mjOBJ_BODY, body_id)
        for turn in (-1, 0, 1):
            env.reset(seed=17)
            action = np.zeros(9, dtype=np.float32)
            action[0] = turn
            for _ in range(15):
                env.step(action)
            frames.append(env.render().copy())
            axes.append(-env.data.camera("ego").xmat.reshape(3, 3)[:, 2].copy())
        angle = np.rad2deg(np.arccos(np.clip(axes[0] @ axes[2], -1, 1)))
        print(json.dumps(dict(camera_parent=parent, frame_shape=list(frames[0].shape),
                              opposite_yaw_axis_angle_deg=float(angle),
                              mean_abs_rgb_change=float(np.abs(frames[0].astype(float) - frames[2]).mean()))))
        if args.figure:
            w, h = env.width, env.height
            sheet = Image.new("RGB", (3 * w, h + 28), "white")
            draw = ImageDraw.Draw(sheet)
            for i, frame in enumerate(frames):
                draw.text((w * i + 8, 7), ["Yaw input -1", "Yaw input 0", "Yaw input +1"][i], fill="black")
                sheet.paste(Image.fromarray(frame), (i * w, 28))
            sheet.save(args.figure)
    finally:
        env.close()


if __name__ == "__main__":
    main()
