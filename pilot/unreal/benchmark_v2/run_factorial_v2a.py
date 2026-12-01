"""Execute and audit the frozen Stationary Core v2a visual factorial."""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import dataclass
from itertools import product
import json
from multiprocessing import get_context
import os
from pathlib import Path
import re
import socket
import subprocess
from tempfile import TemporaryDirectory
from time import sleep

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import torch

from . import learning
from . import sanity_v2a as base
from .catalog import ASSETS, resolve
from .demonstrations import CONDITIONS
from .environment import ChildPlay

OUT = base.PROJECT / "results/factorial_v2a"
TASK6D = base.PROJECT / "results/sanity_v2a_cuefix"
CACHE = base.DATA / "features"
PRIMARY = ("babyview", "web-dinov2", "random")
MODES = ("state", *PRIMARY, "rgb", "blind")
CELLS = tuple(
    (*condition, view) for condition in CONDITIONS for view in ("head", "fixed")
)
CELL_FIELDS = ("room", "finish", "view")
REFERENCE = ("playroom", "familiar", "head")
RGB_CELLS = (REFERENCE, ("playroom", "familiar", "fixed"))
FACTORS = (
    ("Camera", 2, "head", "fixed"),
    ("Finish", 1, "familiar", "neutral"),
    ("Room", 0, "playroom", "plain"),
)
CONTRASTS = (
    ("babyview", "web-dinov2"),
    ("babyview", "random"),
    ("web-dinov2", "random"),
)
BOOTSTRAPS = 5000
BOOTSTRAP_SEED = 942

read = base.read
digest = base.digest
require = base.require
write_json = base.write_json


def cell_id(cell):
    return "/".join(cell)


def cell_metadata(cell):
    return dict(zip(CELL_FIELDS, cell, strict=True))


@dataclass(frozen=True)
class Policy:
    scenario: str
    mode: str
    cell: tuple[str, str, str]
    seed: int

    @property
    def name(self):
        return f"{cell_id(self.cell)}/{self.scenario}/{self.mode}/{self.seed}"

    @property
    def rollout(self):
        return OUT / "rollouts" / (self.name + ".jsonl")

    @property
    def checkpoint(self):
        return OUT / "checkpoints" / (self.name + ".pt")

    @property
    def receipt(self):
        return OUT / "integrity" / (self.name + ".json")

    @property
    def training(self):
        return OUT / "training" / (self.name + ".json")


def policies():
    for mode in MODES:
        cells = (
            CELLS if mode in PRIMARY else RGB_CELLS if mode == "rgb" else (REFERENCE,)
        )
        for cell, scenario, seed in product(cells, base.SCENARIOS, base.SEEDS):
            yield Policy(scenario, mode, cell, seed)


def inputs():
    before = read(base.OUT / "report.json")
    cuefix = read(TASK6D / "report.json")
    manifest_path = base.DEMOS / "manifest.json"
    manifest = read(manifest_path)
    demo_sha = digest(manifest_path)
    learning_sha = digest(Path(learning.__file__))
    frozen = base.frozen_inputs()
    protocol = cuefix["protocol"]
    require(
        frozen == cuefix["frozen_inputs_sha256"]
        and learning_sha == cuefix["learning_sha256"]
        and demo_sha == cuefix["demonstration_manifest_summary"]["sha256"]
        and demo_sha == before["demonstration_manifest_summary"]["sha256"]
        and manifest["replay_verified"] == 800,
        "The simulator, ActionHead, or paired demonstration manifest differs from Task 6d",
    )
    require(
        protocol["encoder_revisions"]
        == {mode: base.REVISIONS.get(mode) for mode in (*PRIMARY, "rgb")}
        and protocol["random_encoder_seed"] == 191
        and protocol["policy_seeds"] == list(base.SEEDS)
        and protocol["budget"] == base.BUDGET
        and protocol["updates"] == base.DEFAULT_UPDATES
        and protocol["episodes_per_policy"] == base.COUNT
        and protocol["split"] == base.SPLIT,
        "Task 6d protocol differs",
    )
    parity = cuefix["control_verification"]
    require(
        parity["bitwise_identical"]
        and parity["checkpoints"] == 48
        and parity["current_learning_sha256"] == learning_sha,
        "Missing verified State and Blind checkpoints",
    )
    eligible = base.eligibility()
    starts = {
        scenario: learning.evaluation_starts(scenario, base.SPLIT, base.COUNT, eligible)
        for scenario in base.SCENARIOS
    }
    demos = {
        scenario: learning.select(
            base.DEMOS, [scenario], base.BUDGET, balance_assets=True
        )
        for scenario in base.SCENARIOS
    }
    for scenario in base.SCENARIOS:
        require(
            [
                dict(
                    seed=seed,
                    asset=asset,
                    target_slot=resolve(scenario, seed, split=base.SPLIT)["slot"],
                )
                for seed, asset in starts[scenario]
            ]
            == protocol["evaluation_starts"][scenario]
            == before["protocol"]["evaluation_starts"][scenario]
            and [int(path.name) for path in demos[scenario]]
            == protocol["training_seeds"][scenario]
            == before["protocol"]["training_seeds"][scenario],
            f"Demo or reset pairing differs for {scenario}",
        )
    return before, cuefix, manifest, starts, demos


def gpu_execution():
    identity = base.slurm_identity()
    require(
        identity["job_partition"] == "ailab"
        and identity["job_account"] == "ailab-c-brenden"
        and torch.cuda.device_count() == 1
        and "NVIDIA H200" in torch.cuda.get_device_name(),
        "A Della ailab H200 is required",
    )
    torch.set_num_threads(1)
    return dict(
        host=socket.gethostname(),
        slurm=identity,
        gpu=torch.cuda.get_device_name(),
        uuid=str(base.assigned_gpu_uuid()),
    )


def cache_features(mode):
    execution = gpu_execution()
    _, _, manifest, _, demos = inputs()
    jobs = []
    for scenario, paths in demos.items():
        episodes = {
            str(e["seed"]): e for e in manifest["scenarios"][scenario]["episodes"]
        }
        conditions = (REFERENCE[:2],) if mode == "rgb" else CONDITIONS
        for path, (room, finish) in product(paths, conditions):
            name = f"{room}-{finish}.npz"
            episode = episodes[path.name]
            jobs.append((path / name, episode["file_sha256"][name], episode["n"]))

    features = base.Features(mode, "cuda")
    channels = 3 if mode == "rgb" else 768
    for i, (path, expected_sha, frames) in enumerate(jobs, start=1):
        require(digest(path) == expected_sha, f"Demo capture SHA-256 differs at {path}")
        for view in ("head", "fixed"):
            scene, cue = learning.cached(path, view, features, mode, CACHE)
            require(
                scene.shape == (frames, channels, 8, 8)
                and cue.shape == (1, channels, 8, 8)
                and scene.dtype == cue.dtype == np.float16,
                f"Unexpected feature format for {mode}, {path}, {view}",
            )
        if i % 100 == 0:
            print(f"{mode} cached {i}/{len(jobs)} paired episodes", flush=True)
    write_json(
        OUT / "cache" / f"{mode}.json",
        dict(paired_captures=len(jobs), cameras=["head", "fixed"], execution=execution),
    )


def verify_demo_files():
    _, _, manifest, _, _ = inputs()
    files = {
        base.DEMOS / scenario / str(row["seed"]) / name: checksum
        for scenario, entry in manifest["scenarios"].items()
        for row in entry["episodes"]
        for name, checksum in row["file_sha256"].items()
    }

    def verify(item):
        path, expected = item
        require(digest(path) == expected, f"Demo SHA-256 mismatch: {path}")

    with ThreadPoolExecutor(max_workers=8) as pool:
        for _ in pool.map(verify, files.items()):
            pass
    require(len(files) == 4800, "Expected 4,800 files for 800 paired demonstrations")
    write_json(
        OUT / "demo_verification.json",
        dict(
            verified_files=len(files),
            verified_episodes=800,
            manifest_sha256=digest(base.DEMOS / "manifest.json"),
        ),
    )
    print(f"Verified SHA-256 of all {len(files)} frozen demo files", flush=True)


ROW_KEYS = {
    "mode",
    "skill",
    "room",
    "finish",
    "view",
    "budget",
    "scenario",
    "reset",
    "policy_seed",
    "split",
    "asset",
    "foil",
    "target_slot",
    "category",
    "lineage",
    "initial_frame",
    "swap_cue",
    "updates",
    "action_head",
    "start",
    "success",
    "wrong_target",
    "decisions",
    "execution",
}
PHYSICAL = ("object", "object_rotation", "foil_position", "foil_rotation", "hand_state")
SHA256 = re.compile("[0-9a-f]{64}")


def verify_execution(execution, visual=True):
    identity = execution["slurm"]
    require(
        (
            identity["job_partition"] == "ailab"
            and identity["job_account"] == "ailab-c-brenden"
            and "NVIDIA H200" in execution["gpu"]
            and execution["uuid"]
            if visual
            else identity["job_partition"] == "cpu"
        )
        and identity["job_id"]
        and execution["host"].startswith("della-"),
        f"Unexpected execution provenance: {execution}",
    )


def rows_for(policy, starts, *, path=None):
    path = path or policy.rollout
    rows = base.jsonl(path)
    require(
        [row["reset"] for row in rows] == [reset for reset, _ in starts],
        f"Unexpected reset IDs or order in {path}",
    )
    visual = policy.mode not in learning.NONVISUAL
    execution = rows[0]["execution"]
    verify_execution(execution, visual)
    expected = dict(
        **cell_metadata(policy.cell),
        scenario=policy.scenario,
        skill=policy.scenario.split("/")[1],
        mode=policy.mode,
        policy_seed=policy.seed,
        split=base.SPLIT,
        budget=base.BUDGET,
        updates=base.DEFAULT_UPDATES,
        initial_frame=False,
        swap_cue=False,
        execution=execution,
    )
    for row, (_, asset) in zip(rows, starts, strict=True):
        spec = resolve(
            policy.scenario,
            row["reset"],
            split=base.SPLIT,
            room=policy.cell[0],
            finish=policy.cell[1],
        )
        start = row["start"]
        hashes = {"cue_sha256", "frame_sha256"} if visual else {"cue_sha256"}
        require(
            row.keys() == ROW_KEYS
            and all(row[key] == value for key, value in expected.items())
            and learning.checkpoint_head(row) == learning.ACTION_HEAD
            and row["asset"] == asset == spec["asset"]
            and row["foil"] == spec["foil"]
            and row["target_slot"] == spec["slot"]
            and row["category"] == ASSETS[asset]["category"]
            and row["lineage"] == ASSETS[asset]["lineage"]
            and (row["success"], row["wrong_target"]) in ((0, 0), (1, 0), (0, 1))
            and 0 <= row["decisions"] <= spec["horizon"]
            and start.keys() == set(PHYSICAL) | hashes
            and all(SHA256.fullmatch(start[key]) for key in hashes),
            f"Invalid rollout metadata or outcome at {path} reset {row['reset']}",
        )
    return rows


def check_checkpoint(policy, demos, *, path=None):
    path = path or policy.checkpoint
    checkpoint = torch.load(path, map_location="cpu", weights_only=True)
    cfg = learning.checkpoint_head(checkpoint)
    expected = dict(
        **cell_metadata(policy.cell),
        scenarios=[policy.scenario],
        skill=policy.scenario.split("/")[1],
        mode=policy.mode,
        seed=policy.seed,
        budget=base.BUDGET,
        updates=base.DEFAULT_UPDATES,
        actions=7,
        encoder_revision=base.REVISIONS.get(policy.mode),
        demos=demos,
    )
    require(
        cfg == learning.ACTION_HEAD
        and all(checkpoint[key] == value for key, value in expected.items())
        and (
            policy.mode in learning.NONVISUAL
            or "log_temperature" in checkpoint["weights"]
        ),
        f"Checkpoint differs from the frozen protocol: {path}",
    )


def artifact_receipt(policy, *, origin, execution):
    return dict(
        policy=policy.name,
        origin=origin,
        execution=execution,
        rollout_sha256=digest(policy.rollout),
        checkpoint_sha256=digest(policy.checkpoint),
    )


def check_receipt(policy):
    receipt = read(policy.receipt)
    require(
        receipt
        == artifact_receipt(
            policy, origin=receipt["origin"], execution=receipt["execution"]
        ),
        f"SHA-256 mismatch for {policy.name}",
    )
    return receipt


def link_verified(source, target, expected):
    require(digest(source) == expected, f"Historical SHA-256 differs for {source}")
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.is_symlink():
        target.symlink_to(source)
    require(
        target.resolve() == source.resolve() and digest(target) == expected,
        f"Reused artifact differs at {target}",
    )


def stage_reuse():
    before, cuefix, _, starts, demos = inputs()
    manifests = {
        scenario: [read(path / "episode.json") for path in paths]
        for scenario, paths in demos.items()
    }
    counts = Counter()
    for policy in policies():
        if policy.cell != REFERENCE:
            continue
        visual = policy.mode not in learning.NONVISUAL
        dataset = cuefix["after"] if visual else before["baseline"]
        source = dataset["per_scenario"][policy.scenario][policy.mode]["per_seed"][
            str(policy.seed)
        ]
        for field, target in (
            ("rollout", policy.rollout),
            ("checkpoint", policy.checkpoint),
        ):
            link_verified(Path(source[field]), target, source[field + "_sha256"])
        rows_for(policy, starts[policy.scenario])
        check_checkpoint(policy, manifests[policy.scenario])
        origin = "sanity_v2a_cuefix" if visual else "sanity_v2a"
        receipt = artifact_receipt(policy, origin=origin, execution=source["execution"])
        write_json(policy.receipt, receipt)
        counts[origin] += base.COUNT
    print(f"Verified and staged {dict(counts)}", flush=True)


def new_shards():
    for scenario, mode, condition in product(
        base.SCENARIOS, (*PRIMARY, "rgb"), CONDITIONS
    ):
        if mode == "rgb" and condition != REFERENCE[:2]:
            continue
        yield scenario, mode, *condition


def shard_policies(shard):
    scenario, mode, room, finish = shard
    for cell in CELLS:
        if cell[:2] == (room, finish) and cell != REFERENCE:
            for seed in base.SEEDS:
                yield Policy(scenario, mode, cell, seed)


def scheduling_plan(workers_per_job, directory=None):
    """Group complete scenario/encoder/condition shards by historical effort."""
    cuefix = read(TASK6D / "report.json")["after"]["per_scenario"]
    estimates = {}
    for scenario, mode in product(base.SCENARIOS, (*PRIMARY, "rgb")):
        paths = cuefix[scenario][mode]["per_seed"].values()
        estimates[scenario, mode] = sum(
            row["decisions"]
            for entry in paths
            for row in base.jsonl(Path(entry["rollout"]))
        )
    shards = [
        shard
        for shard in new_shards()
        if not all(policy.receipt.is_file() for policy in shard_policies(shard))
    ]
    shards.sort(
        key=lambda shard: estimates[shard[:2]]
        * (1 if shard[2:] == REFERENCE[:2] else 2),
        reverse=True,
    )
    directory = directory or OUT / "plans"
    directory.mkdir(parents=True, exist_ok=True)
    plan = directory / "rollouts.txt"
    plan.write_text(
        "".join(
            " ".join(",".join(shard) for shard in shards[i : i + workers_per_job])
            + "\n"
            for i in range(0, len(shards), workers_per_job)
        )
    )
    all_policies = [
        policy
        for shard in shards
        for policy in shard_policies(shard)
        if not policy.training.is_file()
    ]
    batches = min(12, len(all_policies))
    fit_batches = [all_policies[i::batches] for i in range(batches)]
    write_json(
        directory / "fit.json",
        [
            [[p.scenario, p.mode, p.cell, p.seed] for p in batch]
            for batch in fit_batches
        ],
    )
    print(
        f"{len(all_policies)} fits in {len(fit_batches)} batches and {len(shards)} rollout shards in {len(plan.read_text().splitlines())} packs",
        flush=True,
    )
    return len(fit_batches), len(plan.read_text().splitlines())


class CacheOnly:
    def __call__(self, frames):
        raise RuntimeError(
            "Training encountered a missing entry in the prebuilt feature cache"
        )


def fit_batch(batch, manifests):
    execution = gpu_execution()
    for scenario, mode, cell, seed in batch:
        policy = Policy(scenario, mode, tuple(cell), seed)
        if policy.training.is_file():
            receipt = read(policy.training)
            verify_execution(receipt["execution"])
            require(
                receipt["checkpoint_sha256"] == digest(policy.checkpoint),
                f"Training checkpoint SHA-256 differs for {policy.name}",
            )
            continue
        require(
            (OUT / "cache" / f"{mode}.json").is_file(),
            f"{mode} cache stage is incomplete",
        )
        policy.checkpoint.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=policy.checkpoint.parent) as temporary:
            draft = Path(temporary) / policy.checkpoint.name
            learning.train(
                argparse.Namespace(
                    demos=base.DEMOS,
                    cache=CACHE,
                    model=draft,
                    skill=scenario.split("/")[1],
                    mode=mode,
                    budget=base.BUDGET,
                    seed=seed,
                    scenarios=[scenario],
                    updates=base.DEFAULT_UPDATES,
                    device="cuda",
                    balance_assets=True,
                    **learning.ACTION_HEAD,
                    **cell_metadata(cell),
                ),
                features=CacheOnly(),
            )
            check_checkpoint(policy, manifests[scenario], path=draft)
            draft.replace(policy.checkpoint)
        write_json(
            policy.training,
            dict(execution=execution, checkpoint_sha256=digest(policy.checkpoint)),
        )
        print(f"Fit {policy.name}", flush=True)


def fit(plan, index):
    _, _, _, _, demos = inputs()
    manifests = {
        scenario: [read(path / "episode.json") for path in paths]
        for scenario, paths in demos.items()
    }
    batch = read(plan)[index]
    with ProcessPoolExecutor(max_workers=3, mp_context=get_context("spawn")) as pool:
        tasks = [
            pool.submit(fit_batch, batch[offset::3], manifests) for offset in range(3)
        ]
        for task in tasks:
            task.result()


def warm(world, scenario, cell, starts):
    room, finish, view = cell
    kwargs = dict(split=base.SPLIT, room=room, finish=finish, camera=view)
    world.reset(scenario, starts[-1][0], **kwargs)
    if not world.ended:
        world.step(np.zeros(7, dtype=np.float32))
    previous = None
    for _ in range(8):
        frame = world.reset(scenario, starts[0][0], **kwargs)[view]
        require(np.ptp(frame) > 0, f"Blank warm-up frame for {scenario} {cell}")
        if previous is not None and np.array_equal(frame, previous):
            return
        previous = frame
    raise RuntimeError(f"Warm-up capture is unstable for {scenario} {cell}")


def rollout(shard, label):
    execution = gpu_execution()
    base.parity_evidence("ailab")
    _, _, _, starts, demos = inputs()
    scenario, mode, *_ = shard
    starts = starts[scenario]
    pending = []
    for policy in shard_policies(shard):
        if policy.receipt.is_file():
            check_receipt(policy)
        else:
            pending.append(policy)
    if not pending:
        return
    training_demos = [read(path / "episode.json") for path in demos[scenario]]
    features = base.Features(mode, "cuda")
    logfile = OUT / "logs" / f"unreal-{label}.log"
    staging = OUT / "runtime" / label
    staging.mkdir(parents=True, exist_ok=True)
    write_json(staging / "execution.json", execution)
    sleep(8 * int(label.rsplit("-", 1)[-1]))
    with ChildPlay(render=True, log=logfile, timeout=300) as world:
        active_cell = None
        for policy in pending:
            check_checkpoint(policy, training_demos)
            training = read(policy.training)
            verify_execution(training["execution"])
            require(
                training["checkpoint_sha256"] == digest(policy.checkpoint),
                f"Training checkpoint SHA-256 differs for {policy.name}",
            )
            if active_cell != policy.cell:
                warm(world, scenario, policy.cell, starts)
                active_cell = policy.cell
            policy.rollout.parent.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(dir=staging) as directory:
                draft = Path(directory) / "rollout.jsonl"
                learning.evaluate(
                    argparse.Namespace(
                        model=policy.checkpoint,
                        output=draft,
                        device="cuda",
                        eligibility=base.ELIGIBILITY,
                        count=base.COUNT,
                        split=base.SPLIT,
                        initial_frame=False,
                        swap_cue=False,
                    ),
                    features=features,
                    world=world,
                )
                rows = base.jsonl(draft)
                with draft.open("w") as stream:
                    for row in rows:
                        stream.write(json.dumps(dict(row, execution=execution)) + "\n")
                rows_for(policy, starts, path=draft)
                evidence = base.vulkan_log_device(logfile, "ailab")
                adapter = int(os.environ["CHILD_VULKAN_ADAPTER"])
                require(evidence[1] == adapter, f"Wrong Vulkan adapter in {logfile}")
                draft.replace(policy.rollout)
            write_json(
                policy.receipt,
                artifact_receipt(policy, origin="factorial_v2a", execution=execution),
            )
            print(
                f"{policy.name}: {sum(row['success'] for row in rows)}/{len(rows)} successes",
                flush=True,
            )
    write_json(
        OUT / "workers" / f"{label}.json",
        dict(shard=shard, log=str(logfile), **base.simulator_evidence(logfile, True)),
    )


class RecordingWorld:
    """Capture frames around the unmodified closed-loop evaluation."""

    def __init__(self, world):
        self.world = world
        self.frames = []

    def __getattr__(self, name):
        return getattr(self.world, name)

    def reset(self, *args, **kwargs):
        obs = self.world.reset(*args, **kwargs)
        self.frames.append(obs["head"])
        return obs

    def step(self, action):
        result = self.world.step(action)
        self.frames.append(result[0]["head"])
        return result


def video_candidates(scenario, winner, starts):
    for seed in base.SEEDS:
        babyview, web = (
            rows_for(Policy(scenario, mode, REFERENCE, seed), starts)
            for mode in PRIMARY[:2]
        )
        for left, right in zip(babyview, web, strict=True):
            if (
                left["success"] != right["success"]
                and ((left["success"] == 1) == (winner == "babyview"))
                and left["start"]["frame_sha256"] == right["start"]["frame_sha256"]
            ):
                yield left, right


def record_video_pair(world, features, scenario, pair, starts, folder):
    from unittest.mock import patch

    records = []
    for row in pair:
        mode = row["mode"]
        start = (row["reset"], row["asset"])
        policy = Policy(scenario, mode, REFERENCE, row["policy_seed"])
        recorded = RecordingWorld(world)
        warm(world, scenario, REFERENCE, [start, starts[-1]])
        draft = folder / f"{mode}.jsonl"
        draft.unlink(missing_ok=True)
        with patch.object(learning, "evaluation_starts", return_value=[start]):
            learning.evaluate(
                argparse.Namespace(
                    model=policy.checkpoint,
                    output=draft,
                    device="cuda",
                    eligibility=base.ELIGIBILITY,
                    count=1,
                    split=base.SPLIT,
                    initial_frame=False,
                    swap_cue=False,
                ),
                features=features[mode],
                world=recorded,
            )
        (observed,) = base.jsonl(draft)
        if any(
            observed[key] != row[key]
            for key in ("success", "wrong_target", "decisions")
        ):
            return None
        records.append((recorded.frames, observed))
    if records[0][1]["start"]["frame_sha256"] != records[1][1]["start"]["frame_sha256"]:
        return None
    return records


def encode_video(path, scenario, pair, folder):
    labels = ("BabyView", "Web DINOv2")
    font = ImageFont.truetype("DejaVuSans.ttf", 17)
    heading = ImageFont.truetype("DejaVuSans-Bold.ttf", 20)
    colors = {"success": "#7fe0aa", "timeout": "#ffcd83", "wrong_target": "#ff9898"}
    panels = []
    for label, (frames, row) in zip(labels, pair, strict=True):
        panels.append((label, frames, base.outcome(row)))
    count = max(len(frames) for _, frames, _ in panels)
    draft = folder / path.name
    with subprocess.Popen(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pixel_format",
            "rgb24",
            "-video_size",
            "792x384",
            "-framerate",
            "10",
            "-i",
            "-",
            "-an",
            "-c:v",
            "libaom-av1",
            "-cpu-used",
            "6",
            "-crf",
            "24",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(draft),
        ],
        stdin=subprocess.PIPE,
    ) as process:
        for index in range(count + 10):
            frame = Image.new("RGB", (792, 384), "#101b28")
            draw = ImageDraw.Draw(frame)
            row = pair[0][1]
            draw.text(
                (8, 9),
                f"{scenario}   •   Novel start {row['reset']}   •   Policy seed {row['policy_seed']}",
                font=heading,
                fill="white",
            )
            for x, (label, frames, outcome) in zip((8, 400), panels, strict=True):
                draw.text((x, 41), label, fill="white", font=font)
                frame.paste(
                    Image.fromarray(frames[min(index, len(frames) - 1)]), (x, 67)
                )
                status = (
                    outcome.replace("_", " ").title()
                    if index >= len(frames) - 1
                    else f"Step {index}"
                )
                color = colors[outcome] if index >= len(frames) - 1 else "#aab9c7"
                draw.text((x, 361), status, fill=color, font=font)
            process.stdin.write(frame.tobytes())
        process.stdin.close()
        require(process.wait() == 0, f"ffmpeg failed for {scenario}")
    draft.replace(path)


def videos(label):
    execution = gpu_execution()
    _, _, _, starts, _ = inputs()
    features = {mode: base.Features(mode, "cuda") for mode in PRIMARY[:2]}
    log = OUT / "logs" / f"video-{label}-unreal.log"
    manifest = {}
    with (
        ChildPlay(render=True, log=log, timeout=300) as world,
        TemporaryDirectory(dir=OUT) as temp,
    ):
        folder = Path(temp)
        for scenario, winner in (
            ("floor/push", "babyview"),
            ("highchair/lift", "web-dinov2"),
        ):
            path = OUT / f"rollout_{scenario.replace('/', '_')}_bv_vs_dv2.mp4"
            for pair in video_candidates(scenario, winner, starts[scenario]):
                replay = record_video_pair(
                    world, features, scenario, pair, starts[scenario], folder
                )
                if replay is not None:
                    encode_video(path, scenario, replay, folder)
                    manifest[scenario] = dict(
                        video=path.name,
                        sha256=digest(path),
                        rollouts=[row for _, row in replay],
                        original_frame_sha256=pair[0]["start"]["frame_sha256"],
                    )
                    print(
                        f"Recorded {path.name} at reset {pair[0]['reset']}", flush=True
                    )
                    break
            require(
                scenario in manifest, f"No reproducible paired rollout for {scenario}"
            )
    write_json(
        OUT / "video_provenance.json",
        dict(
            videos=manifest,
            execution=execution,
            simulator=base.simulator_evidence(log, True),
        ),
    )


def expected_rollout_counts():
    return {
        mode: sum(base.COUNT for policy in policies() if policy.mode == mode)
        for mode in MODES
    }


def status():
    complete = Counter()
    missing = []
    for policy in policies():
        if policy.receipt.is_file():
            complete[policy.mode] += base.COUNT
        else:
            missing.append(policy.name)
    return dict(
        complete_by_mode={mode: complete[mode] for mode in MODES},
        expected_by_mode=expected_rollout_counts(),
        complete=sum(complete.values()),
        missing_policies=missing,
    )


def verify_rollouts():
    _, _, _, starts, demos = inputs()
    completed = status()
    require(
        not completed["missing_policies"],
        f"Missing {len(completed['missing_policies'])} policies; inspect the status command",
    )
    expected = {policy.rollout for policy in policies()}
    actual = set((OUT / "rollouts").rglob("*.jsonl"))
    require(
        expected == actual, f"Unexpected rollout files: {sorted(actual - expected)}"
    )
    manifest = {
        scenario: [read(path / "episode.json") for path in paths]
        for scenario, paths in demos.items()
    }
    measured = {}
    artifact_info = []
    keys = set()
    counts = Counter()
    origins = Counter()
    starts_by_case = {}
    pose_differences = Counter()
    initial_frames = {}
    pixel_differences = Counter()
    for policy in policies():
        receipt = check_receipt(policy)
        check_checkpoint(policy, manifest[policy.scenario])
        rows = rows_for(policy, starts[policy.scenario])
        require(
            rows[0]["execution"] == receipt["execution"],
            f"Provenance mismatch for {policy.name}",
        )
        for row in rows:
            key = (policy.scenario, policy.cell, policy.mode, policy.seed, row["reset"])
            require(key not in keys, f"Duplicate rollout {key}")
            keys.add(key)
            physical = row["start"]
            case = (policy.scenario, row["reset"])
            original = starts_by_case.setdefault(case, physical)
            if any(
                not np.allclose(
                    physical[field], original[field], rtol=0, atol=tolerance
                )
                for field, tolerance in zip(
                    PHYSICAL, (0.02, 0.15, 0.02, 0.15, 1e-5), strict=True
                )
            ):
                pose_differences[(policy.scenario, policy.cell, policy.mode)] += 1
            if "frame_sha256" in physical:
                frame = physical["frame_sha256"]
                pixel_key = (policy.scenario, policy.cell, row["reset"])
                if frame != initial_frames.setdefault(pixel_key, frame):
                    pixel_differences[(policy.scenario, policy.cell, policy.mode)] += 1
        measured[policy.scenario, policy.cell, policy.mode, policy.seed] = rows
        counts[policy.mode] += len(rows)
        origins[receipt["origin"]] += len(rows)
        artifact_info.append(
            dict(
                rollout=str(policy.rollout.relative_to(OUT)),
                checkpoint=str(policy.checkpoint.relative_to(OUT)),
                **receipt,
            )
        )
    require(
        counts == expected_rollout_counts() and len(keys) == 33600,
        "Unexpected rollout counts",
    )
    evidence = dict(
        rollouts_total=len(keys),
        primary_visual_rollouts=sum(counts[mode] for mode in PRIMARY),
        rollouts_by_mode=dict(counts),
        rollouts_by_origin=dict(origins),
        duplicates=0,
        exact_shared_reset_ids=True,
        reset_ids={
            scenario: [seed for seed, _ in pairs] for scenario, pairs in starts.items()
        },
        demo_ids={
            scenario: [int(p.name) for p in paths] for scenario, paths in demos.items()
        },
        demos=read(OUT / "demo_verification.json"),
        learning_sha256=digest(Path(learning.__file__)),
        eligibility_sha256=digest(base.ELIGIBILITY),
        encoder_revisions={mode: base.REVISIONS[mode] for mode in PRIMARY},
        random_encoder_seed=191,
        same_reset_pose_diagnostic={
            f"{sc}/{cell_id(cell)}/{mode}": count
            for (sc, cell, mode), count in pose_differences.items()
        },
        same_cell_initial_frame_diagnostic={
            f"{sc}/{cell_id(cell)}/{mode}": count
            for (sc, cell, mode), count in pixel_differences.items()
        },
        artifacts=artifact_info,
    )
    write_json(OUT / "rollout_manifest.json", evidence)
    return measured, evidence


def bootstrap_analysis(measured):
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    i = rng.integers(len(base.SEEDS), size=(BOOTSTRAPS, len(base.SEEDS), 1))
    j = rng.integers(base.COUNT, size=(BOOTSTRAPS, 1, base.COUNT))
    rates = {}
    wrong = {}
    for policy in policies():
        key = policy.scenario, policy.cell, policy.mode
        rates.setdefault(key, []).append(
            [row["success"] for row in measured[(*key, policy.seed)]]
        )
        wrong.setdefault(key, []).append(
            [row["wrong_target"] for row in measured[(*key, policy.seed)]]
        )
    rates = {key: np.asarray(value, dtype=np.int8) for key, value in rates.items()}
    wrong = {key: float(np.mean(value)) for key, value in wrong.items()}
    samples = {
        key: (float(matrix.mean()), matrix[i, j].mean(axis=(1, 2)))
        for key, matrix in rates.items()
    }
    situations = ("floor", "highchair")
    skills = ("reach", "lift", "push", "open")
    groups = {
        "macro": base.SCENARIOS,
        **{
            situation: tuple(
                sc for sc in base.SCENARIOS if sc.startswith(situation + "/")
            )
            for situation in situations
        },
        **{
            skill: tuple(sc for sc in base.SCENARIOS if sc.endswith("/" + skill))
            for skill in skills
        },
        **{scenario: (scenario,) for scenario in base.SCENARIOS},
    }

    def interval(draws):
        return np.quantile(draws, [0.025, 0.975]).tolist()

    def average(keys):
        points, draws = zip(*(samples[key] for key in keys), strict=True)
        return float(np.mean(points)), np.mean(draws, axis=0)

    def encoder_summary(scenarios, cells, mode):
        keys = [
            (sc, cell, mode)
            for sc, cell in product(scenarios, cells)
            if (sc, cell, mode) in samples
        ]
        if not keys:
            return None
        point, draws = average(keys)
        return dict(
            success_rate=point,
            success_interval=interval(draws),
            wrong_target_rate=float(np.mean([wrong[key] for key in keys])),
            rollouts=len(keys) * len(base.SEEDS) * base.COUNT,
            visual_cells=sorted({cell_id(cell) for _, cell, _ in keys})
            if mode not in learning.NONVISUAL
            else None,
        )

    def describe(scenarios, cells):
        return {
            mode: result
            for mode in MODES
            if (result := encoder_summary(scenarios, cells, mode)) is not None
        }

    def difference(scenarios, cells, left, right):
        left_point, left_draws = average(
            (sc, cell, left) for sc, cell in product(scenarios, cells)
        )
        right_point, right_draws = average(
            (sc, cell, right) for sc, cell in product(scenarios, cells)
        )
        return left_point - right_point, left_draws - right_draws

    def effect(point, draws):
        return dict(estimate=point, paired_interval=interval(draws))

    contrasts = {}
    for left, right in CONTRASTS:
        comparison = {}
        for name, scenarios in groups.items():
            by_cell = {}
            for cell in CELLS:
                point, draws = difference(scenarios, [cell], left, right)
                by_cell[cell_id(cell)] = dict(
                    **effect(point, draws),
                    encoders={
                        mode: encoder_summary(scenarios, [cell], mode)
                        for mode in (left, right)
                    },
                )
            interactions = {}
            for factor, axis, high, low in FACTORS:
                high_cells = [cell for cell in CELLS if cell[axis] == high]
                low_cells = [cell for cell in CELLS if cell[axis] == low]
                high_point, high_draws = difference(scenarios, high_cells, left, right)
                low_point, low_draws = difference(scenarios, low_cells, left, right)
                simple = {}
                for high_cell, low_cell in zip(high_cells, low_cells, strict=True):
                    hp, hd = difference(scenarios, [high_cell], left, right)
                    lp, ld = difference(scenarios, [low_cell], left, right)
                    label = cell_id(
                        tuple(value for k, value in enumerate(high_cell) if k != axis)
                    )
                    simple[label] = effect(hp - lp, hd - ld)
                interactions[factor] = dict(
                    high=high,
                    low=low,
                    marginal=effect(high_point - low_point, high_draws - low_draws),
                    by_remaining_factors=simple,
                )
            point, draws = difference(scenarios, CELLS, left, right)
            comparison[name] = dict(
                pooled=effect(point, draws),
                by_cell=by_cell,
                interactions=interactions,
            )
        contrasts[f"{left} - {right}"] = comparison

    return dict(
        protocol=dict(
            budget=base.BUDGET,
            updates=base.DEFAULT_UPDATES,
            policy_seeds=base.SEEDS,
            resets_per_scenario=base.COUNT,
            split=base.SPLIT,
            visual_cells=[cell_id(cell) for cell in CELLS],
            visual_training="Each visual policy was trained and evaluated in its assigned cell.",
            nonvisual_control_scope="One set per scenario, independent of visual factors.",
        ),
        bootstrap=dict(
            draws=BOOTSTRAPS,
            seed=BOOTSTRAP_SEED,
            interval_quantiles=[0.025, 0.975],
            method="Crossed bootstrap: sample policy seeds and qualified reset IDs with replacement "
            "on separate axes, then take the Cartesian product, as in analysis.py. "
            "Use the same policy and ordered reset-index draws in every paired condition.",
            macro="Equal scenario weights. Marginal interactions weight the other two factors equally.",
        ),
        rates={
            name: dict(
                pooled=describe(scenarios, CELLS),
                by_cell={cell_id(cell): describe(scenarios, [cell]) for cell in CELLS},
            )
            for name, scenarios in groups.items()
        },
        contrasts=contrasts,
    )


MODE_LABELS = dict(
    state="State",
    babyview="BabyView",
    rgb="RGB",
    random="Random",
    blind="Blind",
    **{"web-dinov2": "Web DINOv2"},
)
SKILLS = ("reach", "lift", "push", "open")


def figure(result):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    colors = ("#587188", "#176e64", "#366eb5", "#a2672b", "#ba546d", "#929ba4")
    fig, (rates, effects) = plt.subplots(
        1,
        2,
        figsize=(12.7, 5.3),
        gridspec_kw={"width_ratios": (1.45, 1)},
        layout="constrained",
    )
    x = np.arange(len(SKILLS))
    width = 0.125
    for index, (mode, color) in enumerate(zip(MODES, colors, strict=True)):
        y = [
            100 * result["rates"][skill]["pooled"][mode]["success_rate"]
            for skill in SKILLS
        ]
        rates.bar(
            x + (index - 2.5) * width,
            y,
            width=width * 0.88,
            color=color,
            label=MODE_LABELS[mode],
        )
    rates.set(
        xticks=x,
        xticklabels=[skill.title() for skill in SKILLS],
        ylabel="Success (%)",
        ylim=(0, 101),
        title="A. Success by skill",
    )
    rates.legend(
        ncols=3, loc="upper center", bbox_to_anchor=(0.5, -0.10), frameon=False
    )
    rates.text(
        0,
        -0.24,
        "8 cells per encoder  ·  2 RGB cameras  ·  1 CPU baseline per control",
        transform=rates.transAxes,
        size=8.5,
        color="#475569",
    )
    effect_labels = []
    for index, (name, _, high, low) in enumerate(FACTORS):
        effect_labels.append(f"{name}\n{high} − {low}")
        for pair, shift, color, label in (
            ("babyview - web-dinov2", -0.19, colors[2], "BabyView − Web DINOv2"),
            ("babyview - random", 0.19, colors[3], "BabyView − Random"),
        ):
            stat = result["contrasts"][pair]["macro"]["interactions"][name]["marginal"]
            y = index + shift
            low_ci, high_ci = np.asarray(stat["paired_interval"]) * 100
            effects.hlines(y, low_ci, high_ci, color=color, linewidth=2)
            effects.plot(
                stat["estimate"] * 100,
                y,
                "o",
                color=color,
                label=label if index == 0 else None,
            )
    effects.axvline(0, color="#677484", linestyle="--", linewidth=1)
    effects.set(
        yticks=range(len(FACTORS)),
        yticklabels=effect_labels,
        xlabel="Change in encoder advantage (pp), 95% CI",
        title="B. Signed paired interactions",
    )
    effects.invert_yaxis()
    effects.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), frameon=False)
    for axis in (rates, effects):
        axis.spines[["top", "right"]].set_visible(False)
        axis.set_axisbelow(True)
    rates.grid(axis="y", alpha=0.23)
    effects.grid(axis="x", alpha=0.23)
    fig.suptitle("Stationary Core v2a visual factorial", fontsize=16, fontweight="bold")
    with TemporaryDirectory(dir=OUT) as temp:
        path = Path(temp) / "factorial_overview.png"
        fig.savefig(path, dpi=200, facecolor="white", bbox_inches="tight")
        path.replace(OUT / path.name)
    plt.close(fig)


def markdown_table(headers, rows):
    return "\n".join(
        [
            "| " + " | ".join(headers) + " |",
            "| "
            + " | ".join(":---" if i == 0 else "---:" for i in range(len(headers)))
            + " |",
        ]
        + ["| " + " | ".join(row) + " |" for row in rows]
    )


def pct(rate):
    return "—" if rate is None else f"{100 * rate['success_rate']:.1f}%"


def signed_interval(stat):
    point = stat["estimate"]
    low, high = stat["paired_interval"]
    return f"{100 * point:+.1f} [{100 * low:+.1f}, {100 * high:+.1f}]"


def summary(result):
    proof = result["integrity"]
    provenance = result["slurm"]
    rates = result["rates"]
    jobs = ", ".join(
        f"{kind} `{job}`" for kind, job in provenance.items() if isinstance(job, str)
    )
    visual_modes = (*PRIMARY, "rgb")
    cell_table = markdown_table(
        ["Room / finish / camera", *(MODE_LABELS[mode] for mode in visual_modes)],
        [
            (
                cell_id(cell).replace("/", " / "),
                *(
                    pct(rates["macro"]["by_cell"][cell_id(cell)].get(mode))
                    for mode in visual_modes
                ),
            )
            for cell in CELLS
        ],
    )
    skill_table = markdown_table(
        ["Group", *(MODE_LABELS[mode] for mode in MODES)],
        [
            (group.title(), *(pct(rates[group]["pooled"][mode]) for mode in MODES))
            for group in ("macro", *SKILLS, "floor", "highchair")
        ],
    )
    interaction_table = markdown_table(
        [
            "Factor",
            *(
                f"{MODE_LABELS[left]} − {MODE_LABELS[right]}"
                for left, right in CONTRASTS
            ),
        ],
        [
            (
                f"{name} ({high} − {low})",
                *(
                    signed_interval(
                        result["contrasts"][f"{left} - {right}"]["macro"][
                            "interactions"
                        ][name]["marginal"]
                    )
                    for left, right in CONTRASTS
                ),
            )
            for name, _, high, low in FACTORS
        ],
    )
    text = [
        "# Stationary Core v2a visual factorial",
        "",
        f"**{proof['rollouts_total']:,} verified rollouts** included {proof['primary_visual_rollouts']:,} "
        "primary visual rollouts. All conditions shared 50 qualified novel starts per scenario and "
        "policy seeds 0–2. Each policy used the same 50 paired demos for its scenario and 1,600 updates. "
        "SHA-256 verification covered every rollout, checkpoint, and file in the 800-episode demo manifest.",
        "",
        "## Success by visual cell",
        "",
        cell_table,
        "",
        "## Macro, skill, and situation success",
        "",
        "BabyView, Web DINOv2, and Random average all eight cells. RGB averages both playroom/familiar "
        "cameras. State and Blind each use one CPU baseline per scenario.",
        "",
        skill_table,
        "",
        "## Signed encoder interactions",
        "",
        "Entries are percentage-point changes in the encoder advantage with 95% paired bootstrap intervals. "
        "Each contrast averages all eight scenarios and the other two factors. The 5,000 crossed bootstrap "
        "draws share policy and reset indices across paired conditions.",
        "",
        interaction_table,
        "",
        "## Compute and provenance",
        "",
        "New visual jobs used Della H200s on `ailab`, account `ailab-c-brenden`, and Unreal 5.8.3 Vulkan. "
        "The playroom/familiar/head visual runs came from Task 6d. State and Blind came from the verified "
        "Della CPU sanity runs. **Lambda spend was $0.**",
        "",
        f"Slurm jobs included {jobs}. SHA-256 receipts and historical job IDs are in `rollout_manifest.json`.",
    ]
    differences = sum(proof["same_cell_initial_frame_diagnostic"].values())
    if differences:
        text.extend(
            (
                "",
                f"Initial frame hashes varied in {differences:,} same-cell comparisons with the first recorded "
                "frame for that reset. All verified reset pairs were retained.",
            )
        )
    pose_differences = sum(proof.get("same_reset_pose_diagnostic", {}).values())
    if pose_differences:
        text.extend(
            (
                "",
                f"Recorded starting poses exceeded the diagnostic tolerances in {pose_differences:,} "
                "same-reset comparisons. The analysis pairs the qualified reset IDs.",
            )
        )
    with TemporaryDirectory(dir=OUT) as temp:
        path = Path(temp) / "summary.md"
        path.write_text("\n".join(text) + "\n")
        path.replace(OUT / path.name)


def analyze():
    verify_demo_files()
    measured, proof = verify_rollouts()
    result = bootstrap_analysis(measured)
    result["integrity"] = {
        key: value for key, value in proof.items() if key != "artifacts"
    }
    result["lambda_spend_usd"] = 0
    result["slurm"] = read(OUT / "slurm_submissions.json")
    result["feature_cache"] = {
        mode: read(OUT / "cache" / f"{mode}.json") for mode in (*PRIMARY, "rgb")
    }
    write_json(OUT / "paired_analysis.json", result)
    figure(result)
    summary(result)
    print(f"Analyzed {proof['rollouts_total']:,} verified rollouts", flush=True)


def verified_videos():
    path = OUT / "video_provenance.json"
    if not path.is_file():
        return False
    manifest = read(path)
    require(
        set(manifest["videos"]) == {"floor/push", "highchair/lift"},
        "The video manifest must include both paired videos",
    )
    verify_execution(manifest["execution"])
    for entry in manifest["videos"].values():
        require(
            digest(OUT / entry["video"]) == entry["sha256"],
            f"Video SHA-256 differs for {entry['video']}",
        )
    return True


def finish(retries):
    """Run analysis after the arrays and resubmit incomplete shards if needed."""
    pending = status()["missing_policies"]
    has_videos = verified_videos()
    if not pending and has_videos:
        analyze()
        return
    require(
        retries > 0,
        f"Remaining: {len(pending)} policies, paired videos ready: {has_videos}",
    )

    runner = Path(__file__).with_suffix(".sbatch")
    submission_path = OUT / "slurm_submissions.json"
    submissions = read(submission_path)

    def submit(stage, options, *args):
        identifier = (
            subprocess.check_output(
                [
                    "sbatch",
                    "--parsable",
                    f"--job-name=v2a-7a-{stage}",
                    f"--output={OUT}/logs/{stage}-%A_%a.log",
                    *options,
                    str(runner),
                    *args,
                ],
                text=True,
            )
            .strip()
            .split(";")[0]
        )
        require(identifier.isdecimal(), f"Unexpected Slurm response: {identifier}")
        history = submissions.setdefault(stage + "_attempts", [submissions[stage]])
        history.append(identifier)
        submissions[stage] = identifier
        write_json(submission_path, submissions)
        return identifier

    wait_for = []
    excluded = submissions.get("excluded_render_nodes", [])
    render_options = [f"--exclude={','.join(excluded)}"] if excluded else []
    if pending:
        plan = OUT / "plans" / f"retry-{os.environ['SLURM_JOB_ID']}"
        fits, packs = scheduling_plan(2, plan)
        dependency = []
        if fits:
            fit_id = submit(
                "fit", [f"--array=0-{fits - 1}%3"], "fit", str(plan / "fit.json")
            )
            dependency = [f"--dependency=afterok:{fit_id}", "--kill-on-invalid-dep=yes"]
            wait_for.append(fit_id)
        rollout_id = submit(
            "rollouts",
            [
                f"--array=0-{packs - 1}%3",
                "--time=01:20:00",
                "--mem=56G",
                *render_options,
                *dependency,
            ],
            "render",
            str(plan / "rollouts.txt"),
        )
        wait_for.append(rollout_id)
    if not has_videos:
        options = ["--time=00:15:00", *render_options]
        if wait_for:
            options.append(f"--dependency=afterany:{wait_for[-1]}")
        wait_for.append(submit("videos", options, "render", "video"))
    submit(
        "analysis",
        [
            "--account=brenden",
            "--partition=cpu",
            "--gres=none",
            "--cpus-per-task=2",
            "--mem=12G",
            "--time=00:15:00",
            f"--dependency=afterany:{':'.join(wait_for)}",
        ],
        "finish",
        str(retries - 1),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("stage-reuse")
    commands.add_parser("verify-demos")
    commands.add_parser("status")
    commands.add_parser("analyze")
    finalizer = commands.add_parser("finish")
    finalizer.add_argument("retries", type=int)
    cache = commands.add_parser("cache")
    cache.add_argument("mode", choices=(*PRIMARY, "rgb"))
    plan = commands.add_parser("plan")
    plan.add_argument("--workers-per-job", type=int, default=4)
    train = commands.add_parser("fit")
    train.add_argument("plan", type=Path)
    train.add_argument("index", type=int)
    worker = commands.add_parser("rollout")
    worker.add_argument("shard")
    worker.add_argument("--label", required=True)
    video = commands.add_parser("video")
    video.add_argument("--label", required=True)
    args = parser.parse_args()
    match args.command:
        case "cache":
            cache_features(args.mode)
        case "stage-reuse":
            stage_reuse()
        case "verify-demos":
            verify_demo_files()
        case "status":
            data = status()
            data["missing_policies"] = len(data["missing_policies"])
            print(json.dumps(data, indent=2))
        case "plan":
            scheduling_plan(args.workers_per_job)
        case "fit":
            fit(args.plan, args.index)
        case "rollout":
            rollout(tuple(args.shard.split(",")), args.label)
        case "video":
            videos(args.label)
        case "analyze":
            analyze()
        case "finish":
            finish(args.retries)


if __name__ == "__main__":
    main()
