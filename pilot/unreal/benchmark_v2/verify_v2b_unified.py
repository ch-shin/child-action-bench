"""Run the unified release gates against one ChildReachEditor binary."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from functools import partial
import json
import os
from pathlib import Path
import subprocess
from xml.etree import ElementTree

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .babyview_envs import LIGHT_PRESETS, home_options, reset_babyview_env
from .catalog import ASSETS, BIMANUAL_SCENARIOS, PROJECT, ROUTES, scenario_ids
from .check_babyview_privacy import scan
from .expert import Expert
from .multistep import SCENARIOS as SEQUENCES
from .multistep import MultiStep
from .qualify import run
from .qualify_core_v2a import BINARY
from .qualify_core_v2b import target_for
from .verify_bimanual_v2b import (
    bimanual_shard,
    core_regression,
    digest,
    encode,
    physics,
    world_at,
    write_json,
)
from .verify_multistep_v2b import run_episode

RELEASE = PROJECT / "results/childplay_v2b_release"
RUNTIME = PROJECT / "Intermediate/UnifiedRelease"
STATIONARY = (
    "table/open",
    "shelf/place",
    "book_nook/lift",
    "patio/push",
    "stroller/reach",
)
NEW = ("floor/stack", "highchair/insert", "table/pull_drawer")
LOCOMOTION = tuple(
    f"{route}/{skill}" for route in ROUTES for skill in ("reach", "lift")
)
MULTISTEP = (
    "floor/lift_then_push",
    "highchair/push_then_lift",
    "floor/lift_then_reach",
)
SHOWCASE = (
    *NEW,
    "floor/bimanual_lift",
    "highchair/hold_and_open",
    "crawl/lift",
    "walk/lift",
    MULTISTEP[1],
    STATIONARY[1],
)


def multistep_world(name, render=False):
    path = RUNTIME / name
    path.mkdir(parents=True, exist_ok=True)
    return MultiStep(
        render=render,
        log=path / "editor.log",
        extra_flags=(
            "-Multiprocess",
            f"-UserDir={path}",
            f"-ShaderWorkingDir={path}/shaders",
        ),
    )


def cases(scenarios, count, *, split, stationary=False):
    rows = []
    with world_at(RUNTIME, scenarios[0].replace("/", "-") + "-suite") as world:
        for scenario in scenarios:
            for seed in range(64500, 64500 + count):
                asset = target_for(scenario, split, seed) if stationary else None
                states, _, _ = run(world, scenario, seed, split=split, asset=asset)
                end = states[-1]
                passed = bool(end["success"] and not end["wrong_target"])
                if scenario in LOCOMOTION:
                    passed &= not states[0]["arrived"] and bool(end["arrived"])
                    passed &= end["base"][0] - states[0]["base"][0] >= 30
                rows.append(
                    dict(
                        scenario=scenario,
                        seed=seed,
                        asset=world.spec["asset"],
                        passed=passed,
                        terminal=end,
                    )
                )
            print(scenario, sum(r["passed"] for r in rows[-count:]), count, flush=True)
    return rows


def sequence_cases():
    with multistep_world("multistep-null") as world:
        return [
            run_episode(world, scenario, seed)[0]
            for scenario in MULTISTEP
            for seed in range(5)
        ]


def home_at(scenario, index):
    situation = ROUTES.get(scenario.split("/")[0], scenario.split("/")[0])
    return home_options()[situation][index % 5]["id"]


def rollout(
    world,
    scenario,
    seed,
    *,
    camera="none",
    home=None,
    preset=None,
    split="train",
    actions=None,
):
    if home:
        obs = reset_babyview_env(
            world,
            scenario,
            seed,
            home,
            camera,
            light_preset=preset,
            split=split,
            goal_mode="all",
        )
    else:
        obs = world.reset(scenario, seed, camera, split=split, goal_mode="all")
    frames = [obs] if camera != "none" else []
    states = [dict(world.audit)]
    sent = []
    expert = Expert(world.spec)
    while not world.ended and (actions is None or len(sent) < len(actions)):
        action = expert.action(world.audit) if actions is None else actions[len(sent)]
        sent.append(np.asarray(action).tolist())
        obs, *_ = world.step(action)
        states.append(dict(world.audit))
        if frames:
            frames.append(obs)
    return states, sent, frames


def home_parity():
    rows = []
    with world_at(RUNTIME, "home-parity") as world:
        for index, (scenario, preset) in enumerate(zip(STATIONARY, LIGHT_PRESETS)):
            env_id = home_at(scenario, index)
            seed = 64500 + index
            plain, actions, _ = rollout(world, scenario, seed)
            home, sent, _ = rollout(
                world, scenario, seed, home=env_id, preset=preset, actions=actions
            )
            rows.append(
                dict(
                    scenario=scenario,
                    seed=seed,
                    home=env_id,
                    light=preset,
                    exact=sent == actions and physics(plain) == physics(home),
                    success=bool(home[-1]["success"]),
                )
            )
    return rows


def null():
    frozen = RUNTIME / "frozen/ChildReach.uproject"
    name_to_check = {
        "core": partial(core_regression, RUNTIME, frozen),
        "stationary": partial(cases, STATIONARY, 5, split="dev", stationary=True),
        "new_skills": partial(cases, NEW, 10, split="dev"),
        "locomotion": partial(cases, LOCOMOTION, 10, split="train"),
        "multistep": sequence_cases,
        "homes": home_parity,
        **{
            scenario: partial(bimanual_shard, RUNTIME, scenario, 10)
            for scenario in BIMANUAL_SCENARIOS
        },
    }
    result = {}
    with ThreadPoolExecutor(max_workers=6) as pool:
        pending = {name: pool.submit(check) for name, check in name_to_check.items()}
        for name, task in pending.items():
            try:
                result[name] = task.result()
            except Exception as error:
                print(f"{name} failed: {error}", flush=True)
                result[name] = {"error": type(error).__name__}
    bimanual = [result.pop(scenario) for scenario in BIMANUAL_SCENARIOS]
    result["bimanual"] = bimanual
    gates = {}
    expected = dict(
        core=80, stationary=25, new_skills=30, locomotion=40, multistep=15, homes=5
    )
    for name, count in expected.items():
        rows = result[name]
        rows = rows if isinstance(rows, list) else []
        predicate = {
            "core": lambda r: r["success"] and r["frozen_success"] and r["exact"],
            "homes": lambda r: r["exact"] and r["success"],
            "multistep": lambda r: r["full_sequence_success"],
        }.get(name, lambda r: r["passed"])
        gates[name] = dict(
            passed=sum(bool(predicate(row)) for row in rows),
            attempts=len(rows),
            expected=count,
        )
    for name, field, key, count in (
        ("bimanual", "expert", "passed", 40),
        ("bimanual_replays", "replays", "exact", 20),
        ("bimanual_controls", "controls", "exercised", 80),
    ):
        rows = [row for group in bimanual for row in group.get(field, [])]
        gates[name] = dict(
            passed=sum(bool(r[key]) and not r.get("success") for r in rows),
            attempts=len(rows),
            expected=count,
        )
    result["control_false_positives"] = sum(
        row["success"] for group in bimanual for row in group.get("controls", [])
    )
    result["gates"] = gates
    result["binary_sha256"] = digest(PROJECT / BINARY)
    result["slurm_job"] = os.environ.get("SLURM_JOB_ID")
    result["passed"] = all(
        g["passed"] == g["attempts"] == g["expected"] for g in gates.values()
    )
    write_json(RUNTIME / "nullrhi.json", result)
    print(gates, flush=True)
    return result["passed"]


def frame(obs, scenario, complete):
    pair = np.concatenate((obs["head"], obs["fixed"]), axis=1)
    canvas = Image.new("RGB", (768, 336), "#111b1d")
    canvas.paste(Image.fromarray(pair), (0, 48))
    draw = ImageDraw.Draw(canvas)
    title = ImageFont.load_default(size=19)
    label = ImageFont.load_default(size=12)
    draw.text((12, 5), scenario, font=title, fill="white")
    draw.text((12, 29), "Head", font=label, fill="#bdcfcd")
    draw.text((396, 29), "Fixed", font=label, fill="#bdcfcd")
    if complete:
        draw.text((686, 12), "SUCCESS", font=label, fill="#91e5b8")
    return canvas


def sequence_capture(scenario, seed, home, preset):
    options = dict(room=home, light_preset=preset)
    frames = []
    with multistep_world("sequence-vulkan-null") as cpu:
        baseline, actions = run_episode(cpu, scenario, seed, **options)
    with multistep_world("sequence-vulkan", render=True) as gpu:
        candidate, sent = run_episode(
            gpu,
            scenario,
            seed,
            replay=actions,
            capture=lambda obs, _: frames.append(obs),
        )
    exact = (
        sent == actions and candidate["physics_sha256"] == baseline["physics_sha256"]
    )
    return exact, candidate["full_sequence_success"], frames


def vulkan():
    rows = []
    grid = Image.new("RGB", (3 * 768, 3 * 336), "#111b1d")
    raw = RUNTIME / "runtime/bimanual_capture.rgb"
    raw.parent.mkdir(exist_ok=True)
    with (
        world_at(RUNTIME, "showcase-null") as cpu,
        world_at(RUNTIME, "showcase-vulkan", render=True) as gpu,
        raw.open("wb") as stream,
    ):
        for index, scenario in enumerate(SHOWCASE):
            is_sequence = scenario in MULTISTEP
            home = home_at(scenario, index) if scenario not in LOCOMOTION else None
            preset = LIGHT_PRESETS[index % len(LIGHT_PRESETS)] if home else None
            seed = 0 if is_sequence else 64500
            if is_sequence:
                exact, success, frames = sequence_capture(scenario, seed, home, preset)
            else:
                options = dict(home=home, preset=preset)
                baseline, actions, _ = rollout(cpu, scenario, seed, **options)
                replay, sent, frames = rollout(
                    gpu, scenario, seed, camera="both", actions=actions, **options
                )
                exact = sent == actions and physics(baseline) == physics(replay)
                success = bool(replay[-1]["success"])
            healthy = all(
                obs[view].std() > 0 for obs in frames for view in ("head", "fixed")
            )
            rows.append(
                dict(
                    scenario=scenario,
                    seed=seed,
                    home=home,
                    light=preset,
                    exact=exact,
                    success=success,
                    both_views=healthy,
                )
            )
            print(rows[-1], flush=True)
            images = [
                frame(obs, scenario, success and i == len(frames) - 1)
                for i, obs in enumerate(frames)
            ]
            grid.paste(images[-1], (index % 3 * 768, index // 3 * 336))
            for image in [images[0]] * 6 + images + [images[-1]] * 10:
                stream.write(image.tobytes())
    encode(RUNTIME, raw)
    (RUNTIME / "bimanual_demo.mp4").replace(RELEASE / "childplay_v2b_sizzle.mp4")
    grid.save(RELEASE / "childplay_v2b_hero.png")
    passed = all(row["exact"] and row["success"] and row["both_views"] for row in rows)
    write_json(
        RUNTIME / "vulkan.json",
        dict(
            passed=passed,
            cases=rows,
            binary_sha256=digest(PROJECT / BINARY),
            slurm_job=os.environ.get("SLURM_JOB_ID"),
        ),
    )
    return passed


def package(privacy_root, build_job):
    def read(name):
        return json.loads((RUNTIME / f"{name}.json").read_text())

    nullrhi, showcase = read("nullrhi"), read("vulkan")
    binary_hash = digest(PROJECT / BINARY)
    assert all(
        report["passed"] and report["binary_sha256"] == binary_hash
        for report in (nullrhi, showcase)
    ), "Unified binary or renderer verification failed"
    test_suites = ElementTree.parse(RUNTIME / "pytest.xml").findall(".//testsuite")
    pytest = {
        field: sum(int(suite.get(field, 0)) for suite in test_suites)
        for field in ("tests", "errors", "failures", "skipped")
    }
    pytest["passed"] = pytest["tests"] - sum(
        pytest[field] for field in ("errors", "failures", "skipped")
    )
    assert pytest["passed"] == pytest["tests"] > 0, "Pytest did not pass every test"
    inventory = (*scenario_ids(), *SEQUENCES)
    groups = {
        "scenarios": len(inventory),
        "skills": len({name.split("/")[1] for name in inventory}),
        "situations": len({name.split("/")[0] for name in inventory}),
        "homes": sum(map(len, home_options().values())),
        "lighting_presets": len(LIGHT_PRESETS),
        "manifest_entries": len(ASSETS),
        "read_qa": {
            split: sum(
                1
                for _ in (
                    PROJECT / f"results/v2b_read_qa/childplay_read_v2b_{split}.jsonl"
                ).open()
            )
            for split in ("dev", "test")
        },
    }
    assert tuple(groups.values())[:5] == (48, 13, 9, 35, 5)
    assert groups["read_qa"] == {"dev": 400, "test": 1200}
    showcase["totals"] = {
        "attempts": len(showcase["cases"]),
        **{
            field: sum(row[field] for row in showcase["cases"])
            for field in ("exact", "success", "both_views")
        },
    }
    review = read("review")
    assert len(review) == 4 and set(review.values()) == {200}
    media = {
        name: digest(RELEASE / name)
        for name in ("childplay_v2b_sizzle.mp4", "childplay_v2b_hero.png")
    }
    result = dict(
        release="childplay-v2b",
        frozen_commit="bdb0997f7172ed9c650603da9ba1a71b475261db",
        binary_sha256=binary_hash,
        build_slurm_job=build_job,
        inventory=groups,
        native=nullrhi,
        vulkan=showcase,
        pytest=pytest,
        review_app_demo=review,
        media_sha256=media,
    )
    receipt = RUNTIME / "unified_verification.json"
    write_json(receipt, result)
    repo = PROJECT.parents[1]
    files = subprocess.check_output(["git", "ls-files", "-z"], cwd=repo)
    paths = {repo / os.fsdecode(path) for path in files.split(b"\0") if path}
    paths.update(RELEASE.rglob("*"))
    result["privacy"] = scan(privacy_root, paths | {receipt})
    print(result["privacy"])
    assert all(
        not count
        for field, count in result["privacy"].items()
        if field != "files_scanned"
    ), "Restricted identifiers found in release inputs"
    write_json(receipt, result)
    receipt.replace(RELEASE / receipt.name)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("renderer", choices=("null", "vulkan", "package"))
    parser.add_argument(
        "--privacy-root", type=Path, default=os.environ.get("BABYVIEW_ROOT")
    )
    parser.add_argument("--build-job")
    args = parser.parse_args()
    RELEASE.mkdir(parents=True, exist_ok=True)
    if args.renderer == "package":
        if not args.privacy_root or not args.build_job:
            parser.error("package requires --privacy-root and --build-job")
        passed = package(args.privacy_root, args.build_job)
    else:
        passed = {"null": null, "vulkan": vulkan}[args.renderer]()
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
