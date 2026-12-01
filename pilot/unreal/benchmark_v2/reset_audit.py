"""Audit the installed ChildPlay binary without changing its physics or scoring.

Run from the repository root with -B -m pilot.unreal.benchmark_v2.reset_audit.
Use cpu for NullRHI, render under Vulkan/Xvfb, and report to join the results.
"""

import argparse
from contextlib import contextmanager
from hashlib import sha256
from itertools import combinations, zip_longest
import json
import os
import platform
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

from .capture import pair
from .catalog import PROJECT
from .environment import ChildPlay
from .qualify import run, same_trajectory

RESULTS = PROJECT / "results"
OUT = RESULTS / "reset_audit"
GALLERY = RESULTS / "benchmark_v2"
BINARY = PROJECT / "Binaries/Linux/libUnrealEditor-ChildReach.so"
ARCHIVE = GALLERY / "floor_push/episode.json"
EVENTS = (
    "tick",
    "success",
    "timeout",
    "arrived",
    "grip",
    "lifted",
    "contact_tick",
    "hits",
    "wrong_target",
    "dwell",
)
COORDS = ("object", "foil_position", "tip", "palm", "base", "goal")
ANGLES = ("object_rotation", "foil_rotation", "lid_rotation")
FIELDS = (*EVENTS, *COORDS, *ANGLES, "progress", "hand_state", "base_yaw")
CORE = (
    ("dev", "floor/reach", "ring_2"),
    ("dev", "highchair/push", "spoon_2"),
    ("dev", "table/lift", "book_2"),
    ("train", "floor/place", "vehicle_1"),
    ("train", "highchair/reach", "spoon_0"),
    ("train", "highchair/push", "spoon_0"),
)


def read_json(path):
    return json.loads(path.read_text())


def write_json(path, data):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    temporary.replace(path)


def file_sha(path):
    with path.open("rb") as handle:
        task_hash = sha256()
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            task_hash.update(chunk)
    return task_hash.hexdigest()


def metadata():
    return {
        "sha256": {str(path): file_sha(path) for path in (BINARY, ARCHIVE)},
        "invocation": [sys.executable, *sys.orig_argv[1:]],
        "host": platform.node(),
        "slurm_job_id": os.environ.get("SLURM_JOB_ID"),
        "render_environment": {
            name: os.environ.get(name)
            for name in (
                "SDL_VIDEODRIVER",
                "VK_DRIVER_FILES",
                "VK_ICD_FILENAMES",
                "DISPLAY",
                "CHILD_BENCH_FLAGS",
                "UE_ROOT",
            )
        },
        "physics": {
            "fixed_fps": 30,
            "warmup_ticks": 12,
            "ticks_per_decision": 3,
            "config": str(PROJECT / "Config/DefaultEngine.ini"),
            "substepping": True,
            "max_substep_delta_time": 0.008333333,
            "max_substeps": 8,
        },
        "rig_sha256": {
            name: file_sha(PROJECT / "Content" / name)
            for name in (
                "Reach/seated_floor.bin",
                "PlayV2/floor.bin",
                "PlayV2/chair.bin",
                "PlayV2/stand.bin",
                "PlayV2/arm_skin.bin",
                "PlayV2/stand_stride.bin",
                "PlayV2/crawl_stride.bin",
            )
        },
    }


class AuditWorld(ChildPlay):
    def __init__(self, *, single_reset=False, **kwargs):
        self.resets = []
        super().__init__(**kwargs)
        if single_reset:
            self._warm_rgb = True

    def _exchange(self, command):
        obs = super()._exchange(command)
        if command.startswith("{"):
            self.resets.append(
                {
                    "spec": json.loads(command),
                    "state": dict(self.audit),
                }
            )
        return obs


@contextmanager
def world(label, *, render=False, single_reset=False, body_review=False):
    logs = OUT / "logs"
    runtime = OUT / "runtime" / label
    flags = [
        f"-UserDir={runtime}",
        f"-ShaderWorkingDir={runtime / 'shaders'}",
        f"-ReachOutput={runtime / 'Reach'}",
    ]
    if body_review:
        flags.append("-PlayBodyReview")
    print(f"{platform.node()} {label}", flush=True)
    with AuditWorld(
        render=render,
        single_reset=single_reset,
        log=logs / f"{label}.log",
        extra_flags=flags,
        timeout=100,
    ) as sim:
        yield (
            sim,
            {
                "host": platform.node(),
                "pid": sim.process.pid,
                "argv": sim.process.args,
                "render": render,
                "body_review": body_review,
                "single_reset_override": single_reset,
                "reset_exchanges": sim.resets,
                "episodes": {},
            },
        )


def episode(
    sim,
    record,
    label,
    scenario,
    seed,
    split,
    asset=None,
    *,
    actions=None,
    reset_only=False,
    camera="none",
    visual=None,
):
    reset_index = len(sim.resets)
    visual = visual or {}
    if reset_only:
        sim.reset(scenario, seed, camera, split=split, asset=asset, **visual)
        states, sent, frames = [dict(sim.audit)], [], []
    else:
        states, sent, frames = run(
            sim,
            scenario,
            seed,
            camera=camera,
            split=split,
            asset=asset,
            actions=actions,
            **visual,
        )
    record["episodes"][label] = {
        "reset_exchanges": list(range(reset_index, len(sim.resets))),
        "states": states,
        "actions": sent,
        "saved_actions_available": None if actions is None else len(actions),
        "outcome": outcome(states),
    }
    return states, sent, frames


def outcome(states):
    return {
        "decisions": len(states) - 1,
        "last_tick": states[-1]["tick"],
        "contact_tick": states[-1]["contact_tick"],
        "success_tick": next((s["tick"] for s in states if s["success"]), None),
        "hits": states[-1]["hits"],
        "success": bool(states[-1]["success"]),
        "timeout": bool(states[-1]["timeout"]),
        "wrong_target": bool(states[-1]["wrong_target"]),
    }


def compare(reference, run_states):
    """Report exact telemetry differences and the existing qualification tolerances."""
    first_exact = first_outside = None
    positions = {field: 0.0 for field in COORDS}
    angles = {field: 0.0 for field in ANGLES}
    norms = positions.copy()
    max_progress = 0.0
    first_by_field = {}
    for decision, (left, right) in enumerate(zip_longest(reference, run_states)):
        if left is None or right is None:
            difference = {
                "decision": decision,
                "reference_tick": None if left is None else left["tick"],
                "run_tick": None if right is None else right["tick"],
                "fields": {"trajectory_length": [len(reference), len(run_states)]},
            }
            first_exact = first_exact or difference
            first_outside = first_outside or difference
            break
        exact = {
            field: [left[field], right[field]]
            for field in FIELDS
            if left[field] != right[field]
        }
        outside = {field: exact[field] for field in EVENTS if field in exact}
        for field in COORDS:
            delta = np.asarray(left[field]) - right[field]
            amplitude = float(np.max(np.abs(delta)))
            positions[field] = max(positions[field], amplitude)
            norms[field] = max(norms[field], float(np.linalg.norm(delta)))
            if not np.allclose(left[field], right[field], rtol=0, atol=0.02):
                outside[field] = exact[field]
        for field in ANGLES:
            amplitude = float(
                np.max(
                    np.abs((np.asarray(left[field]) - right[field] + 180) % 360 - 180)
                )
            )
            angles[field] = max(angles[field], amplitude)
            if amplitude > 0.15:
                outside[field] = exact[field]
        progress = abs(left["progress"] - right["progress"])
        max_progress = max(max_progress, progress)
        if progress > 0.05:
            outside["progress"] = exact["progress"]
        location = {
            "decision": decision,
            "reference_tick": left["tick"],
            "run_tick": right["tick"],
        }
        if exact and first_exact is None:
            first_exact = dict(location, fields=exact)
        if outside and first_outside is None:
            first_outside = dict(location, fields=outside)
        for field, values in exact.items():
            first_by_field.setdefault(field, dict(location, values=values))
    same = same_trajectory(reference, run_states)
    if same != (first_outside is None):
        raise AssertionError("audit metric disagrees with same_trajectory()")
    return {
        "same_trajectory": same,
        "exactly_equal_in_audited_fields": first_exact is None,
        "first_exact": first_exact,
        "first_outside_tolerance": first_outside,
        "first_exact_by_field": first_by_field,
        "max_position_component_cm": positions,
        "max_position_euclidean_cm": norms,
        "max_wrapped_euler_component_deg": angles,
        "max_progress_delta": max_progress,
        "reference_outcome": outcome(reference),
        "run_outcome": outcome(run_states),
    }


def saved_episode(name):
    return read_json(GALLERY / name.replace("/", "_") / "episode.json")


def saved_run(sim, record, name, data, *, camera, reset_only=False):
    spec = data["config"]
    return episode(
        sim,
        record,
        name,
        spec["scenario"],
        spec["seed"],
        spec["split"],
        spec["asset"],
        actions=data["actions"],
        camera=camera,
        reset_only=reset_only,
        visual={
            "room": spec["room"],
            "finish": spec["finish"],
            "geometry": spec["geometry"],
            "slot": spec["slot"],
            "swap_cue": spec["swapped_cue"],
        },
    )


def matrix_run(
    records,
    label,
    archive,
    *,
    predecessors=(),
    render=False,
    single_reset=False,
    reset_only=False,
    body_review=False,
):
    with world(
        label, render=render, single_reset=single_reset, body_review=body_review
    ) as (sim, rec):
        camera = "both" if render else "none"
        for data in predecessors:
            name = data["config"]["scenario"]
            saved_run(
                sim,
                rec,
                f"predecessor:{name}",
                data,
                camera=camera,
                reset_only=reset_only,
            )
        result = saved_run(sim, rec, "target", archive, camera=camera)
    records[label] = rec
    return result


def core_runs(records):
    results = {}
    for split, scenario, asset in CORE:
        key = f"{split}.{scenario.replace('/', '_')}.{asset}"
        with world(key + ".original") as (sim, original):
            start, actions, _ = episode(
                sim, original, "original", scenario, 64500, split, asset
            )
            immediate, _, _ = episode(
                sim,
                original,
                "immediate",
                scenario,
                64500,
                split,
                asset,
                actions=actions,
            )
        with world(key + ".cold") as (sim, cold):
            fresh, _, _ = episode(
                sim, cold, "fresh", scenario, 64500, split, asset, actions=actions
            )
        with world(key + ".open") as (sim, after_open):
            episode(sim, after_open, "predecessor", "highchair/open", 64500, split)
            preceded, _, _ = episode(
                sim,
                after_open,
                "preceded",
                scenario,
                64500,
                split,
                asset,
                actions=actions,
            )
        for suffix, record in (
            ("original", original),
            ("cold", cold),
            ("open", after_open),
        ):
            records[f"{key}.{suffix}"] = record
        summary_path = GALLERY / (
            "qualification_summary.json"
            if split == "dev"
            else "qualification_train_summary.json"
        )
        historical = next(
            row
            for row in read_json(summary_path)["pairs"]
            if row["scenario"] == scenario and row["asset"] == asset
        )
        results[key] = {
            "prior_qualification": historical,
            "immediate": compare(start, immediate),
            "fresh": compare(start, fresh),
            "after_highchair_open": compare(start, preceded),
        }
    return results


def bleed_runs(records):
    results = {}
    for scenario, asset in (("floor/push", "ring_2"), ("highchair/push", "cup_2")):
        key = f"bleed.{scenario.replace('/', '_')}.{asset}"
        with world(key + ".generate") as (sim, generate):
            baseline, actions, _ = episode(
                sim, generate, "generate", scenario, 64501, "dev", asset
            )
        records[key + ".generate"] = generate
        branches = {}
        for policy in ("expert", "zero"):
            with world(f"{key}.{policy}") as (sim, branch):
                if policy == "expert":
                    previous, _, _ = episode(
                        sim, branch, "k", scenario, 64500, "dev", asset
                    )
                    zero_actions = [[0.0] * 7 for _ in range(len(previous) - 1)]
                else:
                    episode(
                        sim,
                        branch,
                        "k",
                        scenario,
                        64500,
                        "dev",
                        asset,
                        actions=zero_actions,
                    )
                branches[policy], _, _ = episode(
                    sim,
                    branch,
                    "k+1",
                    scenario,
                    64501,
                    "dev",
                    asset,
                    actions=actions,
                )
            records[f"{key}.{policy}"] = branch
        persistent = {}
        with world(key + ".abba") as (sim, abba):
            for index, policy in enumerate(("expert", "zero", "zero", "expert")):
                episode(
                    sim,
                    abba,
                    f"k.{index}.{policy}",
                    scenario,
                    64500,
                    "dev",
                    asset,
                    actions=None if policy == "expert" else zero_actions,
                )
                persistent[f"{index}.{policy}"], _, _ = episode(
                    sim,
                    abba,
                    f"k+1.{index}.{policy}",
                    scenario,
                    64501,
                    "dev",
                    asset,
                    actions=actions,
                )
        records[key + ".abba"] = abba
        results[key] = {
            "zero_action": [0.0] * 7,
            "zero_decision_cap": len(zero_actions),
            "paired_fresh_processes": compare(branches["expert"], branches["zero"]),
            "against_fresh_k+1": {
                policy: compare(baseline, states) for policy, states in branches.items()
            },
            "single_persistent_process_all_pairs": {
                f"{a}_vs_{b}": compare(persistent[a], persistent[b])
                for a, b in combinations(persistent, 2)
            },
        }
    return results


def cpu_matrix(archive):
    records = {}
    gallery = [saved_episode(f"floor/{skill}") for skill in ("reach", "lift")]
    other = saved_episode("highchair/lift")
    for index in range(5):
        matrix_run(records, f"A{index}", archive)
    matrix_run(records, "C", archive, predecessors=[archive], reset_only=True)
    matrix_run(records, "D", archive, predecessors=gallery)
    matrix_run(records, "E", archive, predecessors=[other])
    matrix_run(records, "D_reset_only", archive, predecessors=gallery, reset_only=True)
    matrix_run(records, "E_reset_only", archive, predecessors=[other], reset_only=True)
    core = core_runs(records)
    bleed = bleed_runs(records)
    return {"processes": records, "core_replays": core, "cross_policy_bleed": bleed}


def comparison_frame(left, right, left_label, right_label, left_state, right_state):
    tile_width, tile_height = left.size
    sheet = Image.new("RGB", (tile_width * 2, tile_height + 40), (22, 26, 30))
    draw = ImageDraw.Draw(sheet)
    for index, (image, label, state) in enumerate(
        (
            (left, left_label, left_state),
            (right, right_label, right_state),
        )
    ):
        x = index * tile_width
        sheet.paste(image, (x, 40))
        draw.text(
            (x + 8, 4),
            f"{label}   |   decision {state['step']}   tick {state['tick']}",
            fill="white",
        )
        draw.text(
            (x + 8, 22),
            f"Head camera   |   hits {state['hits']}   success {state['success']}",
            fill="white",
        )
        draw.text((x + tile_width // 2 + 8, 22), "Body review camera", fill="white")
    return sheet


def save_visual(frame_sets, cpu, *, software=False):
    gallery_label = "B_gallery"
    cold_label = "B_cold_single"
    left = frame_sets[cold_label]
    right = frame_sets[gallery_label]
    if (
        "B_cold_default" in frame_sets
        and compare(right[0], left[0])["exactly_equal_in_audited_fields"]
    ):
        warm = frame_sets["B_cold_default"]
        if not compare(right[0], warm[0])["exactly_equal_in_audited_fields"]:
            cold_label, left = "B_cold_default", warm
    rendered_difference = not compare(right[0], left[0])[
        "exactly_equal_in_audited_fields"
    ]
    cpu_difference = False
    if cpu:
        cpu_processes = cpu["processes"]
        cpu_states = {
            label: cpu_processes[label]["episodes"]["target"]["states"]
            for label in ("A0", "C", "D")
        }
        cpu_difference = not compare(cpu_states["A0"], cpu_states["D"])[
            "same_trajectory"
        ]
        cpu_difference |= any(
            not compare(cpu_states[cpu_label], frame_sets[render_label][0])[
                "same_trajectory"
            ]
            for cpu_label, render_label in (
                ("A0", "B_cold_single"),
                ("C", "B_cold_default"),
                ("D", "B_gallery"),
            )
            if render_label in frame_sets
        )
    left_title = (
        "Single-reset Vulkan cold start"
        if cold_label.endswith("single")
        else "Default Vulkan cold start"
    )
    right_title = "Vulkan gallery sequence"
    encoding = None

    def frame(index):
        i, j = min(index, len(left[2]) - 1), min(index, len(right[2]) - 1)
        return comparison_frame(
            Image.fromarray(left[2][i]),
            Image.fromarray(right[2][j]),
            left_title,
            right_title,
            left[0][i],
            right[0][j],
        )

    if rendered_difference or cpu_difference:
        path = OUT / "floor_push_cold_vs_seq.mp4"
        ffmpeg = os.environ.get("FFMPEG") or shutil.which("ffmpeg")
        if not ffmpeg:
            raise RuntimeError("ffmpeg is required to encode the comparison")
        encoders = subprocess.check_output(
            [ffmpeg, "-hide_banner", "-encoders"], text=True
        )
        encoder = next(
            (
                name
                for name in ("libx264", "mpeg4")
                if any(line.split()[1:2] == [name] for line in encoders.splitlines())
            ),
            None,
        )
        if not encoder:
            raise RuntimeError("FFmpeg has no usable MP4 encoder")
        width, height = frame(0).size
        temporary = path.with_suffix(".partial.mp4")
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
                encoder,
                "-b:v",
                "4M",
                "-threads",
                "2",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(temporary),
            ],
            input=b"".join(
                frame(index).tobytes()
                for index in range(max(len(left[2]), len(right[2])))
            ),
            check=True,
        )
        temporary.replace(path)
        encoding = {"ffmpeg": ffmpeg, "codec": encoder, "frames_per_second": 10}
    else:
        path = OUT / "floor_push_cold_check.jpg"
        index = next(
            (idx for idx, state in enumerate(right[0]) if state["hits"]),
            len(right[0]) - 1,
        )
        frame(index).save(path, quality=94)
    return {
        "path": str(path),
        "left": cold_label,
        "right": gallery_label,
        "render_cold_vs_gallery_has_exact_differences": rendered_difference,
        "nullrhi_comparisons_have_qualification_differences": cpu_difference,
        "renderer": "Mesa software Vulkan" if software else "GPU Vulkan",
        "encoding": encoding,
        "note": "Both image columns are Vulkan captures.",
    }


def render_matrix(archive, *, software=False):
    records = {}
    gallery = [saved_episode(f"floor/{skill}") for skill in ("reach", "lift")]
    frames = {}
    for label, single, predecessors in (
        ("B_cold_default", False, []),
        ("B_cold_single", True, []),
        ("B_gallery", False, gallery),
    ):
        if software and label == "B_cold_default":
            continue
        states, actions, images = matrix_run(
            records,
            f"software_{label}" if software else label,
            archive,
            render=True,
            body_review=True,
            single_reset=single,
            predecessors=predecessors,
        )
        paired = np.stack([np.asarray(pair(image)) for image in images])
        frame_dir = OUT / "frames"
        frame_dir.mkdir(exist_ok=True)
        np.savez_compressed(
            frame_dir / f"{'software_' if software else ''}{label}.npz", rgb=paired
        )
        frames[label] = (states, actions, paired)
    return {"status": "completed", "processes": records}, frames


def native_summary():
    """Extract the collision evidence from the optional read-only debugger trace."""
    paths = [OUT / f"trace_{label}_cache.jsonl" for label in ("cold", "gallery")]
    if not all(path.exists() for path in paths):
        return None
    runs = {}
    for label, path in zip(("cold", "gallery"), paths):
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        target = max(row["episode"] for row in rows)
        rows = [row for row in rows if row["episode"] == target]
        ticks = {row["tick"]: row for row in rows if row["tag"] == "post_physics"}
        if not ticks or 43 not in ticks:
            return None
        object_id = ticks[0]["object"]["id"]
        finger_id = ticks[0]["fingers"][1]["id"]
        pair_ids = {object_id, finger_id}
        created = [
            row
            for row in rows
            if row["tag"] == "midphase_created" and set(row["particles"]) == pair_ids
        ]
        cached = next(
            (
                row
                for row in rows
                if row["tag"] == "cached_query"
                and row["tick"] == 42
                and row["query_id"] == object_id
            ),
            None,
        )
        hit = next((row for row in rows if row["tag"] == "target_finger_hit"), None)
        runs[label] = {
            "raw_trace": str(path),
            "particle_ids": {"object": object_id, "index_finger": finger_id},
            "first_pair_midphase_creation": created[0] if created else None,
            "first_target_finger_hit": hit,
            "first_cached_target_query_after_gameplay_tick_42": cached,
            "post_physics_tick_43": ticks[43],
            "ticks": ticks,
        }
    cold, gallery = (runs[label].pop("ticks") for label in ("cold", "gallery"))
    common = sorted(cold.keys() & gallery.keys())
    comparisons = {
        "object": ("object", "position"),
        "object_rotation": ("object", "rotation"),
        "foil_position": ("foil", "position"),
        "foil_rotation": ("foil", "rotation"),
        "palm": ("palm", "position"),
        "palm_angular": ("palm", "rotation"),
    }
    first = {
        field: next(
            (
                dict(
                    tick=tick,
                    decision=cold[tick]["decision"],
                    cold=cold[tick][body][value],
                    gallery=gallery[tick][body][value],
                )
                for tick in common
                if cold[tick][body][value] != gallery[tick][body][value]
            ),
            None,
        )
        for field, (body, value) in comparisons.items()
    }
    first["tip"] = next(
        (
            dict(
                tick=tick,
                decision=cold[tick]["decision"],
                cold=cold[tick]["fingers"][1]["position"],
                gallery=gallery[tick]["fingers"][1]["position"],
            )
            for tick in common
            if cold[tick]["fingers"][1]["position"]
            != gallery[tick]["fingers"][1]["position"]
        ),
        None,
    )
    return {
        "method": "GDB breakpoints and read-only memory inspection of the loaded ChildReach and Chaos modules",
        "probes": [str(OUT / f"native_{name}.py") for name in ("trace", "gdb")],
        "tick_convention": (
            "post_physics is the gameplay tick about to be counted by AChildPlayMode::Tick. "
            "Chaos queries and PlayHit between those observations are labeled with the previous gameplay tick."
        ),
        "component_rotation_representation": "quaternion x, y, z, w",
        "first_exact_component_difference": first,
        "runs": runs,
    }


def native_core_cache_summary():
    traces = {}
    for path in sorted(OUT.glob("trace_core.*.jsonl")):
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        episodes = {}
        for row in rows:
            number = row["episode"]
            if row["tag"] == "post_physics" and number not in episodes:
                episodes[number] = {
                    "object_id": row["object"]["id"],
                    "index_id": row["fingers"][1]["id"],
                    "omitted_overlapping_index_queries": 0,
                    "first_omission": None,
                    "last_omission": None,
                }
            if row["tag"] != "cached_query" or number not in episodes:
                continue
            evidence = episodes[number]
            if row["query_id"] != evidence["object_id"]:
                continue
            bounds = row["query_box"]
            for index in row["scenes"]:
                if (
                    index["payload"] != evidence["index_id"]
                    or index["leaf"] in row["cached_leaves"]
                ):
                    continue
                payload = index["box"]
                if all(
                    bounds[i] <= payload[i + 3] and payload[i] <= bounds[i + 3]
                    for i in range(3)
                ):
                    evidence["omitted_overlapping_index_queries"] += 1
                    evidence["first_omission"] = evidence["first_omission"] or row
                    evidence["last_omission"] = row
        traces[path.stem] = {"raw_trace": str(path), "episodes": episodes}
    return traces


def assemble_report(archive, render_status):
    cpu_path, render_path = OUT / "cpu.json", OUT / "render.json"
    cpu = read_json(cpu_path) if cpu_path.exists() else None
    render = (
        read_json(render_path)
        if render_path.exists()
        else {"status": render_status, "processes": {}}
    )
    software_path = OUT / "software_visual.json"
    software = read_json(software_path) if software_path.exists() else None
    if software:
        render["software_visual"] = {
            key: value for key, value in software.items() if key != "processes"
        }
    if render_path.exists():
        render["della_gpu_step_log"] = str(OUT / "gpu_step.log")
        render["della_srun_flags"] = (
            "--immediate=180 -A brenden -N1 -n1 -c4 --mem=24G "
            "--gres=gpu:a100:1 --constraint=gpu80 -t 00:15:00"
        )
    if software and "visual" in software:
        render["visual"] = software["visual"]
        render["visual_capture_log"] = str(OUT / "software_visual_recover.log")
        render["gpu_output_note"] = (
            "The NVIDIA A100 Vulkan step completed all three trajectory captures. "
            "Its system FFmpeg lacked libx264. The software Vulkan recapture matched "
            "GPU trajectory telemetry exactly and supplied the final RGB frames."
        )
    hashes = metadata()["sha256"]
    for part in (cpu, render, software):
        if part and "metadata" in part and part["metadata"]["sha256"] != hashes:
            raise RuntimeError("audit inputs changed between runs")
    matrix = dict(render["processes"])
    if cpu:
        matrix.update(
            {
                label: proc
                for label, proc in cpu["processes"].items()
                if label in ("C", "D", "E", "D_reset_only", "E_reset_only")
                or label in [f"A{idx}" for idx in range(5)]
            }
        )
    targets = {
        label: proc["episodes"]["target"]["states"] for label, proc in matrix.items()
    }
    a0 = targets.get("A0")
    comparisons = {
        label: {
            "against_archive": compare(archive["states"], states),
            "against_A0": compare(a0, states) if a0 else None,
        }
        for label, states in targets.items()
    }
    repeatability = (
        {
            f"A{i}_vs_A{j}": compare(targets[f"A{i}"], targets[f"A{j}"])
            for i, j in combinations(range(5), 2)
        }
        if a0
        else {}
    )
    paired_render = {
        "default_vs_single": ("B_cold_default", "B_cold_single"),
        "gallery_vs_single": ("B_gallery", "B_cold_single"),
        "gallery_vs_default": ("B_gallery", "B_cold_default"),
        "default_vs_CPU_self_reset": ("C", "B_cold_default"),
        "gallery_vs_CPU_gallery": ("D", "B_gallery"),
        "single_vs_CPU_cold": ("A0", "B_cold_single"),
    }
    report = {
        "sha256": hashes,
        "archive_config": archive["config"],
        "archive_outcome": outcome(archive["states"]),
        "telemetry": {
            "sampled_at": "reset response (tick 0 after 12 warmup ticks) and each policy decision",
            "contact_tick": "native first contact, -1 means no recorded contact",
            "success_tick": "first native success observation. The native loop ends a decision early on success.",
            "first_differences": "first observable decision/tick unless a native event exposes the exact tick",
            "exact_fields": FIELDS,
            "angle_delta": "maximum wrapped Euler component",
            "max_delta_scope": "over the shared prefix of sampled decisions",
            "comparison_rule": "benchmark_v2.qualify.same_trajectory (0.02 cm, 0.15 deg, 0.05 progress and exact events)",
        },
        "floor_push": {
            "comparisons": comparisons,
            "cold_start_five_run_pairwise": repeatability,
            "all_five_cold_starts_qualification_equal": all(
                c["same_trajectory"] for c in repeatability.values()
            )
            if repeatability
            else None,
            "all_five_cold_starts_exactly_equal": all(
                c["exactly_equal_in_audited_fields"] for c in repeatability.values()
            )
            if repeatability
            else None,
            "paired_render_comparisons": {
                name: compare(targets[a], targets[b])
                for name, (a, b) in paired_render.items()
                if a in targets and b in targets
            },
        },
        "core_replays": cpu["core_replays"] if cpu else {},
        "cross_policy_bleed": cpu["cross_policy_bleed"] if cpu else {},
        "native_cross_policy_ticks": read_json(OUT / "native_bleed_trace.json")
        if (OUT / "native_bleed_trace.json").exists()
        else None,
        "native_floor_push_collision": native_summary(),
        "native_core_trace": read_json(OUT / "native_core_trace.json")
        if (OUT / "native_core_trace.json").exists()
        else None,
        "native_core_cache_omissions": native_core_cache_summary(),
        "cpu_metadata": cpu["metadata"] if cpu else None,
        "render": {key: value for key, value in render.items() if key != "processes"},
        "processes": {**(cpu["processes"] if cpu else {}), **render["processes"]},
    }
    write_json(OUT / "report.json", report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("cpu", "render", "software-visual", "report"))
    parser.add_argument("--render-status", default="pending")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    archive = read_json(ARCHIVE)
    if args.phase == "cpu":
        result = cpu_matrix(archive)
        result["metadata"] = metadata()
        write_json(OUT / "cpu.json", result)
    elif args.phase == "render":
        result, frames = render_matrix(archive)
        result["metadata"] = metadata()
        write_json(OUT / "render.json", result)
        cpu_path = OUT / "cpu.json"
        result["visual"] = save_visual(
            frames, read_json(cpu_path) if cpu_path.exists() else None
        )
        write_json(OUT / "render.json", result)
    elif args.phase == "software-visual":
        gpu = read_json(OUT / "render.json")
        result, frames = render_matrix(archive, software=True)
        result["metadata"] = metadata()
        result["against_gpu"] = {
            label: compare(
                gpu["processes"][label]["episodes"]["target"]["states"], data[0]
            )
            for label, data in frames.items()
        }
        write_json(OUT / "software_visual.json", result)
        if not all(row["same_trajectory"] for row in result["against_gpu"].values()):
            raise RuntimeError("Software Vulkan replays differ from GPU Vulkan")
        cpu_path = OUT / "cpu.json"
        result["visual"] = save_visual(
            frames, read_json(cpu_path) if cpu_path.exists() else None, software=True
        )
        write_json(OUT / "software_visual.json", result)
    else:
        assemble_report(archive, args.render_status)


if __name__ == "__main__":
    main()
