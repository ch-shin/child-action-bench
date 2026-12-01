"""Audit the twenty home programs against matched Vulkan expert rollouts."""

import json
import os
import subprocess
from hashlib import file_digest
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from ..benchmark.collect import policy_frame
from . import motion_visibility_audit as depth
from .babyview_envs import home_options, reset_babyview_env
from .babyview_priors import OUTPUT, REGIONS, describe_pixels, frame_array, rgb_to_lab
from .environment import ChildPlay
from .expert import Expert
from .qualify import same_trajectory
from .reset_audit import BINARY, write_json

VIEWS = ("head", "fixed")
SCENARIOS = (
    ("floor/push", "ring_2"),
    ("highchair/lift", "spoon_2"),
    ("book_nook/reach", "book_2"),
    ("patio/push", "vehicle_2"),
    ("table/reach", "block_2"),
)
FROZEN_BINARY = "9e6a158f3738c2028219f4c7103bb33b70e748e2bc553bee5381e15de968afde"
INK = "#17242d"
PAPER = "#f6f1e8"
MUTED = "#59696e"


def attach_depth(world):
    # Same read-only depth-buffer observer as Task 3, pinned to the v2a ELF.
    # These offsets are the MeasureVisibility entry and the instructions just
    # after its Scene and Silhouette read calls. Its stack slots are unchanged.
    with BINARY.open("rb") as handle:
        binary_hash = file_digest(handle, "sha256").hexdigest()
    if binary_hash != FROZEN_BINARY:
        raise RuntimeError("Unexpected binary for depth capture")
    depth.OUT = OUTPUT
    depth.DEPTH_BUILD = FROZEN_BINARY
    depth.DEPTH_PROBE = (
        depth.DEPTH_PROBE.replace("0x58070", "0x580b0")
        .replace("0x58295", "0x582d5")
        .replace("0x5888f", "0x588cf")
    )
    return depth.depth_reader(world, os.environ["SLURM_JOB_ID"], binary_hash)


def appearance(rgb, priors):
    frame = frame_array(Image.fromarray(rgb))
    edges, contrast = describe_pixels(frame)
    distances = {}
    for key, region in REGIONS.items():
        points = rgb_to_lab(frame[region][::2, ::2].reshape(-1, 3))
        clusters = priors["regions"][key]["clusters"]
        centers = np.asarray([col["lab"] for col in clusters])
        weights = np.asarray([col["weight"] for col in clusters])
        matrix = np.linalg.norm(points[:, None] - centers, axis=2)
        distances[key] = float((matrix.min(1).mean() + matrix.min(0) @ weights) / 2)
    return {
        "edge_density": edges,
        "edge_density_gap": abs(edges - priors["edge_density"]["mean"]),
        "local_luma_contrast": contrast,
        "local_luma_contrast_gap": abs(
            contrast - priors["local_luma_contrast"]["mean"]
        ),
        "palette_delta_e": float(np.mean(list(distances.values()))),
        "regional_palette_delta_e": distances,
    }


def capture(world, stream, room, priors=None):
    before = dict(world.audit)
    obs = world.observe(room, "familiar", "both")
    if not depth.same_native([before], [world.audit]):
        raise RuntimeError("Appearance capture changed the physical state")
    data = depth.depth_frames(stream, world.audit)
    rows = {}
    for view in VIEWS:
        rgb = obs[view]
        _, _, masks = data[view]
        counts = {
            name: {"projected": int(projected.sum()), "visible": int(visible.sum())}
            for name, (projected, visible) in masks.items()
        }
        rows[view] = {
            "nonblank": bool(rgb.std(axis=(0, 1)).max() > 8),
            "masks": counts,
            "contrast": depth.contrast(policy_frame(rgb), masks),
        }
        if priors is not None:
            rows[view].update(appearance(rgb, priors))
    # With capture disabled the rollout remains fast and sees the same physics.
    world.observe(room, "familiar", "none")
    return {view: obs[view] for view in VIEWS}, rows


def replay(world, stream, scenario, seed, asset, room, priors, actions=None):
    options = {"asset": asset, "split": "dev"}
    if room.startswith("bv_"):
        reset_babyview_env(world, scenario, seed, room, "none", **options)
    else:
        world.reset(
            scenario, seed, "none", room=room, match_rooms=room == "plain", **options
        )
    states = [dict(world.audit)]
    if actions is None:
        expert = Expert(world.spec)
        commands = []
    else:
        commands = actions
    frames, audit = {}, {}
    frames[0], audit["start"] = capture(world, stream, room, priors)
    matched_old = None
    if room == "plain":
        matched_old = capture(world, stream, "playroom", priors)
        world.observe("plain", "familiar", "none")
    while not world.ended:
        index = len(states) - 1
        if actions is not None and index == len(actions):
            break
        command = expert.action(world.audit) if actions is None else actions[index]
        if actions is None:
            commands.append(command)
        world.step(command)
        states.append(dict(world.audit))
        event = (
            "contact"
            if depth.first_contact(world.audit) and "contact" not in audit
            else None
        )
        if event or world.ended or len(states) % 3 == 0:
            frame, row = capture(world, stream, room)
            frames[world.audit["tick"]] = frame
            if event:
                audit[event] = row
            if world.ended:
                audit["terminal"] = row
    return states, commands, frames, audit, matched_old


def live_morph(world, stream, scenario, seed, asset, actions, plain, options):
    # All six captures use the same nonzero expert tick. Each native pair's
    # physics is compared to the original replay before its stage is swapped.
    index = min(6, len(actions) - 1)
    tick = plain[index]["tick"]
    visuals = []

    def advance():
        for action in actions[:index]:
            world.step(action)
        if not depth.same_native([plain[index]], [world.audit]):
            raise RuntimeError("Live morph did not reach the matched expert state")

    def append(room, title):
        frames, _ = capture(world, stream, room)
        visuals.append((scenario, title, {tick: frames}, True))

    world.reset(
        scenario, seed, "none", room="plain", match_rooms=True, asset=asset, split="dev"
    )
    advance()
    append("plain", "Plain")
    append("playroom", "Old Playroom")
    for home in options:
        reset_babyview_env(
            world,
            scenario,
            seed,
            home["id"],
            "none",
            primary_room="plain",
            asset=asset,
            split="dev",
        )
        advance()
        append(home["id"], home["title"])
    return visuals


def compare(baseline, candidate, contrast_required):
    views = {}
    for view in VIEWS:
        start = candidate["start"][view]
        target = start["masks"]["target"]["visible"]
        luma = abs(start["contrast"].get("signed_luma_delta", 0))
        losses = []
        for event in baseline.keys() & candidate.keys():
            for name in baseline[event][view]["masks"]:
                if name not in {"target", "goal"}:
                    continue
                before = baseline[event][view]["masks"][name]["visible"]
                after = candidate[event][view]["masks"][name]["visible"]
                if after < before:
                    losses.append(
                        {"event": event, "object": name, "lost_pixels": before - after}
                    )
        views[view] = {
            "nonblank": all(sample[view]["nonblank"] for sample in candidate.values()),
            "target_visible_pixels_at_reset": target,
            "contrast_at_reset": luma,
            "occlusion_losses": losses,
        }
    return views, all(
        row["nonblank"]
        and row["target_visible_pixels_at_reset"] >= 48
        and not row["occlusion_losses"]
        and (not contrast_required or row["contrast_at_reset"] >= 25)
        for row in views.values()
    )


def font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    try:
        return ImageFont.truetype(name, size)
    except OSError:
        return ImageFont.load_default(size=size)


def showcase(gallery):
    cell_w, cell_h = 404, 309
    page = Image.new("RGB", (2228, 5 * (2 * cell_h + 55) + 112), PAPER)
    draw = ImageDraw.Draw(page)
    draw.text((28, 16), "BabyView Homes", font=font(49, True), fill=INK)
    draw.text(
        (30, 77),
        "Vulkan capture  /  same start, target and camera within each situation",
        font=font(23),
        fill=MUTED,
    )
    for i, (scenario, rooms) in enumerate(gallery.items()):
        y = 112 + i * (2 * cell_h + 55)
        title = scenario.split("/")[0].replace("_", " ").title()
        draw.text((28, y + 6), title, font=font(26, True), fill=INK)
        for j, (title, frames) in enumerate(rooms):
            x = 195 + j * cell_w
            draw.text((x + 4, y + 17), title, font=font(20, True), fill=INK)
            for k, view in enumerate(VIEWS):
                top = y + 45 + k * cell_h
                page.paste(Image.fromarray(frames[view]), (x + 4, top))
                if j == 0:
                    draw.text(
                        (29, top + 15),
                        {"head": "Child view", "fixed": "Fixed view"}[view],
                        font=font(19),
                        fill=MUTED,
                    )
    target = OUTPUT / "babyview_envs_showcase.png"
    page.save(target)
    with Image.open(target) as saved:
        saved.load()
        if (
            saved.size != page.size
            or min(high - low for low, high in saved.getextrema()) < 30
        ):
            raise RuntimeError("Showcase did not decode with the expected content")
    return {"width": page.width, "height": page.height, "panels": 50}


def tour_card(title, scenario, obs, tick, morph, heading="BabyView Homes"):
    card = Image.new("RGB", (1920, 1080), PAPER)
    draw = ImageDraw.Draw(card)
    draw.text(
        (46, 31),
        heading + "   /   "
        + scenario.replace("_", " ").replace("/", " · ").title(),
        font=font(33),
        fill=MUTED,
    )
    draw.text((44, 78), title, font=font(64, True), fill=INK)
    for i, (view, label) in enumerate(zip(VIEWS, ("Child view", "Fixed view"))):
        x = 46 + i * 924
        draw.text((x, 186), label, font=font(28, True), fill=INK)
        image = Image.fromarray(obs[view]).resize((904, 678), Image.Resampling.BICUBIC)
        card.paste(image, (x, 230))
    draw.text(
        (46, 955),
        f"{'Same-tick room swap' if morph else 'Matched expert replay'}   /   Physics tick {tick}",
        font=font(30),
        fill=INK,
    )
    return np.asarray(card)


def tour(clips, morphs, *, path=None, heading="BabyView Homes", repeats=4):
    path = path or OUTPUT / "babyview_envs_tour.mp4"
    writer = imageio_ffmpeg.write_frames(
        str(path),
        (1920, 1080),
        fps=24,
        codec="libx264",
        pix_fmt_out="yuv420p",
        macro_block_size=1,
        output_params=[
            "-preset",
            "veryfast",
            "-crf",
            "18",
            "-movflags",
            "+faststart",
            "-threads",
            "4",
        ],
    )
    frame_count = 0
    writer.send(None)
    try:
        for scenario, title, frames, morph in (*morphs, *clips):
            for index, (tick, obs) in enumerate(sorted(frames.items())):
                frame = tour_card(title, scenario, obs, tick, morph, heading)
                repeat = 29 if morph else 10 if index == 0 else repeats
                for _ in range(repeat):
                    writer.send(frame)
                frame_count += repeat
    finally:
        writer.close()
    reader = imageio_ffmpeg.read_frames(str(path))
    try:
        metadata = next(reader)
        decoded = 0
        for frame in reader:
            decoded += 1
            if (
                decoded in (1, frame_count)
                and np.std(np.frombuffer(frame, dtype=np.uint8)) < 8
            ):
                raise RuntimeError("Blank video frame")
    finally:
        reader.close()
    if (
        decoded != frame_count
        or tuple(metadata["source_size"]) != (1920, 1080)
        or metadata["codec"] != "h264"
    ):
        raise RuntimeError("Tour did not decode with the expected H.264 format")
    return {
        "width": 1920,
        "height": 1080,
        "codec": "h264",
        "decoded_frames": decoded,
        "fps": 24,
        "duration_seconds": decoded / 24,
        "expert_clips": len(clips),
        "same_tick_styles": len(morphs),
    }


def main():
    priors = json.loads((OUTPUT / "babyview_visual_priors.json").read_text())
    options = home_options(legacy=True)
    runtime = Path(os.environ["BABYVIEW_AUDIT_RUNTIME"])
    device = subprocess.check_output(
        ["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"],
        text=True,
    ).strip()
    if "NVIDIA H200" not in device or os.environ["SLURM_JOB_PARTITION"] != "ailab":
        raise RuntimeError("Verification requires the H200 ailab allocation")
    rows, baselines, gallery, clips, morphs = [], {}, {}, [], []
    with (
        ChildPlay(
            log=runtime / "unreal.log", extra_flags=("-BenchVisibility",)
        ) as world,
        attach_depth(world) as stream,
    ):
        for scenario, asset in SCENARIOS:
            situation = scenario.split("/")[0]
            for seed in range(64000, 64012):
                plain, commands, _, baseline, old = replay(
                    world, stream, scenario, seed, asset, "plain", priors
                )
                if plain[-1]["success"]:
                    break
            else:
                raise RuntimeError(f"No successful expert start for {scenario}")
            old_frames, old_audit = old
            gallery[scenario] = [("Old Playroom", old_frames)]
            baselines[scenario] = {
                "seed": seed,
                "asset": asset,
                "plain": baseline,
                "playroom": old_audit,
            }
            if situation == "floor":
                morphs = live_morph(
                    world,
                    stream,
                    scenario,
                    seed,
                    asset,
                    commands,
                    plain,
                    options[situation],
                )
            for home in options[situation]:
                env_id, title = home["id"], home["title"]
                states, _, frames, audit, _ = replay(
                    world, stream, scenario, seed, asset, env_id, priors, commands
                )
                tolerance_match = same_trajectory(plain, states)
                exact_match = depth.same_native(plain, states)
                views, visibility = compare(
                    baseline, audit, situation in {"floor", "highchair"}
                )
                row = {
                    "env_id": env_id,
                    "scenario": scenario,
                    "seed": seed,
                    "asset": asset,
                    "matched_states": len(states),
                    "expert_success": bool(states[-1]["success"]),
                    "same_trajectory": tolerance_match,
                    "exact_native": exact_match,
                    "visibility_contrast_pass": visibility,
                    "views": views,
                    "events": audit,
                }
                rows.append(row)
                print(
                    env_id,
                    "trajectory",
                    exact_match,
                    "visibility",
                    visibility,
                    {
                        view: round(detail["contrast_at_reset"], 1)
                        for view, detail in views.items()
                    },
                    flush=True,
                )
                gallery[scenario].append((title, frames[0]))
                clips.append((scenario, title, frames, False))
    if "NVIDIA H200" not in (runtime / "unreal.log").read_text(errors="replace"):
        raise RuntimeError("H200 missing from the Unreal Vulkan log")
    summary = {}
    metrics = (
        "edge_density",
        "edge_density_gap",
        "palette_delta_e",
        "local_luma_contrast",
        "local_luma_contrast_gap",
    )
    sample_sets = {
        "plain": [record["plain"]["start"] for record in baselines.values()],
        "playroom": [record["playroom"] for record in baselines.values()],
        "babyview": [record["events"]["start"] for record in rows],
    }
    for group, samples in sample_sets.items():
        summary[group] = {
            view: {
                metric: float(np.mean([sample[view][metric] for sample in samples]))
                for metric in metrics
            }
            for view in VIEWS
        }
    verified = sum(
        row["same_trajectory"] and row["exact_native"] and row["expert_success"]
        for row in rows
    )
    visibility = sum(row["visibility_contrast_pass"] for row in rows)
    report = {
        "schema": "babyview_env_audit_v1",
        "slurm_job": os.environ["SLURM_JOB_ID"],
        "partition": "ailab",
        "renderer": "Vulkan",
        "gpu": "NVIDIA H200",
        "exact_replays": verified,
        "visibility_contrast_pass": visibility,
        "environments": len(rows),
        "matched_states": sum(row["matched_states"] for row in rows),
        "contrasts": {
            "minimum_absolute_delta_luma": 25,
            "units": "8-bit Rec.709",
            "evaluation": "familiar target vs local support ring at reset, both cameras",
        },
        "visibility": {
            "events": ["start", "first observed contact", "terminal"],
            "evaluation": "native silhouettes, no loss from plain",
        },
        "metrics": {
            "real_edge_density": priors["edge_density"]["mean"],
            "real_local_luma_contrast": priors["local_luma_contrast"]["mean"],
            "palette_distance": "mean bidirectional nearest-neighbor CIE76",
            "synthetic": summary,
        },
        "baselines": baselines,
        "homes": rows,
        "showcase": showcase(gallery),
    }
    write_json(OUTPUT / "audit_report.json", report)
    report["tour"] = tour(clips, morphs)
    write_json(OUTPUT / "audit_report.json", report)
    if verified != 20 or visibility != 20:
        raise SystemExit(
            f"Audit failed: {verified}/20 exact, {visibility}/20 visibility and contrast"
        )


if __name__ == "__main__":
    main()
