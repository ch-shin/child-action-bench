"""Probe frozen cue localization and rerun the v2a visual sanity gate."""

import argparse
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from inspect import getsource
from pathlib import Path
import socket
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image
import torch

from . import sanity_v2a as base
from . import learning
from .catalog import PROJECT, resolve
from .demonstrations import cue_frame
from .environment import ChildPlay
from .learning import cue_prototype, cue_similarity, evaluation_starts, select

OUT = PROJECT / "results/sanity_v2a_cuefix"
FEATURES = base.DATA / "features"
VISUAL = ("rgb", "random", "web-dinov2", "babyview")
SWAPS = ("random", "web-dinov2", "babyview")
SHARDS = tuple((scenario, mode) for mode in VISUAL for scenario in base.SCENARIOS)
PROBE_PATH = OUT / "cue_localization_probe.json"
CONTROL_VERIFICATION = OUT / "work/control_verification.json"
DISPLAY_MODES = ("state", "blind", *VISUAL)

# Visible object centers in the saved pre-action head frames, labeled before
# scoring. Each entry gives the grid cells (x, y) for physical slots 0 and 1.
PROBE_CELLS = {
    "floor/reach": {
        11: ((4, 5), (5, 5)),
        3: ((4, 5), (5, 5)),
        1: ((4, 5), (5, 5)),
        0: ((4, 5), (5, 5)),
        24: ((4, 5), (5, 5)),
        2: ((4, 5), (5, 5)),
        30: ((4, 5), (5, 5)),
        25: ((4, 5), (5, 5)),
        6: ((4, 5), (5, 4)),
        7: ((4, 5), (5, 5)),
    },
    "highchair/reach": {
        9: ((4, 5), (5, 4)),
        4: ((4, 5), (5, 4)),
        11: ((4, 5), (5, 5)),
        3: ((4, 5), (5, 5)),
        1: ((4, 5), (5, 4)),
        0: ((4, 5), (5, 5)),
        24: ((4, 5), (5, 5)),
        2: ((4, 5), (5, 5)),
        14: ((4, 5), (5, 5)),
        5: ((4, 5), (5, 5)),
    },
}


def cue_thumbnail(asset):
    with Image.open(PROJECT / "Content/PlayV2/cues" / f"{asset}_familiar.png") as image:
        return cue_frame(np.asarray(image.convert("RGB")))


def cue_geometry(frame):
    # The encoder pads 28 rows above and below the 224x168 cue frame.
    # Eight 28-pixel bins then place [2:6, 2:6] at this rectangle in cue_frame.
    crop = frame[28:140, 56:168]
    background = np.array([225, 224, 218])
    base.require(
        np.all(frame[:, :28] == background) and np.all(frame[:, 196:] == background),
        "Expected cue_frame's gray side letterbox",
    )
    foreground = np.any(np.abs(frame.astype(int) - background) > 8, axis=2)
    ys, xs = np.nonzero(foreground)
    return dict(
        letterbox_pixels_in_crop=0,
        crop_foreground_fraction=float(foreground[28:140, 56:168].mean()),
        fraction_of_foreground_in_crop=float(
            foreground[28:140, 56:168].sum() / foreground.sum()
        ),
        foreground_bounds_xyxy=[
            int(xs.min()),
            int(ys.min()),
            int(xs.max()),
            int(ys.max()),
        ],
        crop_rgb_sha256=sha256(crop.tobytes()).hexdigest(),
    )


def probe_metrics(rows):
    count = len(rows)
    return dict(
        episodes=count,
        top1_slot_acc=sum(row["hit"][0] for row in rows) / count,
        swapped_top1_slot_acc=sum(row["hit"][1] for row in rows) / count,
        paired_top1_slot_acc=sum(all(row["hit"]) for row in rows) / count,
        peak_cell_flip_rate=sum(
            row["peak_cells"][0] != row["peak_cells"][1] for row in rows
        )
        / count,
        two_slot_acc=[
            sum(row["two_slot_hit"][i] for row in rows) / count for i in range(2)
        ],
        paired_two_slot_acc=sum(all(row["two_slot_hit"]) for row in rows) / count,
        rows=rows,
    )


@torch.inference_mode()
def probe():
    torch.set_num_threads(2)
    examples = {}
    thumbnails = {}
    for scenario, labels in PROBE_CELLS.items():
        examples[scenario] = []
        for episode in select(base.DEMOS, [scenario], 10, balance_assets=True):
            meta = base.read(episode / "episode.json")
            seed = meta["seed"]
            specs = [resolve(scenario, seed, swap_cue=swap) for swap in (False, True)]
            assets = [spec["asset"] for spec in specs]
            slots = [spec["slot"] for spec in specs]
            base.require(
                meta["replay_verified"]
                and meta["target_slot"] == slots[0]
                and meta["asset"] == assets[0]
                and slots[0] != slots[1],
                f"Unexpected probe episode at {episode}",
            )
            for asset in assets:
                if asset not in thumbnails:
                    thumbnails[asset] = cue_thumbnail(asset)
            path = episode / "playroom-familiar.npz"
            with np.load(path, allow_pickle=False) as data:
                frame, cue = data["head"][0], data["cue"]
            base.require(
                np.array_equal(cue, thumbnails[assets[0]]),
                f"Saved cue differs from runtime cue_frame at {path}",
            )
            examples[scenario].append(
                (seed, assets, slots, labels[seed], base.digest(path), frame)
            )
    result = dict(
        protocol=dict(
            **base.CELL,
            split="train",
            episodes_per_scenario=10,
            selection="First 10 asset-balanced, replay-verified episodes per scenario",
            sample_note="Both seed-0 captures include a visibly different first frame from the fresh capture session. The probe retains those frames and scores them as saved.",
            top1_slot_acc="Global 8x8 argmax lands in the manually labeled center cell of the cued physical object",
            two_slot_acc="Cued center cell scores strictly above the other physical slot's center cell",
            counterfactual="Replace the cue with the canonical familiar thumbnail of the original foil, as selected by resolve(swap_cue=True). Use the identical saved scene feature.",
            channels=dict(rgb=3, random=768, babyview=768, **{"web-dinov2": 768}),
            original_features="Existing float16 caches for RGB, Random and BabyView. Web DINOv2 uses the pinned CPU encoder on saved reset frames, rounded to float16 before scoring.",
            cue_crop_frame_xyxy=[56, 28, 168, 140],
            cue_letterbox_content_frame_xyxy=[28, 0, 196, 168],
            babyview_random_pool_support_frame_xyxy=[48, 20, 176, 148],
            cue_crop_note="The pooled center bins cover object interiors and exclude letterbox padding geometrically. Cue backgrounds and parts outside the crop vary by silhouette. Transformer features can attend outside the pooled bins.",
            scene_grid_cell_coordinates="Zero-based (x,y). The encoder adds one 28-pixel row above and below the scene.",
        ),
        encoder_revisions={mode: base.REVISIONS.get(mode) for mode in VISUAL},
        cue_geometry={
            asset: cue_geometry(frame) for asset, frame in thumbnails.items()
        },
        modes={},
    )
    for mode in VISUAL:
        features = base.Features(mode, "cpu")
        encoded_cues = dict(
            zip(
                thumbnails,
                features(np.stack(list(thumbnails.values()))).half().float(),
                strict=True,
            )
        )
        per_scenario = {}
        for scenario, episodes in examples.items():
            reset_features = (
                features(np.stack([episode[-1] for episode in episodes])).half().float()
                if mode == "web-dinov2"
                else None
            )
            rows = []
            for i, (seed, assets, slots, cells, capture, _) in enumerate(episodes):
                if reset_features is None:
                    cached = FEATURES / mode / base.REVISIONS.get(mode, "rgb") / capture
                    view = torch.from_numpy(
                        np.load(cached / "head.npy", mmap_mode="r")[0].astype(
                            np.float32
                        )
                    )
                    original = torch.from_numpy(
                        np.load(cached / "cue.npy")[0].astype(np.float32)
                    )
                else:
                    view = reset_features[i]
                    original = encoded_cues[assets[0]]
                cues = torch.stack((original, encoded_cues[assets[1]]))
                similarity = cue_similarity(view[None], cue_prototype(cues))[:, 0]
                flat_peaks = similarity.flatten(1).argmax(dim=1).tolist()
                peaks = [(peak % 8, peak // 8) for peak in flat_peaks]
                scores = similarity[:, [y for _, y in cells], [x for x, _ in cells]]
                rows.append(
                    dict(
                        seed=seed,
                        assets=assets,
                        target_slots=slots,
                        slot_cells=cells,
                        capture_sha256=capture,
                        peak_cells=peaks,
                        slot_scores=scores.tolist(),
                        hit=[
                            peak == cells[slot]
                            for peak, slot in zip(peaks, slots, strict=True)
                        ],
                        two_slot_hit=[
                            bool(score[slot] > score[1 - slot])
                            for score, slot in zip(scores, slots, strict=True)
                        ],
                    )
                )
            per_scenario[scenario] = probe_metrics(rows)
        combined = probe_metrics(
            [row for metrics in per_scenario.values() for row in metrics["rows"]]
        )
        del combined["rows"]
        result["modes"][mode] = dict(combined=combined, per_scenario=per_scenario)
        print(mode, combined, flush=True)
    base.write_json(PROBE_PATH, result)


def warm_capture(world, scenario, first_start, warmup_start):
    folder = base.policy_dir(scenario, "babyview", base.DEFAULT_UPDATES, base.SEEDS[0])
    reference = base.jsonl(base.rollout_file(folder, False))[0]["start"]["frame_sha256"]
    conditions = dict(
        split=base.SPLIT,
        room=base.CELL["room"],
        finish=base.CELL["finish"],
        camera=base.CELL["view"],
    )
    world.reset(scenario, warmup_start, **conditions)
    world.step(np.zeros(7, dtype=np.float32))
    stable = 0
    for _ in range(6):
        obs = world.reset(scenario, first_start, **conditions)
        frame = sha256(obs[base.CELL["view"]].tobytes()).hexdigest()
        stable = stable + 1 if frame == reference else 0
        if stable == 2:
            return
    raise RuntimeError(f"Initial capture did not stabilize for {scenario}")


def worker(index, label, refresh_first_original=False):
    scenario, mode = SHARDS[index]
    base.frozen_inputs()
    base.parity_evidence("ailab")
    manifest = base.DEMOS / "manifest.json"
    before = base.read(base.OUT / "report.json")
    base.require(
        base.digest(manifest) == before["demonstration_manifest_summary"]["sha256"]
        and base.read(manifest)["replay_verified"] == 800,
        "Expected the 800 previously verified demonstrations",
    )
    identity = base.slurm_identity()
    torch.set_num_threads(1)
    gpu = torch.cuda.get_device_name()
    base.require(
        identity["job_partition"] == "ailab"
        and identity["job_account"] == "ailab-c-brenden"
        and base.GPU_MODELS["ailab"] in gpu,
        "This worker requires a Della ailab H200",
    )
    execution = dict(
        host=socket.gethostname(),
        slurm=identity,
        gpu=gpu,
        uuid=str(base.assigned_gpu_uuid()),
    )
    starts = evaluation_starts(scenario, base.SPLIT, base.COUNT, base.eligibility())
    log = OUT / "logs" / f"{label}-unreal.log"
    with ChildPlay(render=True, log=log, timeout=300) as world:
        # Prime rendering outside scored rollouts and confirm stable pixels.
        warm_capture(world, scenario, starts[0][0], starts[-1][0])
        features = base.Features(mode, "cuda")
        for seed in base.SEEDS[:1] if refresh_first_original else base.SEEDS:
            base.run_policy(
                scenario,
                mode,
                base.DEFAULT_UPDATES,
                seed,
                world,
                features,
                "cuda",
                starts,
                execution=execution,
                out=OUT,
                swap_modes=SWAPS,
                refresh_original=refresh_first_original,
            )
    base.write_json(
        OUT / "work" / f"{label}-completed.json",
        dict(
            scenario=scenario,
            mode=mode,
            log=str(log),
            warmed_capture=True,
            refresh_first_original=refresh_first_original,
            learning_sha256=base.digest(Path(__file__).with_name("learning.py")),
            demo_manifest_sha256=base.digest(manifest),
            **base.simulator_evidence(log, True),
        ),
    )


@torch.inference_mode()
def verify_controls(source):
    """Compare the original and current control policies on saved demo inputs."""
    spec = spec_from_file_location(__package__ + ".learning_before", source)
    before = module_from_spec(spec)
    spec.loader.exec_module(before)
    torch.set_num_threads(1)
    for name in ("body_input", "train", "checkpoint_head"):
        base.require(
            getsource(getattr(before, name)) == getsource(getattr(learning, name)),
            f"Control path changed in {name}",
        )
    checkpoints = 0
    inputs = 0
    for mode in learning.NONVISUAL:
        for scenario in base.SCENARIOS:
            episode = select(base.DEMOS, [scenario], 1)[0]
            with np.load(episode / "controls.npz") as data:
                actions = data["action"] / learning.ACTION_SCALE[:7]
                prev = np.vstack((np.zeros((1, 7), np.float32), actions[:-1]))
                state = data["state"] if mode == "state" else None
                bodies = torch.from_numpy(
                    learning.body_input(
                        mode, data["proprio"], state, prev, encoding="aligned"
                    )
                )
            for seed in base.SEEDS:
                torch.manual_seed(seed)
                old_head = before.ActionHead(mode, 7).eval()
                torch.manual_seed(seed)
                new_head = learning.ActionHead(mode, 7).eval()
                original = old_head.state_dict()
                current = new_head.state_dict()
                base.require(
                    original.keys() == current.keys()
                    and all(
                        torch.equal(value, current[key])
                        for key, value in original.items()
                    )
                    and torch.equal(old_head(bodies), new_head(bodies)),
                    f"Control initialization changed for {mode}, {scenario}, seed {seed}",
                )
                folder = base.policy_dir(scenario, mode, base.DEFAULT_UPDATES, seed)
                ck = torch.load(
                    folder / "head.pt", map_location="cpu", weights_only=True
                )
                old_head.load_state_dict(ck["weights"])
                new_head.load_state_dict(ck["weights"])
                base.require(
                    torch.equal(old_head(bodies), new_head(bodies)),
                    f"Control output changed for {mode}, {scenario}, seed {seed}",
                )
                checkpoints += 1
                inputs += len(bodies)
    result = dict(
        bitwise_identical=True,
        checkpoints=checkpoints,
        checkpoint_body_inputs=inputs,
        previous_learning_sha256=base.digest(source),
        current_learning_sha256=base.digest(Path(learning.__file__)),
    )
    base.write_json(CONTROL_VERIFICATION, result)
    print(result, flush=True)


def paired_metrics(original, original_rows, swapped, swapped_rows, scenario, eligible):
    originals = [row for seed in base.SEEDS for row in original_rows[seed]]
    swaps = [row for seed in base.SEEDS for row in swapped_rows[seed]]
    paired = base.matched_pairs(originals, swaps, scenario, eligible)
    base.require(
        paired["pose_matches"] == base.COUNT * len(base.SEEDS),
        f"Paired physical resets differ for {scenario} {originals[0]['mode']}",
    )
    if paired["identical_initial_frames"] < paired["pairs"]:
        matched = [
            (first, second)
            for first, second in zip(originals, swaps, strict=True)
            if first["start"]["frame_sha256"] == second["start"]["frame_sha256"]
        ]
        if matched:
            matched_original, matched_swapped = zip(*matched, strict=True)
            paired["identical_frame_subset"] = dict(
                original=base.rates(matched_original),
                swapped=base.rates(matched_swapped),
                paired=base.matched_pairs(
                    matched_original, matched_swapped, scenario, eligible
                ),
            )
    paired["per_seed"] = {
        str(seed): base.matched_pairs(
            original_rows[seed], swapped_rows[seed], scenario, eligible
        )
        for seed in base.SEEDS
    }
    return dict(original=original, swapped=swapped, paired=paired)


def aggregate(before):
    eligible = base.eligibility()
    previous = before["baseline"]
    results, grounding = {}, {}
    for scenario in base.SCENARIOS:
        starts = evaluation_starts(scenario, base.SPLIT, base.COUNT, eligible)
        base.require(
            [
                (row["seed"], row["asset"])
                for row in before["protocol"]["evaluation_starts"][scenario]
            ]
            == starts,
            f"Evaluation starts differ from the baseline for {scenario}",
        )
        results[scenario] = {
            mode: previous["per_scenario"][scenario][mode]
            for mode in learning.NONVISUAL
        }
        for mode in VISUAL:
            original, original_rows = base.per_policy(scenario, mode, starts, out=OUT)
            results[scenario][mode] = original
            if scenario in base.SWAP_SCENARIOS and mode in SWAPS:
                swapped, swapped_rows = base.per_policy(
                    scenario, mode, starts, swap=True, out=OUT
                )
                grounding.setdefault(scenario, {})[mode] = paired_metrics(
                    original, original_rows, swapped, swapped_rows, scenario, eligible
                )
    macro = {mode: previous["macro"][mode] for mode in learning.NONVISUAL}
    for mode in VISUAL:
        rows = [row[mode] for row in results.values()]
        macro[mode] = dict(
            **base.mean_rates(rows),
            per_seed={
                str(seed): base.mean_rates([row["per_seed"][str(seed)] for row in rows])
                for seed in base.SEEDS
            },
        )
    for scenario in base.SWAP_SCENARIOS:
        grounding[scenario]["blind"] = before["swap_cue"]["per_scenario"][scenario][
            "blind"
        ]
    return results, macro, grounding


def worker_provenance(learning_sha, demo_sha):
    workers = []
    for path in sorted((OUT / "work").glob("gpu-*-completed.json")):
        row = base.read(path)
        base.require(
            row["learning_sha256"] == learning_sha
            and row["demo_manifest_sha256"] == demo_sha
            and row["renderer"] == "Vulkan"
            and row["partition"] == row["slurm"]["job_partition"] == "ailab"
            and row["slurm"]["job_account"] == "ailab-c-brenden"
            and base.GPU_MODELS["ailab"] in row["gpu"]
            and base.digest(Path(row["log"])) == row["log_sha256"],
            f"Invalid visual worker provenance at {path}",
        )
        workers.append(row)
    coverage = {(row["scenario"], row["mode"]) for row in workers}
    base.require(
        coverage == set(SHARDS),
        f"Missing worker evidence for {set(SHARDS) - coverage}",
    )
    return workers


def comparison_lines(previous, current):
    lines = [
        "| Scenario | State | Blind | RGB | Random | Web DINOv2 | BabyView |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for scenario, row in current.items():
        cells = []
        for mode in DISPLAY_MODES:
            before = previous[scenario].get(mode)
            after = base.score(row[mode])
            if mode in learning.NONVISUAL:
                cells.append(after)
            else:
                cells.append(f"{base.score(before) if before else '—'} → {after}")
        lines.append("| " + " | ".join((scenario, *cells)) + " |")
    return lines


def grounding_lines(previous, current):
    lines = [
        "| Scenario | BabyView before → after | Web DINOv2 after | Random after | Blind reused |",
        "|---|---:|---:|---:|---:|",
    ]

    def score(row):
        return f"{row['paired']['both_success']} / {base.pct(row['swapped']['wrong_target_rate'])}"

    for scenario, row in current.items():
        cells = [
            f"{score(previous[scenario]['babyview'])} → {score(row['babyview'])}",
            score(row["web-dinov2"]),
            score(row["random"]),
            score(row["blind"]),
        ]
        lines.append("| " + " | ".join((scenario, *cells)) + " |")
    return lines


def summary(result):
    previous = result["before"]
    after = result["after"]
    gates = result["sanity_gates"]
    probe = result["cue_localization_probe"]["combined"]
    paired_results = result["swap_cue"]["per_scenario"]
    frame_differences = [
        f"{scenario} {mode}"
        for scenario, entries in paired_results.items()
        for mode in SWAPS
        if entries[mode]["paired"]["identical_initial_frames"]
        < entries[mode]["paired"]["pairs"]
    ]
    frame_note = (
        " The report also gives identical-frame subset results for "
        + ", ".join(frame_differences)
        + "."
        if frame_differences
        else " All visual pairs had identical initial frames."
    )
    headline = [
        "# Stationary Core v2a cue-conditioning sanity gate",
        "",
        f"**{result['task_7_recommendation']}** "
        "Della H200 on `ailab`, $0 Lambda spend. Reused 800 verified demonstrations "
        "and exact State/Blind checkpoint outputs. Budget 50, 1,600 updates, seeds "
        "0–2, 50 qualified novel starts per seed, playroom/familiar/head.",
        "",
        "**Offline localization.** Global top-1 on original/swapped cues across 20 saved "
        "reach frames (10 per scenario). "
        + ", ".join(
            f"{mode} {base.pct(probe[mode]['top1_slot_acc'])}/{base.pct(probe[mode]['swapped_top1_slot_acc'])}"
            for mode in VISUAL
        )
        + ". The centered crop excludes letterbox padding and covers the object interior.",
        "",
        "**Closed loop.** Success / wrong target, before → after. Single State and Blind "
        "values are reused for both columns of the comparison. Web DINOv2 debuted here.",
        "",
    ]
    return "\n".join(
        [
            *headline,
            *comparison_lines(
                dict(
                    **previous["baseline"]["per_scenario"],
                    Macro=previous["baseline"]["macro"],
                ),
                dict(**after["per_scenario"], Macro=after["macro"]),
            ),
            "",
            "**Cue reversal.** Each entry gives successes under both cues out of 150 pairs / "
            "swapped wrong-target rate. The same physical starts were used in both conditions."
            + frame_note,
            "",
            *grounding_lines(previous["swap_cue"], paired_results),
            "",
            "**Gate results.** "
            + ", ".join(
                f"{name.replace('_', ' ')} {base.passfail(value['passed']).lower()}"
                for name, value in gates.items()
            )
            + f". State reaches {base.pct(after['macro']['state']['success_rate'])} macro "
            f"against the {base.pct(base.STATE_MACRO_THRESHOLD)} minimum. ",
            "",
        ]
    )


def report():
    previous_path = base.OUT / "report.json"
    before = base.read(previous_path)
    frozen = base.frozen_inputs()
    base.require(frozen == before["frozen_inputs_sha256"], "Frozen inputs changed")
    demo_path = base.DEMOS / "manifest.json"
    demo_sha = base.digest(demo_path)
    demo_info = before["demonstration_manifest_summary"]
    base.require(demo_sha == demo_info["sha256"], "Demonstration manifest changed")
    learning_sha = base.digest(Path(learning.__file__))
    control_parity = base.read(CONTROL_VERIFICATION)
    base.require(
        control_parity["bitwise_identical"]
        and control_parity["checkpoints"] == 48
        and control_parity["current_learning_sha256"] == learning_sha,
        "Current State/Blind parity verification is missing",
    )
    workers = worker_provenance(learning_sha, demo_sha)
    data, macro, swapped = aggregate(before)
    protocol = before["protocol"]
    starts = protocol["evaluation_starts"]
    training = protocol["training_seeds"]
    base.require(
        training
        == {
            scenario: [
                int(path.name)
                for path in select(
                    base.DEMOS, [scenario], base.BUDGET, balance_assets=True
                )
            ]
            for scenario in base.SCENARIOS
        },
        "Baseline demonstration selection changed",
    )
    gates = base.sanity_gates(data, macro, swapped)
    passed = all(gate["passed"] for gate in gates.values())
    raw_probe = base.read(PROBE_PATH)
    result = dict(
        release="Stationary Core v2a cue fix",
        lambda_spend_usd=0,
        frozen_inputs_sha256=frozen,
        learning_sha256=learning_sha,
        demonstration_manifest_summary=demo_info,
        feature_cache=base.checked_feature_cache(
            base.read(demo_path), training, modes=VISUAL
        ),
        control_verification=control_parity,
        cue_localization_probe=dict(
            path=str(PROBE_PATH),
            sha256=base.digest(PROBE_PATH),
            combined={mode: raw_probe["modes"][mode]["combined"] for mode in VISUAL},
        ),
        slurm_provenance=dict(
            policy_jobs=workers, fallback_gpu_parity=base.parity_evidence("ailab")
        ),
        protocol=dict(
            **base.CELL,
            budget=base.BUDGET,
            policy_seeds=base.SEEDS,
            episodes_per_policy=base.COUNT,
            updates=base.DEFAULT_UPDATES,
            split=base.SPLIT,
            eligibility=str(base.ELIGIBILITY),
            evaluation_starts=starts,
            training_seeds=training,
            encoder_revisions={mode: base.REVISIONS.get(mode) for mode in VISUAL},
            random_encoder_seed=protocol["random_encoder_seed"],
            visual_action_head=dict(
                protocol["action_head"],
                cue_pool="center 4x4 object-region mean",
                visual_input_dimensions=1157,
                readout="frozen and projected cosine maps and spatial expectations, frozen cosine peak, and sigmoid-gated projected scene",
                temperature="shared trainable log temperature, initialized at log(10), capped at log(100)",
            ),
        ),
        before=dict(
            path=str(previous_path),
            sha256=base.digest(previous_path),
            baseline=before["baseline"],
            swap_cue=before["swap_cue"]["per_scenario"],
            sanity_gates=before["sanity_gates"],
        ),
        after=dict(per_scenario=data, macro=macro),
        swap_cue=dict(
            per_scenario=swapped,
            paired_pose_tolerances=before["swap_cue"]["paired_pose_tolerances"],
            note=before["swap_cue"]["note"],
        ),
        sanity_gates=gates,
        all_visual_gates_passed=all(
            gates[name]["passed"]
            for name in ("babyview_over_blind", "cue_grounding", "headroom")
        ),
        all_gates_passed=passed,
        task_7_recommendation="Proceed to Task 7." if passed else "Hold Task 7.",
    )
    base.write_json(OUT / "report.json", result)
    with TemporaryDirectory(dir=OUT) as temporary:
        path = Path(temporary) / "summary.md"
        path.write_text(summary(result))
        path.replace(OUT / "summary.md")
    print(summary(result), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("probe")
    commands.add_parser("report")
    verify = commands.add_parser("verify-controls")
    verify.add_argument("source", type=Path)
    task = commands.add_parser("worker")
    task.add_argument("index", type=int, choices=range(len(SHARDS)))
    task.add_argument("label")
    task.add_argument("--refresh-first-original", action="store_true")
    args = parser.parse_args()
    if args.command == "probe":
        probe()
    elif args.command == "worker":
        worker(args.index, args.label, args.refresh_first_original)
    elif args.command == "verify-controls":
        verify_controls(args.source)
    else:
        report()


if __name__ == "__main__":
    main()
