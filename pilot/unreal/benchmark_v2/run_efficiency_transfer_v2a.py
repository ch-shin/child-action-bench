"""Run the frozen Stationary Core v2a efficiency and transfer experiments."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
import fcntl
from itertools import product
import json
from multiprocessing import get_context
import os
from pathlib import Path
import socket
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
from PIL import Image
import torch

from . import learning
from . import run_factorial_v2a as factorial
from . import sanity_v2a as base
from .catalog import ASSETS, resolve
from .environment import ChildPlay

OUT = base.PROJECT / "results/efficiency_transfer_v2a"
RUNNER = Path(__file__).with_suffix(".sbatch")
VISUAL = (*factorial.PRIMARY, "rgb")
MODES = (*VISUAL, "state", "blind")
BUDGETS = learning.BUDGETS
SPLITS = ("novel_start", "instance_test", "category_test", "layout_test")
CUE_SCENARIOS = tuple(s for s in base.SCENARIOS if s.endswith(("/reach", "/lift")))
CELL = factorial.REFERENCE
COUNT = base.COUNT
ABLATION_MODES = ("babyview", "web-dinov2")
ABLATION_SPLITS = ("novel_start", "swap_cue")
CAPTURE = "playroom-familiar.npz"
ORDERING = OUT / "demo_ordering.json"
PARITY = base.OUT / "work/vulkan-parity-ailab.json"
FROZEN = {
    "Binaries/Linux/libUnrealEditor-ChildReach.so": "9e6a158f3738c2028219f4c7103bb33b70e748e2bc553bee5381e15de968afde",
    "Config/DefaultEngine.ini": "6d44727dfed517530ff1fe7918b804717c0eb7167b9a5b0af41fc3deb32ff896",
    "Content/PlayV2/floor.bin": "cc5ee1f0442b779f6f750ed2b19c9fcb203dead6fd07973c8d9c062483922837",
}
read = base.read
write_json = base.write_json
digest = base.digest
require = base.require


@dataclass(frozen=True)
class Policy:
    scenario: str
    mode: str
    seed: int
    budget: int = 50
    split: str = "novel_start"
    in_scene: bool = False

    @property
    def swapped(self):
        return self.split == "swap_cue"

    @property
    def simulator_split(self):
        return "novel_start" if self.swapped else self.split

    @property
    def reused_fit(self):
        return self.budget == 50 and not self.in_scene

    @property
    def reused_rollout(self):
        return self.reused_fit and self.split == "novel_start"

    @property
    def visual(self):
        return self.mode in VISUAL

    @property
    def fit_key(self):
        prefix = "in_scene/" if self.in_scene else ""
        return f"{prefix}{self.budget}/{self.scenario}/{self.mode}/{self.seed}"

    @property
    def name(self):
        return f"{self.split}/{self.fit_key}"

    @property
    def historical(self):
        return factorial.Policy(self.scenario, self.mode, CELL, self.seed)

    @property
    def checkpoint(self):
        return (
            self.historical.checkpoint
            if self.reused_fit
            else OUT / "checkpoints" / f"{self.fit_key}.pt"
        )

    @property
    def training(self):
        return OUT / "training" / f"{self.fit_key}.json"

    @property
    def receipt(self):
        return OUT / "integrity" / f"{self.name}.json"

    @property
    def rollout(self):
        return OUT / "rollouts" / f"{self.name}.jsonl"

    def spec(self):
        return [
            self.scenario,
            self.mode,
            self.seed,
            self.budget,
            self.split,
            self.in_scene,
        ]


def policies(scope="full"):
    require(scope in ("full", "transfer"), f"Unknown scope: {scope}")
    for split, scenario, mode, seed in product(
        SPLITS, base.SCENARIOS, MODES, base.SEEDS
    ):
        budgets = BUDGETS if split == "novel_start" and scope == "full" else (50,)
        for budget in budgets:
            yield Policy(scenario, mode, seed, budget, split)


def ablation_policies():
    for scenario, mode, seed, split in product(
        CUE_SCENARIOS, ABLATION_MODES, base.SEEDS, ABLATION_SPLITS
    ):
        yield Policy(scenario, mode, seed, 50, split, True)


def all_policies(scope):
    yield from policies(scope)
    yield from ablation_policies()


def eligibility_file(split):
    suffix = split if split in ("instance_test", "category_test") else "train"
    return base.FREEZE / f"qualification_{suffix}.json"


@lru_cache
def frozen_inputs():
    inputs = base.frozen_inputs()
    require(
        all(inputs[k] == v for k, v in FROZEN.items()), "Requested frozen hashes differ"
    )
    _, cuefix, manifest, _, historical = factorial.inputs()
    evidence = read(base.FREEZE / "manifest.json")["evidence_sha256"]
    for split in SPLITS:
        path = eligibility_file(split)
        require(
            digest(path) == evidence[path.name], f"Frozen allowlist changed: {path}"
        )
    require(
        set(manifest["scenarios"]) == set(base.SCENARIOS)
        and all(
            len(entry["episodes"]) == 100 for entry in manifest["scenarios"].values()
        ),
        "Frozen manifest must contain 100 demos per scenario",
    )
    return cuefix, manifest, historical


@lru_cache
def starts(scenario, split):
    if split == "swap_cue":
        return [
            (seed, resolve(scenario, seed, split="novel_start", swap_cue=True)["asset"])
            for seed, _ in starts(scenario, "novel_start")
        ]
    path = eligibility_file(split)
    eligible = {
        (r["scenario"], r["asset"]) for r in read(path)["pairs"] if r["expert_gate"]
    }
    selected = learning.evaluation_starts(scenario, split, COUNT, eligible)
    if split == "novel_start":
        cuefix, _, _ = frozen_inputs()
        expected = cuefix["protocol"]["evaluation_starts"][scenario]
        require(
            selected == [(r["seed"], r["asset"]) for r in expected],
            f"Novel starts differ from Task 6d/7: {scenario}",
        )
    return selected


@lru_cache
def historical_reference(policy):
    cuefix, _, paths = frozen_inputs()
    report = (
        cuefix["after"] if policy.visual else read(base.OUT / "report.json")["baseline"]
    )
    source = report["per_scenario"][policy.scenario][policy.mode]["per_seed"][
        str(policy.seed)
    ]
    receipt = factorial.check_receipt(policy.historical)
    require(
        all(
            receipt[key] == source[key]
            for key in ("checkpoint_sha256", "rollout_sha256")
        )
        and policy.checkpoint.resolve() == Path(source["checkpoint"]).resolve()
        and policy.historical.rollout.resolve() == Path(source["rollout"]).resolve(),
        f"Historical checkpoint or rollouts differ: {policy.historical.name}",
    )
    factorial.check_checkpoint(
        policy.historical, [read(p / "episode.json") for p in paths[policy.scenario]]
    )
    return source


def execution(visual):
    if visual:
        return factorial.gpu_execution()
    result = dict(host=socket.gethostname(), slurm=base.slurm_identity())
    verify_execution(result, False)
    return result


def verify_execution(value, visual):
    factorial.verify_execution(value, visual)
    if not visual:
        require(
            value["slurm"]["job_account"] == "brenden",
            "Expected brenden CPU allocation",
        )


@lru_cache
def parity_evidence():
    result = read(PARITY)
    require(
        result["exact_physics_parity"]
        and result["capture_verified"]
        and result["renderer"] == "Vulkan"
        and result["partition"] == "ailab"
        and "NVIDIA H200" in result["gpu"]
        and result["slurm"]["job_account"] == "ailab-c-brenden"
        and result["render_flags"] in ("", "-norhithread", "-onethread"),
        "Missing valid Task 6d H200 Vulkan parity evidence",
    )
    require(
        digest(Path(result["vulkan_log"])) == result["log_sha256"],
        "Task 6d H200 Vulkan parity log hash differs",
    )
    return result


def historical_rows(policy):
    source = historical_reference(Policy(policy.scenario, policy.mode, policy.seed))
    if not policy.swapped:
        return factorial.rows_for(
            policy.historical, starts(policy.scenario, "novel_start")
        )

    cuefix, _, _ = frozen_inputs()
    swapped = cuefix["swap_cue"]["per_scenario"][policy.scenario][policy.mode][
        "swapped"
    ]["per_seed"][str(policy.seed)]
    path = Path(swapped["rollout"])
    require(
        digest(path) == swapped["rollout_sha256"]
        and swapped["checkpoint_sha256"] == source["checkpoint_sha256"]
        and Path(swapped["checkpoint"]).resolve()
        == policy.historical.checkpoint.resolve(),
        f"Task 6d studio swap baseline differs: {policy.name}",
    )
    rows = base.validated_rows(
        path,
        policy.scenario,
        policy.mode,
        policy.seed,
        learning.DEFAULT_UPDATES,
        True,
        starts(policy.scenario, "novel_start"),
    )
    verify_execution(swapped["execution"], True)
    require(
        all(row["execution"] == swapped["execution"] for row in rows),
        f"Task 6d studio swap execution differs: {path}",
    )
    return rows


def validate_rows(policy, path, *, rows=None):
    rows = base.jsonl(path) if rows is None else rows
    trial_starts = starts(policy.scenario, policy.split)
    require(
        [r["reset"] for r in rows] == [s for s, _ in trial_starts],
        f"Invalid reset order/count: {path}",
    )
    evidence = rows[0]["execution"]
    verify_execution(evidence, policy.visual)
    expected = dict(
        **factorial.cell_metadata(CELL),
        scenario=policy.scenario,
        mode=policy.mode,
        policy_seed=policy.seed,
        split=policy.simulator_split,
        budget=policy.budget,
        updates=learning.DEFAULT_UPDATES,
        initial_frame=False,
        swap_cue=policy.swapped,
        skill=policy.scenario.split("/")[1],
        execution=evidence,
    )
    hashes = {"cue_sha256", "frame_sha256"} if policy.visual else {"cue_sha256"}
    cue_plan = (
        exemplar_bank(policy.scenario)[0]["evaluation"] if policy.in_scene else {}
    )
    keys = factorial.ROW_KEYS | ({"cue_exemplar"} if policy.in_scene else set())
    for row, (seed, asset) in zip(rows, trial_starts, strict=True):
        spec = resolve(
            policy.scenario,
            seed,
            split=policy.simulator_split,
            room=CELL[0],
            finish=CELL[1],
            swap_cue=policy.swapped,
        )
        if policy.in_scene:
            cue = cue_plan[asset]
            require(
                row["cue_exemplar"] == cue
                and row["start"]["cue_sha256"] == cue["rgb_sha256"],
                f"Incorrect training exemplar for {policy.name} reset {seed}",
            )
        require(
            row.keys() == keys
            and all(row[k] == v for k, v in expected.items())
            and learning.checkpoint_head(row) == learning.ACTION_HEAD
            and row["asset"] == asset == spec["asset"]
            and row["foil"] == spec["foil"]
            and row["target_slot"] == spec["slot"]
            and row["category"] == ASSETS[asset]["category"]
            and row["lineage"] == ASSETS[asset]["lineage"]
            and (row["success"], row["wrong_target"]) in ((0, 0), (1, 0), (0, 1))
            and 0 <= row["decisions"] <= spec["horizon"]
            and row["start"].keys() == set(factorial.PHYSICAL) | hashes
            and all(factorial.SHA256.fullmatch(row["start"][k]) for k in hashes),
            f"Invalid rollout row: {path} reset {seed}",
        )
    return rows


@contextmanager
def artifact_lock(path):
    lock = path.with_suffix(".lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    with lock.open("a") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        yield


def checkpoint_sha(policy):
    if policy.reused_fit:
        original = Policy(policy.scenario, policy.mode, policy.seed)
        return historical_reference(original)["checkpoint_sha256"]
    receipt = read(policy.training)
    episodes = training_episodes(policy.scenario)[: policy.budget]
    require(
        receipt["demo_ids"] == [row["seed"] for row in episodes]
        and receipt["demo_ordering_sha256"] == digest(ORDERING)
        and (
            not policy.in_scene
            or receipt["training_exemplars"]
            == exemplar_bank(policy.scenario)[0]["training"]
        ),
        f"Training data differ for {policy.fit_key}",
    )
    verify_execution(receipt["execution"], policy.visual)
    require(
        receipt["fit_key"] == policy.fit_key
        and receipt["checkpoint_sha256"] == digest(policy.checkpoint),
        f"Invalid training receipt: {policy.fit_key}",
    )
    return receipt["checkpoint_sha256"]


def checked_rollout(policy):
    receipt = read(policy.receipt)
    verify_execution(receipt["execution"], policy.visual)
    simulator = receipt["simulator"]
    require(
        receipt["policy"] == policy.name
        and receipt["checkpoint_sha256"] == checkpoint_sha(policy)
        and receipt["rollout_sha256"] == digest(policy.rollout)
        and receipt["episodes"] == COUNT
        and simulator["renderer"] == ("Vulkan" if policy.visual else "NullRHI")
        and (
            not policy.visual
            or simulator["render_flags"] == parity_evidence()["render_flags"]
        ),
        f"Invalid rollout receipt: {policy.name}",
    )
    return receipt


def warm(world, policy):
    kwargs = dict(
        split=policy.simulator_split,
        swap_cue=policy.swapped,
        room=CELL[0],
        finish=CELL[1],
        camera=CELL[2],
    )
    trial_starts = starts(policy.scenario, policy.split)
    world.reset(policy.scenario, trial_starts[-1][0], **kwargs)
    if not world.ended:
        world.step(np.zeros(7, dtype=np.float32))
    previous = None
    for _ in range(8):
        frame = world.reset(policy.scenario, trial_starts[0][0], **kwargs)[CELL[2]]
        require(np.ptp(frame) > 0, f"Blank warm-up frame: {policy.name}")
        if previous is not None and np.array_equal(frame, previous):
            return
        previous = frame
    raise RuntimeError(f"Unstable warm-up capture: {policy.name}")


ARTIFACT_ERRORS = (OSError, ValueError, TypeError, KeyError, RuntimeError)


def ready(check, policy):
    try:
        check(policy)
    except ARTIFACT_ERRORS:
        return False
    return True


def rollout(shard, label):
    frozen_inputs()
    first = shard[0]
    evidence = execution(first.visual)
    torch.set_num_threads(1)
    if first.visual:
        require(
            os.environ["CHILD_VULKAN_RENDER_FLAGS"]
            == parity_evidence()["render_flags"],
            "Worker Vulkan flags differ from verified H200 settings",
        )
    pending = [p for p in shard if not ready(checked_rollout, p)]
    if not pending:
        print(f"{label}: shard already verified", flush=True)
        return
    for policy in pending:
        require(
            (policy.scenario, policy.mode, policy.split)
            == (first.scenario, first.mode, first.split),
            "Mixed rollout shard",
        )
        checkpoint_sha(policy)
    logfile = OUT / "logs" / f"unreal-{label}.log"
    runtime = OUT / "runtime" / label
    write_json(
        runtime / "execution.json", dict(**evidence, policies=[p.name for p in pending])
    )
    device = "cuda" if first.visual else "cpu"
    features = (
        base.Features(first.mode, device) if first.visual else factorial.CacheOnly()
    )
    with ChildPlay(render=first.visual, log=logfile, timeout=300) as world:
        if first.visual:
            warm(world, first)
            gpu, adapter = base.vulkan_log_device(logfile, "ailab")
            require(
                str(adapter) == os.environ["CHILD_VULKAN_ADAPTER"],
                "Wrong H200 Vulkan adapter",
            )
            simulator = dict(
                renderer="Vulkan",
                gpu=gpu,
                adapter=adapter,
                render_flags=os.environ["CHILD_VULKAN_RENDER_FLAGS"],
            )
        else:
            world.reset(
                first.scenario,
                starts(first.scenario, first.split)[0][0],
                camera="none",
                split=first.simulator_split,
                swap_cue=first.swapped,
            )
            require(
                "-nullrhi" in logfile.read_text(errors="replace").lower(),
                "NullRHI launch missing",
            )
            simulator = dict(renderer="NullRHI")
        write_json(
            runtime / "started.json",
            dict(**evidence, simulator=simulator, first_policy=first.name),
        )
        print(f"Simulator ready on {evidence['host']}: {simulator}", flush=True)
        for policy in pending:
            with artifact_lock(policy.receipt):
                if ready(checked_rollout, policy):
                    continue
                checksum = checkpoint_sha(policy)
                policy.rollout.parent.mkdir(parents=True, exist_ok=True)
                with TemporaryDirectory(dir=policy.rollout.parent) as temp:
                    draft = Path(temp) / "rollout.jsonl"
                    eval_world = (
                        InSceneCueWorld(world, policy.scenario)
                        if policy.in_scene
                        else world
                    )
                    cue_transform = (
                        patch.object(learning, "cue_frame", lambda rgb: rgb)
                        if policy.in_scene
                        else nullcontext()
                    )
                    eval_features = (
                        InSceneFeatures(features) if policy.in_scene else features
                    )
                    with cue_transform:
                        learning.evaluate(
                            argparse.Namespace(
                                model=policy.checkpoint,
                                output=draft,
                                device=device,
                                eligibility=eligibility_file(policy.split),
                                count=COUNT,
                                split=policy.simulator_split,
                                initial_frame=False,
                                swap_cue=policy.swapped,
                            ),
                            features=eval_features,
                            world=eval_world,
                        )
                    rows = [dict(row, execution=evidence) for row in base.jsonl(draft)]
                    if policy.in_scene:
                        for row in rows:
                            row["cue_exemplar"] = eval_world.used[row["reset"]]

                    validate_rows(policy, draft, rows=rows)
                    with draft.open("w") as stream:
                        for row in rows:
                            stream.write(json.dumps(row) + "\n")
                    draft.replace(policy.rollout)
                write_json(
                    policy.receipt,
                    dict(
                        policy=policy.name,
                        episodes=COUNT,
                        checkpoint_sha256=checksum,
                        rollout_sha256=digest(policy.rollout),
                        execution=evidence,
                        simulator=simulator,
                        log=str(logfile),
                    ),
                )
                print(
                    f"{policy.name}: {sum(r['success'] for r in rows)}/{COUNT}",
                    flush=True,
                )


@lru_cache
def frozen_cameras():
    return read(base.FREEZE / "manifest.json")["cameras"]


def reset_projection(scenario, spec, view):
    situation = scenario.split("/")[0]
    cameras = frozen_cameras()
    if view == "head":
        camera = cameras["head"]
        eye = camera["mounts"][situation]["reset_eye_world_cm"]
        pitch, yaw = -82 + spec["pitch_jitter"], spec["yaw_jitter"]
    else:
        camera = cameras["fixed"][situation]
        eye = camera["location_cm"]
        pitch, yaw, _ = camera["unreal_rotator_pitch_yaw_roll_deg"]
    p, y = np.deg2rad([pitch, yaw])
    forward = np.array([np.cos(p) * np.cos(y), np.cos(p) * np.sin(y), np.sin(p)])
    right = np.array([-np.sin(y), np.cos(y), 0])
    up = np.cross(forward, right)
    focal = 112 / np.tan(np.deg2rad(camera["horizontal_fov_deg"] / 2))

    def project(xyz):
        delta = xyz - eye
        depth = delta @ forward
        require(np.all(depth > 0), f"Object behind camera in {scenario}/{spec['seed']}")
        return (
            focal * (delta @ np.stack((right, -up), axis=1)) / np.expand_dims(depth, -1)
        )

    return project


def project_slots(scenario, episode, state, view):
    """Project reset bounding-box centers to the cuefix 28-pixel grid."""
    spec = resolve(scenario, episode["seed"], split="train")
    project = reset_projection(scenario, spec, view)
    return tuple(
        tuple(
            np.floor(
                (112 + project(xyz + np.mean(ASSETS[asset]["bounds"], axis=0))) / 28
            )
            .astype(int)
            .tolist()
        )
        for xyz, asset in ((state[:3], spec["asset"]), (state[9:12], spec["foil"]))
    )


def probe_targets(scenario, state, proprio):
    target = state[:, :3]
    tip = proprio[:, :3] + state[:, 12:15]
    offset = target - tip
    skill = scenario.split("/")[1]
    if skill == "reach":
        progress = np.linalg.norm(offset[0]) - np.linalg.norm(offset, axis=1)
    elif skill == "lift":
        progress = target[:, 2] - target[0, 2]
    elif skill == "push":
        direction = state[0, 6:8] - target[0, :2]
        progress = (target[:, :2] - target[0, :2]) @ (
            direction / np.linalg.norm(direction)
        )
    else:
        # UE FRotator pitch of the lid's forward vector, with native opening sign.
        progress = -state[:, 19] + state[0, 19]
    return np.column_stack((target, offset, progress))


def feature_paths(mode, capture_hash, view):
    key = Path(mode) / base.REVISIONS.get(mode, "rgb") / capture_hash
    scene, cue = (
        factorial.CACHE / key / f"{view}.npy",
        factorial.CACHE / key / "cue.npy",
    )
    return (scene, cue) if scene.is_file() and cue.is_file() else None


def pooled_features(paths, frames, mode, episode_length):
    scene, cue = (np.load(path, mmap_mode="r", allow_pickle=False) for path in paths)
    width = 3 if mode == "rgb" else 768
    require(
        scene.shape == (episode_length, width, 8, 8)
        and cue.shape == (1, width, 8, 8)
        and scene.dtype == cue.dtype == np.float16,
        f"Unexpected cached feature format at {paths[0]}",
    )
    values = scene[frames].astype(np.float32)
    return (
        values.mean(axis=(2, 3)),
        values[0],
        cue[0, :, 2:6, 2:6].astype(np.float32).mean((1, 2)),
    )


def localization(examples):
    groups = defaultdict(list)
    for item in examples:
        groups[(item["scenario"], item["asset"])].append(item)
    per_episode = []
    unavailable = []
    for group in groups.values():
        for i, query in enumerate(group):
            if len(group) < 2:
                unavailable.append(
                    dict(
                        scenario=query["scenario"],
                        seed=query["seed"],
                        reason="no other usable episode for this asset",
                    )
                )
                continue
            exemplar = group[(i + 1) % len(group)]
            require(
                query["seed"] != exemplar["seed"], "Exemplar is the held-out episode"
            )
            patches = query["scene"]
            x, y = query["target"]
            fx, fy = query["foil"]
            ex, ey = exemplar["target"]
            row = {k: query[k] for k in ("scenario", "seed", "asset", "target", "foil")}
            row["exemplar_seed"] = exemplar["seed"]
            for name, prototype in (
                ("studio", query["studio"]),
                ("in_scene", exemplar["scene"][:, ey, ex]),
            ):
                norm = np.maximum(np.linalg.norm(patches, axis=0), 1e-6)
                scores = (prototype @ patches.reshape(len(prototype), 64)).reshape(8, 8)
                scores /= norm * max(np.linalg.norm(prototype), 1e-6)
                ranking = np.argsort(-scores.ravel(), kind="stable")
                row[name] = dict(
                    top1=float(ranking[0] == y * 8 + x),
                    top3=float(y * 8 + x in ranking[:3]),
                    target_minus_foil_cosine=float(scores[y, x] - scores[fy, fx]),
                )
            per_episode.append(row)
    return dict(
        episodes=len(per_episode),
        unmatched=unavailable,
        per_episode=per_episode,
        **{
            cue: {
                key: float(np.mean([row[cue][key] for row in per_episode]))
                for key in ("top1", "top3", "target_minus_foil_cosine")
            }
            for cue in ("studio", "in_scene")
        },
    )


ALPHAS = (0.01, 0.1, 1.0, 10.0, 100.0, 1000.0)
TARGETS = {
    "target_position": slice(0, 3),
    "hand_to_target": slice(3, 6),
    "progress": slice(6, 7),
}


def ridge_predictions(x, y, test, alphas):
    from scipy.linalg import eigh

    center = x.mean(axis=0)
    scale = x.std(axis=0)
    scale[scale < 1e-7] = 1
    x = (x - center) / scale
    test = (test - center) / scale
    y_mean = y.mean(axis=0)
    eigenvalues, basis = eigh(x.T @ x, check_finite=False, driver="evd")
    cross = basis.T @ (x.T @ (y - y_mean))
    test_basis = test @ basis
    return np.stack(
        [
            test_basis @ (cross / (eigenvalues.clip(min=0)[:, None] + alpha)) + y_mean
            for alpha in alphas
        ]
    )


def fit_ridge_fold(x, y, scenarios, train, test):
    training_targets = y[train].copy()
    progress_scale = {}
    for skill in ("reach", "lift", "push", "open"):
        train_skill = np.char.endswith(scenarios[train], "/" + skill)
        progress = training_targets[train_skill, 6]
        center, scale = float(progress.mean()), max(float(progress.std()), 1e-7)
        training_targets[train_skill, 6] = (progress - center) / scale
        progress_scale[skill] = center, scale
    predictions = ridge_predictions(x[train], training_targets, x[test], ALPHAS)
    for skill, (center, scale) in progress_scale.items():
        test_skill = np.char.endswith(scenarios[test], "/" + skill)
        predictions[:, test_skill, 6] = predictions[:, test_skill, 6] * scale + center
    return predictions


def grouped_folds(episodes):
    rng = np.random.default_rng(827)
    assignment = {}
    for scenario in base.SCENARIOS:
        seeds = sorted({seed for sc, seed in episodes if sc == scenario})
        require(len(seeds) >= 5, f"Too few episode groups for five folds: {scenario}")
        assignment.update(
            {
                (scenario, int(seed)): i % 5
                for i, seed in enumerate(rng.permutation(seeds))
            }
        )
    return np.array([assignment[episode] for episode in episodes])


def ridge_metrics(x, y, episodes):
    folds = grouped_folds(episodes)
    scenario_names = np.array([scenario for scenario, _ in episodes])
    predictions = np.empty_like(y)
    selected = []
    for outer in range(5):
        tuning_loss = {key: np.zeros(len(ALPHAS)) for key in TARGETS}
        for inner in range(5):
            if outer == inner:
                continue
            train = (folds != outer) & (folds != inner)
            valid = folds == inner
            guesses = fit_ridge_fold(x, y, scenario_names, train, valid)
            for key, columns in TARGETS.items():
                errors = (guesses[:, :, columns] - y[valid, columns]) ** 2
                if key == "progress":
                    for skill in ("reach", "lift", "push", "open"):
                        training_skill = np.char.endswith(
                            scenario_names[train], "/" + skill
                        )
                        valid_skill = np.char.endswith(
                            scenario_names[valid], "/" + skill
                        )
                        variance = y[train, 6][training_skill].var()
                        errors[:, valid_skill] /= max(variance, 1e-12)
                tuning_loss[key] += errors.sum(axis=(1, 2))
        choice = {key: int(np.argmin(loss)) for key, loss in tuning_loss.items()}
        selected.append({key: ALPHAS[i] for key, i in choice.items()})
        train = folds != outer
        values = fit_ridge_fold(x, y, scenario_names, train, ~train)
        for key, columns in TARGETS.items():
            predictions[~train, columns] = values[choice[key], :, columns]
    per_scenario = {}
    for scenario in base.SCENARIOS:
        mask = scenario_names == scenario
        actual, predicted = y[mask], predictions[mask]
        stats = {}
        for key, columns in TARGETS.items():
            obs, pred = actual[:, columns], predicted[:, columns]
            variance = ((obs - obs.mean(axis=0)) ** 2).sum()
            stats[key] = dict(
                r2=float(1 - ((obs - pred) ** 2).sum() / variance)
                if variance > 1e-12
                else None
            )
            if key != "progress":
                stats[key]["euclidean_mae_cm"] = float(
                    np.linalg.norm(obs - pred, axis=1).mean()
                )
        per_scenario[scenario] = stats
    macro = {}
    for key in TARGETS:
        macro[key] = {}
        for metric in per_scenario[base.SCENARIOS[0]][key]:
            values = [
                entry[key][metric]
                for entry in per_scenario.values()
                if entry[key][metric] is not None
            ]
            macro[key][metric] = float(np.mean(values)) if values else None
    groups = defaultdict(list)
    for (scenario, seed), fold in sorted(set(zip(episodes, folds.tolist()))):
        groups[scenario].append(dict(seed=seed, fold=fold))
    return dict(
        frames=len(y),
        episodes=len(set(episodes)),
        alphas_by_outer_fold=selected,
        fold_by_scenario=groups,
        macro=macro,
        per_scenario=per_scenario,
    )


def probe_cell(cell, episode_ids):
    from .sanity_v2a_cuefix import PROBE_CELLS

    room, finish, view = cell
    modes = VISUAL if cell in factorial.RGB_CELLS else factorial.PRIMARY
    data = {mode: dict(x=[], examples=[]) for mode in modes}
    targets, sample_episodes, coverage, omitted = [], [], defaultdict(list), []
    camera_audit = Counter()
    for scenario in base.SCENARIOS:
        for episode in manifest_episodes(scenario):
            seed = episode["seed"]
            if seed not in episode_ids[scenario]:
                continue
            capture = episode["file_sha256"][f"{room}-{finish}.npz"]
            paths = {mode: feature_paths(mode, capture, view) for mode in modes}
            if not all(paths.values()):
                omitted.append(
                    dict(
                        scenario=scenario,
                        seed=seed,
                        missing_modes=[mode for mode in modes if paths[mode] is None],
                    )
                )
                continue
            control = base.DEMOS / scenario / str(seed) / "controls.npz"
            require(
                digest(control) == episode["file_sha256"][control.name],
                f"Changed controls: {control}",
            )
            with np.load(control, allow_pickle=False) as saved:
                state, proprio = saved["state"], saved["proprio"]
            frames = np.rint(np.linspace(0, len(state) - 1, min(8, len(state)))).astype(
                int
            )
            coverage[scenario].append(seed)
            sample_episodes.extend([(scenario, seed)] * len(frames))
            targets.append(probe_targets(scenario, state, proprio)[frames])
            use_patch = False
            if scenario in CUE_SCENARIOS:
                target, foil = project_slots(scenario, episode, state[0], view)
                if cell == CELL and seed in PROBE_CELLS.get(scenario, {}):
                    manual = PROBE_CELLS[scenario][seed]
                    slot = episode["target_slot"]
                    camera_audit["manual_labels"] += 1
                    camera_audit["projection_matches_both"] += int(
                        (target, foil) == (manual[slot], manual[1 - slot])
                    )
                    target, foil = manual[slot], manual[1 - slot]
                use_patch = target != foil and all(0 <= n < 8 for n in (*target, *foil))
                camera_audit["usable" if use_patch else "off_grid_or_shared_patch"] += 1
            for mode in modes:
                x, scene, studio = pooled_features(
                    paths[mode], frames, mode, len(state)
                )
                data[mode]["x"].append(x)
                if use_patch:
                    data[mode]["examples"].append(
                        dict(
                            scenario=scenario,
                            seed=seed,
                            asset=episode["asset"],
                            target=target,
                            foil=foil,
                            scene=scene,
                            studio=studio,
                        )
                    )
    require(
        not omitted
        and all(set(coverage[sc]) == episode_ids[sc] for sc in base.SCENARIOS),
        f"Incomplete probe cell {factorial.cell_id(cell)}: {len(omitted)} missing episodes",
    )
    y = np.concatenate(targets).astype(np.float64)
    result = {}
    for mode, items in data.items():
        result[mode] = dict(
            ridge=ridge_metrics(
                np.concatenate(items["x"]).astype(np.float64), y, sample_episodes
            ),
            localization=localization(items["examples"]),
        )
        loc = result[mode]["localization"]
        print(
            f"{factorial.cell_id(cell)} {mode}: {len(coverage[base.SCENARIOS[0]])} demos/scenario, "
            f"studio top-1={loc['studio']['top1']:.3f}, exemplar top-1={loc['in_scene']['top1']:.3f}",
            flush=True,
        )
    return dict(
        modes=result,
        cached_episode_ids=coverage,
        missing=omitted,
        camera_audit=dict(camera_audit),
    )


def probe_contrasts(cells):
    metrics = {}
    for mode in factorial.PRIMARY:
        metrics[mode] = {}
        for _, index, positive, negative in factorial.FACTORS:
            differences = {}
            for key in TARGETS:
                example = next(iter(cells.values()))["modes"][mode]["ridge"]["macro"][
                    key
                ]
                differences[key] = {}
                for metric in example:
                    means = [
                        np.mean(
                            [
                                value["modes"][mode]["ridge"]["macro"][key][metric]
                                for cell, value in cells.items()
                                if cell.split("/")[index] == level
                            ]
                        )
                        for level in (positive, negative)
                    ]
                    differences[key][metric] = float(means[0] - means[1])
            metrics[mode][f"{positive}_minus_{negative}"] = differences
    return metrics


def save_plot(fig, name):
    with TemporaryDirectory(dir=OUT) as temporary:
        draft = Path(temporary) / name
        fig.savefig(draft, dpi=180, bbox_inches="tight")
        draft.replace(OUT / name)


def probe_figure(result):
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    fig, axes = plt.subplots(2, 1, figsize=(11, 8), layout="constrained")
    names = list(result["cells"])
    colors = ("#247387", "#bd5b28", "#6e64a5", "#68737e")
    names.append("Full reference (800)")
    offsets = np.arange(len(names))
    for i, mode in enumerate(VISUAL):
        x, studio, scene, r2 = [], [], [], []
        for j, name in enumerate(names):
            cell = (
                result["cells"][name]
                if name in result["cells"]
                else result["full_reference"]
            )
            metrics = cell["modes"].get(mode)
            if metrics is None:
                continue
            x.append(j + (i - 1.5) * 0.16)
            studio.append(metrics["localization"]["studio"]["top1"])
            scene.append(metrics["localization"]["in_scene"]["top1"])
            r2.append(metrics["ridge"]["macro"]["target_position"]["r2"])
        axes[0].scatter(
            x, studio, facecolors="none", edgecolors=colors[i], marker="o", s=42
        )
        axes[0].scatter(
            x, scene, color=colors[i], s=28, label=factorial.MODE_LABELS[mode]
        )
        axes[1].scatter(x, r2, color=colors[i], s=32)
    for ax in axes:
        ax.set_xticks(offsets, [n.replace("/", "\n") for n in names])
        ax.grid(axis="y", alpha=0.24)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("Top-1 localization")
    axes[0].set_title(
        "Open markers show studio cues. Filled markers show in-scene exemplars.",
        loc="left",
        fontsize=10,
    )
    axes[0].legend(ncols=4, frameon=False, loc="lower left", bbox_to_anchor=(0, 1.15))
    axes[1].set_ylabel("Target position ridge R²")
    axes[1].axhline(0, color="#777777", linewidth=0.7)
    title = "Representation and cue grounding"
    fig.suptitle(title, fontweight="bold", x=0.02, ha="left")
    save_plot(fig, "representation_probes.png")
    plt.close(fig)


def probes():
    historical = {sc: set(demo_ordering()[sc][:50]) for sc in base.SCENARIOS}
    full = {sc: set(demo_ordering()[sc]) for sc in base.SCENARIOS}
    cells = {
        factorial.cell_id(cell): probe_cell(cell, historical)
        for cell in factorial.CELLS
    }
    reference = probe_cell(CELL, full)
    result = dict(
        complete=True,
        full_reference=dict(cell=factorial.cell_id(CELL), **reference),
        frozen_manifest_sha256=digest(base.DEMOS / "manifest.json"),
        protocol=dict(
            scene="Cached float16 features; eight evenly spaced unique frames at most",
            factorial_sample="The identical 400 historical episodes in all eight cells",
            full_reference_sample="All 800 episodes in playroom/familiar/head",
            grouping="Five outer episode folds stratified by scenario; four remaining folds for alpha tuning",
            ridge="Global spatial mean; fold-local feature standardization; progress standardized by skill within each training fold; vector R² uses total squared error and total variance within scenario; macro over scenarios",
            alpha_grid=ALPHAS,
            distances="World-space object origin and object-minus-index-fingertip; Euclidean absolute error in cm",
            progress=dict(
                reach="distance reduction toward target in cm",
                lift="vertical displacement in cm",
                push="displacement toward the goal in cm",
                open="native lid opening angle change in degrees",
            ),
            localization="Frame zero; cuefix manual center labels where available, otherwise projected bounds centers using frozen camera calibration and 28-pixel grid with top letterbox",
            exemplar="Cyclic next usable episode with the same scenario and asset within this cell",
        ),
        execution=dict(host=socket.gethostname(), slurm=base.slurm_identity()),
        cells=cells,
        contrasts=probe_contrasts(cells),
    )
    probe_figure(result)
    write_json(OUT / "representation_probes.json", result)


def manifest_episodes(scenario):
    _, manifest, _ = frozen_inputs()
    return manifest["scenarios"][scenario]["episodes"]


def canonical_ids(historical_ids):
    ordered = {}
    for scenario, prefix in historical_ids.items():
        episodes = manifest_episodes(scenario)
        remaining = defaultdict(list)
        for row in sorted(episodes, key=lambda row: row["seed"]):
            if row["seed"] not in prefix:
                remaining[row["asset"]].append(row["seed"])
        suffix = [
            remaining[asset][rank]
            for rank in range(max(map(len, remaining.values())))
            for asset in sorted(remaining)
            if rank < len(remaining[asset])
        ]
        ids = prefix + suffix
        require(
            len(ids) == len(set(ids)) == 100
            and len(prefix) == 50
            and ids[:50] == prefix
            and set(ids) == {row["seed"] for row in episodes}
            and all(set(ids[:a]) < set(ids[:b]) for a, b in zip(BUDGETS, BUDGETS[1:])),
            f"Invalid nested asset-balanced ordering: {scenario}",
        )
        ordered[scenario] = ids
    return ordered


@lru_cache
def demo_ordering():
    payload = read(ORDERING)
    _, _, historical = frozen_inputs()
    prefixes = {
        sc: [int(path.name) for path in historical[sc]] for sc in base.SCENARIOS
    }
    require(
        payload["manifest_sha256"] == digest(base.DEMOS / "manifest.json")
        and payload["budgets"] == list(BUDGETS)
        and payload["scenarios"] == canonical_ids(prefixes),
        "Saved ordering differs from the verified historical prefix and asset-balanced suffix",
    )
    return payload["scenarios"]


def write_ordering(comparison):
    prefixes = {sc: comparison[sc]["historical_ids"] for sc in base.SCENARIOS}
    payload = dict(
        manifest_sha256=digest(base.DEMOS / "manifest.json"),
        budgets=list(BUDGETS),
        scenarios=canonical_ids(prefixes),
    )
    if ORDERING.is_file():
        require(read(ORDERING) == payload, f"Existing ordering differs: {ORDERING}")
    else:
        write_json(ORDERING, payload)
    demo_ordering()


@lru_cache
def training_episodes(scenario):
    by_seed = {row["seed"]: row for row in manifest_episodes(scenario)}
    return [by_seed[seed] for seed in demo_ordering()[scenario]]


def cache_work():
    return [
        (scenario, row, mode)
        for scenario in base.SCENARIOS
        for row in training_episodes(scenario)[50:]
        for mode in VISUAL
        if feature_paths(mode, row["file_sha256"][CAPTURE], CELL[2]) is None
    ]


@lru_cache(maxsize=800)
def verified_demo(scenario, seed, name, checksum):
    path = base.DEMOS / scenario / str(seed) / name
    require(digest(path) == checksum, f"Frozen demo SHA-256 differs: {path}")
    return path


def cache_missing():
    evidence = execution(True)
    work = cache_work()
    features = {}
    published = Counter()
    # learning.cached writes into a private mirror. Publish by linking so
    # an existing shared file survives even if another writer wins the race.
    with TemporaryDirectory(dir=OUT, prefix=".cache-missing-") as tmp:
        stage = Path(tmp)
        for scenario, row, mode in work:
            checksum = row["file_sha256"][CAPTURE]
            path = verified_demo(scenario, row["seed"], CAPTURE, checksum)
            revision = Path(mode) / base.REVISIONS.get(mode, "rgb") / checksum
            dest = factorial.CACHE / revision
            staging = stage / revision
            staging.mkdir(parents=True)
            for filename in ("head.npy", "cue.npy"):
                source = dest / filename
                if source.is_file():
                    (staging / filename).symlink_to(source)
            if mode not in features:
                features[mode] = base.Features(mode, "cuda")
            scene, cue = learning.cached(path, CELL[2], features[mode], mode, stage)
            channels = 3 if mode == "rgb" else 768
            require(
                scene.shape == (row["n"], channels, 8, 8)
                and cue.shape == (1, channels, 8, 8)
                and scene.dtype == cue.dtype == np.float16,
                f"Unexpected cached feature format for {path} / {mode}",
            )
            dest.mkdir(parents=True, exist_ok=True)
            for file in staging.iterdir():
                if not file.is_symlink():
                    try:
                        os.link(file, dest / file.name)
                    except FileExistsError:
                        pass
                    file.unlink()
            published[mode] += 1
            if published[mode] % 100 == 0:
                print(
                    f"{mode}: completed {published[mode]} missing entries", flush=True
                )
    require(not cache_work(), "Reference cache is still incomplete")
    write_json(
        OUT / "cache_missing.json", dict(processed=published, execution=evidence)
    )


def reference_mismatch():
    _, _, historical = frozen_inputs()
    differences = {}
    for scenario in base.SCENARIOS:
        current = [int(p.name) for p in historical[scenario]]
        proposed = [r["seed"] for r in manifest_episodes(scenario)[:50]]
        differences[scenario] = dict(
            sequence_identical=current == proposed,
            historical_only=sorted(set(current) - set(proposed)),
            manifest_only=sorted(set(proposed) - set(current)),
            historical_ids=current,
            manifest_prefix_ids=proposed,
        )
    return differences


def preflight(scope, selection=None):
    frozen_inputs()
    selected = tuple(all_policies(scope))
    reused = {p for p in selected if p.reused_rollout}
    comparison = reference_mismatch()
    existing = OUT / "preflight.json"
    if existing.is_file():
        saved = read(existing)["budget_50_manifest_comparison"]
        require(
            all(
                saved[sc]["historical_ids"] == comparison[sc]["historical_ids"]
                for sc in base.SCENARIOS
            ),
            "Historical IDs in preflight differ from the verified checkpoints",
        )
        comparison = saved
    write_ordering(comparison)
    trial_counts = {
        f"{split}/{scenario}": len(starts(scenario, split))
        for split, scenario in product(SPLITS, base.SCENARIOS)
    }
    trial_counts.update(
        {f"swap_cue/{sc}": len(starts(sc, "swap_cue")) for sc in CUE_SCENARIOS}
    )
    h200_episodes = 0
    for policy in sorted(reused, key=lambda p: p.name):
        historical_reference(policy)
        if policy.visual:
            h200_episodes += len(historical_rows(policy))
    require(
        len(reused) == 144 and h200_episodes == 4800,
        "Unexpected historical reuse totals",
    )
    for policy in ablation_policies():
        if policy.swapped:
            historical_rows(policy)
    coverage = {}
    for room, finish, view in factorial.CELLS:
        modes = (
            VISUAL if (room, finish, view) in factorial.RGB_CELLS else factorial.PRIMARY
        )
        coverage[f"{room}/{finish}/{view}"] = {
            mode: sum(
                feature_paths(mode, row["file_sha256"][f"{room}-{finish}.npz"], view)
                is not None
                for scenario in base.SCENARIOS
                for row in manifest_episodes(scenario)
            )
            for mode in modes
        }
    missing_cache = [
        dict(scenario=scenario, mode=mode, seed=row["seed"])
        for scenario, row, mode in cache_work()
    ]
    result = dict(
        frozen_simulator_sha256=base.frozen_inputs(),
        reused_checkpoint_count=len(reused),
        verified_h200_novel_start_episodes=h200_episodes,
        start_counts=trial_counts,
        frozen_demo_manifest_sha256=digest(base.DEMOS / "manifest.json"),
        budget_50_manifest_comparison=comparison,
        feature_episode_coverage=coverage,
        missing_efficiency_visual_features=missing_cache,
        scope=scope,
        demo_selection=selection,
        reused_h200_novel_start_policies=h200_episodes // COUNT,
        rollout_counts=Counter(
            f"{'8d/' if p.in_scene else ''}{p.split}/{'gpu' if p.visual else 'cpu'}"
            for p in selected
            if not p.reused_rollout
        ),
    )
    write_json(OUT / "preflight.json", result)
    print(
        f"Verified {len(reused)} historical checkpoint hashes and {len(trial_counts)} start lists. "
        f"Missing {len(missing_cache)} reference-cell mode/episode feature entries.",
        flush=True,
    )
    return result


@lru_cache
def exemplar_sources(scenario):
    episodes = training_episodes(scenario)[:50]
    targets, foils = defaultdict(list), defaultdict(list)
    for row in episodes:
        seed = row["seed"]
        spec = resolve(scenario, seed, split="train")
        require(spec["asset"] == row["asset"], f"Demo asset differs: {scenario}/{seed}")
        targets[row["asset"]].append((seed, "target"))
        foils[spec["foil"]].append((seed, "foil"))

    def source(asset, pair):
        seed, role = pair
        return dict(
            asset=asset, demo_seed=seed, source_role=role, crop_key=f"{role}_{seed}"
        )

    training = {}
    for asset, group in targets.items():
        require(
            len(group) >= 2, f"No leave-one-out target exemplar for {scenario}/{asset}"
        )
        for i, (seed, _) in enumerate(group):
            other = group[(i + 1) % len(group)]
            require(other[0] != seed, f"Self cue for {scenario}/{seed}")
            training[str(seed)] = source(asset, other)
    evaluation = {}
    for split in ABLATION_SPLITS:
        for reset, asset in starts(scenario, split):
            require(
                str(reset) not in training,
                f"Evaluation start in training: {scenario}/{reset}",
            )
            candidates = targets[asset] or foils[asset]
            require(candidates, f"No training-demo image of {scenario}/{asset}")
            evaluation[asset] = source(asset, candidates[0])
    return dict(training=training, evaluation=evaluation)


def square_crop(frame, project, xyz, bounds, rotation):
    from scipy.spatial.transform import Rotation

    corners = np.array(list(product(*np.asarray(bounds).T)))
    roll, pitch, yaw = rotation
    corners = Rotation.from_euler("ZYX", (yaw, -pitch, -roll), degrees=True).apply(
        corners
    )
    height, width = frame.shape[:2]
    pixels = project(xyz + corners) + [width / 2, height / 2]
    low, high = pixels.min(axis=0), pixels.max(axis=0)
    require(
        np.all((low + high) / 2 >= 0) and np.all((low + high) / 2 < [width, height]),
        "Exemplar center lies outside the recorded image",
    )
    side = int(np.ceil(max(high - low))) + 2
    origin = np.clip(
        np.floor((low + high - side) / 2).astype(int), 0, [width - side, height - side]
    )
    x, y = map(int, origin)
    box = [x, y, x + side, y + side]
    crop = (
        Image.fromarray(frame).crop(box).resize((224, 224), Image.Resampling.BILINEAR)
    )
    return np.asarray(crop), box


def build_exemplar_bank(scenario):
    root = OUT / "cue_exemplars" / scenario
    index = root / "index.json"
    with artifact_lock(index):
        if index.is_file():
            exemplar_bank(scenario)
            return
        sources = exemplar_sources(scenario)
        unique = {
            ref["crop_key"]: ref
            for mapping in sources.values()
            for ref in mapping.values()
        }
        rows = {row["seed"]: row for row in training_episodes(scenario)[:50]}
        crops, metadata = {}, {}
        for key, ref in unique.items():
            seed = ref["demo_seed"]
            row = rows[seed]
            controls, capture = [
                verified_demo(scenario, seed, name, row["file_sha256"][name])
                for name in ("controls.npz", CAPTURE)
            ]
            with np.load(controls, allow_pickle=False) as saved:
                state = saved["state"][0]
            with np.load(capture, allow_pickle=False) as saved:
                frame = saved["head"][0]
            spec = resolve(scenario, seed, split="train")
            foil = ref["source_role"] == "foil"
            xyz, rotation = (
                (state[9:12], (0, 0, 0)) if foil else (state[:3], state[3:6])
            )
            crop, box = square_crop(
                frame,
                reset_projection(scenario, spec, "head"),
                xyz,
                ASSETS[ref["asset"]]["bounds"],
                rotation,
            )
            crops[key] = crop
            metadata[key] = dict(
                **ref,
                frame=0,
                capture_sha256=row["file_sha256"][CAPTURE],
                rgb_sha256=sha256(crop.tobytes()).hexdigest(),
                box_xyxy=box,
            )
        with TemporaryDirectory(dir=root) as temp:
            path = Path(temp) / "crops.npz"
            np.savez_compressed(path, **crops)
            checksum = digest(path)
            path.replace(root / path.name)
        write_json(
            index,
            dict(
                scenario=scenario,
                crop_archive_sha256=checksum,
                **{
                    kind: {
                        key: metadata[ref["crop_key"]] for key, ref in mapping.items()
                    }
                    for kind, mapping in sources.items()
                },
            ),
        )
        exemplar_bank(scenario)


@lru_cache
def exemplar_bank(scenario):
    root = OUT / "cue_exemplars" / scenario
    index = read(root / "index.json")
    archive = root / "crops.npz"
    sources = exemplar_sources(scenario)
    require(
        index["scenario"] == scenario
        and index["crop_archive_sha256"] == digest(archive)
        and all(
            index[kind].keys() == mapping.keys()
            and all(
                all(index[kind][key][field] == value for field, value in ref.items())
                for key, ref in mapping.items()
            )
            for kind, mapping in sources.items()
        ),
        f"Cue bank differs from deterministic training-only plan: {scenario}",
    )
    crops = {}
    with np.load(archive, allow_pickle=False) as saved:
        for mapping in sources:
            for ref in index[mapping].values():
                key = ref["crop_key"]
                if key not in crops:
                    crops[key] = saved[key]
                crop = crops[key]
                require(
                    crop.shape == (224, 224, 3)
                    and crop.dtype == np.uint8
                    and sha256(crop.tobytes()).hexdigest() == ref["rgb_sha256"],
                    f"Invalid exemplar crop: {scenario}/{key}",
                )
    return index, crops


class InSceneCueWorld:
    def __init__(self, world, scenario):
        self.world = world
        bank, self.crops = exemplar_bank(scenario)
        self.evaluation = bank["evaluation"]
        self.used = {}

    def __getattr__(self, name):
        return getattr(self.world, name)

    def reset(self, scenario, seed, *args, **kwargs):
        obs = self.world.reset(scenario, seed, *args, **kwargs)
        ref = self.evaluation[self.world.spec["asset"]]
        self.used[seed] = ref
        return dict(obs, goal_rgb=self.crops[ref["crop_key"]])


class InSceneFeatures:
    """Use the frozen scene encoder on either native frames or square crops."""

    def __init__(self, encoder):
        self.encoder = encoder

    @torch.inference_mode()
    def __call__(self, frames):
        if frames.shape[1:3] != (224, 224):
            return self.encoder(frames)
        # Square crops already fill the encoder input. Use the same channel
        # normalization, patch-token selection and pooling as Features.
        x = torch.as_tensor(np.asarray(frames).copy(), device=self.encoder.device)
        x = x.permute(0, 3, 1, 2).float() / 255
        mean = x.new_tensor([0.485, 0.456, 0.406])[None, :, None, None]
        std = x.new_tensor([0.229, 0.224, 0.225])[None, :, None, None]
        model = self.encoder.model
        out = model(pixel_values=(x - mean) / std).last_hidden_state
        n = 224 // model.config.patch_size
        patch_tokens = out[:, -n * n :].transpose(1, 2).reshape(len(x), -1, n, n)
        return torch.nn.functional.adaptive_avg_pool2d(patch_tokens, (8, 8))


def fit_head(policy, episodes, draft):
    folders = [base.DEMOS / policy.scenario / str(row["seed"]) for row in episodes]
    by_folder = dict(zip(folders, episodes, strict=True))
    cues = {}
    if policy.in_scene:
        bank, crops = exemplar_bank(policy.scenario)
        refs = bank["training"]
        keys = list(dict.fromkeys(ref["crop_key"] for ref in refs.values()))
        features = InSceneFeatures(base.Features(policy.mode, "cuda"))
        encoded = {
            key: value[None]
            for batch in chunks(keys, 16)
            for key, value in zip(
                batch,
                features(np.stack([crops[key] for key in batch])).cpu().half().numpy(),
                strict=True,
            )
        }
        cues = {int(seed): encoded[ref["crop_key"]] for seed, ref in refs.items()}

    def selected(demos, scenarios, budget, **kwargs):
        require(
            demos == base.DEMOS
            and scenarios == [policy.scenario]
            and budget == len(folders),
            f"Unexpected frozen trainer selection: {policy.fit_key}",
        )
        return folders

    def cached(path, view, features, mode, root):
        row = by_folder[path.parent]
        paths = feature_paths(mode, row["file_sha256"][path.name], view)
        require(
            paths is not None, f"Missing exact cached visual features: {path} / {mode}"
        )
        scene = np.load(paths[0], mmap_mode="r", allow_pickle=False)
        cue = (
            cues[row["seed"]]
            if policy.in_scene
            else np.load(paths[1], mmap_mode="r", allow_pickle=False)
        )
        return scene, cue

    # Scoped to a single fit worker. The frozen trainer owns optimization,
    # sample order within the supplied episodes, and checkpoint serialization.
    with (
        patch.object(learning, "select", selected),
        patch.object(learning, "cached", cached),
    ):
        learning.train(
            argparse.Namespace(
                demos=base.DEMOS,
                cache=factorial.CACHE,
                model=draft,
                mode=policy.mode,
                skill=policy.scenario.split("/")[1],
                seed=policy.seed,
                budget=policy.budget,
                scenarios=[policy.scenario],
                updates=learning.DEFAULT_UPDATES,
                device="cuda" if policy.visual else "cpu",
                **learning.ACTION_HEAD,
                **factorial.cell_metadata(CELL),
            ),
            features=factorial.CacheOnly(),
        )


def fit_one(spec, provenance):
    policy = Policy(*spec)
    with artifact_lock(policy.training):
        if ready(checkpoint_sha, policy):
            return
        episodes = training_episodes(policy.scenario)[: policy.budget]
        for row in episodes:
            names = (
                ("episode.json", "controls.npz", CAPTURE)
                if policy.visual
                else (
                    "episode.json",
                    "controls.npz",
                )
            )
            for name in names:
                verified_demo(
                    policy.scenario, row["seed"], name, row["file_sha256"][name]
                )
        policy.checkpoint.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=policy.checkpoint.parent) as temporary:
            draft = Path(temporary) / "head.pt"
            fit_head(policy, episodes, draft)
            ck = torch.load(draft, weights_only=True, map_location="cpu")
            require(
                [row["seed"] for row in ck["demos"]]
                == [row["seed"] for row in episodes]
                and learning.checkpoint_head(ck) == learning.ACTION_HEAD
                and ck["updates"] == learning.DEFAULT_UPDATES,
                f"Training metadata differs for {policy.fit_key}",
            )
            draft.replace(policy.checkpoint)
        receipt = dict(
            fit_key=policy.fit_key,
            checkpoint_sha256=digest(policy.checkpoint),
            execution=provenance,
            demo_ordering_sha256=digest(ORDERING),
            demo_ids=[row["seed"] for row in episodes],
        )
        if policy.in_scene:
            receipt["training_exemplars"] = exemplar_bank(policy.scenario)[0][
                "training"
            ]
        write_json(policy.training, receipt)
        print(f"Fit {policy.fit_key}", flush=True)


def fit_worker(batch):
    frozen_inputs()
    visual = Policy(*batch[0]).visual
    evidence = execution(visual)
    torch.set_num_threads(1)
    for spec in batch:
        require(Policy(*spec).visual == visual, "Mixed GPU and CPU training batch")
        fit_one(spec, evidence)


def fit(plan, index):
    frozen_inputs()
    batch = read(plan)["batches"][index]
    visual = Policy(*batch[0]).visual
    label = f"fit-{os.environ['SLURM_JOB_ID']}"
    write_json(
        OUT / "runtime" / label / "started.json",
        dict(**execution(visual), policies=[Policy(*spec).fit_key for spec in batch]),
    )
    workers = 2 if visual else 4
    with ProcessPoolExecutor(
        max_workers=workers, mp_context=get_context("spawn")
    ) as pool:
        futures = [
            pool.submit(fit_worker, batch[offset::workers])
            for offset in range(min(workers, len(batch)))
        ]
        for future in futures:
            future.result()


def chunks(items, size):
    return [items[i : i + size] for i in range(0, len(items), size)]


STAGES = {
    "cache-missing": (),
    "fit-gpu": ("cache-missing",),
    "fit-cpu": (),
    "rollouts-cpu-transfer": (),
    "rollouts-cpu-efficiency": ("fit-cpu",),
    "probes-full": ("cache-missing",),
    "rollouts-8d": ("fit-gpu", "cache-missing"),
    "rollouts-8ab": ("fit-gpu", "cache-missing"),
}
GPU_STAGES = {"cache-missing", "fit-gpu", "rollouts-8d", "rollouts-8ab"}
EXPECTED_EXCLUSIONS = [
    "della-i19g[1-3]",
    "della-i20g[1-3]",
    "della-i21g1",
    "della-i22g2",
]


def probe_complete():
    try:
        result = read(OUT / "representation_probes.json")
        return (
            result["complete"]
            and result["frozen_manifest_sha256"] == digest(base.DEMOS / "manifest.json")
            and (OUT / "representation_probes.png").is_file()
            and set(result["cells"])
            == {factorial.cell_id(cell) for cell in factorial.CELLS}
            and all(
                all(row["ridge"]["episodes"] == 400 for row in cell["modes"].values())
                for cell in result["cells"].values()
            )
            and all(
                result["full_reference"]["modes"][mode]["ridge"]["episodes"] == 800
                for mode in VISUAL
            )
        )
    except ARTIFACT_ERRORS:
        return False


def plan_wave(pending, directory):
    plan = {}
    work = cache_work()
    if work:
        plan["cache-missing"] = dict(entries=len(work))
    if work or not probe_complete():
        plan["probes-full"] = {}
    for visual, stage, size in ((True, "fit-gpu", 6), (False, "fit-cpu", 8)):
        fits = {}
        for policy in sorted(pending, key=lambda p: not p.in_scene):
            if policy.visual == visual and not policy.reused_fit:
                fits.setdefault(policy.fit_key, policy)
        missing = [p.spec() for p in fits.values() if not ready(checkpoint_sha, p)]
        if missing:
            sets = chunks(missing, size)
            path = directory / f"{stage}.json"
            write_json(path, dict(batches=sets))
            plan[stage] = dict(path=str(path), tasks=len(sets), policies=len(missing))
    groups = defaultdict(lambda: defaultdict(list))
    for p in pending:
        if p.in_scene:
            stage = "rollouts-8d"
        elif p.visual:
            stage = "rollouts-8ab"
        elif p.reused_fit:
            stage = "rollouts-cpu-transfer"
        else:
            stage = "rollouts-cpu-efficiency"
        groups[stage][(p.split, p.scenario, p.mode, p.budget)].append(p.spec())
    for stage, by_worker in groups.items():
        shards = list(by_worker.values())
        packs = chunks(shards, 2 if stage in GPU_STAGES else 1)
        path = directory / f"{stage}.json"
        write_json(path, packs)
        plan[stage] = dict(
            path=str(path),
            tasks=len(packs),
            policies=sum(map(len, shards)),
        )
    return plan


def sbatch(stage, options, *args):
    identifier = (
        subprocess.check_output(
            [
                "sbatch",
                "--parsable",
                f"--chdir={base.PROJECT.parents[1]}",
                f"--job-name=v2a-8-{stage}",
                f"--output={OUT}/logs/{stage}-%j.log",
                *options,
                str(RUNNER),
                stage,
                *args,
            ],
            text=True,
        )
        .strip()
        .split(";", 1)[0]
    )
    require(identifier.isdecimal(), f"Unexpected sbatch response: {identifier}")
    return identifier


def slurm_options(stage, tasks=None):
    if stage in GPU_STAGES:
        excluded = read(factorial.OUT / "slurm_submissions.json")[
            "excluded_render_nodes"
        ]
        require(excluded == EXPECTED_EXCLUSIONS, "Task 7 render exclusions changed")
        options = [
            "--account=ailab-c-brenden",
            "--partition=ailab",
            "--qos=gpu-short",
            "--gres=gpu:h200:1",
            "--cpus-per-task=6",
            "--mem=40G",
            "--time=00:20:00" if stage == "cache-missing" else "--time=01:30:00",
            "--exclude=" + ",".join(excluded),
        ]
        concurrency = 6
    else:
        options = [
            "--account=brenden",
            "--partition=cpu",
            "--qos=short",
            "--cpus-per-task=4",
            "--mem=12G",
            "--time=01:15:00",
        ]
        concurrency = 12
    if tasks is not None:
        options.append(f"--array=0-{tasks - 1}%{concurrency}")
    return options


def pending_rollouts(scope):
    return [
        p
        for p in all_policies(scope)
        if not p.reused_rollout and not ready(checked_rollout, p)
    ]


def submit_wave(ledger, generation, retries):
    path = OUT / "slurm_submissions.json"
    waves = ledger.setdefault("production", [])
    if len(waves) == generation:
        pending = pending_rollouts(ledger["scope"])
        directory = OUT / "plans" / f"wave-{generation}"
        plan = plan_wave(pending, directory)
        waves.append(
            dict(
                generation=generation,
                plan=plan,
                jobs={},
                missing_policies=len(pending),
                exclusions=EXPECTED_EXCLUSIONS,
                retries_remaining=retries,
            )
        )
        write_json(path, ledger)
    wave = waves[generation]
    jobs = wave["jobs"]
    for stage, prerequisites in STAGES.items():
        if stage not in wave["plan"] or stage in jobs:
            continue
        data = wave["plan"][stage]
        options = slurm_options(stage, data.get("tasks"))
        dependency = [jobs[key] for key in prerequisites if key in jobs]
        if stage.startswith("rollouts-8") and "fit-gpu" in jobs:
            dependency = [jobs["fit-gpu"]]  # fit already depends on cache
        if dependency:
            options += [
                "--dependency=afterok:" + ":".join(dependency),
                "--kill-on-invalid-dep=yes",
            ]
        args = [data["path"]] if "path" in data else []
        jobs[stage] = sbatch(stage, options, *args)
        write_json(path, ledger)
    if "finish" not in jobs:
        options = slurm_options("finish")
        if jobs:
            options.append("--dependency=afterany:" + ":".join(jobs.values()))
        jobs["finish"] = sbatch("finish", options, str(generation))
        write_json(path, ledger)
    print(json.dumps(wave, indent=2), flush=True)


def submit(scope):
    parity_evidence()
    path = OUT / "slurm_submissions.json"
    with artifact_lock(path):
        ledger = read(path) if path.is_file() else {}
        selection = "historical"
        if ledger.get("production"):
            require(
                (scope, selection) == (ledger["scope"], ledger["demo_selection"]),
                "Existing submission uses a different scope or demo ordering",
            )
        else:
            preflight(scope, selection)
            for scenario in CUE_SCENARIOS:
                build_exemplar_bank(scenario)
        ledger.update(scope=scope, demo_selection=selection)
        submit_wave(ledger, 0, 3)


def finish(generation):
    frozen_inputs()
    parity_evidence()
    path = OUT / "slurm_submissions.json"
    with artifact_lock(path):
        ledger = read(path)
        wave = ledger["production"][generation]
        missing = pending_rollouts(ledger["scope"])
        cache_entries = len(cache_work())
        needs_probes = not probe_complete()
        if missing or cache_entries or needs_probes:
            retries = wave["retries_remaining"]
            write_json(
                OUT / "finish_status.json",
                dict(
                    generation=generation,
                    missing_policies=[p.name for p in missing],
                    missing_cache_entries=cache_entries,
                    missing_full_probes=needs_probes,
                    retries_remaining=retries,
                ),
            )
            require(retries > 0, "Task 8 has incomplete artifacts after three retries")
            submit_wave(ledger, generation + 1, retries - 1)
            return
        analyze(ledger["scope"], ledger["demo_selection"])


BOOTSTRAPS = 10_000
BOOTSTRAP_SEED = 827
GROUPS = {
    "overall": tuple(range(len(base.SCENARIOS))),
    "cue_matching": tuple(
        i for i, sc in enumerate(base.SCENARIOS) if sc in CUE_SCENARIOS
    ),
    "cue_free": tuple(
        i for i, sc in enumerate(base.SCENARIOS) if sc not in CUE_SCENARIOS
    ),
    **{sc: (i,) for i, sc in enumerate(base.SCENARIOS)},
}
MODEL_PAIRS = (
    ("babyview", "web-dinov2"),
    ("babyview", "random"),
    ("web-dinov2", "random"),
)


def ci(point, samples):
    valid = samples[np.isfinite(samples)]
    return dict(
        estimate=float(point) if np.isfinite(point) else None,
        ci95=[float(x) for x in np.quantile(valid, (0.025, 0.975))]
        if len(valid)
        else None,
        valid_resamples=len(valid),
    )


def start_bootstrap(outcomes, rng, count=BOOTSTRAPS):
    """Resample scenario-specific starts, synchronizing draws across policies."""
    n_scenarios, _, _, n_starts, _ = outcomes.shape
    weights = rng.multinomial(
        n_starts, np.full(n_starts, 1 / n_starts), size=(n_scenarios, count)
    )
    resampled = (
        np.einsum("srt,smctk->srmck", weights, outcomes, optimize=True) / n_starts
    )
    return outcomes.mean(axis=3), resampled


def aggregates(values, indices):
    point, draws = values
    return point[list(indices)].mean(axis=0), draws[list(indices)].mean(axis=0)


def outcome_cube(measured, conditions, split="novel_start"):
    cube = np.empty((len(base.SCENARIOS), len(MODES), len(conditions), COUNT, 2))
    for si, scenario in enumerate(base.SCENARIOS):
        for mi, mode in enumerate(MODES):
            for i, value in enumerate(conditions):
                budget, split_name = (
                    (value, split) if isinstance(value, int) else (50, value)
                )
                rows = [
                    measured[Policy(scenario, mode, seed, budget, split_name)]
                    for seed in base.SEEDS
                ]
                cube[si, mi, i] = np.mean(rows, axis=0)
    return cube


def model_contrasts(point, draws):
    result = {}
    for first, second in MODEL_PAIRS:
        a, b = MODES.index(first), MODES.index(second)
        result[f"{first}_minus_{second}"] = ci(
            point[a] - point[b], draws[:, a] - draws[:, b]
        )
    return result


def efficiency_analysis(measured, selection):
    values = start_bootstrap(
        outcome_cube(measured, BUDGETS), np.random.default_rng(BOOTSTRAP_SEED)
    )
    logs = np.log(BUDGETS)
    widths = np.diff(logs) / (logs[-1] - logs[0])
    weights = np.r_[widths[0], widths[:-1] + widths[1:], widths[-1]] / 2
    groups = {}
    for name, indices in GROUPS.items():
        point, draws = aggregates(values, indices)
        auc = point[:, :, 0] @ weights
        auc_draws = draws[:, :, :, 0] @ weights
        groups[name] = dict(
            modes={
                mode: dict(
                    log_budget_auc=ci(auc[m], auc_draws[:, m]),
                    budgets={
                        str(budget): dict(
                            success=ci(point[m, i, 0], draws[:, m, i, 0]),
                            wrong_target=ci(point[m, i, 1], draws[:, m, i, 1]),
                        )
                        for i, budget in enumerate(BUDGETS)
                    },
                )
                for m, mode in enumerate(MODES)
            },
            auc_contrasts=model_contrasts(auc, auc_draws),
            budget_contrasts={
                str(budget): model_contrasts(point[:, i, 0], draws[:, :, i, 0])
                for i, budget in enumerate(BUDGETS)
            },
        )
    return dict(
        budgets=BUDGETS,
        split="novel_start",
        demo_selection=selection,
        budget_50_reused=True,
        nested_all_budgets=selection == "historical",
        budget_50_manifest_comparison=reference_mismatch(),
        bootstrap=dict(
            resamples=BOOTSTRAPS,
            seed=BOOTSTRAP_SEED,
            design="Draw starts within scenario, sharing draws across seeds, modes and budgets. Average seeds and scenarios with equal weight.",
        ),
        auc="Trapezoidal area on the natural log budget axis divided by log(100/5)",
        groups=groups,
    )


def ratio(numerator, denominator):
    return np.divide(
        numerator,
        denominator,
        out=np.full_like(numerator, np.nan, dtype=float),
        where=denominator != 0,
    )


def transfer_analysis(measured):
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    outcomes = outcome_cube(measured, SPLITS)
    split_samples = [
        start_bootstrap(outcomes[:, :, i : i + 1], rng) for i in range(len(SPLITS))
    ]
    groups = {}
    for name, indices in GROUPS.items():
        point, draws = zip(
            *(aggregates(values, indices) for values in split_samples), strict=True
        )
        means = np.concatenate(point, axis=1)
        samples = np.concatenate(draws, axis=2)
        groups[name] = dict(
            modes={
                mode: {
                    split: dict(
                        success=ci(means[m, i, 0], samples[:, m, i, 0]),
                        wrong_target=ci(means[m, i, 1], samples[:, m, i, 1]),
                        drop=ci(
                            means[m, 0, 0] - means[m, i, 0],
                            samples[:, m, 0, 0] - samples[:, m, i, 0],
                        ),
                        retention=ci(
                            ratio(means[m, i, 0], means[m, 0, 0]),
                            ratio(samples[:, m, i, 0], samples[:, m, 0, 0]),
                        ),
                    )
                    for i, split in enumerate(SPLITS)
                }
                for m, mode in enumerate(MODES)
            },
            success_contrasts={
                split: model_contrasts(means[:, i, 0], samples[:, :, i, 0])
                for i, split in enumerate(SPLITS)
            },
            drop_contrasts={
                split: model_contrasts(
                    means[:, 0, 0] - means[:, i, 0],
                    samples[:, :, 0, 0] - samples[:, :, i, 0],
                )
                for i, split in enumerate(SPLITS)
            },
        )
    return dict(
        splits=SPLITS,
        budget=50,
        checkpoint_count=144,
        bootstrap=dict(
            resamples=BOOTSTRAPS,
            seed=BOOTSTRAP_SEED,
            design="Share draws across seeds and modes within each scenario and split. Draw independently across distinct split start sets.",
        ),
        transfer_drop="Novel-start success minus held-out success",
        transfer_retention="Held-out success divided by novel-start success. Undefined for zero baseline.",
        groups=groups,
    )


PALETTE = ("#247387", "#bd5b28", "#6e64a5", "#68737e", "#237747", "#80724e")
SPLIT_LABELS = ("Novel start", "Instance", "Category", "Layout")


def analysis_plot(result, efficiency):
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    from matplotlib.ticker import PercentFormatter, FixedLocator, ScalarFormatter

    names = list(GROUPS) if efficiency else list(GROUPS)[:3]
    if efficiency:
        fig, grid = plt.subplots(
            4, 3, figsize=(12, 13), sharey=True, layout="constrained"
        )
        axes = grid.ravel()
        axes[-1].set_axis_off()
        x = np.asarray(BUDGETS)
        xlabel = "Demonstrations (log scale)"
    else:
        fig, axes = plt.subplots(
            1, 3, figsize=(12, 4), sharey=True, layout="constrained"
        )
        x = np.arange(len(SPLITS))
        xlabel = "Evaluation split"
    for name, ax in zip(names, axes):
        group = result["groups"][name]["modes"]
        for i, mode in enumerate(MODES):
            series = group[mode]["budgets"] if efficiency else group[mode]
            stats = [item["success"] for item in series.values()]
            means = np.array([v["estimate"] for v in stats])
            bounds = np.array([v["ci95"] for v in stats])
            label = factorial.MODE_LABELS[mode]
            if efficiency:
                ax.plot(
                    x, means, "o-", ms=3, linewidth=1.5, color=PALETTE[i], label=label
                )
                ax.fill_between(
                    x, bounds[:, 0], bounds[:, 1], color=PALETTE[i], alpha=0.10
                )
            else:
                positions = x + (i - 2.5) * 0.09
                ax.errorbar(
                    positions,
                    means,
                    yerr=np.maximum(0, np.abs(bounds.T - means)),
                    fmt="o",
                    capsize=2,
                    ms=4,
                    color=PALETTE[i],
                    label=label,
                )
        if efficiency:
            ax.set_xscale("log")
            ax.xaxis.set_major_locator(FixedLocator(BUDGETS))
            ax.xaxis.set_major_formatter(ScalarFormatter())
            ax.minorticks_off()
        else:
            ax.set_xticks(x, SPLIT_LABELS, rotation=25, ha="right")
        ax.set_ylim(-0.025, 1.025)
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.set_title(
            name.replace("_", " ").replace("/", " · ").capitalize(), loc="left"
        )
        ax.grid(axis="y", alpha=0.22)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(
        handles, labels, ncols=len(MODES), frameon=False, loc="outside upper center"
    )
    fig.supxlabel(xlabel)
    fig.supylabel("Success rate")
    save_plot(fig, "efficiency_curves.png" if efficiency else "transfer_overview.png")
    plt.close(fig)


def ablation_analysis():
    results = {}
    for split in ABLATION_SPLITS:
        cube = np.empty((len(CUE_SCENARIOS), len(ABLATION_MODES), 2, COUNT, 2))
        audits = {}
        for si, scenario in enumerate(CUE_SCENARIOS):
            for mi, mode in enumerate(ABLATION_MODES):
                pairs = []
                for seed in base.SEEDS:
                    policy = Policy(scenario, mode, seed, 50, split, True)
                    receipt = checked_rollout(policy)
                    in_scene = validate_rows(policy, policy.rollout)
                    studio = historical_rows(policy)
                    identity = ("reset", "asset", "foil", "target_slot", "policy_seed")
                    require(
                        all(
                            all(a[key] == b[key] for key in identity)
                            for a, b in zip(studio, in_scene, strict=True)
                        ),
                        f"Unpaired studio and in-scene starts: {policy.name}",
                    )
                    audits[policy.fit_key] = dict(
                        starts=COUNT,
                        studio_rollout=(
                            historical_reference(Policy(scenario, mode, seed))[
                                "rollout"
                            ]
                            if not policy.swapped
                            else frozen_inputs()[0]["swap_cue"]["per_scenario"][
                                scenario
                            ][mode]["swapped"]["per_seed"][str(seed)]["rollout"]
                        ),
                        in_scene_rollout=str(policy.rollout),
                        in_scene_sha256=receipt["rollout_sha256"],
                        exact_physics=sum(
                            all(
                                a["start"][k] == b["start"][k]
                                for k in factorial.PHYSICAL
                            )
                            for a, b in zip(studio, in_scene, strict=True)
                        ),
                        exact_initial_frame=sum(
                            a["start"]["frame_sha256"] == b["start"]["frame_sha256"]
                            for a, b in zip(studio, in_scene, strict=True)
                        ),
                    )
                    pairs.append(
                        [
                            [[row["success"], row["wrong_target"]] for row in rows]
                            for rows in (studio, in_scene)
                        ]
                    )
                cube[si, mi] = np.mean(pairs, axis=0)
        samples = start_bootstrap(cube, np.random.default_rng(BOOTSTRAP_SEED))
        names = {"overall": tuple(range(len(CUE_SCENARIOS)))}
        names.update({scenario: (i,) for i, scenario in enumerate(CUE_SCENARIOS)})
        groups = {}
        for name, indices in names.items():
            point, draws = aggregates(samples, indices)
            groups[name] = {}
            for k, metric in enumerate(("success", "wrong_target")):
                group = groups[name][metric] = {}
                for mi, mode in enumerate(ABLATION_MODES):
                    p, d = point[mi, :, k], draws[:, mi, :, k]
                    group[mode] = dict(
                        studio=ci(p[0], d[:, 0]),
                        in_scene=ci(p[1], d[:, 1]),
                        in_scene_minus_studio=ci(p[1] - p[0], d[:, 1] - d[:, 0]),
                    )
                gap = point[0, :, k] - point[1, :, k]
                gap_draws = draws[:, 0, :, k] - draws[:, 1, :, k]
                group["babyview_minus_web-dinov2"] = dict(
                    studio=ci(gap[0], gap_draws[:, 0]),
                    in_scene=ci(gap[1], gap_draws[:, 1]),
                    in_scene_minus_studio=ci(
                        gap[1] - gap[0], gap_draws[:, 1] - gap_draws[:, 0]
                    ),
                )
        results[split] = dict(groups=groups, pairing=audits)
    return dict(
        cell=factorial.cell_id(CELL),
        budget=50,
        training_demos={
            scenario: demo_ordering()[scenario][:50] for scenario in CUE_SCENARIOS
        },
        exemplar_indexes={
            scenario: str(OUT / "cue_exemplars" / scenario / "index.json")
            for scenario in CUE_SCENARIOS
        },
        protocol=dict(
            scenarios=CUE_SCENARIOS,
            modes=ABLATION_MODES,
            seed=list(base.SEEDS),
            action_head=learning.ACTION_HEAD,
            updates=learning.DEFAULT_UPDATES,
            training="Cyclic next target crop from a different episode of the same asset.",
            evaluation="First target crop for the requested asset from the ordered training set. For assets present only as foils, use the first training scene showing the asset as a foil.",
            crop="Projected mesh bounds at frame zero, square RGB crop resized to 224 x 224, then frozen encoder patch tokens pooled to 8 x 8.",
            swap="Task 6d novel-start resets with swap_cue=True, including its target/foil and scorer role reversal.",
            policies=24,
            episodes_per_split=1200,
        ),
        bootstrap=dict(
            resamples=BOOTSTRAPS,
            seed=BOOTSTRAP_SEED,
            design="Sample starts within scenario with shared draws across cue conditions, encoders, policy seeds and splits.",
        ),
        splits=results,
    )


def ablation_figure(result):
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    from matplotlib.ticker import PercentFormatter

    fig, axes = plt.subplots(2, 2, figsize=(10, 6), layout="constrained", sharey=True)
    labels = [
        "BabyView cue effect",
        "Web DINOv2 cue effect",
        "Encoder gap with studio cue",
        "Encoder gap with in-scene cue",
    ]
    for j, split in enumerate(ABLATION_SPLITS):
        for i, metric in enumerate(("success", "wrong_target")):
            ax = axes[i, j]
            group = result["splits"][split]["groups"]["overall"][metric]
            gap = group["babyview_minus_web-dinov2"]
            stats = [group[mode]["in_scene_minus_studio"] for mode in ABLATION_MODES]
            stats.extend((gap["studio"], gap["in_scene"]))
            for y, (stat, color) in enumerate(zip(stats, PALETTE, strict=False)):
                lo, hi = stat["ci95"]
                ax.hlines(y, lo, hi, color=color, linewidth=2)
                ax.scatter(stat["estimate"], y, color=color, zorder=3)
            ax.axvline(0, color="#777777", linewidth=0.8)
            ax.set_yticks(range(len(labels)), labels)
            ax.set_ylim(len(labels) - 0.5, -0.5)
            ax.xaxis.set_major_formatter(PercentFormatter(1))
            ax.grid(axis="x", alpha=0.2)
            ax.spines[["top", "right"]].set_visible(False)
            ax.set_title(
                f"{split.replace('_', ' ').title()} · {metric.replace('_', ' ')}",
                loc="left",
            )
    fig.suptitle("Closed-loop in-scene cue ablation", fontweight="bold")
    fig.supxlabel("Absolute rate difference with paired 95% confidence interval")
    save_plot(fig, "in_scene_cue_ablation.png")
    plt.close(fig)


def interval(stat, *, signed=False):
    if stat["estimate"] is None:
        return "—"
    value = stat["estimate"]
    lo, hi = stat["ci95"]
    pattern = "+.1%" if signed else ".1%"
    return f"{value:{pattern}} [{lo:{pattern}}, {hi:{pattern}}]"


def write_summary(efficiency, transfer, ablation, probes, scope):
    lines = [
        "# Stationary Core v2a Task 8",
        "",
        "Reused all 144 verified budget-50 checkpoints and all 96 H200 novel-start "
        "visual policy results (4,800 episodes). New visual rollouts used ailab H200s "
        "with the verified Task 6d Vulkan configuration. State and Blind evaluations "
        "used CPU NullRHI. Closed-loop intervals are percentile 95% confidence "
        "intervals from 10,000 paired start resamples.",
        "",
        "## Sample efficiency",
        "",
    ]
    if scope == "full":
        lines += [
            "Each budget uses a prefix of the canonical 100-demo asset-balanced sequence. "
            "The first 50 IDs exactly match Task 6d and Task 7.",
            "",
        ]
        for name, group in efficiency["groups"].items():
            lines += [
                f"### {name.replace('_', ' ').title()}",
                "",
                factorial.markdown_table(
                    ["Mode", *map(str, BUDGETS), "Normalized log-budget AUC"],
                    [
                        [
                            factorial.MODE_LABELS[m],
                            *[
                                interval(row["budgets"][str(b)]["success"])
                                for b in BUDGETS
                            ],
                            interval(row["log_budget_auc"]),
                        ]
                        for m, row in group["modes"].items()
                    ],
                ),
                "",
            ]
        modes = efficiency["groups"]["overall"]["modes"]
        leader = max(MODES, key=lambda m: modes[m]["log_budget_auc"]["estimate"])
        lines += [
            f"{factorial.MODE_LABELS[leader]} had the highest observed overall log-budget AUC "
            f"({interval(modes[leader]['log_budget_auc'])}).",
            "",
        ]
    else:
        lines += [
            "This submission evaluated the verified budget-50 baseline. The five-budget "
            "curve is pending resolution of demo order and visual cache coverage.",
            "",
        ]
    lines += [
        "## Held-out transfer",
        "",
        "Drop and retention use each mode’s own novel-start baseline. The retained "
        "policies are the verified historical budget-50 heads.",
        "",
    ]
    for name, group in transfer["groups"].items():
        lines += [
            f"### {name.replace('_', ' ').title()}",
            "",
            factorial.markdown_table(
                ["Mode", "Split", "Success", "Drop", "Retention"],
                [
                    [
                        factorial.MODE_LABELS[mode],
                        split,
                        interval(entry["success"]),
                        interval(entry["drop"], signed=True),
                        interval(entry["retention"]),
                    ]
                    for mode, mode_stats in group["modes"].items()
                    for split, entry in mode_stats.items()
                ],
            ),
            "",
        ]
    model = transfer["groups"]["overall"]["modes"]["babyview"]
    split = max(SPLITS[1:], key=lambda name: model[name]["drop"]["estimate"])
    lines += [
        f"BabyView’s largest observed overall transfer drop occurred on {split} "
        f"({interval(model[split]['drop'], signed=True)}).",
        "",
        "## Offline representation",
        "",
    ]
    cell = probes["full_reference"]
    n = cell["modes"][VISUAL[0]]["ridge"]["episodes"]
    lines += [
        f"The playroom/familiar/head probes covered {n} demonstrations. "
        "In-scene prototypes came from other episodes of the same asset. "
        "The eight-cell factorial probe used the same 400 historical demonstrations in every cell.",
        "",
        factorial.markdown_table(
            ["Mode", "Studio top-1", "In-scene top-1", "Target R²", "Offset R²"],
            [
                [
                    factorial.MODE_LABELS[m],
                    f"{v['localization']['studio']['top1']:.1%}",
                    f"{v['localization']['in_scene']['top1']:.1%}",
                    f"{v['ridge']['macro']['target_position']['r2']:.3f}",
                    f"{v['ridge']['macro']['hand_to_target']['r2']:.3f}",
                ]
                for m, v in cell["modes"].items()
            ],
        ),
        "",
    ]
    lines += [
        "## Closed-loop in-scene cue ablation",
        "",
        "Twenty-four policies were trained on the same 50 demos and evaluated on "
        "the 50 novel starts under each of the original and swapped target roles. "
        "The reported cue effect compares held-out success for in-scene and studio cues.",
        "",
        factorial.markdown_table(
            [
                "Starts",
                "BabyView cue effect",
                "Web DINOv2 cue effect",
                "Studio encoder gap",
                "In-scene encoder gap",
            ],
            [
                [
                    split,
                    interval(stats["babyview"]["in_scene_minus_studio"], signed=True),
                    interval(stats["web-dinov2"]["in_scene_minus_studio"], signed=True),
                    interval(stats["babyview_minus_web-dinov2"]["studio"], signed=True),
                    interval(
                        stats["babyview_minus_web-dinov2"]["in_scene"], signed=True
                    ),
                ]
                for split, data in ablation["splits"].items()
                for stats in (data["groups"]["overall"]["success"],)
            ],
        ),
        "",
    ]
    with TemporaryDirectory(dir=OUT) as temporary:
        path = Path(temporary) / "summary.md"
        path.write_text("\n".join(lines))
        path.replace(OUT / path.name)


def analyze(scope, selection):
    measured = {}
    for policy in policies(scope):
        if policy.reused_rollout:
            rows = historical_rows(policy)
        else:
            checked_rollout(policy)
            rows = validate_rows(policy, policy.rollout)
        measured[policy] = [[r["success"], r["wrong_target"]] for r in rows]
    transfer = transfer_analysis(measured)
    write_json(OUT / "transfer_analysis.json", transfer)
    analysis_plot(transfer, False)
    efficiency = None
    if scope == "full":
        efficiency = efficiency_analysis(measured, selection)
        write_json(OUT / "efficiency_analysis.json", efficiency)
        analysis_plot(efficiency, True)
    ablation = ablation_analysis()
    write_json(OUT / "in_scene_cue_ablation.json", ablation)
    ablation_figure(ablation)
    write_summary(
        efficiency, transfer, ablation, read(OUT / "representation_probes.json"), scope
    )
    write_json(
        OUT / "finish_status.json",
        dict(
            complete=True,
            scope=scope,
            verified_policies=len(measured) + 48,
            ablation_policies=24,
            ablation_rollout_shards=48,
            efficiency=sum(p.split == "novel_start" for p in measured),
            transfer=sum(p.split != "novel_start" for p in measured),
            missing_policies=[],
            missing_efficiency=0,
            missing_transfer=0,
        ),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("cache-missing", "probes-full", "probes"):
        commands.add_parser(name)
    for name in ("preflight", "submit"):
        command = commands.add_parser(name)
        command.add_argument("--scope", choices=("full", "transfer"), default="full")
        command.add_argument(
            "--selection", choices=("historical",), default="historical"
        )
    for name in ("fit", "rollout"):
        command = commands.add_parser(name)
        command.add_argument("plan", type=Path)
        command.add_argument("index", type=int)
        if name == "rollout":
            command.add_argument("slot", type=int)
    final = commands.add_parser("finish")
    final.add_argument("generation", type=int)
    args = parser.parse_args()

    if args.command == "cache-missing":
        cache_missing()
    elif args.command in ("probes", "probes-full"):
        probes()
    elif args.command == "preflight":
        preflight(args.scope, args.selection)
    elif args.command == "submit":
        submit(args.scope)
    elif args.command == "fit":
        fit(args.plan, args.index)
    elif args.command == "rollout":
        specs = read(args.plan)[args.index][args.slot]
        rollout(
            [Policy(*spec) for spec in specs],
            f"{os.environ['SLURM_JOB_ID']}-{args.slot}",
        )
    else:
        finish(args.generation)


if __name__ == "__main__":
    main()
