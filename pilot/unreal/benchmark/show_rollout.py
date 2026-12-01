"""Record a trained policy's actions and two synchronized UE cameras on one specified start."""

import argparse
import json
import os
import subprocess
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont

from collect import policy_frame
from environment import ChildReach
from policy import Features, Head, body_features, tensor


def panel(obs, step, info, seed, final):
    image = Image.new("RGB", (800, 412), "#13202a")
    d = ImageDraw.Draw(image)
    bold = ImageFont.truetype("DejaVuSans-Bold.ttf", 21)
    normal = ImageFont.truetype("DejaVuSans.ttf", 15)
    task = {
        "reach": "Touch the block",
        "push": "Push the block inside the blue square",
    }[info["task"]]
    d.text((12, 9), task, font=bold, fill="white")
    status = (
        "success"
        if final["success"]
        else "timed out"
        if final["timeout"]
        else "in progress"
    )
    d.text(
        (12, 42),
        f"BabyView   |   {info['budget']} demonstrations   |   start {seed}   |   decision {step:02d}   |   {status}",
        font=normal,
        fill="#b6dce0",
    )
    for view, x, label in (
        ("head", 12, "Seated head camera"),
        ("fixed", 404, "Fixed camera"),
    ):
        image.paste(Image.fromarray(obs[view]), (x, 76))
        d.text(
            (x, 378),
            label
            + (
                "   ·   policy input"
                if view == info["view"]
                else "   ·   simultaneous recording"
            ),
            font=normal,
            fill="white",
        )
    return image


@torch.inference_mode()
def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("model", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--seed", type=int, default=100000)
    p.add_argument("--device", default="cuda")
    a = p.parse_args()
    torch.set_num_threads(1)
    info = torch.load(a.model, map_location="cpu", weights_only=True)
    mode, task, finish, view = [info[k] for k in ("mode", "task", "finish", "view")]
    if mode != "babyview":
        raise ValueError("This labeled preview expects a BabyView policy")
    features = Features(mode, a.device)
    head = Head(mode).to(a.device).eval()
    head.load_state_dict(info["weights"])
    a.output.mkdir(exist_ok=True, parents=True)
    frames, log = [], []
    with ChildReach(render=True) as env:
        obs = env.reset(a.seed, task, finish, "both")
        while True:
            frames.append(panel(obs, env.audit["step"], info, a.seed, env.audit))
            row = {"state": dict(env.audit)}
            log.append(row)
            if env.ended:
                break
            vision = features(policy_frame(obs[view])[None])
            action = (
                head(tensor(body_features(obs["proprio"])[None], a.device), vision)[0]
                .cpu()
                .numpy()
            )
            row["action"] = action.tolist()
            obs, *_ = env.step(action)
    stem = f"{task}_{finish}_{view}_seed{a.seed}"
    (a.output / (stem + ".json")).write_text(json.dumps(log))
    dst = a.output / (stem + ".mp4")
    cmd = [
        os.environ.get("FFMPEG", "ffmpeg"),
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-s",
        "800x412",
        "-framerate",
        "10",
        "-i",
        "pipe:0",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "17",
        "-movflags",
        "+faststart",
        str(dst),
    ]
    # Hold the first and last frames for inspection, preserving the native decision cadence in between.
    data = b"".join(
        np.asarray(f).tobytes() for f in [frames[0]] * 8 + frames + [frames[-1]] * 12
    )
    subprocess.run(cmd, input=data, check=True)
    frames[0].save(a.output / (stem + "_start.jpg"), quality=94)
    frames[-1].save(a.output / (stem + "_end.jpg"), quality=94)
    print(task, log[-1]["state"]["success"], len(frames) - 1, flush=True)


if __name__ == "__main__":
    main()
