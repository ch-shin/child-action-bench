"""Reproduce Assignment 2's Della verification against the original reset audit."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import combinations
import json
import os
from pathlib import Path
import runpy
from statistics import median
import subprocess
from time import perf_counter

import numpy as np
from PIL import Image, ImageDraw

from pilot.unreal.benchmark.environment import VIEWS
from pilot.unreal.benchmark_v2 import reset_audit as audit

OUT = Path(__file__).resolve().parent
audit.OUT = OUT
ARCHIVED_AUDIT = OUT.with_name("reset_audit")
CVAR = "p.Chaos.AccelerationStructureCacheOverlappingLeaves"
DETERMINISM = "p.Chaos.Solver.Deterministic"
REGRESSION = (
    ("floor/reach", "ring_2"),
    ("floor/lift", "ring_2"),
    ("floor/push", "ring_2"),
    ("floor/open", "snackbox_2"),
    ("highchair/reach", "cup_2"),
    ("highchair/lift", "spoon_2"),
    ("highchair/push", "cup_2"),
    ("highchair/push", "spoon_2"),
    ("highchair/open", "snackbox_2"),
)
KEYS = ("head", "fixed")


def check_cvar(path, expected, variable=CVAR):
    log = path.read_text(errors="replace")
    assignments = [
        line.rsplit(":", 1)[-1].rstrip("] ")
        for line in log.splitlines()
        if f"Set CVar: [[{variable}:" in line or f"Set CVar [[{variable}:" in line
    ]
    if not assignments or assignments[-1] != str(expected):
        raise RuntimeError(f"Expected {variable}={expected} in {path}: {assignments}")
    return dict(path=str(path), cvar=variable, assignments=assignments)


def matrix(render=False):
    original_world = audit.world
    original_core = audit.core_runs
    original_bleed = audit.bleed_runs
    if render:
        # Repeat every NullRHI process history using Vulkan with observations off
        # so the matching records differ only in the selected RHI.
        def world(label, **kwargs):
            kwargs.pop("render", None)
            return original_world(f"vulkan.{label}", render=True, **kwargs)

        audit.world = world
    try:
        # Independent case groups share the allocation. Process histories stay serial.
        with ThreadPoolExecutor(max_workers=2) as workers:

            def parallel_group(run):
                group_records = {}
                future = workers.submit(run, group_records)

                def join(records):
                    result = future.result()
                    records.update(group_records)
                    return result

                return join

            audit.core_runs = parallel_group(original_core)
            audit.bleed_runs = parallel_group(original_bleed)
            result = audit.cpu_matrix(audit.read_json(audit.ARCHIVE))
    finally:
        audit.world = original_world
        audit.core_runs = original_core
        audit.bleed_runs = original_bleed
    prefix = "vulkan." if render else ""
    result["cvar"] = [
        check_cvar(OUT / "logs" / f"{prefix}{label}.log", 0)
        for label in result["processes"]
    ]
    result["metadata"] = audit.metadata()
    audit.write_json(OUT / ("vulkan_matrix.json" if render else "cpu.json"), result)
    if render:
        legacy_rgb_histories()


def timed_episode(sim, record, name, scenario, asset, seed, actions=None):
    start = perf_counter()
    states, sent, _ = audit.episode(
        sim, record, name, scenario, seed, "dev", asset, actions=actions
    )
    elapsed = perf_counter() - start
    del record["episodes"][name]
    return states, sent, dict(seconds=elapsed, **audit.outcome(states))


def regression():
    original_flags = os.environ.get("CHILD_BENCH_FLAGS", "")
    data = {"metadata": audit.metadata(), "cache_on": {}, "cache_off": {}}
    for scenario, asset in REGRESSION:
        key = f"{scenario}.{asset}"
        for mode, expected in (("cache_on", 1), ("cache_off", 0)):
            label = f"regression.{mode}.{scenario.replace('/', '_')}.{asset}"
            os.environ["CHILD_BENCH_FLAGS"] = original_flags
            if expected:
                os.environ["CHILD_BENCH_FLAGS"] += (
                    f" '-ini:Engine:[ConsoleVariables]:{CVAR}=1,"
                    f"[ConsoleVariables]:{DETERMINISM}=-1'"
                )
            rows = []
            with audit.world(label) as (sim, rec):
                # Prime process startup outside the episode timer.
                sim.reset(scenario, 64499, "none", split="dev", asset=asset)
                evidence = check_cvar(sim.log, expected)
                evidence["determinism"] = check_cvar(
                    sim.log, -1 if expected else 1, DETERMINISM
                )
                for seed in range(64500, 64510):
                    original, actions, timing = timed_episode(
                        sim, rec, "expert", scenario, asset, seed
                    )
                    replay, _, replay_timing = timed_episode(
                        sim, rec, "replay", scenario, asset, seed, actions
                    )
                    rows.append(
                        {
                            "seed": seed,
                            "expert": timing,
                            "replay": replay_timing,
                            "comparison": audit.compare(original, replay),
                        }
                    )
            data[mode][key] = {
                "cvar": evidence,
                "expert_successes": sum(row["expert"]["success"] for row in rows),
                "replay_passes": sum(
                    row["comparison"]["same_trajectory"] for row in rows
                ),
                "median_expert_seconds": median(
                    row["expert"]["seconds"] for row in rows
                ),
                "median_replay_seconds": median(
                    row["replay"]["seconds"] for row in rows
                ),
                "median_replay_ms_per_decision": median(
                    1000 * row["replay"]["seconds"] / row["replay"]["decisions"]
                    for row in rows
                ),
                "episodes": rows,
            }
            print(
                f"{key} {mode}: {data[mode][key]['expert_successes']}/10 expert, "
                f"{data[mode][key]['replay_passes']}/10 replay",
                flush=True,
            )
            audit.write_json(OUT / "stationary_regression.json", data)


class RGBWorld(audit.AuditWorld):
    def __init__(self, **kwargs):
        self.exchanges = []
        super().__init__(**kwargs)

    def _exchange(self, command):
        obs = super()._exchange(command)
        self.exchanges.append(
            (command if not command.startswith("{") else "reset", dict(self.audit), obs)
        )
        return obs


def physics(status):
    return {key: value for key, value in status.items() if key != "views"}


def rgb_metrics(frame):
    return {
        "sha256": sha256(frame.tobytes()).hexdigest(),
        "min": int(frame.min()),
        "max": int(frame.max()),
        "standard_deviation": float(frame.std()),
        "nonblack_fraction": float(np.any(frame > 0, axis=2).mean()),
        "near_black_fraction": float(np.all(frame <= 5, axis=2).mean()),
    }


def warmup_checks():
    original = audit.AuditWorld
    audit.AuditWorld = RGBWorld
    results = {}
    sheet = Image.new("RGB", (768, 3 * 312), (22, 26, 30))
    draw = ImageDraw.Draw(sheet)
    try:
        for index, (room, finish) in enumerate(
            (("everyday", "familiar"), ("plain", "neutral"), ("playroom", "familiar"))
        ):
            label = f"warmup.{room}"
            cases = {}
            for bypass in (False, True):
                with audit.world(
                    label + (".control" if bypass else ""),
                    render=True,
                    single_reset=bypass,
                    body_review=True,
                ) as (sim, _):
                    kwargs = dict(room=room, finish=finish, split="dev", asset="ring_2")
                    obs = sim.reset("floor/push", 64000, "both", **kwargs)
                    exchanges = sim.exchanges.copy()
                    after_reset = dict(sim.audit)
                    if not bypass:
                        assert [entry[0] for entry in exchanges] == [
                            "reset",
                            f"view {room} {finish} 3",
                        ]
                        assert physics(exchanges[0][1]) == physics(exchanges[1][1])
                        assert after_reset["tick"] == 0
                        assert all(obs[key] is exchanges[1][2][key] for key in KEYS)
                        frames = {key: rgb_metrics(obs[key]) for key in KEYS}
                        assert all(
                            metric["standard_deviation"] > 10
                            and metric["nonblack_fraction"] > 0.75
                            for metric in frames.values()
                        ), frames
                        sheet.paste(audit.pair(obs), (0, index * 312 + 24))
                        draw.text(
                            (8, index * 312 + 5),
                            f"{room} / {finish}   |   first returned RGB   |   tick 0",
                            fill="white",
                        )
                    else:
                        assert [entry[0] for entry in exchanges] == ["reset"]
                    steps = [after_reset]
                    action = [0.7, 0, 0, 0, 0, 0, 1]
                    for _ in range(5):
                        sim.step(action)
                        steps.append(dict(sim.audit))
                    if not bypass:
                        expected = physics(sim.audit)
                        masks = {}
                        for camera in ("none", "head", "fixed", "both"):
                            viewed = sim.observe(room, finish, camera)
                            keys = [key for key in KEYS if key in viewed]
                            mask = sim.audit["views"]
                            assert mask == VIEWS[camera]
                            assert keys == [
                                key for bit, key in enumerate(KEYS) if mask & 1 << bit
                            ]
                            assert physics(sim.audit) == expected
                            masks[camera] = dict(
                                mask=mask, tick=sim.audit["tick"], rgb_keys=keys
                            )
                    for _ in range(5):
                        sim.step(action)
                        steps.append(dict(sim.audit))
                    if not bypass:
                        count = len(sim.exchanges)
                        sim.reset("floor/push", 64000, "both", **kwargs)
                        assert [entry[0] for entry in sim.exchanges[count:]] == [
                            "reset"
                        ]
                    cases[bypass] = steps
            matches = [physics(s) for s in cases[False]] == [
                physics(s) for s in cases[True]
            ]
            assert matches
            results[room] = {
                "initial_commands": ["reset", f"view {room} {finish} 3"],
                "initial_tick_before_and_after_view": [0, 0],
                "initial_physics_exact": True,
                "later_primary_room_view_masks": masks,
                "following_trajectory_exact_against_no_view_control": matches,
                "subsequent_rgb_reset_commands": ["reset"],
                "returned_rgb": frames,
            }
    finally:
        audit.AuditWorld = original
    sheet.save(OUT / "first_rgb_rooms.jpg", quality=95)
    return results


def encode(frames):
    left, right = (frames[name] for name in ("B_cold_single", "B_gallery"))
    assert len(left[2]) == len(right[2])
    sheets = [
        audit.comparison_frame(
            Image.fromarray(cold),
            Image.fromarray(gallery),
            "Single-reset Vulkan cold start",
            "Vulkan gallery sequence",
            left[0][idx],
            right[0][idx],
        )
        for idx, (cold, gallery) in enumerate(zip(left[2], right[2], strict=True))
    ]
    width, height = sheets[0].size
    ffmpeg = os.environ["FFMPEG"]
    target = OUT / "floor_push_cold_vs_seq_fixed.mp4"
    temporary = target.with_suffix(".partial.mp4")
    subprocess.run(
        [
            ffmpeg,
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{width}x{height}",
            "-r",
            "10",
            "-i",
            "pipe:0",
            "-c:v",
            "libx264",
            "-threads",
            "2",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(temporary),
        ],
        input=b"".join(frame.tobytes() for frame in sheets),
        check=True,
    )
    temporary.replace(target)
    first_hit = next(index for index, sample in enumerate(left[0]) if sample["hits"])
    moments = {"reset": 0, "first_contact": first_hit, "terminal": len(sheets) - 1}
    sheet = Image.new("RGB", (width, height * len(moments)))
    for row, index in enumerate(moments.values()):
        sheet.paste(sheets[index], (0, height * row))
    sheet.save(OUT / "floor_push_visual_review.jpg", quality=95)
    diff = np.abs(left[2].astype("int16") - right[2])
    return {
        "path": str(target),
        "ffmpeg": ffmpeg,
        "encoder": "libx264",
        "fps": 10,
        "resolution": list(sheets[0].size),
        "frames": len(sheets),
        "sha256": audit.file_sha(target),
        "frame_indices": moments,
        "per_view_max_rgb_delta": {
            "head": int(diff[:, :, :384].max()),
            "body": int(diff[:, :, 384:].max()),
        },
        "mean_absolute_rgb_delta": float(diff.mean()),
    }


def render():
    result, frames = audit.render_matrix(audit.read_json(audit.ARCHIVE))
    result["metadata"] = audit.metadata()
    result["gpu"] = subprocess.check_output(
        ["nvidia-smi", "--query-gpu=name,driver_version,pci.bus_id", "--format=csv"],
        text=True,
    ).strip()
    result["cvar"] = [
        check_cvar(OUT / "logs" / f"{label}.log", 0) for label in result["processes"]
    ]
    result["visual"] = encode(frames)
    audit.write_json(OUT / "render.json", result)
    audit.write_json(OUT / "warmup.json", warmup_checks())


class LegacyRGBWorld(audit.AuditWorld):
    def reset(self, scenario_id, seed, camera="head", **kwargs):
        if camera != "none" and not self._warm_rgb:
            self._warm_rgb = True
            super().reset(scenario_id, seed, camera, **kwargs)
        return super().reset(scenario_id, seed, camera, **kwargs)


def legacy_rgb_histories():
    archive = audit.read_json(audit.ARCHIVE)
    gallery = [audit.saved_episode(f"floor/{skill}") for skill in ("reach", "lift")]
    original = audit.AuditWorld
    audit.AuditWorld = LegacyRGBWorld
    records = {}
    try:
        for label, history in (("cold", ()), ("gallery", gallery)):
            audit.matrix_run(
                records,
                f"legacy.{label}",
                archive,
                predecessors=history,
                render=True,
                body_review=True,
            )
    finally:
        audit.AuditWorld = original
    for label, record in records.items():
        assert len(next(iter(record["episodes"].values()))["reset_exchanges"]) == 2
        check_cvar(OUT / "logs" / f"{label}.log", 0)
    audit.write_json(OUT / "legacy_vulkan.json", records)


def native_targets(path):
    samples = {}
    with path.open() as stream:
        for line in stream:
            row = json.loads(line)
            if row["tag"] == "error":
                raise RuntimeError(row)
            number, tick = row["episode"], row["tick"]
            if number % 2 or number == 0 or tick < 0:
                continue
            if row["tag"] == "post_physics":
                entry = {"decision": row["decision"]}
                bodies = {key: row[key] for key in ("object", "foil", "palm")}
                bodies.update({f"finger_{i}": b for i, b in enumerate(row["fingers"])})
                for key, body in bodies.items():
                    entry[f"{key}_position_cm"] = body["position"]
                    entry[f"{key}_quaternion"] = body["rotation"]
                for key in ("object", "foil"):
                    velocity = bodies[key]["gt_velocities"]
                    entry[f"{key}_linear_velocity_cm_s"] = velocity[:3]
                    entry[f"{key}_angular_velocity_rad_s"] = velocity[3:]
                entry.update(contact_tick=row["contact_tick"], hits=row["hits"])
                samples.setdefault(number, {})[tick] = entry
            elif row["tag"] == "post_measure":
                assert tick == row["step"]
                samples[number][tick].update(
                    {
                        key: row[key]
                        for key in (
                            "contact_tick",
                            "hits",
                            "dwell",
                            "progress",
                            "success",
                            "wrong_target",
                        )
                    }
                )
    for number, ticks in samples.items():
        assert set(ticks) == set(range(max(ticks) + 1)), (path, number)
        assert all("success" in ticks[tick] for tick in ticks if tick > 0)
    return samples


def compare_native(left, right):
    first = None
    max_delta = {}
    for tick in sorted(left.keys() | right.keys()):
        a, b = left.get(tick), right.get(tick)
        if a is None or b is None:
            first = first or {"tick": tick, "missing_sample": True}
            continue
        for key in a:
            delta = float(np.max(np.abs(np.asarray(a[key]) - b[key])))
            max_delta[key] = max(max_delta.get(key, 0), delta)
            if a[key] != b[key] and first is None:
                first = {"tick": tick, "field": key, "left": a[key], "right": b[key]}
    return {
        "exact": first is None,
        "ticks": [len(left), len(right)],
        "first_difference": first,
        "max_absolute_delta_by_field": max_delta,
    }


def native():
    # Reuse Task 1's read-only GDB probe against the identical ChildReach module.
    probe = OUT / "native_gdb.py"
    if not probe.exists():
        probe.symlink_to(Path("..") / ARCHIVED_AUDIT.name / probe.name)
    debugger = runpy.run_path(str(ARCHIVED_AUDIT / "native_trace.py"))["debugger"]
    os.environ["RESET_AUDIT_TICK_ONLY"] = "1"
    matrix = audit.read_json(OUT / "cpu.json")["processes"]
    result = {}
    for scenario, asset in (("floor/push", "ring_2"), ("highchair/push", "cup_2")):
        key = f"bleed.{scenario.replace('/', '_')}.{asset}"
        cases = {}
        evidence = {}
        for policy in ("expert", "zero", "abba"):
            label = f"native.{key}.{policy}"
            source = matrix[f"{key}.{policy}"]["episodes"]
            with audit.world(label) as (sim, rec), debugger(sim, label):
                for name, previous in source.items():
                    seed = 64501 if name.startswith("k+1") else 64500
                    states, _, _ = audit.episode(
                        sim,
                        rec,
                        name,
                        scenario,
                        seed,
                        "dev",
                        asset,
                        actions=previous["actions"],
                    )
                    assert states == previous["states"], (label, name)
            path = OUT / f"{label}.jsonl"
            traces = native_targets(path)
            assert len(traces) == len(source) // 2
            for number, name in enumerate(source, 1):
                if name.startswith("k+1"):
                    assert max(traces[number]) == source[name]["states"][-1]["tick"]
                    cases[policy if policy != "abba" else name] = traces[number]
            evidence[policy] = {
                "trace": str(path),
                "exact_socket_match": True,
                "host": rec["host"],
                "slurm_job_id": os.environ.get("SLURM_JOB_ID"),
                "cvar": check_cvar(sim.log, 0),
            }
        persistent = [name for name in cases if name.startswith("k+1")]
        result[key] = {
            "trace_evidence": evidence,
            "fresh": compare_native(cases["expert"], cases["zero"]),
            "persistent": {
                f"{a} vs {b}": compare_native(cases[a], cases[b])
                for a, b in combinations(persistent, 2)
            },
        }
        audit.write_json(OUT / "native_bleed.json", result)


def target(record):
    return record["episodes"]["target"]["states"]


def hashes(path):
    return dict(line.split("  ", 1)[::-1] for line in path.read_text().splitlines())


def engine_inventory_without_ubt_directory(path):
    digest = sha256()
    with path.open("rb") as stream:
        for row in stream:
            if row.split(b"\t", 5)[4] != b"./Engine/Intermediate/UbtRuns":
                digest.update(row)
    return digest.hexdigest()


def integrity():
    project_before = hashes(OUT / "project.before.sha256")
    project_after = hashes(OUT / "project.after.sha256")
    manifests = {}
    for name, extension in (
        ("baseline", "sha256"),
        ("engine", "inventory"),
        ("engine-chaos", "sha256"),
    ):
        manifests[name] = {
            side: audit.file_sha(OUT / f"{name}.{side}.{extension}")
            for side in ("before", "after")
        }
        manifests[name]["identical"] = (
            manifests[name]["before"] == manifests[name]["after"]
        )
    engine_inventory = {
        side: engine_inventory_without_ubt_directory(OUT / f"engine.{side}.inventory")
        for side in ("before", "after")
    }
    return {
        "project_sha256": {
            str(Path(path).resolve()): dict(before=digest, after=project_after[path])
            for path, digest in project_before.items()
        },
        "manifest_sha256": manifests,
        "engine_inventory_excluding_ubt_directory_metadata": engine_inventory,
        "engine_inventory_identical_excluding_ubt_directory_metadata": (
            engine_inventory["before"] == engine_inventory["after"]
        ),
        "ubt_directory_unchanged_during_final_runs": (
            (OUT / "ubt_directory_restart.stat").read_text()
            == (OUT / "ubt_directory_after.stat").read_text()
        ),
        "engine_startup_side_effect": (
            "Initial launches triggered stock SDK discovery. UnrealBuildTool created and removed temporary markers in "
            "Engine/Intermediate/UbtRuns, changing that directory's timestamps. The final verification used "
            "UE_SKIP_UBT_SDK_SETUP=1. The full path inventory and Chaos hashes verify all installed files retained their "
            "original metadata and checked contents."
        ),
        "engine_binary_sha256": {
            path: {
                side: hashes(OUT / f"engine-chaos.{side}.sha256")[path]
                for side in ("before", "after")
            }
            for path in (
                "Engine/Binaries/Linux/UnrealEditor",
                "Engine/Binaries/Linux/libUnrealEditor-Chaos.so",
            )
        },
    }


def backend_comparison(cpu, gpu):
    assert cpu.keys() == gpu.keys()
    comparisons = {}
    for label, run in cpu.items():
        null, vulkan = run["episodes"], gpu[label]["episodes"]
        assert null.keys() == vulkan.keys()
        for name, episode in null.items():
            a, b = episode["states"], vulkan[name]["states"]
            comparisons[f"{label}:{name}"] = {
                "exact_physics_telemetry": [physics(s) for s in a]
                == [physics(s) for s in b],
                "exact_actions": episode["actions"] == vulkan[name]["actions"],
                "observations": [len(a), len(b)],
            }
    return comparisons


def timing_summary(regression):
    totals = {}
    for mode in ("cache_on", "cache_off"):
        rows = [row for pair in regression[mode].values() for row in pair["episodes"]]
        totals[mode] = {
            "expert_successes": sum(row["expert"]["success"] for row in rows),
            "replay_passes": sum(row["comparison"]["same_trajectory"] for row in rows),
            "attempts": len(rows),
            "median_expert_seconds": median(row["expert"]["seconds"] for row in rows),
            "median_replay_seconds": median(row["replay"]["seconds"] for row in rows),
            "median_replay_ms_per_decision": median(
                1000 * row["replay"]["seconds"] / row["replay"]["decisions"]
                for row in rows
            ),
        }
    totals["cache_off_percent_change"] = {
        metric: 100 * (totals["cache_off"][metric] / totals["cache_on"][metric] - 1)
        for metric in (
            "median_expert_seconds",
            "median_replay_seconds",
            "median_replay_ms_per_decision",
        )
    }
    return totals


def report():
    archive = audit.read_json(audit.ARCHIVE)
    baseline = audit.read_json(ARCHIVED_AUDIT / "report.json")
    cpu = audit.read_json(OUT / "cpu.json")
    vulkan = audit.read_json(OUT / "vulkan_matrix.json")
    render = audit.read_json(OUT / "render.json")
    legacy = audit.read_json(OUT / "legacy_vulkan.json")
    warmup = audit.read_json(OUT / "warmup.json")
    traces = audit.read_json(OUT / "native_bleed.json")
    regression = audit.read_json(OUT / "stationary_regression.json")
    cache_only = audit.read_json(OUT / "cache_only/cpu.json")
    stock_probes = {
        path.stem.removeprefix("stock."): audit.read_json(path)
        for path in sorted(OUT.glob("stock.*.json"))
    }
    sha = cpu["metadata"]["sha256"]
    assert all(
        part["metadata"]["sha256"] == sha for part in (vulkan, render, regression)
    )
    rig_sha = baseline["cpu_metadata"]["rig_sha256"]
    assert all(
        part["metadata"]["rig_sha256"] == rig_sha
        for part in (cpu, vulkan, render, regression)
    )

    labels = [f"A{i}" for i in range(5)] + [
        "C",
        "D",
        "E",
        "D_reset_only",
        "E_reset_only",
    ]
    targets = {name: target(cpu["processes"][name]) for name in labels}
    targets.update(
        {name: target(record) for name, record in render["processes"].items()}
    )
    assert len(targets) == 13
    pairwise = {
        f"{a} vs {b}": audit.compare(targets[a], targets[b])
        for a, b in combinations(targets, 2)
    }
    against_archive = {
        name: audit.compare(archive["states"], states)
        for name, states in targets.items()
    }
    legacy_comparisons = {
        name: audit.compare(archive["states"], target(record))
        for name, record in legacy.items()
    }
    parity = backend_comparison(cpu["processes"], vulkan["processes"])
    rendered_parity = {
        f"A0 vs {name}": [physics(s) for s in targets["A0"]]
        == [physics(s) for s in targets[name]]
        for name in render["processes"]
    }
    bleed = list(cpu["cross_policy_bleed"].values()) + list(
        vulkan["cross_policy_bleed"].values()
    )
    core = list(cpu["core_replays"].values()) + list(vulkan["core_replays"].values())
    regression_totals = timing_summary(regression)
    video = render["visual"]
    video_decode = OUT / "video_decode.log"
    gate = {
        "a_floor_push": all(
            c["exactly_equal_in_audited_fields"] and c["same_trajectory"]
            for c in (
                *pairwise.values(),
                *against_archive.values(),
                *legacy_comparisons.values(),
            )
        )
        and all(
            c["run_outcome"]["contact_tick"] == 42
            and c["run_outcome"]["success"]
            and not c["run_outcome"]["timeout"]
            and not c["run_outcome"]["wrong_target"]
            for c in against_archive.values()
        ),
        "b_six_core_pairs": len(core) == 12
        and all(
            c[mode]["same_trajectory"]
            for c in core
            for mode in ("immediate", "fresh", "after_highchair_open")
        ),
        "c_cross_policy_bleed": len(bleed) == 4
        and all(
            comp["same_trajectory"] and comp["exactly_equal_in_audited_fields"]
            for scenario in bleed
            for comp in (
                scenario["paired_fresh_processes"],
                *scenario["single_persistent_process_all_pairs"].values(),
            )
        )
        and len(traces) == 2
        and all(
            comp["exact"]
            for case in traces.values()
            for comp in (case["fresh"], *case["persistent"].values())
        ),
        "d_stationary_core_regression": regression_totals["cache_off"]["replay_passes"]
        == 90,
        "e_a100_visual": video["frames"] == 42
        and "NVIDIA A100" in render["gpu"]
        and audit.file_sha(Path(video["path"])) == video["sha256"]
        and "frame=   42" in video_decode.read_text(),
        "rgb_warmup": set(warmup) == {"everyday", "plain", "playroom"}
        and all(
            row["initial_physics_exact"]
            and row["following_trajectory_exact_against_no_view_control"]
            for row in warmup.values()
        ),
        "exact_vulkan_nullrhi_parity": all(rendered_parity.values())
        and all(
            row["exact_physics_telemetry"] and row["exact_actions"]
            for row in parity.values()
        ),
    }
    file_integrity = integrity()
    file_integrity["rig_sha256_matches_baseline"] = rig_sha
    gate["engine_files_and_pre_fix_artifacts_unchanged"] = all(
        (
            file_integrity[
                "engine_inventory_identical_excluding_ubt_directory_metadata"
            ],
            file_integrity["ubt_directory_unchanged_during_final_runs"],
            file_integrity["manifest_sha256"]["baseline"]["identical"],
            file_integrity["manifest_sha256"]["engine-chaos"]["identical"],
        )
    )
    run_cvars = [
        *cpu["cvar"],
        *vulkan["cvar"],
        *render["cvar"],
        *(
            pair["cvar"]
            for mode in ("cache_on", "cache_off")
            for pair in regression[mode].values()
        ),
        *(
            evidence["cvar"]
            for scenario in traces.values()
            for evidence in scenario["trace_evidence"].values()
        ),
        *(check_cvar(OUT / "logs" / f"{name}.log", 0) for name in legacy),
        *(
            check_cvar(OUT / "logs" / f"warmup.{room}{suffix}.log", 0)
            for room in warmup
            for suffix in ("", ".control")
        ),
    ]
    gate["stock_sdk_discovery_skipped_in_final_runs"] = all(
        "Launching UnrealBuildTool"
        not in Path(entry["path"]).read_text(errors="replace")
        for entry in run_cvars
    )
    determinism_evidence = [
        check_cvar(
            Path(entry["path"]),
            -1 if entry["assignments"][-1] == "1" else 1,
            DETERMINISM,
        )
        for entry in run_cvars
    ]
    audit.write_json(
        OUT / "report.json",
        {
            "passed": all(gate.values()),
            "gates": gate,
            "fix": {
                "settings": {
                    CVAR: {"before": 1, "after": 0},
                    DETERMINISM: {"before": -1, "after": 1},
                },
                "mechanism": "Skip dynamic-leaf overlap caching at solver startup and use regular tree traversal. Enable deterministic constraint ordering for the remaining book-lift replay mismatch.",
                "python": "Send one reset, then prime the first RGB observation using view at the same tick.",
                "native_rebuild": False,
                "lambda_spend_usd": 0,
                "startup_determinism_cvar_evidence": determinism_evidence,
            },
            "integrity": file_integrity,
            "stock_trials": {
                "cache_off_only_core_replays": cache_only["core_replays"],
                "cache_off_only_report_data": str(OUT / "cache_only/cpu.json"),
                "stock_ordering_probes": stock_probes,
            },
            "artifacts": {
                key: str(OUT / key)
                for key in (
                    "cpu.json",
                    "vulkan_matrix.json",
                    "render.json",
                    "legacy_vulkan.json",
                    "warmup.json",
                    "native_bleed.json",
                    "stationary_regression.json",
                    "first_rgb_rooms.jpg",
                    "floor_push_visual_review.jpg",
                    "video_decode.log",
                    "artifact_paths.txt",
                )
            },
            "floor_push": {
                "archive_path": str(audit.ARCHIVE),
                "config": archive["config"],
                "archive_outcome": audit.outcome(archive["states"]),
                "pre_fix_outcomes": {
                    key: value["against_archive"]["run_outcome"]
                    for key, value in baseline["floor_push"]["comparisons"].items()
                },
                "condition_count": len(targets),
                "pairwise_comparisons": pairwise,
                "against_archive": against_archive,
                "supplemental_legacy_double_reset_histories": legacy_comparisons,
            },
            "backend_parity": {
                "method": "Exact equality of every socket physics field, with camera mask excluded, at reset and each action observation.",
                "rendered_against_nullrhi_A0": rendered_parity,
                "mirrored_episode_count": len(parity),
                "mirrored_episode_comparisons": parity,
            },
            "core_replays": {
                "pre_fix": baseline["core_replays"],
                "nullrhi": cpu["core_replays"],
                "vulkan": vulkan["core_replays"],
            },
            "cross_policy_bleed": {
                "nullrhi": cpu["cross_policy_bleed"],
                "vulkan": vulkan["cross_policy_bleed"],
                "nullrhi_native_tick_by_tick": traces,
            },
            "stationary_core_v2a": {
                "seeds": list(range(64500, 64510)),
                "method": "Ran the original engine defaults (cache on, solver determinism from config) and the final project settings (cache off, solver determinism on) for each scenario–asset pair on one Della node. Each fresh process received one untimed reset before timing the expert and immediate recorded-action replay for each seed.",
                "totals": regression_totals,
                "per_asset": regression,
            },
            "rgb_warmup": warmup,
            "visual": dict(
                video,
                gpu=render["gpu"],
                decoded_frames=42,
                visual_review="Both arms contact the ring and move it into the goal in the head and body views. Reviewed reset, contact and success frames and the six first RGB room views.",
            ),
            "della": {
                key: part["metadata"]
                for key, part in (
                    ("nullrhi", cpu),
                    ("vulkan", vulkan),
                    ("render", render),
                    ("regression", regression),
                )
            },
        },
    )


def main():
    os.environ["UE_SKIP_UBT_SDK_SETUP"] = "1"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "phase",
        choices=("cpu", "vulkan-matrix", "regression", "render", "native", "report"),
    )
    phase = parser.parse_args().phase
    if phase == "regression":
        regression()
    elif phase == "render":
        render()
    elif phase == "native":
        native()
    elif phase == "report":
        report()
    else:
        matrix(render=phase == "vulkan-matrix")


if __name__ == "__main__":
    main()
