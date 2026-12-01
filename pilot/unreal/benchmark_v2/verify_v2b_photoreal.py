"""Check v2b Chaos behavior and capture live Vulkan material and prop comparisons."""

import argparse
from hashlib import file_digest
import json
import os
from pathlib import Path
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial.transform import Rotation

from ..benchmark import environment as native
from ..make_v2b_materials import SURFACES
from .catalog import PROJECT, resolve
from .cues import geometry
from .environment import ChildPlay
from .qualify import run, same_trajectory
from .qualify_core_v2a import EXPECTED_BINARY, SCENARIOS, write_json
from .scenery import furnish

OUT = PROJECT / "results/v2b_photoreal_assets"
CONTENT = PROJECT / "Content/PlayV2"
SEEDS = range(64500, 64510)
KEYS = [f"{category}_{i}" for category in ("sippy", "train", "plush") for i in range(4)]
SPLIT = ("train", "train", "dev", "instance_test")
TINTS = (
    (0.67, 0.53, 0.37),
    (0.44, 0.39, 0.30),
    (0.28, 0.52, 0.47),
    (0.74, 0.64, 0.49),
    (0.55, 0.31, 0.14),
    (0.25, 0.40, 0.13),
)


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def frozen_regression(runtime, frozen):
    binary = frozen.parent / "Binaries/Linux/libUnrealEditor-ChildReach.so"
    if sha(binary) != EXPECTED_BINARY:
        raise RuntimeError("Wrong frozen reference binary")
    original = native.PROJECT
    try:
        native.PROJECT = frozen
        with ChildPlay(render=False, log=runtime / "frozen.log") as baseline:
            native.PROJECT = original
            with ChildPlay(
                render=False, log=runtime / "core-regression.log"
            ) as current:
                rows = []
                for scenario in SCENARIOS:
                    for seed in SEEDS:
                        states, actions, _ = run(
                            baseline, scenario, seed, split="train"
                        )
                        replay, _, _ = run(
                            current, scenario, seed, split="train", actions=actions
                        )
                        rows.append(
                            dict(
                                scenario=scenario,
                                seed=seed,
                                target=baseline.spec["asset"],
                                decisions=len(actions),
                                pass_=same_trajectory(states, replay),
                                frozen_success=bool(states[-1]["success"]),
                                rebuilt_success=bool(replay[-1]["success"]),
                            )
                        )
    finally:
        native.PROJECT = original
    return dict(
        seeds=list(SEEDS),
        frozen_binary_sha256=EXPECTED_BINARY,
        rebuilt_binary_sha256=sha(
            original.parent / "Binaries/Linux/libUnrealEditor-ChildReach.so"
        ),
        passed=sum(row["pass_"] for row in rows),
        total=len(rows),
        episodes=rows,
    )


def split_for(key):
    return SPLIT[int(key[-1])]


def settle(world, situation, key):
    world.reset(f"{situation}/reach", 64500, "none", asset=key, split=split_for(key))
    first = dict(world.audit)
    for _ in range(8):
        world.step([0, 0, 0, 0, 0, 0, 1])
    last = world.audit
    vertices, _ = geometry(CONTENT / f"{key}.mesh")
    xyz = (
        Rotation.from_euler(
            "xyz", np.asarray(last["object_rotation"]) * [-1, -1, 1], degrees=True
        ).apply(vertices[:, :3])
        + last["object"]
    )
    bottom = float(xyz[:, 2].min())
    drift = float(np.linalg.norm(np.subtract(last["object"], first["object"])))
    tilt = float(np.max(np.abs(last["object_rotation"][:2])))
    return dict(
        settled=bool(-0.12 <= bottom <= 0.18 and drift <= 0.15 and tilt <= 5),
        bottom_cm=bottom,
        post_warmup_drift_cm=drift,
        tilt_deg=tilt,
    )


def physics(runtime):
    logs = runtime / "new-assets-nullrhi.log"
    with ChildPlay(render=False, log=logs) as world:
        results = {}
        for key in KEYS:
            surfaces = {}
            for situation in ("floor", "highchair"):
                surface = settle(world, situation, key)
                checks = {}
                for skill in ("reach", "lift", "push"):
                    # The fixed short sweep samples two clear workspaces per seed.
                    attempts = []
                    for seed in SEEDS:
                        for slot in (0, 1):
                            states, _, _ = run(
                                world,
                                f"{situation}/{skill}",
                                seed,
                                asset=key,
                                split=split_for(key),
                                slot=slot,
                            )
                            end = states[-1]
                            attempts.append(
                                dict(
                                    seed=seed,
                                    slot=slot,
                                    success=bool(end["success"]),
                                    wrong_target=bool(end["wrong_target"]),
                                    contact_tick=end["contact_tick"],
                                    max_height_cm=max(
                                        row["object"][2] for row in states
                                    ),
                                    progress_cm=end["progress"],
                                )
                            )
                            if end["success"]:
                                break
                        if end["success"]:
                            break
                    checks[skill] = dict(passed=bool(end["success"]), attempts=attempts)
                surface["actions"] = checks
                surfaces[situation] = surface
                print(
                    key,
                    situation,
                    surface["settled"],
                    {skill: record["passed"] for skill, record in checks.items()},
                    flush=True,
                )
            results[key] = surfaces
    return results


def frame(obs, view):
    pixels = obs[view]
    if pixels.shape != (288, 384, 3) or pixels.std() < 1:
        raise RuntimeError(f"Empty {view} capture")
    return Image.fromarray(pixels)


def label(draw, position, text):
    draw.text(
        position, text, font=ImageFont.truetype("DejaVuSans.ttf", 19), fill="white"
    )


def load_surface(world, key, tint, *, preload=False):
    spec = resolve("floor/reach", SEEDS.start, room="plain", asset="block_0")
    pieces = furnish(spec)
    mat = next(piece for piece in pieces if piece[10] and piece[3] + piece[6] / 2 == 0)
    mat[0], mat[7:10] = key, tint
    if preload:
        pieces.extend(
            [surface, 1200, 0, -50, 20, 20, 2, *tint, 0, 0, 0, 0]
            for surface in SURFACES
        )
    spec.update(pieces=pieces, views=1)
    world.spec = spec
    world._exchange(json.dumps(spec))
    for _ in range(3):
        obs = world._exchange("view plain familiar 1")
    return frame(obs, "head")


def material_sheet(world):
    sheet = Image.new("RGB", (2 * 768, 3 * 320), "#17232a")
    draw = ImageDraw.Draw(sheet)
    results = {}
    for i, (key, tint) in enumerate(zip(SURFACES, TINTS)):
        flat = load_surface(world, "cube", tint, preload=i == 0)
        textured = load_surface(world, key, tint)
        alternate = load_surface(world, key, (0.15, 0.29, 0.62))
        x, y = i % 2 * 768, i // 2 * 320
        for j, (name, image) in enumerate((("Flat cube paint", flat), (key, textured))):
            label(draw, (x + j * 384 + 10, y + 4), name)
            sheet.paste(image, (x + j * 384, y + 31))
        changed = np.mean(np.any(np.asarray(flat) != np.asarray(textured), axis=-1))
        recolored = np.mean(
            np.any(np.asarray(alternate) != np.asarray(textured), axis=-1)
        )
        results[key] = dict(
            loaded=True,
            changed_pixels_fraction=float(changed),
            tint_changed_pixels_fraction=float(recolored),
        )
        if min(changed, recolored) < 0.01:
            raise RuntimeError(f"{key} did not visibly change the live surface")
    sheet.save(OUT / "pbr_materials_before_after.png")
    return results


def prop_sheet(world):
    width, height = 1000, 320
    sheet = Image.new("RGB", (width * 2, height * 6), "#17232a")
    draw = ImageDraw.Draw(sheet)
    for i, key in enumerate(KEYS):
        situation = "highchair" if key.startswith("sippy") else "floor"
        world.reset(
            f"{situation}/reach",
            SEEDS.start,
            "none",
            asset=key,
            split=split_for(key),
            photoreal=True,
        )
        # Capture stationary poses to keep the two views and cues comparable.
        for _ in range(3):
            obs = world.observe("everyday", "familiar", "both")
        x, y = i % 2 * width, i // 2 * height
        for offset, view in ((0, "head"), (384, "fixed")):
            label(draw, (x + offset + 10, y + 4), f"{key} / {view}")
            sheet.paste(frame(obs, view), (x + offset, y + 31))
        label(draw, (x + 778, y + 4), "Studio cues")
        for j, finish in enumerate(("familiar", "neutral")):
            with Image.open(CONTENT / "cues" / f"{key}_{finish}.png") as cue:
                sheet.paste(cue, (x + 768 + 112 * j, y + 58))
            label(draw, (x + 778 + 112 * j, y + 177), finish)
    sheet.save(OUT / "new_toddler_assets_gallery.png")


def errors(log):
    return [
        line
        for line in log.read_text(errors="replace").splitlines()
        if re.search(
            r": (Error|Fatal):|invalid convex|failed to compile material", line, re.I
        )
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime", type=Path)
    parser.add_argument("frozen", type=Path)
    parser.add_argument("--null-only", action="store_true")
    args = parser.parse_args()
    runtime = args.runtime
    if args.null_only:
        regression = frozen_regression(runtime, args.frozen)
        write_json(
            runtime / "null-only.json",
            dict(regression=regression, assets=physics(runtime)),
        )
        return
    vulkan = runtime / "vulkan.log"
    with ChildPlay(
        render=True,
        log=vulkan,
        extra_flags=(
            "-norhithread",
            f"-graphicsadapter={os.environ['CHILD_VULKAN_ADAPTER']}",
        ),
    ) as world:
        materials = material_sheet(world)
        prop_sheet(world)
    source = vulkan.read_text(errors="replace")
    device = re.findall(r"LogVulkanRHI: Display: - DeviceName: ([^\n\r]+)", source)
    if not device or "H200" not in device[-1] or "-RenderOffscreen" not in source:
        raise RuntimeError("H200 offscreen Vulkan renderer not confirmed")
    regression = frozen_regression(runtime, args.frozen)
    assets = physics(runtime)
    log_errors = {log.name: errors(log) for log in sorted(runtime.glob("*.log"))}
    passed = (
        regression["passed"] == regression["total"]
        and not any(log_errors.values())
        and all(
            surface["settled"]
            and all(check["passed"] for check in surface["actions"].values())
            for result in assets.values()
            for surface in result.values()
        )
    )
    write_json(
        OUT / "verification.json",
        dict(
            passed=passed,
            slurm_job_id=os.environ["SLURM_JOB_ID"],
            gpu=device[-1],
            renderer="Vulkan",
            core_v2a_regression=regression,
            materials=materials,
            assets=assets,
            log_errors=log_errors,
        ),
    )
    if not passed:
        raise SystemExit("Failed one or more verification gates; see verification.json")


if __name__ == "__main__":
    main()
