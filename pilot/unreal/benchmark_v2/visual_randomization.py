"""Deterministic visual overrides for native scenery and camera parameters."""

from functools import lru_cache

import numpy as np

from .catalog import ASSETS, PROJECT
from .cues import geometry

CLUTTER = {"none": 0, "low": 4, "medium": 8, "high": 16}
CAMERAS = ("standard", "child_nod_jitter")
CLEARANCE = ((-155, 65), (-38, 38), (-50, 75))
LUMA = np.array([0.2126, 0.7152, 0.0722])
MIN_CONTRAST = 30


def luma(rgb):
    return np.asarray(rgb) @ LUMA * 255


@lru_cache(maxsize=None)
def target_luma(asset, finish):
    if finish == "neutral":
        return float(luma((0.32, 0.36, 0.40)))
    keys = (asset, asset + "_lid") if "pivot" in ASSETS[asset] else (asset,)
    colors = [
        geometry(PROJECT / "Content/PlayV2" / f"{key}.mesh")[0][:, 6:9] for key in keys
    ]
    return float(luma(np.median(np.concatenate(colors), axis=0)))


def _paint(rng, targets):
    # Sample broadly, then enforce the margin even when switching finish with observe().
    colors = np.vstack((rng.uniform(0.025, 0.9, (32, 3)), np.zeros(3), np.ones(3)))
    valid = np.all(abs(luma(colors)[:, None] - targets) >= MIN_CONTRAST, axis=1)
    return colors[np.flatnonzero(valid)[0]].tolist()


def parameters(seed, preset):
    if seed is not None and (
        isinstance(seed, (bool, np.bool_))
        or not isinstance(seed, (int, np.integer))
        or not 0 <= seed < 2**64
    ):
        raise ValueError("domain_rand_seed must be an unsigned 64-bit integer")
    if preset is None:
        return None if seed is None else (int(seed), "none", "standard")
    if isinstance(preset, str):
        if preset in CAMERAS:
            preset = {"camera": preset}
        else:
            preset = {"clutter": preset}
    if not isinstance(preset, dict) or preset.keys() - {"clutter", "camera"}:
        raise ValueError("visual_preset accepts clutter and camera settings")
    clutter, camera = preset.get("clutter", "none"), preset.get("camera", "standard")
    if clutter not in CLUTTER or camera not in CAMERAS:
        raise ValueError("Unsupported clutter density or camera preset")
    return (0 if seed is None else int(seed), clutter, camera)


def randomize_pieces(spec, pieces, config):
    if config is None:
        return pieces
    seed, clutter, _ = config
    rng = np.random.default_rng(seed)
    targets = np.array([target_luma(spec["asset"], f) for f in ("neutral", "familiar")])
    original = pieces[0]
    floor_top = original[3] + original[6] / 2
    visual = []
    for i, piece in enumerate(pieces):
        if piece[10]:
            # Paint a thin noncolliding cap. Leave native colliders byte-for-byte intact.
            _, x, y, z, dx, dy, dz, *_ = piece
            visual.append(
                [
                    "cube",
                    x,
                    y,
                    z + dz / 2 + 0.012,
                    dx,
                    dy,
                    0.012,
                    *_paint(rng, targets),
                    0,
                    0,
                    0,
                    0,
                ]
            )
        elif i in (1, 2) and piece[6] == 190:
            piece = [*piece[:7], *_paint(rng, targets), *piece[10:]]
        pieces[i] = piece
    # A grid beyond the clearance box keeps full bounding boxes outside it.
    for i in rng.permutation(16)[: CLUTTER[clutter]]:
        x = 72 + i % 2 * 15 + rng.uniform(-1, 1)
        y = -37 + i // 2 * 10 + rng.uniform(-1, 1)
        dx, dy, dz = rng.uniform([3, 3, 6], [6, 6, 17])
        shape = rng.choice(["cube", "cylinder", "sphere"]).item()
        visual.append(
            [
                shape,
                x,
                y,
                floor_top + dz / 2,
                dx,
                dy,
                dz,
                *rng.uniform(0.08, 0.78, 3),
                0,
                0,
                0,
                0,
            ]
        )
    return pieces + visual


def jitter_camera(spec, config):
    if config is not None and config[2] == "child_nod_jitter":
        rng = np.random.default_rng(np.random.SeedSequence(config[0], spawn_key=(1,)))
        spec["yaw_jitter"] += float(rng.uniform(-5, 5))
        spec["pitch_jitter"] += float(rng.uniform(-6, 6))
