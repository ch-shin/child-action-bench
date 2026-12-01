"""Task 9: matched-architecture Web DINOv3 across experiments 7A and 8A–D."""

import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from contextlib import nullcontext
from dataclasses import asdict, dataclass
from functools import lru_cache
from itertools import product
import json
from multiprocessing import get_context
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
import torch

from . import learning
from . import run_efficiency_transfer_v2a as task8
from . import run_factorial_v2a as factorial
from . import sanity_v2a as base
from .environment import ChildPlay

OUT = base.PROJECT / "results/web_dinov3_v2a"
RUNNER = Path(__file__).with_suffix(".sbatch").resolve()
CACHE = factorial.CACHE
LEDGER = OUT / "slurm_submissions.json"
CACHE_RECEIPT = OUT / "feature_cache.json"
PROBES = OUT / "representation_probes_web_dinov3.json"
MODEL = "facebook/dinov3-vitb16-pretrain-lvd1689m"
MODE = "web-dinov3"
REVISION = "5931719e67bbdb9737e363e781fb0c67687896bc"
HF_CACHE = Path("/scratch/gpfs/BRENDEN/changho/hf_home/hub")
REF = factorial.REFERENCE
MODES = ("babyview", MODE, "web-dinov2", "random")
PAIRS = ((MODES[0], MODE), (MODE, MODES[2]), (MODE, MODES[3]))
METRICS = ("success", "wrong_target")
IDENTITY = ("reset", "asset", "foil", "target_slot", "policy_seed")
DRAWS = 5_000
BOOTSTRAP_SEED = 942
read = base.read
write_json = base.write_json
digest = base.digest
require = base.require
starts = task8.starts
ORIGINAL_RIDGE_METRICS = task8.ridge_metrics


@dataclass(frozen=True)
class Policy:
    scenario: str
    cell: tuple[str, str, str]
    seed: int
    budget: int = 50
    split: str = "novel_start"
    in_scene: bool = False

    mode = MODE
    visual = True

    @property
    def swapped(self):
        return self.split == "swap_cue"

    @property
    def simulator_split(self):
        return "novel_start" if self.swapped else self.split

    @property
    def fit_key(self):
        cue = "in_scene" if self.in_scene else "studio"
        return f"{factorial.cell_id(self.cell)}/{self.budget}/{cue}/{self.scenario}/{self.seed}"

    @property
    def name(self):
        return f"{self.split}/{self.fit_key}"

    @property
    def checkpoint(self):
        return OUT / "checkpoints" / f"{self.fit_key}.pt"

    @property
    def training(self):
        return OUT / "training" / f"{self.fit_key}.json"

    @property
    def rollout(self):
        return OUT / "rollouts" / f"{self.name}.jsonl"

    @property
    def receipt(self):
        return OUT / "integrity" / f"{self.name}.json"

    @classmethod
    def from_plan(cls, row):
        return cls(**dict(row, cell=tuple(row["cell"])))


def experiments():
    reference = tuple(product(base.SCENARIOS, base.SEEDS))
    cues = tuple(product(task8.CUE_SCENARIOS, base.SEEDS))
    groups = {
        "7A": [
            Policy(sc, cell, seed) for cell in factorial.CELLS for sc, seed in reference
        ],
        "8A": [
            Policy(sc, REF, seed, budget=budget)
            for budget in learning.BUDGETS
            if budget != 50
            for sc, seed in reference
        ],
        "8B": [
            Policy(sc, REF, seed, split=split)
            for split in task8.SPLITS[1:]
            for sc, seed in reference
        ],
        "8D": [
            Policy(sc, REF, seed, split=split, in_scene=in_scene)
            for split, in_scene in (
                ("swap_cue", False),
                ("novel_start", True),
                ("swap_cue", True),
            )
            for sc, seed in cues
        ],
    }
    require(
        [len(group) for group in groups.values()] == [192, 96, 72, 36]
        and len({p.name for group in groups.values() for p in group}) == 396
        and len({p.fit_key for group in groups.values() for p in group}) == 300,
        "Task 9 policy inventory differs from the frozen design",
    )
    return groups


@lru_cache
def inputs():
    _, manifest, _ = task8.frozen_inputs()
    ordering = task8.demo_ordering()
    task8.parity_evidence()
    return dict(
        model=MODEL,
        revision=REVISION,
        frozen_sha256=base.frozen_inputs(),
        demo_manifest_sha256=digest(base.DEMOS / "manifest.json"),
        demo_ordering_sha256=digest(task8.ORDERING),
        demo_ordering=ordering,
        learning_sha256=digest(Path(learning.__file__)),
        vulkan_parity_sha256=digest(task8.PARITY),
        qualification_sha256={
            split: digest(task8.eligibility_file(split)) for split in task8.SPLITS
        },
        starts={
            split: {
                sc: starts(sc, split)
                for sc in (
                    task8.CUE_SCENARIOS if split == "swap_cue" else base.SCENARIOS
                )
            }
            for split in (*task8.SPLITS, "swap_cue")
        },
        exemplar_sha256={
            sc: task8.exemplar_bank(sc)[0]["crop_archive_sha256"]
            for sc in task8.CUE_SCENARIOS
        },
        demo_count=manifest["replay_verified"],
    )


def offline_environment():
    os.environ.pop("HF_TOKEN", None)
    os.environ.pop("HUGGING_FACE_HUB_TOKEN", None)
    os.environ.update(
        HF_HOME=str(HF_CACHE.parent),
        HF_HUB_CACHE=str(HF_CACHE),
        HUGGINGFACE_HUB_CACHE=str(HF_CACHE),
        HF_HUB_OFFLINE="1",
        TRANSFORMERS_OFFLINE="1",
        HF_HUB_DISABLE_IMPLICIT_TOKEN="1",
        HF_HUB_DISABLE_PROGRESS_BARS="1",
    )


def verify_model():
    from huggingface_hub import snapshot_download
    from huggingface_hub.utils import disable_progress_bars

    disable_progress_bars()
    require(base.REVISIONS[MODE] == REVISION, "Web DINOv3 revision differs")
    snapshot = Path(snapshot_download(MODEL, revision=REVISION, local_files_only=True))
    expected = (
        HF_CACHE / ("models--" + MODEL.replace("/", "--")) / "snapshots" / REVISION
    )
    weights = snapshot / "model.safetensors"
    require(snapshot == expected, f"Unexpected Web DINOv3 snapshot: {snapshot}")
    checksum = digest(weights)
    require(checksum == weights.resolve().name, "Web DINOv3 weight blob hash differs")
    torch.set_num_threads(1)
    features = base.Features(MODE, "cpu")
    config = features.model.config
    require(
        (
            config.model_type,
            config.patch_size,
            config.hidden_size,
            config.num_hidden_layers,
        )
        == ("dinov3_vit", 16, 768, 12)
        and not features.model.training
        and not any(p.requires_grad for p in features.model.parameters()),
        "Expected a frozen ViT-B/16 DINOv3",
    )
    rgb = np.random.default_rng(9).integers(0, 256, (1, 168, 224, 3), dtype=np.uint8)
    square = np.pad(rgb, ((0, 0), (28, 28), (0, 0), (0, 0)))
    for tensor in (features(rgb), task8.InSceneFeatures(features)(square)):
        require(
            tuple(tensor.shape) == (1, 768, 8, 8) and tensor.isfinite().all().item(),
            "Offline feature forward pass failed",
        )
    return dict(
        snapshot=str(snapshot), weights_sha256=checksum, feature_shape=[768, 8, 8]
    )


def preflight():
    evidence = inputs()
    require(evidence["demo_count"] == 800, "Incomplete replay-verified demo bank")
    for scenarios in evidence["starts"].values():
        require(
            all(
                len(pairs) == len({seed for seed, _ in pairs}) == 50
                for pairs in scenarios.values()
            ),
            "An evaluation split has missing or duplicate starts",
        )
    evidence = dict(evidence, offline_load=verify_model())
    write_json(OUT / "preflight.json", evidence)
    print(
        "Verified frozen inputs, demo ordering, starts, exemplars and offline Web DINOv3",
        flush=True,
    )


@lru_cache
def cache_inventory():
    capture_views = {}
    files = {}
    lengths = {}
    for sc in base.SCENARIOS:
        for i, row in enumerate(task8.training_episodes(sc)):
            folder = base.DEMOS / sc / str(row["seed"])
            for name, checksum in row["file_sha256"].items():
                if name.endswith(".npz"):
                    files[folder / name] = checksum
            cells = factorial.CELLS if i < 50 else (REF,)
            for room, finish, view in cells:
                path = folder / f"{room}-{finish}.npz"
                capture_views.setdefault(path, []).append(view)
                lengths[path] = row["n"]
    require(
        len(files) == 4000 and sum(map(len, capture_views.values())) == 3600,
        "Frozen demo NPZ or cache-entry count differs",
    )
    return files, capture_views, lengths


def verify_demo(item):
    path, checksum = item
    require(digest(path) == checksum, f"Frozen demo SHA-256 mismatch: {path}")


def cache_features():
    inputs()
    evidence = factorial.gpu_execution()
    files, capture_views, lengths = cache_inventory()
    with ThreadPoolExecutor(max_workers=5) as pool:
        for _ in pool.map(verify_demo, files.items()):
            pass
    encoder = base.Features(MODE, "cuda")
    write_json(
        OUT / "runtime" / f"cache-{os.environ['SLURM_JOB_ID']}" / "started.json",
        evidence,
    )
    entries = []
    for path, views in capture_views.items():
        key = CACHE / MODE / REVISION / files[path]
        length = lengths[path]
        for view in views:
            # Repair only a malformed Task 9 NPY. learning.cached publishes it atomically.
            for name, count in ((view, length), ("cue", 1)):
                dest = key / f"{name}.npy"
                if dest.is_file() and not valid_features(dest, count, finite=True):
                    dest.unlink()
            scene, cue = learning.cached(path, view, encoder, MODE, CACHE)
            require(
                valid_array(scene, length, finite=True)
                and valid_array(cue, 1, finite=True),
                f"Invalid Web DINOv3 features for {path}/{view}",
            )
            entries.append(
                dict(
                    capture=str(path.relative_to(base.DEMOS)),
                    sha256=files[path],
                    view=view,
                    frames=length,
                )
            )
        if len(entries) % 200 == 0:
            print(f"Cached {len(entries)}/3600 Web DINOv3 entries", flush=True)
    write_json(
        CACHE_RECEIPT,
        dict(
            execution=evidence,
            verified_demo_npz=len(files),
            revision=REVISION,
            manifest_sha256=inputs()["demo_manifest_sha256"],
            entries=entries,
        ),
    )


def valid_array(array, length, *, finite=False):
    return (
        array.dtype == np.float16
        and array.shape == (length, 768, 8, 8)
        and (not finite or np.isfinite(array).all())
    )


def valid_features(path, length, *, finite=False):
    try:
        return valid_array(
            np.load(path, mmap_mode="r", allow_pickle=False), length, finite=finite
        )
    except (OSError, ValueError, EOFError):
        return False


def verify_cache_receipt():
    result = read(CACHE_RECEIPT)
    files, capture_views, lengths = cache_inventory()
    expected = [
        (str(path.relative_to(base.DEMOS)), files[path], view, lengths[path])
        for path, views in capture_views.items()
        for view in views
    ]
    factorial.verify_execution(result["execution"])
    require(
        result["revision"] == REVISION
        and result["verified_demo_npz"] == len(files)
        and result["manifest_sha256"] == inputs()["demo_manifest_sha256"]
        and [
            (r["capture"], r["sha256"], r["view"], r["frames"])
            for r in result["entries"]
        ]
        == expected,
        "Incomplete Web DINOv3 cache receipt",
    )
    for row in result["entries"]:
        key = CACHE / MODE / REVISION / row["sha256"]
        require(
            row["frames"] > 0
            and valid_features(key / f"{row['view']}.npy", row["frames"])
            and valid_features(key / "cue.npy", 1),
            f"Missing or malformed Web DINOv3 cached features: {key}/{row['view']}",
        )


def checkpoint_metadata(policy, episodes):
    return dict(
        **factorial.cell_metadata(policy.cell),
        scenarios=[policy.scenario],
        skill=policy.scenario.split("/")[1],
        mode=MODE,
        seed=policy.seed,
        budget=policy.budget,
        actions=7,
        updates=learning.DEFAULT_UPDATES,
        encoder_revision=REVISION,
        demos=[
            read(base.DEMOS / policy.scenario / str(row["seed"]) / "episode.json")
            for row in episodes
        ],
    )


def training_provenance(policy, episodes):
    return dict(
        fit_key=policy.fit_key,
        encoder_revision=REVISION,
        demo_ordering_sha256=inputs()["demo_ordering_sha256"],
        demo_ids=[row["seed"] for row in episodes],
        exemplar_archive_sha256=inputs()["exemplar_sha256"][policy.scenario]
        if policy.in_scene
        else None,
    )


def check_checkpoint(policy):
    receipt = read(policy.training)
    factorial.verify_execution(receipt["execution"])
    expected = training_provenance(
        policy, task8.training_episodes(policy.scenario)[: policy.budget]
    )
    require(
        all(receipt[key] == value for key, value in expected.items())
        and receipt["checkpoint_sha256"] == digest(policy.checkpoint),
        f"Invalid checkpoint receipt: {policy.fit_key}",
    )
    return receipt["checkpoint_sha256"]


def fit_worker(batch, evidence):
    offline_environment()
    torch.set_num_threads(1)
    for row in batch:
        policy = Policy.from_plan(row)
        with task8.artifact_lock(policy.training):
            if verified(check_checkpoint, policy):
                continue
            episodes = task8.training_episodes(policy.scenario)[: policy.budget]
            capture = f"{policy.cell[0]}-{policy.cell[1]}.npz"
            for episode in episodes:
                folder = base.DEMOS / policy.scenario / str(episode["seed"])
                for name in ("episode.json", "controls.npz", capture):
                    verify_demo((folder / name, episode["file_sha256"][name]))
            policy.checkpoint.parent.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(dir=policy.checkpoint.parent) as temporary:
                draft = Path(temporary) / "head.pt"
                with patch.object(task8, "CELL", policy.cell):
                    task8.fit_head(policy, episodes, draft)
                ckpt = torch.load(draft, map_location="cpu", weights_only=True)
                require(
                    all(
                        ckpt[key] == value
                        for key, value in checkpoint_metadata(policy, episodes).items()
                    )
                    and learning.checkpoint_head(ckpt) == learning.ACTION_HEAD
                    and "log_temperature" in ckpt["weights"],
                    f"Training metadata differs: {policy.fit_key}",
                )
                draft.replace(policy.checkpoint)
            write_json(
                policy.training,
                dict(
                    **training_provenance(policy, episodes),
                    execution=evidence,
                    checkpoint_sha256=digest(policy.checkpoint),
                ),
            )
            print(f"Fit {policy.fit_key}", flush=True)


def fit(plan, index):
    inputs()
    evidence = factorial.gpu_execution()
    batch = read(plan)[index]
    write_json(
        OUT / "runtime" / f"fit-{os.environ['SLURM_JOB_ID']}" / "started.json",
        dict(**evidence, policies=[Policy.from_plan(row).fit_key for row in batch]),
    )
    with ProcessPoolExecutor(max_workers=2, mp_context=get_context("spawn")) as pool:
        futures = [
            pool.submit(fit_worker, items, evidence)
            for items in (batch[::2], batch[1::2])
            if items
        ]
        for future in futures:
            future.result()


def validate_rows(policy, path, rows=None):
    if policy.cell == REF:
        return task8.validate_rows(policy, path, rows=rows)
    return factorial.rows_for(policy, starts(policy.scenario, policy.split), path=path)


@lru_cache
def log_device(path):
    return base.vulkan_log_device(path, "ailab")


def check_rollout(policy):
    receipt = read(policy.receipt)
    evidence = receipt["execution"]
    factorial.verify_execution(evidence)
    simulator = receipt["simulator"]
    log = Path(receipt["log"])
    require(
        receipt["policy"] == policy.name
        and receipt["revision"] == REVISION
        and receipt["rollout_sha256"] == digest(policy.rollout)
        and receipt["checkpoint_sha256"] == check_checkpoint(policy)
        and receipt["episodes"] == base.COUNT
        and receipt["vulkan_parity_sha256"] == inputs()["vulkan_parity_sha256"]
        and simulator["renderer"] == "Vulkan"
        and simulator["render_flags"] == task8.parity_evidence()["render_flags"]
        and log.parent == OUT / "logs"
        and log.name.startswith("unreal-")
        and (simulator["gpu"], simulator["adapter"]) == log_device(log),
        f"Invalid rollout receipt: {policy.name}",
    )
    rows = validate_rows(policy, policy.rollout)
    require(
        rows[0]["execution"] == evidence, f"Rollout execution mismatch: {policy.name}"
    )
    return rows


def rollout(plan, index, slot, label):
    provenance = inputs()
    evidence = factorial.gpu_execution()
    flags = task8.parity_evidence()["render_flags"]
    require(os.environ["CHILD_VULKAN_RENDER_FLAGS"] == flags, "Unverified Vulkan flags")
    policies = [Policy.from_plan(row) for row in read(plan)[index][slot]]
    pending = [p for p in policies if not verified(check_rollout, p)]
    if not pending:
        return
    for policy in pending:
        check_checkpoint(policy)
    encoder = base.Features(MODE, "cuda")
    scene_encoder = task8.InSceneFeatures(encoder)
    logfile = OUT / "logs" / f"unreal-{label}.log"
    runtime = OUT / "runtime" / label
    write_json(
        runtime / "execution.json", dict(**evidence, policies=[p.name for p in pending])
    )
    with ChildPlay(render=True, log=logfile, timeout=300) as world:
        active = None
        for policy in pending:
            state = (policy.scenario, policy.cell, policy.split)
            if state != active:
                if policy.cell == REF:
                    task8.warm(world, policy)
                else:
                    factorial.warm(
                        world,
                        policy.scenario,
                        policy.cell,
                        starts(policy.scenario, policy.split),
                    )
                active = state
            gpu, adapter = log_device(logfile)
            require(
                str(adapter) == os.environ["CHILD_VULKAN_ADAPTER"],
                "Wrong Vulkan adapter",
            )
            simulator = dict(
                renderer="Vulkan", gpu=gpu, adapter=adapter, render_flags=flags
            )
            if not (runtime / "started.json").exists():
                write_json(
                    runtime / "started.json",
                    dict(**evidence, simulator=simulator, first_policy=policy.name),
                )
            with task8.artifact_lock(policy.receipt):
                if verified(check_rollout, policy):
                    continue
                checksum = check_checkpoint(policy)
                policy.rollout.parent.mkdir(parents=True, exist_ok=True)
                with TemporaryDirectory(dir=policy.rollout.parent) as temporary:
                    draft = Path(temporary) / "rollout.jsonl"
                    eval_world = (
                        task8.InSceneCueWorld(world, policy.scenario)
                        if policy.in_scene
                        else world
                    )
                    cue_transform = (
                        patch.object(learning, "cue_frame", lambda rgb: rgb)
                        if policy.in_scene
                        else nullcontext()
                    )
                    with cue_transform:
                        learning.evaluate(
                            argparse.Namespace(
                                model=policy.checkpoint,
                                output=draft,
                                device="cuda",
                                eligibility=task8.eligibility_file(policy.split),
                                count=base.COUNT,
                                split=policy.simulator_split,
                                initial_frame=False,
                                swap_cue=policy.swapped,
                            ),
                            features=scene_encoder if policy.in_scene else encoder,
                            world=eval_world,
                        )
                    rows = [dict(row, execution=evidence) for row in base.jsonl(draft)]
                    if policy.in_scene:
                        for row in rows:
                            row["cue_exemplar"] = eval_world.used[row["reset"]]
                    with draft.open("w") as stream:
                        for row in rows:
                            stream.write(json.dumps(row, allow_nan=False) + "\n")
                    validate_rows(policy, draft, rows=rows)
                    draft.replace(policy.rollout)
                write_json(
                    policy.receipt,
                    dict(
                        policy=policy.name,
                        revision=REVISION,
                        episodes=base.COUNT,
                        checkpoint_sha256=checksum,
                        rollout_sha256=digest(policy.rollout),
                        execution=evidence,
                        simulator=simulator,
                        log=str(logfile),
                        vulkan_parity_sha256=provenance["vulkan_parity_sha256"],
                    ),
                )
                print(
                    f"{policy.name}: {sum(r['success'] for r in rows)}/50", flush=True
                )


def describe(samples):
    return dict(
        modes={
            mode: task8.ci(values[0], values[1:]) for mode, values in samples.items()
        },
        contrasts={
            f"{left} - {right}": task8.ci(diff[0], diff[1:])
            for left, right in PAIRS
            if left in samples and right in samples
            for diff in (samples[left] - samples[right],)
        },
    )


def bootstrap_weights(count, rng):
    draws = rng.multinomial(count, np.full(count, 1 / count), size=DRAWS)
    return np.vstack((np.ones(count, dtype=np.int64), draws)).astype(np.float64)


def ridge_with_predictions(x, y, episodes, collected):
    """Capture the outer-fold predictions from the unchanged Task 8 fitting routine."""
    outer = []
    fit_fold = task8.fit_ridge_fold
    ridge_metrics = ORIGINAL_RIDGE_METRICS

    def record(x, y, scenarios, train, test):
        predictions = fit_fold(x, y, scenarios, train, test)
        if np.all(train | test):
            outer.append((test, predictions))
        return predictions

    with patch.object(task8, "fit_ridge_fold", record):
        metrics = ridge_metrics(x, y, episodes)
    prediction = np.empty_like(y)
    for (mask, values), alphas in zip(
        outer, metrics["alphas_by_outer_fold"], strict=True
    ):
        for target, columns in task8.TARGETS.items():
            prediction[mask, columns] = values[
                task8.ALPHAS.index(alphas[target]), :, columns
            ]
    collected.append((y, episodes, prediction))
    return metrics


def ridge_intervals(collected, modes, result):
    actual, episodes, _ = collected[0]
    require(
        all(ids == episodes and np.array_equal(y, actual) for y, ids, _ in collected),
        "Ridge model targets or episode groups differ",
    )
    indices = defaultdict(list)
    for i, (scenario, seed) in enumerate(episodes):
        indices[scenario, seed].append(i)
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    by_scenario = {}
    for scenario in base.SCENARIOS:
        groups = [rows for (sc, _), rows in indices.items() if sc == scenario]
        weights = bootstrap_weights(len(groups), rng)
        count = weights @ np.array([len(idx) for idx in groups])
        by_scenario[scenario] = {}
        for target, columns in task8.TARGETS.items():
            obs = actual[:, columns]
            center = obs[np.concatenate(groups)].mean(axis=0)
            centered = obs - center
            sums = np.stack([centered[idx].sum(axis=0) for idx in groups])
            squares = np.array([(centered[idx] ** 2).sum() for idx in groups])
            variance = weights @ squares - ((weights @ sums) ** 2).sum(axis=1) / count
            stats = defaultdict(dict)
            for mode, (_, _, pred) in zip(modes, collected, strict=True):
                errors = ((obs - pred[:, columns]) ** 2).sum(axis=1)
                sse = weights @ np.array([errors[idx].sum() for idx in groups])
                r2 = 1 - np.divide(
                    sse,
                    variance,
                    out=np.full_like(variance, np.nan),
                    where=variance > 1e-12,
                )
                stats["r2"][mode] = r2
                if target != "progress":
                    norms = np.sqrt(errors)
                    stats["euclidean_mae_cm"][mode] = (
                        weights @ np.array([norms[idx].sum() for idx in groups]) / count
                    )
                expected = result["modes"][mode]["ridge"]["per_scenario"][scenario][
                    target
                ]
                for metric, by_mode in stats.items():
                    point = by_mode[mode][0]
                    value = expected[metric]
                    require(
                        (value is None and np.isnan(point))
                        or (value is not None and np.isclose(point, value)),
                        f"Out-of-fold reconstruction differs: {scenario}/{mode}/{target}/{metric}",
                    )
            by_scenario[scenario][target] = stats
    macro = {}
    for target, metrics in by_scenario[base.SCENARIOS[0]].items():
        macro[target] = {}
        for metric in metrics:
            samples = {}
            for mode in modes:
                vectors = np.stack(
                    [entry[target][metric][mode] for entry in by_scenario.values()]
                )
                n = np.isfinite(vectors).sum(axis=0)
                samples[mode] = np.divide(
                    np.nansum(vectors, axis=0),
                    n,
                    out=np.full(n.shape, np.nan),
                    where=n > 0,
                )
            macro[target][metric] = describe(samples)
    return dict(
        macro=macro,
        per_scenario={
            sc: {
                target: {metric: describe(values) for metric, values in metrics.items()}
                for target, metrics in outcomes.items()
            }
            for sc, outcomes in by_scenario.items()
        },
    )


def localization_intervals(result, modes):
    rows = {
        mode: result["modes"][mode]["localization"]["per_episode"] for mode in modes
    }
    fields = ("scenario", "seed", "asset", "target", "foil", "exemplar_seed")
    pairing = [tuple(row[key] for key in fields) for row in rows[MODE]]
    require(
        all(
            [tuple(row[key] for key in fields) for row in rows[mode]] == pairing
            for mode in modes
        ),
        "Probe localization queries or exemplar assignments differ by model",
    )
    groups = {
        sc: [i for i, row in enumerate(pairing) if row[0] == sc]
        for sc in task8.CUE_SCENARIOS
    }
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    weights = {sc: bootstrap_weights(len(ids), rng) for sc, ids in groups.items()}
    result = dict(
        episodes=len(pairing), overall={}, per_scenario={sc: {} for sc in groups}
    )
    for cue in ("studio", "in_scene"):
        result["overall"][cue] = {}
        for sc in groups:
            result["per_scenario"][sc][cue] = {}
        for metric in ("top1", "top3", "target_minus_foil_cosine"):
            samples = {}
            for sc, ids in groups.items():
                require(ids, f"No cross-episode localization queries for {sc}")
                samples[sc] = {
                    mode: weights[sc]
                    @ np.array([rows[mode][i][cue][metric] for i in ids])
                    for mode in modes
                }
                result["per_scenario"][sc][cue][metric] = describe(
                    {mode: v / len(ids) for mode, v in samples[sc].items()}
                )
            result["overall"][cue][metric] = describe(
                {
                    mode: sum(samples[sc][mode] for sc in groups) / len(pairing)
                    for mode in modes
                }
            )
    return result


def probe_cell(cell, count):
    collected = []
    ordering = task8.demo_ordering()
    episode_ids = {sc: set(ids[:count]) for sc, ids in ordering.items()}

    def ridge(x, y, episodes):
        return ridge_with_predictions(x, y, episodes, collected)

    # probe_cell iterates these mode lists in order. The patch is local to this job.
    with (
        patch.object(task8, "VISUAL", MODES),
        patch.object(factorial, "PRIMARY", MODES),
        patch.object(task8, "ridge_metrics", ridge),
    ):
        result = task8.probe_cell(cell, episode_ids)
    return dict(
        **result,
        paired_bootstrap=dict(
            ridge=ridge_intervals(collected, MODES, result),
            localization=localization_intervals(result, MODES),
        ),
    )


def probes():
    provenance = inputs()
    execution = task8.execution(False)
    verify_cache_receipt()
    previous = read(task8.OUT / "representation_probes.json")
    require(
        previous["complete"]
        and previous["frozen_manifest_sha256"] == provenance["demo_manifest_sha256"],
        "Task 8 probe protocol reference changed",
    )
    cells = {factorial.cell_id(cell): probe_cell(cell, 50) for cell in factorial.CELLS}
    full = probe_cell(REF, 100)
    write_json(
        PROBES,
        dict(
            complete=True,
            revision=REVISION,
            frozen_manifest_sha256=provenance["demo_manifest_sha256"],
            demo_ordering_sha256=provenance["demo_ordering_sha256"],
            source_protocol_sha256=digest(task8.OUT / "representation_probes.json"),
            protocol=previous["protocol"],
            execution=execution,
            bootstrap=dict(
                draws=DRAWS,
                seed=BOOTSTRAP_SEED,
                method="Resample paired episodes within each scenario. Recompute R² and cm MAE "
                "from fixed out-of-fold predictions and localization rates from paired queries.",
            ),
            cells=cells,
            full_reference=dict(cell=factorial.cell_id(REF), **full),
        ),
    )


def check_probes():
    result = read(PROBES)
    provenance = inputs()
    task8.verify_execution(result["execution"], False)
    require(
        result["complete"]
        and result["revision"] == REVISION
        and result["frozen_manifest_sha256"] == provenance["demo_manifest_sha256"]
        and result["demo_ordering_sha256"] == provenance["demo_ordering_sha256"]
        and set(result["cells"])
        == {factorial.cell_id(cell) for cell in factorial.CELLS}
        and result["full_reference"]["cell"] == factorial.cell_id(REF)
        and result["bootstrap"]["draws"] == DRAWS,
        "The representation probe receipt differs from Task 9",
    )
    for count, cell in [
        *((50, cell) for cell in result["cells"].values()),
        (100, result["full_reference"]),
    ]:
        require(
            not cell["missing"]
            and set(cell["modes"]) == set(MODES)
            and cell["paired_bootstrap"]["localization"]["episodes"] > 0
            and cell["paired_bootstrap"]["ridge"]["macro"]["progress"]["r2"]["modes"][
                MODE
            ]["estimate"]
            is not None
            and {sc: set(ids) for sc, ids in cell["cached_episode_ids"].items()}
            == {sc: set(ids[:count]) for sc, ids in provenance["demo_ordering"].items()}
            and all(
                row["ridge"]["episodes"] == 8 * count
                and len(row["ridge"]["alphas_by_outer_fold"]) == 5
                and row["localization"]["episodes"]
                == len(row["localization"]["per_episode"])
                > 0
                for row in cell["modes"].values()
            ),
            f"Incomplete representation probe group with {count} episodes per scenario",
        )
    return result


def scenario_groups(scenarios):
    return {
        "overall": tuple(scenarios),
        **{
            group: tuple(sc for sc in scenarios if group in sc.split("/"))
            for group in dict.fromkeys(
                part for sc in scenarios for part in sc.split("/")
            )
        },
        **{sc: (sc,) for sc in scenarios},
    }


class RolloutAnalysis:
    def __init__(self, web):
        self.web = web
        self.sources = {}
        self.unavailable = {}
        self.samples = {}
        rng = np.random.default_rng(BOOTSTRAP_SEED)
        self.seed_weights = bootstrap_weights(len(base.SEEDS), rng)
        self.start_weights = {
            (sc, split): bootstrap_weights(base.COUNT, rng)
            for sc, split in product(base.SCENARIOS, task8.SPLITS)
        }

    def baseline(self, policy, mode):
        if (
            policy.budget == 50
            and policy.split == "novel_start"
            and not policy.in_scene
        ):
            prior = factorial.Policy(policy.scenario, mode, policy.cell, policy.seed)
            receipt = factorial.check_receipt(prior)
            episodes = task8.training_episodes(policy.scenario)[:50]
            demos = checkpoint_metadata(policy, episodes)["demos"]
            factorial.check_checkpoint(prior, demos)
            rows = factorial.rows_for(prior, starts(policy.scenario, policy.split))
            require(
                rows[0]["execution"] == receipt["execution"],
                f"Task 7 execution mismatch: {prior.name}",
            )
            source = prior.rollout
            checksum = receipt["rollout_sha256"]
        else:
            prior = task8.Policy(
                policy.scenario,
                mode,
                policy.seed,
                policy.budget,
                policy.split,
                policy.in_scene,
            )
            if policy.swapped and not policy.in_scene:
                rows = task8.historical_rows(prior)
                cuefix, _, _ = task8.frozen_inputs()
                entry = cuefix["swap_cue"]["per_scenario"][policy.scenario][mode][
                    "swapped"
                ]["per_seed"][str(policy.seed)]
                source, checksum = Path(entry["rollout"]), entry["rollout_sha256"]
            else:
                receipt = task8.checked_rollout(prior)
                rows = task8.validate_rows(prior, prior.rollout)
                require(
                    rows[0]["execution"] == receipt["execution"],
                    f"Task 8 execution mismatch: {prior.name}",
                )
                source, checksum = prior.rollout, receipt["rollout_sha256"]
        require(
            all(
                all(a[field] == b[field] for field in IDENTITY)
                for a, b in zip(self.web[policy], rows, strict=True)
            ),
            f"Unpaired baseline {mode}/{policy.name}",
        )
        self.sources[f"{mode}/{policy.name}"] = dict(path=str(source), sha256=checksum)
        return rows

    def get(self, scenario, mode, cell, budget, split, in_scene):
        condition = (scenario, mode, cell, budget, split, in_scene)
        if condition in self.samples:
            return self.samples[condition]
        if condition in self.unavailable:
            return None
        trials = []
        for seed in base.SEEDS:
            policy = Policy(scenario, cell, seed, budget, split, in_scene)
            if mode == MODE:
                rows = self.web[policy]
            else:
                try:
                    if in_scene and mode not in task8.ABLATION_MODES:
                        raise FileNotFoundError(
                            f"Task 8 has no in-scene policies for {mode}"
                        )
                    rows = self.baseline(policy, mode)
                except task8.ARTIFACT_ERRORS as error:
                    if budget == 50 and split == "novel_start" and not in_scene:
                        raise
                    self.unavailable[condition] = dict(
                        mode=mode, policy=policy.name, reason=str(error)
                    )
                    return None
            trials.append([[row[metric] for metric in METRICS] for row in rows])
        weights = self.start_weights[scenario, policy.simulator_split]
        draws = np.einsum(
            "ds,dt,stm->dm",
            self.seed_weights,
            weights,
            np.asarray(trials),
            optimize=True,
        ) / (len(base.SEEDS) * base.COUNT)
        self.samples[condition] = draws
        return draws

    def aggregate(
        self, scenarios, *, cells=(REF,), budget=50, split="novel_start", in_scene=False
    ):
        samples = {}
        for mode in MODES:
            values = [
                self.get(sc, mode, cell, budget, split, in_scene)
                for sc, cell in product(scenarios, cells)
            ]
            if all(value is not None for value in values):
                samples[mode] = np.mean(values, axis=0)
        return samples


def describe_rollouts(samples):
    return {
        metric: describe({mode: values[:, i] for mode, values in samples.items()})
        for i, metric in enumerate(METRICS)
    }


def differences(high, low):
    return {
        mode: high[mode] - low[mode] for mode in MODES if mode in high and mode in low
    }


def analyze_factorial(analysis):
    groups = {}
    for name, scenarios in scenario_groups(base.SCENARIOS).items():
        cells = {
            cell: analysis.aggregate(scenarios, cells=(cell,))
            for cell in factorial.CELLS
        }
        interactions = {}
        for factor, axis, high, low in factorial.FACTORS:
            effects = {}
            for cell in factorial.CELLS:
                if cell[axis] == high:
                    other = tuple(low if i == axis else v for i, v in enumerate(cell))
                    label = "/".join(v for i, v in enumerate(cell) if i != axis)
                    effects[label] = differences(cells[cell], cells[other])
            marginal = {
                mode: np.mean([e[mode] for e in effects.values()], axis=0)
                for mode in MODES
            }
            interactions[factor] = dict(
                high=high,
                low=low,
                marginal=describe_rollouts(marginal),
                by_remaining_factors={
                    key: describe_rollouts(t) for key, t in effects.items()
                },
            )
        groups[name] = dict(
            pooled=describe_rollouts(
                analysis.aggregate(scenarios, cells=factorial.CELLS)
            ),
            cells={
                factorial.cell_id(cell): describe_rollouts(value)
                for cell, value in cells.items()
            },
            interactions=interactions,
        )
    return dict(groups=groups, budget=50, split="novel_start")


def analyze_efficiency(analysis):
    budgets = learning.BUDGETS
    span = np.log(budgets)
    widths = np.diff(span) / (span[-1] - span[0])
    weights = np.r_[widths[0], widths[:-1] + widths[1:], widths[-1]] / 2
    all_scenarios = scenario_groups(base.SCENARIOS)
    overall = {b: analysis.aggregate(base.SCENARIOS, budget=b) for b in budgets}
    complete = set.intersection(*(set(samples) for samples in overall.values()))
    groups = {}
    for name, scenarios in all_scenarios.items():
        points = {b: analysis.aggregate(scenarios, budget=b) for b in budgets}
        for budget in budgets:
            if budget != 50:
                points[budget] = {
                    mode: v for mode, v in points[budget].items() if mode in complete
                }
        auc = {
            mode: np.stack([points[b][mode][:, 0] for b in budgets], axis=1) @ weights
            for mode in MODES
            if mode in complete
        }
        groups[name] = dict(
            budgets={
                str(b): describe_rollouts(samples) for b, samples in points.items()
            },
            normalized_log_budget_auc=describe(auc),
        )
    return dict(
        budgets=budgets,
        budget_50_reused=True,
        full_curve_modes=[mode for mode in MODES if mode in complete],
        auc="Trapezoidal success-rate area on the natural-log budget axis divided by log(100/5).",
        groups=groups,
    )


def analyze_transfer(analysis):
    return {
        split: {
            name: describe_rollouts(analysis.aggregate(scenarios, split=split))
            for name, scenarios in scenario_groups(base.SCENARIOS).items()
        }
        for split in task8.SPLITS
    }


def analyze_ablation(analysis):
    groups = {}
    for name, scenarios in scenario_groups(task8.CUE_SCENARIOS).items():
        splits = {}
        changes = {}
        for split in task8.ABLATION_SPLITS:
            studio = analysis.aggregate(scenarios, split=split)
            in_scene = analysis.aggregate(scenarios, split=split, in_scene=True)
            changes[split] = differences(in_scene, studio)
            splits[split] = dict(
                studio=describe_rollouts(studio),
                in_scene=describe_rollouts(in_scene),
                in_scene_minus_studio=describe_rollouts(changes[split]),
            )
        groups[name] = dict(
            splits=splits,
            cue_swing_swap_minus_novel=describe_rollouts(
                differences(changes["swap_cue"], changes["novel_start"])
            ),
        )
    return dict(groups=groups, budget=50, cell=factorial.cell_id(REF))


def write_summary(result):
    names = {
        "babyview": "BabyView DINOv3",
        MODE: "Web DINOv3",
        "web-dinov2": "Web DINOv2",
        "random": "Random",
    }
    headers = [
        "Condition",
        "Web DINOv3",
        "BabyView DINOv3 − Web DINOv3",
        "Web DINOv3 − Web DINOv2",
        "Web DINOv3 − Random",
    ]

    def interval(stat, scale=100):
        if not stat or stat["ci95"] is None or stat["estimate"] is None:
            return "—"
        lo, hi = (v * scale for v in stat["ci95"])
        return f"{stat['estimate'] * scale:.2f} [{lo:.2f}, {hi:.2f}]"

    def row(label, stat, scale=100):
        return [
            label,
            interval(stat["modes"].get(MODE), scale),
            *(interval(stat["contrasts"].get(f"{a} - {b}"), scale) for a, b in PAIRS),
        ]

    lines = [
        "# Task 9 · Matched-architecture Web DINOv3 benchmark",
        "",
        f"Pinned Web DINOv3 revision `{REVISION}`. Verified 396 policy evaluations "
        "(19,800 visual rollouts) and 300 checkpoints.",
        "",
        f"Entries show estimates [95% CI] from {DRAWS:,} paired draws. "
        "Rates use percentages and rate differences use percentage points. "
        "A dash marks an unavailable comparison.",
        "",
        "## 7A · Visual factorial",
        "",
    ]
    seven = result["7A"]["groups"]
    rows = [row(name, group["pooled"]["success"]) for name, group in seven.items()]
    overall = seven["overall"]
    rows += [row(cell, stats["success"]) for cell, stats in overall["cells"].items()]
    rows += [
        row(
            f"{factor} ({entry['high']} − {entry['low']})", entry["marginal"]["success"]
        )
        for factor, entry in overall["interactions"].items()
    ]
    lines.append(factorial.markdown_table(headers, rows))
    eight = result["8A"]
    full_modes = ", ".join(names[mode] for mode in eight["full_curve_modes"])
    lines += [
        "",
        "## 8A · Sample efficiency",
        "",
        f"Verified full curves for {full_modes}. All four encoders use the 7A checkpoint at budget 50.",
        "",
    ]
    efficiency = eight["groups"]["overall"]
    rows = [
        row(f"{b} demos", stats["success"])
        for b, stats in efficiency["budgets"].items()
    ]
    rows.append(
        row("Normalized log-budget AUC", efficiency["normalized_log_budget_auc"])
    )
    lines.append(factorial.markdown_table(headers, rows))
    lines += ["", "## 8B · Held-out transfer", ""]
    lines.append(
        factorial.markdown_table(
            headers,
            [
                row(split, groups["overall"]["success"])
                for split, groups in result["8B"].items()
            ],
        )
    )
    lines += ["", "## 8C · Offline representation probes", ""]
    probe = result["8C"]
    for title, stats in [
        *probe["cells"].items(),
        (f"{factorial.cell_id(REF)} (800 demos)", probe["full_reference"]),
    ]:
        ridge = stats["ridge"]["macro"]
        loc = stats["localization"]["overall"]
        rows = [
            row(f"{cue} top-{k}", loc[cue][f"top{k}"])
            for cue, k in product(("studio", "in_scene"), (1, 3))
        ]
        rows += [
            row(f"{target.replace('_', ' ')} · {metric}", values, 1)
            for target, metrics in ridge.items()
            for metric, values in metrics.items()
        ]
        lines += [f"### {title}", ""]
        lines.append(factorial.markdown_table(headers, rows))
        lines.append("")
    lines += ["## 8D · In-scene cues and studio cue swaps", ""]
    ablation = result["8D"]["groups"]["overall"]
    rows = [
        row(f"{split} · {cue}", stats["success"])
        for split, conditions in ablation["splits"].items()
        for cue, stats in conditions.items()
    ]
    rows.append(
        row(
            "In-scene gain on swap minus gain on novel starts",
            ablation["cue_swing_swap_minus_novel"]["success"],
        )
    )
    lines.append(factorial.markdown_table(headers, rows))
    lines += [
        "",
        "Random has verified studio controls. Task 8 did not train Random in-scene heads.",
        "",
        "The JSON report includes scenario-level estimates, wrong-target rates, signed "
        "factor interactions, and the verified baseline sources.",
        "",
    ]
    with TemporaryDirectory(dir=OUT) as directory:
        draft = Path(directory) / "summary.md"
        draft.write_text("\n".join(lines))
        draft.replace(OUT / "summary.md")


def analyze(measured, probes_result):
    analysis = RolloutAnalysis(measured)
    result = {
        "protocol": dict(
            model=MODEL,
            revision=REVISION,
            action_head=learning.ACTION_HEAD,
            updates=learning.DEFAULT_UPDATES,
            seeds=base.SEEDS,
            starts_per_policy=base.COUNT,
            simulator="H200 Vulkan",
            inputs=str(OUT / "preflight.json"),
        ),
        "bootstrap": dict(
            draws=DRAWS,
            seed=BOOTSTRAP_SEED,
            rolls="Crossed policy seed and reset resampling. Share seed draws globally and "
            "reset draws across matched conditions within scenario and split. Swap and novel share reset draws.",
            macro="Equal scenario weights, with equal weights across cells for the factorial average.",
            probes=probes_result["bootstrap"],
        ),
        "7A": analyze_factorial(analysis),
        "8A": analyze_efficiency(analysis),
        "8B": analyze_transfer(analysis),
        "8C": dict(
            file=str(PROBES),
            sha256=digest(PROBES),
            cells={
                key: cell["paired_bootstrap"]
                for key, cell in probes_result["cells"].items()
            },
            full_reference=probes_result["full_reference"]["paired_bootstrap"],
        ),
        "8D": analyze_ablation(analysis),
        "integrity": dict(
            policies=len(measured),
            rollouts=sum(map(len, measured.values())),
            verified_comparison_rollouts=analysis.sources,
            unavailable_comparisons=list(analysis.unavailable.values()),
        ),
    }
    write_json(OUT / "paired_analysis.json", result)
    write_summary(result)


def verified(check, *args):
    try:
        check(*args)
    except (*task8.ARTIFACT_ERRORS, IndexError, EOFError):
        return False
    return True


def rollout_packs(policies):
    groups = defaultdict(list)
    for policy in policies:
        key = (
            policy.scenario,
            policy.cell,
            policy.budget,
            policy.split,
            policy.in_scene,
        )
        groups[key].append(asdict(policy))
    shards = list(groups.values())
    if len(shards) % 2:
        for i, shard in enumerate(shards):
            if len(shard) > 1:
                shards[i : i + 1] = [shard[:1], shard[1:]]
                break
    return task8.chunks(shards, 2)


def build_plan(pending, directory, *, needs_cache, needs_probes):
    plan = {}
    if needs_cache:
        plan["cache"] = {}
    if needs_probes or needs_cache:
        plan["probes"] = {}
    fits = {policy.fit_key: policy for policy in pending}
    missing_fits = [
        asdict(policy)
        for policy in fits.values()
        if not verified(check_checkpoint, policy)
    ]
    for stage, batches, count in (
        ("fit", task8.chunks(missing_fits, 6), len(missing_fits)),
        ("rollouts", rollout_packs(pending), len(pending)),
    ):
        if batches:
            path = directory / f"{stage}.json"
            write_json(path, batches, compact=True)
            plan[stage] = dict(path=str(path), tasks=len(batches), policies=count)
    return plan


def slurm_options(stage, stage_plan):
    if stage in {"cache", "fit", "rollouts"}:
        times = dict(cache="00:25:00", fit="00:30:00", rollouts="01:30:00")
        options = [
            "--account=ailab-c-brenden",
            "--partition=ailab",
            "--qos=gpu-short",
            "--gres=gpu:h200:1",
            "--cpus-per-task=6",
            "--mem=40G",
            f"--time={times[stage]}",
            "--exclude=" + ",".join(task8.EXPECTED_EXCLUSIONS),
        ]
    else:
        options = [
            "--account=brenden",
            "--partition=cpu",
            "--qos=short",
            "--cpus-per-task=4",
            "--mem=12G",
            "--time=01:15:00",
        ]
    if "tasks" in stage_plan:
        throttle = 8 if stage == "fit" else 10
        options.append(f"--array=0-{stage_plan['tasks'] - 1}%{throttle}")
    return options


def submit_job(stage, stage_plan, dependencies, args):
    options = slurm_options(stage, stage_plan)
    if dependencies:
        after = "afterany" if stage == "finish" else "afterok"
        options.append(f"--dependency={after}:" + ":".join(dependencies))
        if stage != "finish":
            options.append("--kill-on-invalid-dep=yes")
    root = base.PROJECT.parents[1]
    receipt = subprocess.check_output(
        [
            "sbatch",
            "--parsable",
            f"--chdir={root}",
            f"--job-name=v2a-9-{stage}",
            f"--output={OUT}/logs/{stage}-%j.log",
            *options,
            str(RUNNER),
            stage,
            *args,
        ],
        cwd=root,
        text=True,
    ).strip()
    job = receipt.split(";", 1)[0]
    require(job.isdecimal(), f"Unexpected sbatch response: {receipt}")
    print(f"Submitted {stage} as {job}", flush=True)
    return job


def submit_wave(ledger, generation, plan=None):
    waves = ledger["waves"]
    if generation == len(waves):
        waves.append(dict(generation=generation, plan=plan, jobs={}))
        write_json(LEDGER, ledger)
    wave = waves[generation]
    plan, jobs = wave["plan"], wave["jobs"]
    for stage in ("cache", "probes", "fit", "rollouts", "finish"):
        if stage in jobs or (stage not in plan and stage != "finish"):
            continue
        stage_plan = plan.get(stage, {})
        dependencies = {
            "cache": (),
            "probes": ("cache",),
            "fit": ("cache",),
            "rollouts": ("fit",) if "fit" in plan else ("cache",),
            "finish": ("probes", "rollouts"),
        }[stage]
        dependency_ids = [jobs[key] for key in dependencies if key in jobs]
        args = (
            [str(generation)]
            if stage == "finish"
            else ([stage_plan["path"]] if "path" in stage_plan else [])
        )
        jobs[stage] = submit_job(stage, stage_plan, dependency_ids, args)
        write_json(LEDGER, ledger)


def submit():
    with task8.artifact_lock(LEDGER):
        if LEDGER.is_file():
            ledger = read(LEDGER)
            require(
                ledger["revision"] == REVISION, "A different Task 9 submission exists"
            )
            submit_wave(ledger, 0)
            return
        preflight()
        (OUT / "logs").mkdir(parents=True, exist_ok=True)
        pending = [p for group in experiments().values() for p in group]
        plan = build_plan(
            pending, OUT / "plans/wave-0", needs_cache=True, needs_probes=True
        )
        require(
            plan["fit"]["policies"] == 300 and plan["rollouts"]["policies"] == 396,
            "Initial Task 9 plan is incomplete",
        )
        ledger = dict(
            model=MODEL,
            revision=REVISION,
            maximum_retries=3,
            excluded_nodes=task8.EXPECTED_EXCLUSIONS,
            waves=[],
        )
        submit_wave(ledger, 0, plan)


def finish(generation):
    inputs()
    with task8.artifact_lock(LEDGER):
        ledger = read(LEDGER)
        if len(ledger["waves"]) > generation + 1:
            submit_wave(ledger, generation + 1)
            return
        measured = {}
        missing = []
        errors = {}
        for group in experiments().values():
            for policy in group:
                try:
                    measured[policy] = check_rollout(policy)
                except (*task8.ARTIFACT_ERRORS, IndexError, EOFError) as error:
                    missing.append(policy)
                    errors[policy.name] = str(error)
        cache_ok = verified(verify_cache_receipt)
        probes_ok = verified(check_probes)
        status = dict(
            generation=generation,
            complete=False,
            verified_policies=len(measured),
            missing_policies=errors,
            cache_verified=cache_ok,
            probes_verified=probes_ok,
            retries_remaining=ledger["maximum_retries"] - generation,
        )
        target = OUT / "finish_status.json"
        write_json(target, status)
        if missing or not probes_ok or not cache_ok:
            require(
                status["retries_remaining"] > 0,
                "Task 9 still has incomplete artifacts after three retries",
            )
            plan = build_plan(
                missing,
                OUT / "plans" / f"wave-{generation + 1}",
                needs_cache=not cache_ok,
                needs_probes=not probes_ok,
            )
            submit_wave(ledger, generation + 1, plan)
            return
        analyze(measured, check_probes())
        write_json(
            target,
            dict(
                status,
                complete=True,
                verified_rollouts=sum(map(len, measured.values())),
            ),
        )
        print(
            "Verified and analyzed all 396 Task 9 policy evaluations and the 8C probes",
            flush=True,
        )


def main():
    offline_environment()
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="stage", required=True)
    for stage in ("preflight", "submit", "cache", "probes"):
        commands.add_parser(stage)
    for stage in ("fit", "rollout"):
        command = commands.add_parser(stage)
        command.add_argument("plan", type=Path)
        command.add_argument("index", type=int)
        if stage == "rollout":
            command.add_argument("slot", type=int)
            command.add_argument("label")
    commands.add_parser("finish").add_argument("generation", type=int)
    args = vars(parser.parse_args())
    stage = args.pop("stage")
    actions = dict(
        preflight=preflight,
        submit=submit,
        cache=cache_features,
        probes=probes,
        fit=fit,
        rollout=rollout,
        finish=finish,
    )
    actions[stage](**args)


if __name__ == "__main__":
    main()
