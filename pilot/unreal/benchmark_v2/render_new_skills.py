"""Capture native Head and Fixed camera pairs and verify Vulkan against NullRHI."""

import argparse
import os
from pathlib import Path
import socket

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .catalog import PROJECT
from .environment import ChildPlay
from .qualify import run
from .qualify_core_v2a import BINARY, write_json
from .qualify_new_skills import digest, same_replay, start_conditions
from .sanity_v2a import vulkan_log_device

DEMONSTRATIONS = (
    ("floor/stack", 64500, "Stack"),
    ("highchair/insert", 64501, "Insert ring on peg"),
    ("table/pull_drawer", 64502, "Pull drawer"),
)
PANEL_SIZE = (768, 336)
FPS = 10
BACKGROUND = "#142630"
FOREGROUND = "#f5f4ef"


def panel(frame, label, status):
    image = Image.new("RGB", PANEL_SIZE, BACKGROUND)
    for x, key, title in ((0, "head", "Head"), (384, "fixed", "Fixed")):
        image.paste(Image.fromarray(frame[key]), (x, 48))
        draw = ImageDraw.Draw(image)
        draw.text(
            (x + 12, 25),
            title,
            font=ImageFont.truetype("DejaVuSans.ttf", 15),
            fill="#afcfda",
        )
    draw = ImageDraw.Draw(image)
    draw.text(
        (12, 3),
        label,
        font=ImageFont.truetype("DejaVuSans-Bold.ttf", 19),
        fill=FOREGROUND,
    )
    draw.text(
        (756, 5),
        status,
        anchor="ra",
        font=ImageFont.truetype("DejaVuSans.ttf", 16),
        fill=FOREGROUND,
    )
    return image


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("runtime", type=Path)
    args = p.parse_args()
    out, runtime = args.output, args.runtime
    video = out / "new_skills_demo.mp4"
    keymoments = Image.new("RGB", (PANEL_SIZE[0] * 3, PANEL_SIZE[1] * 3), BACKGROUND)
    clip_log = runtime / "vulkan.log"
    report = dict(
        host=socket.gethostname(),
        partition=os.environ.get("SLURM_JOB_PARTITION"),
        job=os.environ.get("SLURM_JOB_ID"),
        build_sha256=digest(PROJECT / BINARY),
        render_flags=os.environ.get("CHILD_VULKAN_RENDER_FLAGS"),
        demonstrations=[],
    )
    writer = imageio_ffmpeg.write_frames(
        str(video),
        PANEL_SIZE,
        fps=FPS,
        codec="libx264",
        pix_fmt_out="yuv420p",
        output_params=["-crf", "17", "-movflags", "+faststart"],
    )
    writer.send(None)
    encoded = 0
    try:
        with (
            ChildPlay(render=False, log=runtime / "nullrhi.log") as null,
            ChildPlay(render=True, log=clip_log) as vulkan,
        ):
            for row, (name, seed, label) in enumerate(DEMONSTRATIONS):
                conditions = start_conditions(seed)
                baseline, actions, _ = run(null, name, seed, **conditions)
                states, sent, frames = run(
                    vulkan, name, seed, "both", actions=actions, **conditions
                )
                parity = same_replay(baseline, states, sent, actions)
                contact = next(
                    (
                        i
                        for i, state in enumerate(states)
                        if state.get("fixture_contact")
                        or (
                            name.endswith("pull_drawer")
                            and state["grip"]
                            and state["progress"] >= 4
                        )
                    ),
                    None,
                )
                camera_motion = {
                    key: int(np.any(frames[0][key] != frames[-1][key], axis=2).sum())
                    for key in ("head", "fixed")
                }
                evidence = dict(
                    scenario=name,
                    seed=seed,
                    asset=vulkan.spec["asset"],
                    success=states[-1]["success"],
                    same_trajectory=parity,
                    native_decisions=len(actions),
                    contact_frame=contact,
                    success_frame=len(states) - 1,
                    camera_changed_pixels=camera_motion,
                )
                report["demonstrations"].append(evidence)
                write_json(
                    runtime / f"{label.split()[0].lower()}-replay.json",
                    dict(
                        spec=vulkan.spec,
                        actions=actions,
                        nullrhi=baseline,
                        vulkan=states,
                    ),
                )
                if not (
                    baseline[-1]["success"]
                    and states[-1]["success"]
                    and parity
                    and contact is not None
                    and min(camera_motion.values()) > 100
                ):
                    raise RuntimeError(
                        f"Native rendering or replay gate failed for {name}: {evidence}"
                    )
                print(evidence, flush=True)
                for col, (index, title) in enumerate(
                    zip(
                        (0, contact, len(frames) - 1),
                        ("Start", "Contact", "Success"),
                        strict=True,
                    )
                ):
                    keymoments.paste(
                        panel(frames[index], label, title),
                        (col * PANEL_SIZE[0], row * PANEL_SIZE[1]),
                    )
                for index, frame in enumerate(frames):
                    status = (
                        "Success"
                        if states[index]["success"]
                        else f"{states[index]['tick'] / 30:.1f} s"
                    )
                    pixels = panel(
                        frame, f"{label} · {name.split('/')[0]}", status
                    ).tobytes()
                    repeat = 10 if index in (0, len(frames) - 1) else 1
                    for _ in range(repeat):
                        writer.send(pixels)
                        encoded += 1
    finally:
        writer.close()
    keymoments.save(out / "new_skills_keymoments.png")
    report["gpu"], report["adapter"] = vulkan_log_device(clip_log, "ailab")
    decoded, seconds = imageio_ffmpeg.count_frames_and_secs(str(video))
    if decoded != encoded or seconds <= 0 or report["partition"] != "ailab":
        raise RuntimeError("Encoded video or render partition failed verification")
    report.update(
        exact_physics_parity=True,
        frames=decoded,
        seconds=seconds,
        video_sha256=digest(video),
        keymoments_sha256=digest(out / "new_skills_keymoments.png"),
    )
    write_json(out / "runtime" / "vulkan_parity.json", report)


if __name__ == "__main__":
    main()
