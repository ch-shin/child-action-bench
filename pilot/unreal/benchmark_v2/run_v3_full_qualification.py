#!/usr/bin/env python3
"""Parallel full v2b qualification suite for ChildPlay v3/unified (all 5 tracks + Vulkan parity + SHA-256 manifest)."""

from concurrent.futures import ProcessPoolExecutor, as_completed
from hashlib import file_digest
import json
import os
from pathlib import Path
import time

WORKTREE = Path(
    os.environ.get(
        "CHILDPLAY_WORKTREE",
        "/scratch/gpfs/BRENDEN/changho/child-action-bench-wt/v3-unified",
    )
)
OUT = WORKTREE / "pilot/unreal/results/v3_unified_qualification"
OUT.mkdir(parents=True, exist_ok=True)
SEEDS = range(64500, 64600)
REPLAY_SEEDS = range(64500, 64505)


def _init_project():
    import pilot.unreal.benchmark.environment as b_env

    b_env.PROJECT = WORKTREE / "pilot/unreal/ChildReach.uproject"


def _make_world(tag: str, render: bool = False):
    from pilot.unreal.benchmark_v2.environment import ChildPlay

    rt = Path("/tmp/v3-qual") / tag
    rt.mkdir(parents=True, exist_ok=True)
    flags = [
        "-Multiprocess",
        f"-UserDir={rt}",
        f"-ShaderWorkingDir={rt}/shaders",
        f"-ReachOutput={rt}/Reach",
    ]
    if render:
        flags += ["-graphicsadapter=0", "-norhithread"]
    return ChildPlay(render=render, timeout=240, log=str(rt / "unreal.log"), extra_flags=tuple(flags))


def run_stationary_scenario(scenario: str):
    _init_project()
    from pilot.unreal.benchmark_v2.qualify import run, same_trajectory
    from pilot.unreal.benchmark_v2.qualify_core_v2b import target_for

    splits = ("train", "dev", "instance_test", "category_test")
    ok_cnt = 0
    replay_ok = 0
    failures = []
    with _make_world("stat-" + scenario.replace("/", "-")) as w:
        for i, seed in enumerate(SEEDS):
            split = splits[i % 4]
            asset = target_for(scenario, split, seed)
            states, actions, _ = run(w, scenario, seed, split=split, asset=asset)
            end = states[-1]
            passed = bool(end["success"] and not end["wrong_target"])
            ok_cnt += int(passed)
            if not passed and len(failures) < 5:
                failures.append({"seed": seed, "split": split, "asset": w.spec["asset"], "step": end["step"], "wt": end["wrong_target"]})
            if seed in REPLAY_SEEDS:
                rep, sent, _ = run(w, scenario, seed, split=split, asset=asset, actions=actions)
                replay_ok += int(sent == actions and same_trajectory(states, rep))
    return {
        "track": "stationary_28",
        "scenario": scenario,
        "successes": ok_cnt,
        "attempts": len(SEEDS),
        "replay_ok": replay_ok,
        "replay_attempts": len(REPLAY_SEEDS),
        "sample_failures": failures,
    }


def run_new_skill_scenario(scenario: str):
    _init_project()
    from pilot.unreal.benchmark_v2.negative_controls import NEW_CONTROLS, one
    from pilot.unreal.benchmark_v2.qualify import run, same_trajectory

    splits = ("train", "dev", "instance_test")
    ok_cnt = 0
    replay_ok = 0
    ctrl_fp = 0
    ctrl_n = 0
    failures = []
    with _make_world("new-" + scenario.replace("/", "-")) as w:
        for seed in SEEDS:
            split = splits[seed % 3]
            states, actions, _ = run(w, scenario, seed, split=split)
            end = states[-1]
            passed = bool(end["success"] and not end["wrong_target"])
            ok_cnt += int(passed)
            if not passed and len(failures) < 5:
                failures.append({"seed": seed, "split": split, "asset": w.spec["asset"], "step": end["step"], "prog": round(end.get("progress", 0.0), 2)})
            if seed in REPLAY_SEEDS:
                rep, sent, _ = run(w, scenario, seed, split=split, actions=actions)
                replay_ok += int(sent == actions and same_trajectory(states, rep))
        for ctrl in NEW_CONTROLS:
            for seed in range(65400, 65405):
                st = one(w, *scenario.split("/"), seed, ctrl, split=splits[seed % 3])
                ctrl_n += 1
                ctrl_fp += int(bool(st["success"]))
    return {
        "track": "new_skills_6",
        "scenario": scenario,
        "successes": ok_cnt,
        "attempts": len(SEEDS),
        "replay_ok": replay_ok,
        "replay_attempts": len(REPLAY_SEEDS),
        "control_fp": ctrl_fp,
        "controls_run": ctrl_n,
        "sample_failures": failures,
    }


def run_bimanual_scenario(scenario: str):
    _init_project()
    from pilot.unreal.benchmark_v2.qualify import run, same_trajectory
    from pilot.unreal.benchmark_v2.verify_bimanual_v2b import CONTROLS, control

    ok_cnt = 0
    replay_ok = 0
    ctrl_fp = 0
    ctrl_n = 0
    failures = []
    sample_actions = None
    with _make_world("bi-" + scenario.replace("/", "-")) as w:
        for seed in SEEDS:
            states, actions, _ = run(w, scenario, seed)
            if sample_actions is None:
                sample_actions = actions
            end = states[-1]
            passed = bool(end["success"] and not end["wrong_target"])
            ok_cnt += int(passed)
            if not passed and len(failures) < 5:
                failures.append({"seed": seed, "step": end["step"], "wt": end["wrong_target"]})
            if seed in REPLAY_SEEDS:
                rep, sent, _ = run(w, scenario, seed, actions=actions)
                replay_ok += int(sent == actions and same_trajectory(states, rep))
        for mode in CONTROLS:
            for seed in range(65400, 65403):
                _, pos_act, _ = run(w, scenario, seed)
                res = control(w, scenario, seed, mode, pos_act)
                ctrl_n += 1
                ctrl_fp += int(bool(res["success"]))
    return {
        "track": "bimanual_4",
        "scenario": scenario,
        "successes": ok_cnt,
        "attempts": len(SEEDS),
        "replay_ok": replay_ok,
        "replay_attempts": len(REPLAY_SEEDS),
        "control_fp": ctrl_fp,
        "controls_run": ctrl_n,
        "sample_failures": failures,
    }


def run_locomotion_scenario(scenario: str):
    _init_project()
    from pilot.unreal.benchmark_v2.qualify import run, same_trajectory

    ok_cnt = 0
    replay_ok = 0
    failures = []
    with _make_world("loco-" + scenario.replace("/", "-")) as w:
        for seed in SEEDS:
            states, actions, _ = run(w, scenario, seed)
            end = states[-1]
            passed = bool(
                end["success"]
                and not end["wrong_target"]
                and not states[0]["arrived"]
                and end["arrived"]
                and (end["base"][0] - states[0]["base"][0] >= 30.0)
            )
            ok_cnt += int(passed)
            if not passed and len(failures) < 5:
                failures.append({"seed": seed, "step": end["step"], "arrived": end.get("arrived"), "dx": round(end["base"][0] - states[0]["base"][0], 1)})
            if seed in REPLAY_SEEDS:
                rep, sent, _ = run(w, scenario, seed, actions=actions)
                replay_ok += int(sent == actions and same_trajectory(states, rep))
    return {
        "track": "locomotion_4",
        "scenario": scenario,
        "successes": ok_cnt,
        "attempts": len(SEEDS),
        "replay_ok": replay_ok,
        "replay_attempts": len(REPLAY_SEEDS),
        "sample_failures": failures,
    }


def run_multistep_scenario(scenario: str):
    _init_project()
    from pilot.unreal.benchmark_v2.multistep import MultiStep
    from pilot.unreal.benchmark_v2.verify_multistep_v2b import CONTROLS, run_episode

    rt = Path("/tmp/v3-qual") / ("ms-" + scenario.replace("/", "-"))
    rt.mkdir(parents=True, exist_ok=True)
    ok_cnt = 0
    replay_ok = 0
    ctrl_fp = 0
    ctrl_n = 0
    failures = []
    n_seeds = 25
    with MultiStep(
        render=False,
        log=str(rt / "unreal.log"),
        extra_flags=("-Multiprocess", f"-UserDir={rt}", f"-ShaderWorkingDir={rt}/shaders"),
    ) as w:
        for seed in range(n_seeds):
            row, actions = run_episode(w, scenario, seed)
            passed = bool(row["full_sequence_success"])
            ok_cnt += int(passed)
            if not passed and len(failures) < 5:
                failures.append({"seed": seed, "stage1": row.get("stage1_success"), "stage2": row.get("stage2_success")})
            if seed < 5:
                rep, _ = run_episode(w, scenario, seed, replay=actions)
                replay_ok += int(row == rep and len(actions) == rep["last_step"])
        for mode in CONTROLS:
            for seed in range(3):
                row, _ = run_episode(w, scenario, seed, mode)
                ctrl_n += 1
                ctrl_fp += int(bool(row["full_sequence_success"]))
    return {
        "track": "multistep_6",
        "scenario": scenario,
        "successes": ok_cnt,
        "attempts": n_seeds,
        "replay_ok": replay_ok,
        "replay_attempts": 5,
        "control_fp": ctrl_fp,
        "controls_run": ctrl_n,
        "sample_failures": failures,
    }


def check_vulkan_parity():
    _init_project()
    from pilot.unreal.benchmark_v2.qualify import run, same_trajectory

    cases = [
        ("floor/lift", 43),
        ("floor/insert", 64500),
        ("floor/pull_drawer", 64500),
        ("floor/bimanual_lift", 64500),
        ("highchair/lift", 64500),
        ("table/pull_drawer", 64500),
    ]
    null_traces = {}
    with _make_world("parity-null", render=False) as w:
        for sc, sd in cases:
            states, actions, _ = run(w, sc, sd)
            null_traces[(sc, sd)] = (states, actions)
    parity = []
    with _make_world("parity-vk", render=True) as w:
        for sc, sd in cases:
            states0, actions0 = null_traces[(sc, sd)]
            states1, actions1, _ = run(w, sc, sd, camera="both", actions=actions0)
            ok = actions1 == actions0 and same_trajectory(states0, states1)
            parity.append({"scenario": sc, "seed": sd, "exact_parity": ok, "success": bool(states1[-1]["success"])})
            print(f"  [vulkan-parity] {sc:22s} exact_parity={ok} success={states1[-1]['success']}", flush=True)
    return parity


def compute_sha256_manifest():
    proj = WORKTREE / "pilot/unreal"
    files = [
        "Binaries/Linux/libUnrealEditor-ChildReach.so",
        "Config/DefaultEngine.ini",
        "Content/PlayV2/floor.bin",
        "Content/PlayV2/floor_arm_skin.bin",
        "Content/PlayV2/arm_skin.bin",
        "Content/PlayV2/chair.bin",
        "Content/PlayV2/stand.bin",
        "Content/PlayV2/crawl.bin",
        "Content/Reach/seated_floor.bin",
        "Content/Reach/view_head_floor.bin",
        "Content/Reach/view_head.bin",
    ]
    out = {}
    for rel in files:
        p = proj / rel
        if p.is_file():
            with p.open("rb") as f:
                out[rel] = file_digest(f, "sha256").hexdigest()
    return out


def main():
    t0 = time.time()
    _init_project()
    from pilot.unreal.benchmark_v2.catalog import BIMANUAL_SCENARIOS, CLASSIC_SKILLS, NEW_SCENARIOS, ROUTES, SITUATIONS
    from pilot.unreal.benchmark_v2.multistep import SCENARIOS as MULTISTEP_SCENARIOS

    stationary = [f"{sit}/{sk}" for sit, (_, skills, *_) in SITUATIONS.items() for sk in skills if sk in CLASSIC_SKILLS]
    new_skills = [f"{sit}/{sk}" for sit, skills in NEW_SCENARIOS.items() for sk in skills]
    bimanual = list(BIMANUAL_SCENARIOS.keys())
    locomotion = [f"{r}/{sk}" for r in ROUTES for sk in ("reach", "lift")]
    multistep = list(MULTISTEP_SCENARIOS.keys()) if isinstance(MULTISTEP_SCENARIOS, dict) else list(MULTISTEP_SCENARIOS)

    jobs = (
        [(run_stationary_scenario, s) for s in stationary]
        + [(run_new_skill_scenario, s) for s in new_skills]
        + [(run_bimanual_scenario, s) for s in bimanual]
        + [(run_locomotion_scenario, s) for s in locomotion]
        + [(run_multistep_scenario, s) for s in multistep]
    )
    print(f"Launching {len(jobs)} scenarios across 12 parallel workers...", flush=True)
    rows = []
    with ProcessPoolExecutor(max_workers=12) as ex:
        futs = {ex.submit(fn, sc): sc for fn, sc in jobs}
        for fut in as_completed(futs):
            res = fut.result()
            rows.append(res)
            rate = 100.0 * res["successes"] / max(1, res["attempts"])
            fp = f" ctrl_fp={res['control_fp']}/{res['controls_run']}" if "control_fp" in res else ""
            print(
                f"  [{res['track']:13s}] {res['scenario']:26s} {res['successes']:3d}/{res['attempts']:<3d} ({rate:5.1f}%) "
                f"replay={res['replay_ok']}/{res['replay_attempts']}{fp}",
                flush=True,
            )

    rows.sort(key=lambda r: (r["track"], r["scenario"]))
    print("=== Checking Vulkan vs NullRHI exact physics parity ===", flush=True)
    parity = check_vulkan_parity()
    manifest = compute_sha256_manifest()

    by_track = {}
    for r in rows:
        t = by_track.setdefault(r["track"], {"scenarios": 0, "successes": 0, "attempts": 0, "replay_ok": 0, "replay_attempts": 0, "control_fp": 0, "controls_run": 0})
        t["scenarios"] += 1
        t["successes"] += r["successes"]
        t["attempts"] += r["attempts"]
        t["replay_ok"] += r["replay_ok"]
        t["replay_attempts"] += r["replay_attempts"]
        t["control_fp"] += r.get("control_fp", 0)
        t["controls_run"] += r.get("controls_run", 0)

    summary = {
        "elapsed_sec": round(time.time() - t0, 1),
        "total_scenarios": len(rows),
        "total_successes": sum(r["successes"] for r in rows),
        "total_attempts": sum(r["attempts"] for r in rows),
        "by_track": by_track,
        "vulkan_parity": parity,
        "sha256_manifest": manifest,
        "scenarios": rows,
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(
        f"ALL DONE in {summary['elapsed_sec']}s: {summary['total_successes']}/{summary['total_attempts']} "
        f"({100.0*summary['total_successes']/summary['total_attempts']:.2f}%) across {len(rows)} scenarios; "
        f"vulkan_parity={sum(p['exact_parity'] for p in parity)}/{len(parity)}",
        flush=True,
    )


if __name__ == "__main__":
    main()
