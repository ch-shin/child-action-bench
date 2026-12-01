"""Summarize BabyView appearance without retaining frames or identifiers."""

import argparse
import itertools
import json
import os
import random
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageCms

OUTPUT = Path(__file__).resolve().parents[1] / "results/babyview_envs_v2b"
LUMA = np.array([0.2126, 0.7152, 0.0722])
REGIONS = {"lower": slice(40, 64), "upper": slice(0, 24)}
RESOLUTION = (88, 64)


def rgb_to_lab(rgb):
    transform = ImageCms.buildTransform(
        ImageCms.createProfile("sRGB"), ImageCms.createProfile("LAB"), "RGB", "LAB"
    )
    packed = Image.fromarray(np.rint(rgb).astype(np.uint8).reshape(1, -1, 3))
    lab = np.asarray(ImageCms.applyTransform(packed, transform)).reshape(-1, 3)
    chroma = lab[:, 1:].view(np.int8).astype(float)
    return np.column_stack((lab[:, 0] * (100 / 255), chroma))


def describe_pixels(rgb):
    luma = rgb @ LUMA
    horizontal = np.abs(np.diff(luma, axis=1))
    vertical = np.abs(np.diff(luma, axis=0))
    edges = np.count_nonzero(horizontal >= 18) + np.count_nonzero(vertical >= 18)
    blocks = luma.reshape(8, 8, 11, 8).transpose(0, 2, 1, 3)
    return edges / (horizontal.size + vertical.size), blocks.std(axis=(2, 3)).mean()


def frame_array(image):
    return np.asarray(image.convert("RGB").resize(RESOLUTION, Image.Resampling.BOX))


def sample_paths(root, seed, snapshot_limit=None):
    rng = random.Random(seed)
    for collection in ("BV", "BVPreschool"):
        subjects = {}
        for session in sorted((root / collection).iterdir()):
            if session.is_dir() and re.fullmatch(r"S\d{8}", session.name):
                subjects.setdefault(session.name[:5], []).append(session)
        for sessions in rng.sample(list(subjects.values()), min(20, len(subjects))):
            paths = []
            for session in sessions:
                with os.scandir(session) as entries:
                    sample = (
                        entries
                        if snapshot_limit is None
                        else itertools.islice(entries, snapshot_limit)
                    )
                    paths.extend(
                        entry.path
                        for entry in sample
                        if entry.name.lower().endswith((".jpg", ".jpeg", ".png"))
                    )
            if len(paths) < 10:
                continue
            paths.sort()
            spans = np.linspace(0, len(paths), 11, dtype=int)
            yield [paths[rng.randrange(a, b)] for a, b in itertools.pairwise(spans)]


def read_frame(path):
    # Pillow exceptions can carry source paths. Keep diagnostics aggregate-only.
    try:
        with Image.open(path) as im:
            rgb = frame_array(im)
    except (OSError, ValueError):
        return None
    return (
        {
            name: rgb[region][::2, ::2].reshape(-1, 3)
            for name, region in REGIONS.items()
        },
        describe_pixels(rgb),
    )


def palette(rgb, seed, count=14):
    lab = rgb_to_lab(rgb)
    rng = np.random.default_rng(seed)
    centers = lab[rng.choice(len(lab), count, replace=False)]
    for _ in range(14):
        labels = np.argmin(((lab[:, None, :] - centers) ** 2).sum(2), axis=1)
        centers = np.array(
            [
                lab[labels == i].mean(0) if np.any(labels == i) else centers[i]
                for i in range(count)
            ]
        )
    return sorted(
        [
            {
                "rgb": rgb[labels == i].mean(0).round().astype(int).tolist(),
                "lab": centers[i].round(3).tolist(),
                "weight": float(np.mean(labels == i)),
            }
            for i in range(count)
            if np.any(labels == i)
        ],
        key=lambda item: -item["weight"],
    )


def extract(root, seed=12012, *, snapshot_limit=None):
    groups = list(sample_paths(root, seed, snapshot_limit))
    with ThreadPoolExecutor(max_workers=12) as workers:
        records = list(workers.map(read_frame, (p for group in groups for p in group)))
    valid = [record for record in records if record is not None]
    subjects = sum(
        any(record is not None for record in records[i : i + 10])
        for i in range(0, len(records), 10)
    )
    if subjects < 25 or len(valid) < 300:
        raise RuntimeError(
            f"Insufficient readable input ({subjects} subjects, {len(valid)} frames)"
        )
    regions = {}
    for name in REGIONS:
        rgb = np.concatenate([record[0][name] for record in valid])
        regions[name] = {
            "clusters": palette(rgb, seed),
            "luma_percentiles": np.percentile(rgb @ LUMA, [5, 25, 50, 75, 95])
            .round(3)
            .tolist(),
        }
    edge, contrast = np.asarray([record[1] for record in valid]).T
    return {
        "schema": "babyview_visual_priors_v1",
        "seed": seed,
        "frames": len(valid),
        "subject_groups": subjects,
        "decode_failures": len(records) - len(valid),
        "resolution": list(RESOLUTION),
        "regions": regions,
        "edge_density": {"mean": float(edge.mean()), "std": float(edge.std())},
        "local_luma_contrast": {
            "mean": float(contrast.mean()),
            "std": float(contrast.std()),
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--root", type=Path, default=os.environ.get("BABYVIEW_ROOT"))
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Limit directory reads to 4096 entries per session on a fixed filesystem snapshot.",
    )
    args = parser.parse_args()
    if args.quick and args.output is None:
        parser.error(
            "--quick requires --output to preserve the released full-scan priors"
        )
    if args.root is None:
        parser.error("set BABYVIEW_ROOT or pass --root")
    output = args.output or OUTPUT / "babyview_visual_priors.json"
    try:
        result = extract(args.root, snapshot_limit=4096 if args.quick else None)
    except OSError:
        raise SystemExit("Unable to read the BabyView collections") from None
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(
        f"Aggregated {result['frames']} frames across {result['subject_groups']} subject groups"
    )


if __name__ == "__main__":
    main()
