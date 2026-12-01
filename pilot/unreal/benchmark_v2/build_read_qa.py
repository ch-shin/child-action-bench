"""Build ChildPlay-Read v2b from the frozen, replay-verified demonstrations."""

import argparse
from collections import Counter, defaultdict
import hashlib
from itertools import product
import json
from pathlib import Path
import textwrap

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .catalog import resolve
from .eval_read_qa import CELLS, baselines, evaluate, load_jsonl

UNREAL = Path(__file__).resolve().parents[1]
DEMOS = UNREAL / "benchmark_data/v2a/demos"
OUTPUT = UNREAL / "results/v2b_read_qa"
FREEZE = UNREAL / "results/core_v2a_freeze/manifest.json"
QUOTAS = {"Q1": 12, "Q2": 14, "Q3": 12, "Q4": 12}
CHOICES = {
    "Q1": ("left", "right"),
    "Q2": ("first", "second"),
    "Q3": ("up-left", "up-right", "down-left", "down-right"),
    "Q4": ("yes", "no"),
}
NAMES = {
    "vehicle": "toy vehicle",
    "block": "block",
    "snackbox": "snack box",
    "chest": "toy chest",
    "ring": "ring",
    "rattle": "rattle",
}


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def read(path):
    return json.loads(path.read_text())


def write_jsonl(path, rows):
    with path.open("w", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, sort_keys=True) + "\n")


def name(asset):
    category = asset.rsplit("_", 1)[0]
    return NAMES.get(category, category)


def project(points, cameras, situation, view, spec):
    """Project world centimeters to the frozen policy raster."""
    if view == "head":
        camera = cameras["head"]
        eye = camera["mounts"][situation]["reset_eye_world_cm"]
        pitch, yaw = -82 + spec["pitch_jitter"], spec["yaw_jitter"]
    else:
        camera = cameras["fixed"][situation]
        eye = camera["location_cm"]
        pitch, yaw, roll = camera["unreal_rotator_pitch_yaw_roll_deg"]
        if roll != 0:
            raise ValueError("Projection expects the frozen zero-roll fixed camera")
    pitch, yaw = np.deg2rad([pitch, yaw])
    forward = np.array(
        [np.cos(pitch) * np.cos(yaw), np.cos(pitch) * np.sin(yaw), np.sin(pitch)]
    )
    right = np.array([-np.sin(yaw), np.cos(yaw), 0])
    down = np.cross(right, forward)
    width, height = cameras["policy_frame_width_height_px"]
    focal = width / (2 * np.tan(np.deg2rad(camera["horizontal_fov_deg"] / 2)))
    delta = np.asarray(points) - eye
    depth = delta @ forward
    if np.any(depth <= 0):
        raise ValueError("Projected point is behind the camera")
    return (width / 2, height / 2) + focal * (
        delta @ np.stack((right, down), axis=1)
    ) / depth[:, None]


def lid_angle(state):
    # Native Progress = atan2(Front.Z, -Front.X), where Front is rotated -X.
    pitch, yaw = np.deg2rad(state[:, 18]), np.deg2rad(state[:, 19])
    return np.rad2deg(np.arctan2(-np.sin(pitch), np.cos(pitch) * np.cos(yaw)))


def queries(episode, state, proprio, ticks, cameras):
    scenario, seed = episode["scenario"], episode["seed"]
    situation, skill = scenario.split("/")
    spec = resolve(scenario, seed, split="train")
    if (spec["asset"], spec["layout"], spec["slot"]) != (
        episode["asset"],
        episode["layout"],
        episode["target_slot"],
    ):
        raise ValueError(f"Catalog mismatch in {scenario}/{seed}")
    target, foil = name(episode["asset"]), name(spec["foil"])
    if target == foil:
        raise ValueError(f"Ambiguous object names in {scenario}/{seed}")

    def query(family, question, label, indices, evidence):
        labels = CHOICES[family]
        options = sorted((target, foil)) if family == "Q2" else labels
        return dict(
            family=family,
            question=question,
            label=label,
            answer=options[labels.index(label)],
            options=sorted(options),
            indices=list(indices),
            ticks=[int(ticks[i]) for i in indices],
            evidence=evidence,
        )

    points = state[0, [0, 1, 2, 9, 10, 11]].reshape(2, 3)
    fixed = project(points, cameras, situation, "fixed", spec)
    head = project(points, cameras, situation, "head", spec)
    frame_size = cameras["policy_frame_width_height_px"]
    if (
        np.all((fixed >= 0) & (fixed < frame_size))
        and np.all((head >= 0) & (head < frame_size))
        and abs(fixed[0, 0] - fixed[1, 0]) >= 2
    ):
        yield query(
            "Q1",
            f"If viewed from the third-person fixed camera, is the "
            f"{target} to the left or right of the {foil}?",
            "left" if fixed[0, 0] < fixed[1, 0] else "right",
            (0,),
            dict(fixed_x_px=fixed[:, 0].tolist()),
        )

    mid = len(ticks) // 2
    yaw = np.deg2rad(state[mid, 15])
    x, y, z = proprio[mid, 3:6].astype(float)
    # Native stationary Control() transforms the local Hand command by Base.
    palm = state[mid, 12:15] + [
        x * np.cos(yaw) - y * np.sin(yaw),
        x * np.sin(yaw) + y * np.cos(yaw),
        z,
    ]
    distances = np.linalg.norm(state[mid, :12].reshape(4, 3)[[0, 3]] - palm, axis=1)
    if abs(distances[0] - distances[1]) >= 1.5:
        first, second = sorted((target, foil))
        yield query(
            "Q2",
            f"Which object is physically closer to the child's palm "
            f"in 3D, the {first} or the {second}?",
            "first" if (distances[0] < distances[1]) == (target == first) else "second",
            (mid,),
            dict(
                target_cm=float(distances[0]),
                foil_cm=float(distances[1]),
                target=target,
                foil=foil,
            ),
        )

    if skill == "push":
        points = state[0, :9].reshape(3, 3)[[0, 2]]
        pixels = project(points, cameras, situation, "head", spec)
        dx, dy = delta = pixels[1] - pixels[0]
        if np.all((pixels >= 0) & (pixels < frame_size)) and min(abs(dx), abs(dy)) > 0:
            label = ("down" if dy > 0 else "up") + ("-right" if dx > 0 else "-left")
            yield query(
                "Q3",
                f"In the child's head-camera view, which direction "
                f"should the {target} be pushed to reach the blue goal square?",
                label,
                (0,),
                dict(head_delta_px=delta.tolist()),
            )

    if skill in ("open", "lift"):
        values = lid_angle(state) if skill == "open" else state[:, 20]
        threshold = 30 if skill == "open" else 0.5
        action = (
            "been opened past 30°" if skill == "open" else "been lifted at least 5 cm"
        )
        # Hold the frame interval fixed across classes and skills.
        indices = np.flatnonzero(ticks == 54)
        if not len(indices):
            return
        end = int(indices[0])
        if values[0] <= threshold and (skill == "lift" or abs(values[end] - 30) >= 1):
            yield query(
                "Q4",
                f"By the second frame, has the {target} {action} yet?",
                "yes" if values[end] > threshold else "no",
                (0, end),
                dict(skill=skill, values=values[[0, end]].tolist()),
            )


def pool(demos, manifest):
    cameras = read(FREEZE)["cameras"]
    candidates, source = [], []
    for scenario, entry in sorted(manifest["scenarios"].items()):
        for frozen in sorted(entry["episodes"], key=lambda row: row["seed"]):
            seed = frozen["seed"]
            path = demos / scenario / str(seed)
            episode = read(path / "episode.json")
            if not episode["replay_verified"] or any(
                frozen.get(key) != value for key, value in episode.items()
            ):
                raise ValueError(f"Unverified or mismatched metadata in {path}")
            if (
                hashlib.sha256((path / "controls.npz").read_bytes()).hexdigest()
                != (frozen["file_sha256"]["controls.npz"])
            ):
                raise ValueError(f"Controls checksum mismatch in {path}")
            source.append((scenario, seed))
            with np.load(path / "controls.npz") as controls:
                state, proprio, ticks = (
                    controls[key] for key in ("state", "proprio", "tick")
                )
            if state.shape != (episode["n"], 21) or proprio.shape != (len(state), 12):
                raise ValueError(f"Malformed privileged state in {path}")
            if len(ticks) != len(state) or not np.all(np.diff(ticks) > 0):
                raise ValueError(f"Malformed physics ticks in {path}")
            for query in queries(episode, state, proprio, ticks, cameras):
                candidates.append(dict(query, scenario=scenario, seed=seed))
    if len(source) != 800 or len(set(source)) != len(source):
        raise ValueError("Expected exactly 800 unique frozen demonstrations")
    return candidates, source


def select(candidates, split, multiplier):
    buckets = defaultdict(list)
    for row in candidates:
        seed, family = row["seed"], row["family"]
        # Partition globally by numeric seed, including repeated seeds in other scenarios.
        side = (
            "dev" if int(digest(f"read-v2b-seed/{seed}")[:8], 16) % 4 == 0 else "test"
        )
        if split != side:
            continue
        skill = row["evidence"]["skill"] if family == "Q4" else ""
        buckets[family, row["label"], skill].append(row)
    selected = []
    for family, count in QUOTAS.items():
        skills = ("lift", "open") if family == "Q4" else ("",)
        quota = multiplier * count // (len(CHOICES[family]) * len(skills))
        for label, skill in product(CHOICES[family], skills):
            choices = sorted(
                buckets[family, label, skill],
                key=lambda r: digest(
                    f"read-v2b-select/{family}/{r['scenario']}/{r['seed']}"
                ),
            )
            if len(choices) < quota:
                raise ValueError(
                    f"{split}/{family}/{label}/{skill}: {len(choices)} candidates, need {quota}"
                )
            selected.extend(choices[:quota])
    return selected


def expand(groups):
    rows = []
    for group in groups:
        key = digest(f"{group['family']}/{group['scenario']}/{group['seed']}")[:20]
        episode = f"{group['scenario']}/{group['seed']}"
        for room, finish, camera in CELLS:
            cell = f"{room}-{finish}-{camera}"
            rows.append(
                dict(
                    group,
                    id=digest(f"{key}/{cell}")[:24],
                    pair_id=key,
                    room=room,
                    finish=finish,
                    camera=camera,
                    frame_archive=f"{episode}/{room}-{finish}.npz",
                )
            )
    return sorted(rows, key=lambda row: row["id"])


def frames(demos, row):
    with np.load(demos / row["frame_archive"]) as archive:
        indices = row["indices"]
        if archive["tick"][indices].tolist() != row["ticks"]:
            raise ValueError(f"Camera tick mismatch for {row['id']}")
        return archive[row["camera"]][indices]


def audit_frames(demos, rows, checksums):
    by_archive = defaultdict(list)
    for row in rows:
        by_archive[row["frame_archive"]].append(row)
    for path, group in by_archive.items():
        archive_path = demos / path
        if hashlib.sha256(archive_path.read_bytes()).hexdigest() != checksums[path]:
            raise ValueError(f"Frozen image checksum mismatch in {path}")
        with np.load(archive_path) as archive:
            ticks = archive["tick"]
            for view in ("head", "fixed"):
                rgb = archive[view]
                if rgb.shape != (len(ticks), 168, 224, 3) or rgb.dtype != np.uint8:
                    raise ValueError(f"Malformed RGB stream in {path}/{view}")
            for row in group:
                if ticks[row["indices"]].tolist() != row["ticks"]:
                    raise ValueError(f"Mismatched physics ticks in {path}/{row['id']}")


def export_images(demos, output, rows):
    """Materialize model inputs with only the selected RGB frames and question text."""
    image_dir = output / "images"
    image_dir.mkdir(parents=True, exist_ok=True)
    prompts = []
    for row in rows:
        paths = []
        for i, frame in enumerate(frames(demos, row)):
            path = f"images/{row['id']}-{i}.png"
            Image.fromarray(frame).save(output / path)
            paths.append(path)
        prompts.append(
            {key: row[key] for key in ("id", "question", "options")} | {"images": paths}
        )
    write_jsonl(output / "questions.jsonl", prompts)


def showcase(demos, rows, dest):
    cards = []
    for family in QUOTAS:
        cards.append(
            next(
                row
                for row in rows
                if row["family"] == family
                and (row["room"], row["finish"], row["camera"]) == CELLS[0]
            )
        )
    alternate = next(
        row
        for row in rows
        if row["family"] == "Q1" and row["pair_id"] != cards[0]["pair_id"]
    )
    pair = [
        next(
            row
            for row in rows
            if row["pair_id"] == alternate["pair_id"]
            and (row["room"], row["finish"], row["camera"]) == cell
        )
        for cell in (CELLS[0], CELLS[-1])
    ]
    sheet = Image.new("RGB", (1180, 1208), "#f3f5f6")
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.load_default(size=38)
    heading = ImageFont.load_default(size=26)
    body = ImageFont.load_default(size=21)
    small = ImageFont.load_default(size=17)
    draw.text((30, 18), "ChildPlay-Read v2b", font=title, fill="#172633")
    titles = (
        "Q1  Imagined viewpoint",
        "Q2  Palm proximity",
        "Q3  Push direction",
        "Q4  Physical outcome",
        "Q5  Visual invariance",
    )
    for i, title_text in enumerate(titles):
        y = 73 + 222 * i
        draw.rounded_rectangle((22, y, 1158, y + 207), radius=14, fill="white")
        draw.text((520, y + 16), title_text, font=heading, fill="#172633")
        row = cards[i] if i < len(cards) else pair[0]
        images = (
            frames(demos, row)
            if i < len(cards)
            else [frames(demos, cell)[0] for cell in pair]
        )
        tags = (
            [f"Head / tick {tick}" for tick in row["ticks"]]
            if i < len(cards)
            else ["Head / plain / neutral", "Fixed / playroom / familiar"]
        )
        for j, (frame, tag) in enumerate(zip(images, tags, strict=True)):
            x = 38 + 236 * j
            sheet.paste(Image.fromarray(frame), (x, y + 10))
            draw.text((x, y + 181), tag, font=small, fill="#384956")
        question = textwrap.fill(row["question"], width=60)
        draw.multiline_text(
            (520, y + 55), question, font=body, fill="#172633", spacing=4
        )
        draw.text(
            (520, y + 129),
            "Options   " + "   /   ".join(row["options"]),
            font=body,
            fill="#384956",
        )
        answer = f"Ground truth   {row['answer']}"
        if i == len(cards):
            answer += f" in all eight cells at tick {row['ticks'][0]}"
        draw.text((520, y + 163), answer, font=body, fill="#087565")
    sheet.save(dest)


def build(demos, output):
    manifest = read(demos / "manifest.json")
    freeze = read(FREEZE)
    if manifest["binary_sha256"] != freeze["binary_sha256"]:
        raise ValueError("Demo and camera freeze versions disagree")
    candidates, source = pool(demos, manifest)
    groups = {
        split: select(candidates, split, factor)
        for split, factor in (("dev", 1), ("test", 3))
    }
    datasets = {split: expand(items) for split, items in groups.items()}
    seeds = {split: {row["seed"] for row in items} for split, items in groups.items()}
    if seeds["dev"] & seeds["test"]:
        raise ValueError("Read dev and test overlap")
    evaluation_seeds = seeds["dev"] | seeds["test"]
    stats = dict(
        source_episodes=len(source),
        source_manifest_sha256=hashlib.sha256(
            (demos / "manifest.json").read_bytes()
        ).hexdigest(),
        camera_manifest_sha256=hashlib.sha256(FREEZE.read_bytes()).hexdigest(),
        seed_splits={
            split: sorted(values)
            for split, values in (
                seeds | {"train": {seed for _, seed in source} - evaluation_seeds}
            ).items()
        },
        splits={},
    )
    checksums = {
        f"{entry['scenario']}/{entry['seed']}/{file}": sha
        for scenario in manifest["scenarios"].values()
        for entry in scenario["episodes"]
        for file, sha in entry["file_sha256"].items()
    }
    audit_frames(demos, [row for rows in datasets.values() for row in rows], checksums)
    output.mkdir(parents=True, exist_ok=True)
    for split, rows in datasets.items():
        dataset_path = output / f"childplay_read_v2b_{split}.jsonl"
        write_jsonl(dataset_path, rows)
        stats["splits"][split] = dict(
            questions=len(rows),
            sha256=hashlib.sha256(dataset_path.read_bytes()).hexdigest(),
            pairs=len(groups[split]),
            episodes=len({(row["scenario"], row["seed"]) for row in rows}),
            families={
                family: dict(
                    Counter(row["label"] for row in rows if row["family"] == family)
                )
                for family in QUOTAS
            },
            baselines={
                mode: evaluate(rows, predictions)
                for mode, predictions in baselines(rows, datasets["dev"]).items()
            },
        )
    showcase(demos, datasets["dev"], output / "read_qa_showcase.png")
    (output / "dataset_stats.json").write_text(
        json.dumps(stats, indent=2, sort_keys=True) + "\n"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demos", type=Path, default=DEMOS)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument(
        "--export",
        type=Path,
        metavar="GOLD_JSONL",
        help="Export RGB-only inputs to --output instead of building",
    )
    args = parser.parse_args()
    if args.export:
        export_images(args.demos, args.output, load_jsonl(args.export))
    else:
        build(args.demos, args.output)


if __name__ == "__main__":
    main()
