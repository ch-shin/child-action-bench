"""Capture the independent cue bank and Vulkan showcase in a single GPU job."""

import json
import os
import textwrap
from hashlib import sha256
from itertools import product

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .catalog import ASSETS, PROJECT, SITUATIONS, SPLITS, eligible_categories, resolve
from .environment import ChildPlay
from .goals import BANK
from .qualify import run, same_trajectory
from .scenery import furnish
from .visual_randomization import CLUTTER


def reference_cells():
    for situation, (_, skills, *_) in SITUATIONS.items():
        assets = {"cuboid_0", "cylinder_0"}
        for split, variants in SPLITS.items():
            for skill in skills:
                categories = eligible_categories(situation, skill, split)
                if categories and skill in ("reach", "lift"):
                    categories = [*categories, "block", "ring"]
                assets.update(
                    f"{category}_{v}" for category in categories for v in variants
                )
        yield from ((situation, asset) for asset in sorted(assets))


def reference_spec(situation, asset):
    metadata = ASSETS[asset]
    hinged = "pivot" in metadata
    scenario = f"{situation}/{'open' if hinged else 'reach'}"
    spec = resolve(scenario, 0, room="plain", split="train")
    # Dedicated authored poses outside the benchmark's randomized episode namespace.
    spec.update(
        seed=None,
        split="cue_reference",
        slot=None,
        asset=asset,
        start=[25, -5, 0.06],
        bounds=metadata["bounds"],
        pivot=metadata.get("pivot", [0, 0, 0]),
        hand=[18.5, 13, spec["hand"][2]],
        foil="block_0" if asset != "block_0" else "ring_0",
        foil_at=[38, 15, 0.06],
        foil_pivot=[],
        yaw_jitter=0,
        pitch_jitter=0,
        views=1,
    )
    spec["pieces"] = furnish(spec, contrast=False)
    return spec


def crop_target(frame, spec, position):
    mount = np.frombuffer(
        (PROJECT / f"Content/PlayV2/{spec['pose']}.bin").read_bytes(),
        dtype="<f4",
        count=3,
        offset=100,
    )
    eye = mount + [0, 0, {"floor": 0, "stand": -8, "chair": -9}[spec["pose"]]]
    p = np.deg2rad(-82)
    forward = np.array([np.cos(p), 0, np.sin(p)])
    up = np.cross(forward, [0, 1, 0])
    delta = np.asarray(list(product(*np.asarray(spec["bounds"]).T))) + position - eye
    pixels = (
        192 * (delta @ np.column_stack(([0, 1, 0], -up))) / (delta @ forward)[:, None]
    )
    low, high = pixels.min(axis=0), pixels.max(axis=0)
    side = int(np.ceil(max(high - low))) + 8
    x, y = np.floor((low + high - side) / 2 + [192, 144]).astype(int)
    box = [int(x), int(y), int(x + side), int(y + side)]
    assert 0 <= box[0] < box[2] <= 384 and 0 <= box[1] < box[3] <= 288, box
    return np.asarray(
        Image.fromarray(frame).crop(box).resize((112, 112), Image.Resampling.BILINEAR)
    ), box


def capture_bank(world):
    crops, evidence = {}, {}
    for situation, asset in reference_cells():
        spec = reference_spec(situation, asset)
        command = json.dumps(spec, separators=(",", ":"), allow_nan=False)
        world._exchange(command)
        for finish in ("familiar", "neutral"):
            frame = world._exchange(f"view plain {finish} 1")["head"]
            rgb, box = crop_target(frame, spec, world.audit["object"])
            key = f"{situation}/{asset}/{finish}"
            crops[key] = rgb
            evidence[key] = {
                "cell": key,
                "source_split": "cue_reference",
                "source_seed": None,
                "source_room": "plain",
                "source_view": "head",
                "source_protocol": "childplay-reference-v1",
                "frame": 0,
                "box_xyxy": box,
                "source_spec_sha256": sha256(command.encode()).hexdigest(),
                "frame_sha256": sha256(frame.tobytes()).hexdigest(),
                "rgb_sha256": sha256(rgb.tobytes()).hexdigest(),
            }
    archive = BANK / "reference_cues.npz"
    np.savez_compressed(archive, **crops)
    (BANK / "reference_cues.json").write_text(
        json.dumps(
            {
                "protocol": "childplay-reference-v1",
                "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
                "crops": evidence,
            },
            indent=2,
        )
        + "\n"
    )
    return len(crops)


def image_panel(canvas, image, xy, size):
    canvas.paste(Image.fromarray(image).resize(size, Image.Resampling.LANCZOS), xy)


def showcase(world):
    scenario, seed = "floor/push", 23
    baseline, actions, frames = run(
        world, scenario, seed, "both", split="train", goal_mode="all"
    )
    canvas = Image.new("RGB", (1600, 900), "#f4f1e8")
    draw = ImageDraw.Draw(canvas)
    font_dir = "/usr/share/fonts/dejavu/DejaVuSans"

    def font(size, bold=False):
        suffix = "-Bold" if bold else ""
        try:
            return ImageFont.truetype(f"{font_dir}{suffix}.ttf", size)
        except OSError:
            return ImageFont.load_default(size=size)

    def label(x, y, text, size=26, color="#172923", bold=False):
        draw.text((x, y), text, fill=color, font=font(size, bold))

    label(40, 26, "ChildPlay | Multimodal goals", 39, bold=True)
    reset = frames[0]
    for i, (title, key) in enumerate(
        (
            ("Studio Cue", "studio_cue"),
            ("In-Scene Cue", "in_scene_cue"),
            ("Language Instruction + Paraphrases", None),
        )
    ):
        x = 40 + i * 518
        label(x, 90, title, 25, bold=True)
        image_panel(canvas, reset["head"], (x, 130), (258, 193))
        if key:
            image_panel(canvas, reset[key], (x + 272, 130), (193, 193))
        else:
            for j, line in enumerate(
                (reset["instruction"], *reset["instructions_paraphrases"])
            ):
                words = "\n".join(textwrap.wrap(line, width=28))
                label(x + 269, 126 + j * 72, words, 15, bold=(j == 0))
    draw.line((40, 422, 1560, 422), fill="#9baaa0", width=2)
    tick_index = min(4, len(actions))
    label(
        40,
        447,
        f"Visual randomization | Same action sequence at physics tick {baseline[tick_index]['tick']}",
        31,
        bold=True,
    )
    evidence = {}
    for i, clutter in enumerate(CLUTTER):
        states, _, randomized = run(
            world,
            scenario,
            seed,
            "both",
            split="train",
            actions=actions,
            domain_rand_seed=100 + i,
            visual_preset={"clutter": clutter, "camera": "child_nod_jitter"},
        )
        parity = same_trajectory(baseline, states)
        exact = baseline == states
        evidence[clutter] = {
            "same_trajectory": bool(parity),
            "exact_audit": exact,
            "seed": 100 + i,
        }
        assert parity and exact, evidence
        x = 40 + i * 385
        label(
            x, 508, f"{clutter.title()} | {CLUTTER[clutter]} added props", 23, bold=True
        )
        image_panel(canvas, randomized[tick_index]["head"], (x, 547), (365, 274))
    label(
        40,
        852,
        "UE 5.8.3 Vulkan | NVIDIA H200 | Native audit records match exactly",
        21,
    )
    canvas.save(BANK / "multimodal_goal_and_dr_showcase.png")
    return {
        "scenario": scenario,
        "decisions": len(actions),
        "showcase_tick": baseline[tick_index]["tick"],
        "conditions": evidence,
        "cue_provenance": world.cue_provenance,
    }


def main():
    BANK.mkdir(parents=True, exist_ok=True)
    with ChildPlay(log=BANK / "logs/vulkan-unreal.log") as world:
        count = capture_bank(world)
        print(f"Verified source capture count: {count}", flush=True)
        evidence = showcase(world)
    evidence.update(
        job_id=os.environ["SLURM_JOB_ID"],
        node=os.environ["SLURMD_NODENAME"],
        renderer="Vulkan",
        gpu="NVIDIA H200",
        reference_crops=count,
    )
    (BANK / "work/vulkan.json").write_text(json.dumps(evidence, indent=2) + "\n")


if __name__ == "__main__":
    main()
