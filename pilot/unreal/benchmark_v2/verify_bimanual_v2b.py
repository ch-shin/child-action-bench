"""Qualify native bimanual tasks, replay against Core v2a, and capture Vulkan demos."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import subprocess
from unittest.mock import patch

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .catalog import ASSETS, BIMANUAL_SCENARIOS, PROJECT
from .environment import ChildPlay
from .qualify import run
from .qualify_core_v2a import EXPECTED_BINARY, SCENARIOS as CORE_SCENARIOS

OUT = PROJECT / "results/v2b_bimanual"
SEEDS = range(64500, 64600)
REPLAY_SEEDS = range(64500, 64505)
CORE_SEEDS = range(64500, 64510)
CONTROLS = ("idle", "foil-first", "right-hand-only", "left-hand-only")
IDLE = np.array([0.0, 0.0, 0.0, 1.0])


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def audit_digest(states):
    return sha256(
        json.dumps(states, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def physics(states):
    return [
        {
            k: v
            for k, v in row.items()
            if k not in ("views", "head_pixels", "fixed_pixels")
        }
        for row in states
    ]


def write_json(path, value):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")
    temp.replace(path)


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def world_at(output, name, render=False, project=None):
    runtime = output / "runtime" / name
    runtime.mkdir(parents=True, exist_ok=True)
    flags = (
        "-Multiprocess",
        f"-UserDir={runtime}",
        f"-ShaderWorkingDir={runtime}/shaders",
        f"-ReachOutput={runtime}/Reach",
    )
    kwargs = dict(
        render=render, extra_flags=flags, log=output / "logs" / (name + ".log")
    )
    if project is None:
        return ChildPlay(**kwargs)
    with patch("pilot.unreal.benchmark.environment.PROJECT", project):
        return ChildPlay(**kwargs)


def control(world, scenario, seed, mode, positive_actions):
    world.reset(scenario, seed, "none")
    spec = world.spec
    foil_top = np.asarray(spec["foil_at"]) + [
        0,
        -3.0,
        ASSETS[spec["foil"]]["bounds"][1][2],
    ]
    states = [world.audit.copy()]
    while not world.ended:
        index = len(states) - 1
        action = np.tile(IDLE, 2)
        if mode == "foil-first":
            palm = np.asarray(world.audit["right_palm_cm"])
            target = foil_top.copy()
            if np.linalg.norm((target - palm)[:2]) > 0.35:
                target[2] += 3.0
            action[:3] = target - palm
        elif mode == "right-hand-only":
            action[:4] = positive_actions[min(index, len(positive_actions) - 1)][:4]
        elif mode == "left-hand-only":
            action[4:] = positive_actions[min(index, len(positive_actions) - 1)][4:]
        world.step(action)
        states.append(world.audit.copy())
    end = states[-1]
    grips = {side: any(s[f"{side}_grip"] for s in states) for side in ("right", "left")}
    exercised = {
        "idle": not any(grips.values()) and not end["wrong_target"],
        "foil-first": end["wrong_target"] and not any(grips.values()),
        "right-hand-only": grips["right"] and not grips["left"],
        "left-hand-only": grips["left"] and not grips["right"],
    }[mode]
    return dict(
        seed=seed,
        mode=mode,
        success=bool(end["success"]),
        exercised=bool(exercised),
        wrong_target=bool(end["wrong_target"]),
        peak_progress=max(s["progress"] for s in states),
        grips=grips,
    )


def bimanual_shard(output, scenario, count):
    rows, replays, controls = [], [], []
    with world_at(output, scenario.replace("/", "_") + "-null") as world:
        for seed in list(SEEDS)[:count]:
            states, actions, _ = run(world, scenario, seed, split="train")
            end = states[-1]
            is_lift = world.spec["skill"] == "bimanual_lift"
            passed = bool(
                end["success"]
                and end["right_grip"]
                and end["left_grip"]
                and end["left_contact"]
                and end["right_contact"]
                and not end["wrong_target"]
            )
            passed &= (
                end["lift_clearance_cm"] >= 8.0
                and end["bin_tilt_deg"] <= 10.0
                and end["dwell"] >= 11
                if is_lift
                else end["progress"] >= 60.0
                and end["base_drift_cm"] < 3.0
                and end["dwell"] >= 9
            )
            rows.append(
                dict(seed=seed, asset=world.spec["asset"], passed=passed, terminal=end)
            )
            if seed in REPLAY_SEEDS:
                replay, sent, _ = run(
                    world, scenario, seed, split="train", actions=actions
                )
                signature = audit_digest(physics(states))
                replays.append(
                    dict(
                        seed=seed,
                        exact=actions == sent and physics(states) == physics(replay),
                        trajectory_sha256=signature,
                    )
                )
                for mode in CONTROLS:
                    controls.append(control(world, scenario, seed, mode, actions))
                if seed == SEEDS.start:
                    name = scenario.replace("/", "_")
                    write_json(
                        output / "runtime" / (name + "-replay.json"),
                        dict(
                            seed=seed,
                            actions=actions,
                            physics=physics(states),
                        ),
                    )
            if not passed:
                print(
                    f"{scenario} seed={seed} failed at decision {end['step']}",
                    flush=True,
                )
    print(
        f"{scenario}: {sum(r['passed'] for r in rows)}/{len(rows)} expert", flush=True
    )
    return dict(scenario=scenario, expert=rows, replays=replays, controls=controls)


def core_regression(output, frozen):
    baseline = frozen.parent / "Binaries/Linux/libUnrealEditor-ChildReach.so"
    require(digest(baseline) == EXPECTED_BINARY, "Frozen Core v2a binary hash differs")
    pairs = json.loads(
        (PROJECT / "results/core_v2a_freeze/qualification_train.json").read_text()
    )["pairs"]
    rows = []
    # Construct both worlds here before starting the parallel bimanual shards.
    with (
        world_at(output, "core-current") as current,
        world_at(output, "core-frozen", project=frozen) as reference,
    ):
        for scenario in CORE_SCENARIOS:
            inventory = [
                row["asset"]
                for row in pairs
                if row["scenario"] == scenario
                and row["successes"] == 100
                and row["replay_ok"]
            ]
            for index, seed in enumerate(CORE_SEEDS):
                asset = inventory[index % len(inventory)]
                states, actions, _ = run(
                    reference, scenario, seed, asset=asset, split="train"
                )
                replay, sent, _ = run(
                    current, scenario, seed, asset=asset, split="train", actions=actions
                )
                rows.append(
                    dict(
                        scenario=scenario,
                        seed=seed,
                        asset=asset,
                        frozen_success=bool(states[-1]["success"]),
                        success=bool(replay[-1]["success"]),
                        exact=actions == sent and states == replay,
                        trajectory_sha256=audit_digest(states),
                    )
                )
            print(f"Core regression {scenario} complete", flush=True)
    return rows


def null_qualification(output, frozen, count):
    core = core_regression(output, frozen) if frozen else []
    # A shared engine process cannot run independent episodes concurrently.
    with ThreadPoolExecutor(max_workers=4) as pool:
        shards = list(
            pool.map(
                lambda scenario: bimanual_shard(output, scenario, count),
                BIMANUAL_SCENARIOS,
            )
        )
    expert = [case for shard in shards for case in shard["expert"]]
    replays = [case for shard in shards for case in shard["replays"]]
    controls = [case for shard in shards for case in shard["controls"]]
    totals = dict(
        expert_passed=sum(c["passed"] for c in expert),
        expert_attempts=len(expert),
        replays_exact=sum(c["exact"] for c in replays),
        replay_attempts=len(replays),
        control_false_positives=sum(c["success"] for c in controls),
        controls_exercised=sum(c["exercised"] for c in controls),
        control_attempts=len(controls),
        core_successes=sum(c["success"] for c in core),
        core_exact=sum(c["exact"] for c in core),
        core_attempts=len(core),
    )
    passed = (
        totals["expert_passed"] == len(expert)
        and totals["replays_exact"] == len(replays)
        and totals["controls_exercised"] == len(controls)
        and totals["control_false_positives"] == 0
        and totals["core_successes"] == totals["core_exact"] == len(core)
        and all(c["frozen_success"] for c in core)
    )
    evidence = dict(
        nullrhi_passed=passed,
        totals=totals,
        scenarios=shards,
        core=core,
        seed_range=[SEEDS.start, SEEDS.start + count - 1],
        slurm_job=os.environ.get("SLURM_JOB_ID"),
        binary_sha256=digest(PROJECT / "Binaries/Linux/libUnrealEditor-ChildReach.so"),
    )
    write_json(output / "qualification.json", evidence)
    print(totals, flush=True)
    require(passed, "NullRHI qualification did not meet all gates")


def paired_frame(obs):
    return Image.fromarray(np.concatenate([obs["head"], obs["fixed"]], axis=1))


def labeled_frame(obs, scenario, state):
    frame = Image.new("RGB", (768, 336), (17, 27, 29))
    frame.paste(paired_frame(obs), (0, 48))
    draw = ImageDraw.Draw(frame)
    title = ImageFont.load_default(size=19)
    label = ImageFont.load_default(size=12)
    draw.text((12, 5), scenario, font=title, fill="white")
    draw.text((12, 29), "HEAD", font=label, fill="#bdcfcd")
    draw.text((396, 29), "FIXED", font=label, fill="#bdcfcd")
    if state["success"]:
        draw.text((678, 12), "SUCCESS", font=label, fill="#91e5b8")
    return frame


def capture(output):
    evidence = json.loads((output / "qualification.json").read_text())
    require(
        evidence["nullrhi_passed"]
        and evidence["totals"]["expert_attempts"] == 400
        and evidence["totals"]["core_attempts"] == 80,
        "Run the full NullRHI and Core v2a qualification before Vulkan",
    )
    require(
        evidence["binary_sha256"]
        == digest(PROJECT / "Binaries/Linux/libUnrealEditor-ChildReach.so"),
        "Vulkan and NullRHI binaries differ",
    )
    parity, clips = [], []
    grid = Image.new("RGB", (1152, 4 * 315 + 34), (17, 27, 29))
    draw = ImageDraw.Draw(grid)
    font = ImageFont.load_default(size=18)
    for col, stage in enumerate(("Start", "Dual Contact", "Success")):
        draw.text((col * 384 + 9, 7), stage, font=font, fill="white")
    with world_at(output, "vulkan", render=True) as world:
        for row, scenario in enumerate(BIMANUAL_SCENARIOS):
            path = output / "runtime" / (scenario.replace("/", "_") + "-replay.json")
            recorded = json.loads(path.read_text())
            states, sent, observations = run(
                world,
                scenario,
                recorded["seed"],
                camera="both",
                split="train",
                actions=recorded["actions"],
            )
            exact = (
                sent == recorded["actions"] and physics(states) == recorded["physics"]
            )
            healthy = all(
                obs[view].std() > 0
                for obs in observations
                for view in ("head", "fixed")
            )
            require(
                exact and healthy and states[-1]["success"],
                f"Vulkan physics or capture differs for {scenario}",
            )
            contact = next(
                i for i, s in enumerate(states) if s["left_grip"] and s["right_grip"]
            )
            for col, index in enumerate((0, contact, len(states) - 1)):
                y = 34 + row * 315
                grid.paste(
                    Image.fromarray(observations[index]["fixed"]), (col * 384, y + 25)
                )
                if col == 0:
                    draw.text((9, y + 2), scenario, font=font, fill="white")
            clips.append(
                [
                    labeled_frame(obs, scenario, state)
                    for obs, state in zip(observations, states)
                ]
            )
            parity.append(
                dict(
                    scenario=scenario,
                    seed=recorded["seed"],
                    exact=exact,
                    both_views=healthy,
                    decisions=len(sent),
                    trajectory_sha256=audit_digest(physics(states)),
                    terminal=states[-1],
                )
            )
            print(f"{scenario}: exact Vulkan replay, {len(sent)} actions", flush=True)
    raw = output / "runtime" / "bimanual_capture.rgb"
    with raw.open("wb") as frames:
        for clip in clips:
            for frame in [clip[0]] * 6 + clip + [clip[-1]] * 9:
                frames.write(frame.tobytes())
    grid.save(output / "bimanual_keymoments.png")
    evidence["vulkan"] = dict(
        exact_passed=sum(c["exact"] for c in parity),
        attempts=len(parity),
        scenarios=parity,
        slurm_job=os.environ.get("SLURM_JOB_ID"),
        gpu_identity=subprocess.check_output(
            [
                "nvidia-smi",
                "-i",
                os.environ.get("CHILD_ASSIGNED_GPU_UUID", "0"),
                "--query-gpu=name,uuid,driver_version",
                "--format=csv,noheader",
            ],
            text=True,
        ).strip(),
    )
    write_json(output / "qualification.json", evidence)
    encode(output, raw)
    write_summary(output, evidence)


def encode(output, raw):
    ffmpeg = os.environ.get("FFMPEG", "ffmpeg")
    encoders = subprocess.check_output([ffmpeg, "-hide_banner", "-encoders"], text=True)
    codec = (
        ["-c:v", "libx264"]
        if "libx264 " in encoders
        else ["-c:v", "mpeg4", "-q:v", "3"]
    )
    temp = output / "runtime" / "bimanual_demo.mp4"
    subprocess.run(
        [
            ffmpeg,
            "-loglevel",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            "768x336",
            "-r",
            "10",
            "-i",
            str(raw),
            "-an",
            *codec,
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(temp),
        ],
        check=True,
    )
    temp.replace(output / "bimanual_demo.mp4")


def write_summary(output, results):
    totals = results["totals"]
    vulkan = results["vulkan"]
    lines = [
        "# ChildPlay v2b bimanual qualification",
        "",
        "NullRHI seeds 64500–64599 per scenario. Replays and each negative control use seeds 64500–64504.",
        "Core v2a regression uses seeds 64500–64509 with frozen-qualified train assets.",
        "",
        "| Gate | Result |",
        "| --- | --- |",
        f"| Native expert | {totals['expert_passed']}/{totals['expert_attempts']} |",
        f"| Exact NullRHI replay | {totals['replays_exact']}/{totals['replay_attempts']} |",
        f"| Negative-control false positives | {totals['control_false_positives']}/{totals['control_attempts']} |",
        f"| Core v2a successes and exact frozen parity | {totals['core_successes']}/{totals['core_attempts']} successes, {totals['core_exact']}/{totals['core_attempts']} exact |",
        f"| Vulkan–NullRHI exact physics | {vulkan['exact_passed']}/{vulkan['attempts']} |",
        "",
        "Exact replays compare every serialized physics audit field at each decision, including the reset.",
        "",
        "| Scenario | Expert | Replay | False positives |",
        "| --- | --- | --- | --- |",
    ]
    for shard in results["scenarios"]:
        expert, replay, controls = (
            shard[key] for key in ("expert", "replays", "controls")
        )
        lines.append(
            f"| `{shard['scenario']}` | {sum(x['passed'] for x in expert)}/{len(expert)} "
            f"| {sum(x['exact'] for x in replay)}/{len(replay)} "
            f"| {sum(x['success'] for x in controls)}/{len(controls)} |"
        )
    lines.extend(
        [
            "",
            f"NullRHI job {results['slurm_job']}. Vulkan job {vulkan['slurm_job']} on {vulkan['gpu_identity']}.",
            "",
            "[Side-by-side demo](bimanual_demo.mp4) · [Key moments](bimanual_keymoments.png) · [Audit data](qualification.json)",
        ]
    )
    (output / "summary.md").write_text("\n".join(lines) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("renderer", choices=("null", "vulkan"))
    parser.add_argument("--output", type=Path, default=OUT)
    parser.add_argument("--frozen-project", type=Path)
    parser.add_argument("--count", type=int, choices=range(1, 101), default=100)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "runtime").mkdir(exist_ok=True)
    if args.renderer == "null":
        null_qualification(args.output, args.frozen_project, args.count)
    else:
        capture(args.output)


if __name__ == "__main__":
    main()
