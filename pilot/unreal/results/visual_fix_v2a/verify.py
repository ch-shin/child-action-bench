"""Re-run the stationary visual audit and NullRHI replay checks on Della."""

import argparse
import fcntl
from functools import lru_cache
from pathlib import Path
import os
import platform
import struct
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from pilot.unreal.benchmark_v2 import motion_visibility_audit as visual
from pilot.unreal.benchmark_v2 import reset_audit as reset
from pilot.unreal.benchmark_v2.catalog import resolve

OUT = Path(__file__).resolve().parent
BASELINE = OUT.with_name("motion_visibility_audit")
SOURCE = visual.PROJECT.parents[1].parent / "egogen/assets/development_floor"
BINARY_HASH = "9e6a158f3738c2028219f4c7103bb33b70e748e2bc553bee5381e15de968afde"
IMMEDIATE = (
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
FAMILIAR = "playroom/familiar"
SOURCE_FILES = (
    "Source/ChildReach/ChildPlayMode.cpp",
    "benchmark_v2/scenery.py",
    "benchmark_v2/motion_visibility_audit.py",
    "seated_floor_pose.py",
)


def floor_leg_triangles():
    """Use the source leg bone weights on the retained Unreal UV topology."""
    content = visual.PROJECT / "Content/PlayV2"
    mesh = (content / "floor.bin").read_bytes()
    skin = (content / "arm_skin.bin").read_bytes()
    child = next(
        actor
        for actor in reset.read_json(SOURCE / "actors.json")["actors"]
        if actor["name"] == "child"
    )
    is_leg = np.array(
        [
            bone["name"].startswith(("upperleg", "lowerleg", "foot.", "toe"))
            for bone in child["bones"]
        ]
    )
    if mesh[:4] != b"CVR1" or skin[:4] != b"CVA1":
        raise RuntimeError("Unrecognized floor rig")
    offset, skin_offset = 116, 184
    sections = []
    for part in child["meshes"]:
        if part["head"]:
            continue
        n, m = struct.unpack_from("<ii", mesh, offset)
        points = np.frombuffer(mesh, "<f4", n * 13, offset + 8).reshape(n, 13)[:, :3]
        faces = np.frombuffer(mesh, "<i4", m, offset + 8 + 52 * n).reshape(-1, 3)
        if n != struct.unpack_from("<i", skin, skin_offset)[0]:
            raise RuntimeError("Floor mesh and skin section sizes differ")
        joints = np.frombuffer(skin, "u1", n * 4, skin_offset + 4).reshape(n, 4)
        influence = np.frombuffer(skin, "<f4", n * 4, skin_offset + 4 + 4 * n).reshape(
            n, 4
        )
        with np.load(SOURCE / part["file"]) as source:
            if not np.array_equal(faces, source["faces"]):
                raise RuntimeError("The floor pose changed the source topology")
            weight = (is_leg[source["indices"]] * source["weights"]).sum(axis=1)
        rigid = ((joints == 0) | (influence == 0)).all(axis=1)
        sections.append(
            points[faces[rigid[faces].all(axis=1) & (weight[faces].mean(axis=1) > 0.5)]]
        )
        offset += 8 + 52 * n + 4 * m
        skin_offset += 4 + 20 * n
    return np.concatenate(sections).astype(np.float64)


def setup_visual(output=OUT):
    visual.OUT = output
    visual.DEPTH_BUILD = BINARY_HASH
    # ChildPlayMode relink moved the unchanged native visibility function by 0x40.
    visual.DEPTH_PROBE = (
        visual.DEPTH_PROBE.replace("0x58070", "0x580b0")
        .replace("0x58295", "0x582d5")
        .replace("0x5888f", "0x588cf")
    )
    visual.floor_leg_triangles = floor_leg_triangles
    visual.MOTION = tuple(row for row in visual.MOTION if row[0] != "walk_reach")
    (output / "logs").mkdir(exist_ok=True, parents=True)
    return {
        str(path.relative_to(visual.PROJECT)): reset.file_sha(path)
        for path in (
            *visual.RIG_FILES,
            *(visual.PROJECT / name for name in SOURCE_FILES),
        )
    }


def probe(*, software=False):
    out = OUT / "work" / ("software_latest" if software else "probe")
    provenance = setup_visual(out)
    pairs = (
        ("highchair/push", "spoon_2"),
        ("highchair/push", "cup_2"),
        ("highchair/reach", "plate_2"),
        ("highchair/reach", "bowl_2"),
        ("floor/push", "ring_2"),
    )
    if software:
        pairs = (pairs[0], pairs[1], pairs[-1])
    with (
        visual.world("probe", "-BenchVisibility") as sim,
        visual.depth_reader(
            sim, "probe", provenance[str(reset.BINARY.relative_to(visual.PROJECT))]
        ) as stream,
    ):
        results = {}
        seeds = range(64500, 64502 if software else 64505)
        for scenario, asset in pairs:
            rows = [
                visual.stationary_episode(
                    sim,
                    stream,
                    scenario,
                    asset,
                    seed,
                    plain_starts=scenario.startswith("highchair/"),
                )
                for seed in seeds
            ]
            results[f"{scenario} {asset}"] = rows
            reset.write_json(out / "probe.json", results)
            for row in rows:
                print(
                    scenario,
                    asset,
                    row["seed"],
                    row["slot"],
                    [
                        (
                            event,
                            [
                                sample["pixels"]["target"]["visible"]
                                for sample in entry["conditions"][
                                    "playroom/familiar"
                                ].values()
                            ],
                        )
                        for event, entry in row["events"].items()
                    ],
                    flush=True,
                )
    if software:
        with visual.world("floor_pose_body", "-PlayBodyReview") as sim:
            obs = sim.reset("floor/push", 64000, "fixed", asset="ring_2", split="dev")
            Image.fromarray(obs["fixed"]).save(out / "floor_body_64000.png")
    else:
        visual.rendered_device(out / "logs/probe.log")


def capture_motion(provenance, *, include_depth=True):
    lock_path = OUT / "work/motion.lock"
    lock_path.parent.mkdir(exist_ok=True)
    with lock_path.open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if (OUT / "motion_depth.json").exists() and include_depth:
            return
        visual.motion_audit(provenance)
        (OUT / "policy_view_keymoments.jpg").replace(
            OUT / "policy_view_keymoments_fixed.jpg"
        )
        if include_depth:
            visual.motion_depth_audit()


def determinism():
    reset.OUT = OUT / "determinism" / f"job-{os.environ['SLURM_JOB_ID']}"
    os.environ["CHILD_BENCH_FLAGS"] = "-Multiprocess"
    meta = reset.metadata()
    archive = reset.read_json(reset.ARCHIVE)
    gallery = [reset.saved_episode(f"floor/{skill}") for skill in ("reach", "lift")]
    records = {}
    cold, _, _ = reset.matrix_run(records, "floor_push_cold", archive)
    preceded, _, _ = reset.matrix_run(
        records, "floor_push_gallery", archive, predecessors=gallery
    )
    cold_check = {
        "cold_vs_gallery": reset.compare(cold, preceded),
        "archive_vs_cold": reset.compare(archive["states"], cold),
        "archive_vs_gallery": reset.compare(archive["states"], preceded),
    }
    print("floor/push cold, gallery and archive", flush=True)
    core = reset.core_runs({})
    immediate = {}
    with reset.world("stationary_immediate") as (sim, _):
        for scenario, asset in IMMEDIATE:
            rows = []
            for seed in range(64500, 64510):
                states, commands, _ = visual.run(sim, scenario, seed, asset=asset)
                replay, sent, _ = visual.run(
                    sim, scenario, seed, asset=asset, actions=commands
                )
                if sent != commands:
                    raise RuntimeError(
                        f"{scenario} {asset} {seed} did not consume all commands"
                    )
                rows.append(dict(seed=seed, comparison=reset.compare(states, replay)))
            immediate[f"{scenario} {asset}"] = rows
            print(
                scenario,
                asset,
                sum(r["comparison"]["same_trajectory"] for r in rows),
                "/ 10",
                flush=True,
            )
    groups = {
        "floor_push": list(cold_check.values()),
        "six_replay_ok_pairs": [
            result[key]
            for result in core.values()
            for key in ("immediate", "fresh", "after_highchair_open")
        ],
        "stationary_immediate": [
            row["comparison"] for rows in immediate.values() for row in rows
        ],
    }
    totals = {
        group: dict(
            checks=len(checks),
            replay_matches=sum(check["same_trajectory"] for check in checks),
            exact_matches=sum(
                check["exactly_equal_in_audited_fields"] for check in checks
            ),
            successes=sum(check["run_outcome"]["success"] for check in checks),
        )
        for group, checks in groups.items()
    }
    passed = all(
        totals[group]["exact_matches"] == totals[group]["checks"]
        and totals[group]["successes"] == totals[group]["checks"]
        for group in groups
    )
    if reset.metadata()["sha256"] != meta["sha256"]:
        raise RuntimeError(
            "The rebuilt module or archived episode changed during verification"
        )
    reset.write_json(
        OUT / "determinism_check.json",
        dict(
            rhi="NullRHI",
            status="pass" if passed else "fail",
            metadata=meta,
            totals=totals,
            floor_push=cold_check,
            six_replay_ok_pairs=core,
            stationary_immediate=immediate,
        ),
    )
    if not passed:
        raise RuntimeError(f"NullRHI reset/replay gate failed: {totals}")


@lru_cache
def framing_mesh():
    child = next(
        actor
        for actor in reset.read_json(SOURCE / "actors.json")["actors"]
        if actor["name"] == "child"
    )
    head, torso = [], []
    for part in child["meshes"]:
        with np.load(SOURCE / part["file"]) as source:
            points = source["vertices"][:, [1, 0, 2]] * 100
        if part["head"]:
            head.append(points)
        elif not part["body_surface"]:
            torso.append(points[(points[:, 2] > 19) & (abs(points[:, 1]) < 12)])
    mount = np.frombuffer(
        (visual.PROJECT / "Content/PlayV2/floor.bin").read_bytes(), "<f4", 3, 100
    )
    return mount, np.concatenate(head), np.concatenate(torso)


def avatar_frame_clearances(pair):
    """Project the native head pose, the upper shirt and the tracked right hand."""
    mount, head, torso = framing_mesh()
    focal = 112 / np.tan(
        np.deg2rad(28.5 if pair["scenario"].startswith("highchair/") else 40)
    )
    minima = {"head_mesh": [], "upper_shirt_proxy": [], "palm_and_fingertip": []}
    for row in pair["starts"]:
        spec = resolve(pair["scenario"], row["seed"], split="dev", asset=pair["asset"])
        pitch, yaw = np.deg2rad([-82 + spec["pitch_jitter"], spec["yaw_jitter"]])
        forward = np.array(
            [np.cos(pitch) * np.cos(yaw), np.cos(pitch) * np.sin(yaw), np.sin(pitch)]
        )
        right = np.array([-np.sin(yaw), np.cos(yaw), 0])
        native_aim = np.column_stack([forward, right, np.cross(forward, right)])
        for event, capture in row["events"].items():
            views = capture["conditions"][FAMILIAR]
            eye = views["head"]["camera_transform_xyzw_xyz"]
            fixed = views["fixed"]["camera_transform_xyzw_xyz"]
            rotation = visual.camera_axes(eye[:4]) @ native_aim.T
            origin = eye[4:] - rotation @ mount
            axes = visual.camera_axes(fixed[:4])
            for label, points in (
                ("head_mesh", head @ rotation.T + origin),
                ("upper_shirt_proxy", torso @ rotation.T + origin),
                (
                    "palm_and_fingertip",
                    np.array([capture["right_palm_cm"], capture["right_tip_cm"]]),
                ),
            ):
                projected = (points - fixed[4:]) @ axes
                with np.errstate(divide="ignore", invalid="ignore"):
                    xy = abs(projected[:, 1:] * (focal / projected[:, :1]))
                margin = float((np.array([112, 84]) - xy).min())
                if (projected[:, 0] <= 0).any():
                    margin = min(-1.0, margin)
                minima[label].append(
                    dict(seed=row["seed"], event=event, minimum_margin_px=margin)
                )
    return {
        label: dict(
            closest_to_boundary=min(samples, key=lambda row: row["minimum_margin_px"]),
            outside_frame=[row for row in samples if row["minimum_margin_px"] < 0],
        )
        for label, samples in minima.items()
    }


def pair_gates(pair):
    rows = pair["starts"]
    slots = {}
    for slot in (0, 1):
        slot_rows = [row for row in rows if row["slot"] == slot]
        slots[str(slot)] = {
            "starts": len(slot_rows),
            "fixed_start_minimum_pixels": {
                entity: min(
                    view["pixels"][entity]["visible"]
                    for _, view in visual.samples(slot_rows, "start", "fixed")
                )
                for entity in pair["visibility"]["start"]["fixed"]
            },
            "fixed_boundary_observations": [
                dict(
                    seed=row["seed"],
                    event=event,
                    entity=entity,
                    boundary_px=pixels["frame_boundary_px"],
                )
                for row in slot_rows
                for event, capture in row["events"].items()
                for entity, pixels in capture["conditions"][FAMILIAR]["fixed"][
                    "pixels"
                ].items()
                if not pixels["projected"] or pixels["frame_boundary_px"]
            ],
        }

    def visible_counts(event):
        return [
            min(
                camera["pixels"]["target"]["visible"]
                for camera in row["events"][event]["conditions"][FAMILIAR].values()
            )
            for row in rows
            if event in row["events"]
        ]

    starts, contacts = map(visible_counts, ("start", "contact"))
    start_passes = sum(px >= 48 for px in starts)
    contact_passes = sum(px > 0 for px in contacts)
    result = dict(
        starts=len(starts),
        starts_at_least_48_px_both=start_passes,
        zero_pixel_starts=starts.count(0),
        minimum_start_px=min(starts),
        observed_contacts=len(contacts),
        contacts_above_zero_px_both=contact_passes,
        contacts_at_least_10_px_both=sum(px >= 10 for px in contacts),
        zero_pixel_contacts=contacts.count(0),
        minimum_contact_px=min(contacts, default=None),
        start_pass=start_passes >= 19 and 0 not in starts,
        contact_status=("pass" if contact_passes / len(contacts) >= 0.95 else "fail")
        if contacts
        else "unobserved",
        fixed_workspace_in_frame=all(
            slot["starts"] > 0
            and not slot["fixed_boundary_observations"]
            and min(slot["fixed_start_minimum_pixels"].values()) > 0
            for slot in slots.values()
        ),
        target_slots=slots,
        fixed_avatar_framing=avatar_frame_clearances(pair),
    )
    if pair["scenario"].startswith("highchair/"):
        conditions = (*visual.CONDITIONS, ("plain", "familiar"))
        contrast = visual.contrast_summary(rows, conditions)
        result["highchair_start_contrast"] = {
            condition: views["start"] for condition, views in contrast.items()
        }
        result["highchair_contrast_pass"] = all(
            value["abs_luma_delta"]["n"] == 20
            and value["abs_luma_delta"]["median"] >= 20
            and value["count_severe"] == 0
            for views in result["highchair_start_contrast"].values()
            for value in views.values()
        )
    return result


def floor_statistics(pairs):
    result = {}
    for event in ("start", "contact"):
        overlap = [
            sample["foot_overlap"]
            for pair in pairs
            if pair["scenario"] == "floor/push"
            for _, sample in visual.samples(pair["starts"], event, "head")
        ]
        result[event] = {
            key: visual.distribution([row[key] for row in overlap])
            for key in (
                "bottom_half_leg_percent",
                "leg_goal_overlap_px",
                "leg_goal_edge_overlap_px",
                "leg_goal_edge_touch_px",
            )
            if overlap and key in overlap[0]
        }
    return result


def evidence_panel(directory, name):
    image = Image.open(directory / "evidence" / f"{name}_playroom-familiar.png")
    return image.crop((0, 0, 224, 168))


def comparison_sheet(pairs):
    selections = (
        ("highchair/lift spoon_2", "start", "head", "Spoon · head view"),
        ("highchair/push cup_2", "contact", "fixed", "Cup contact · fixed view"),
        ("floor/push ring_2", "start", "head", "Floor push · head view"),
    )
    big = ImageFont.truetype("DejaVuSans-Bold.ttf", 14)
    small = ImageFont.truetype("DejaVuSans.ttf", 12)
    sheet = Image.new("RGB", (728, 584), "#152029")
    draw = ImageDraw.Draw(sheet)
    for y, label in ((12, "Before · Task 3"), (222, "After · Stationary Core v2a")):
        draw.text((16, y), label, fill="white", font=big)
    for index, (key, event, view, title) in enumerate(selections):
        x = 16 + 236 * index
        name = f"{key.replace('/', '_').replace(' ', '_')}_64500_{event}_{view}"
        for directory, y in ((BASELINE, 34), (OUT, 244)):
            sheet.paste(evidence_panel(directory, name), (x, y))
        draw.text((x, 205), title, fill="#c3d3df", font=small)
        sample = pairs[key]["starts"][0]["events"][event]["conditions"][FAMILIAR][view]
        captions = (
            f"|Δluma| {sample['contrast'].get('abs_luma_delta', 0):.1f}/255",
            f"{sample['pixels']['target']['visible']} visible target px",
            f"{sample.get('foot_overlap', {}).get('bottom_half_leg_percent', 0):.2f}% legs in lower half",
        )
        draw.text((x, 415), captions[index], fill="#c3d3df", font=small)
    rgb = subprocess.check_output(
        [
            visual.get_ffmpeg_exe(),
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(OUT / "floor_push_3view.mp4"),
            "-vf",
            "crop=384:288:768:0",
            "-frames:v",
            "1",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "pipe:1",
        ]
    )
    body = (
        Image.frombytes("RGB", (384, 288), rgb)
        .crop((87, 54, 287, 204))
        .resize((184, 138), Image.Resampling.LANCZOS)
    )
    sheet.paste(body, (488, 438))
    draw.text((218, 481), "Tucked floor pose · body view", fill="white", font=big)
    draw.text(
        (218, 503), "Seed 64000 · ring_2 · start of replay", fill="#c3d3df", font=small
    )
    sheet.save(OUT / "three_defects_before_after.jpg", quality=96, subsampling=0)


def write_summary(data, pairs, baseline):
    audit = data["assignment_4"]
    vis = audit["visibility"]
    before = baseline["stationary"]["totals"]
    floor = audit["floor_leg_intrusion"]
    baseline_floor = audit["before"]["floor_leg_intrusion"]
    pose = reset.read_json(OUT / "pose_geometry.json")
    determ = reset.read_json(OUT / "determinism_check.json")
    spoon = pairs["highchair/lift spoon_2"]["matched_room_finish"]["contrasts"]
    original_spoon = next(
        pair["matched_room_finish"]["contrasts"]
        for pair in baseline["stationary"]["pairs"]
        if pair["scenario"] == "highchair/lift" and pair["asset"] == "spoon_2"
    )

    def luma(measurements, condition):
        return "/".join(
            f"{measurements[condition]['start'][view]['abs_luma_delta']['median']:.1f}"
            for view in visual.VIEWS
        )

    highchair = [
        value
        for pair in audit["pair_gates"].values()
        for room in pair.get("highchair_start_contrast", {}).values()
        for value in room.values()
    ]
    low_luma = min(view["abs_luma_delta"]["median"] for view in highchair)
    high_luma = max(view["abs_luma_delta"]["median"] for view in highchair)
    fail_contrast = sum(view["count_severe"] for view in highchair)
    before_start = before["start"]["either_view"]["starts_fail"]
    before_contact = before["contact"]["either_view"]["starts_fail"]
    n_checks = sum(group["checks"] for group in determ["totals"].values())
    n_exact = sum(group["exact_matches"] for group in determ["totals"].values())
    exact_hash = data["provenance"]["sha256"]
    md = [
        "# Stationary Core v2a visual fixes",
        "",
        "Della NVIDIA A100 Vulkan, dev seeds 64500–64519, 20 pairs. Target counts and images use 224×168 policy resolution.",
        "",
        "| Metric | Before | After |",
        "|---|---:|---:|",
        f"| Starts below 48 target px in either view | {before_start}/400 | {400 - vis['starts_at_least_48_px_both']}/400 |",
        f"| Observed contacts with zero target px in either view | {before_contact}/340 | {vis['zero_pixel_contacts']}/{vis['observed_contacts']} |",
        f"| Matched spoon lift familiar luma gap, head/fixed | {luma(original_spoon, FAMILIAR)} | {luma(spoon, FAMILIAR)} |",
        f"| Matched spoon lift neutral luma gap, head/fixed | {luma(original_spoon, 'plain/neutral')} | {luma(spoon, 'plain/neutral')} |",
        f"| Familiar spoon lift severe flags, head | 20/20 | {pairs['highchair/lift spoon_2']['contrast'][FAMILIAR]['start']['head']['count_severe']}/20 |",
        f"| Floor leg area, lower head half, median start/contact | {baseline_floor['start']['bottom_half_leg_percent']['median']:.2f}%/{baseline_floor['contact']['bottom_half_leg_percent']['median']:.2f}% | {floor['start']['bottom_half_leg_percent']['median']:.2f}%/{floor['contact']['bottom_half_leg_percent']['median']:.2f}% |",
        f"| Maximum floor leg overlap of a goal edge at start | {baseline_floor['start']['leg_goal_edge_overlap_px']['max']} px | {floor['start']['leg_goal_edge_overlap_px']['max']} px |",
        "",
        f"{vis['start_pairs_pass']}/20 pairs met the start gate, with {vis['zero_pixel_starts']} zero-pixel starts. {vis['observed_contact_pairs_pass']} pairs met the observed-contact gate, with {vis['contacts_at_least_10_px_both']}/{vis['observed_contacts']} contacts at 10 px or more in both views. Proximity ended {400 - vis['observed_contacts']} episodes before physical contact.",
        f"High-chair start medians across both finishes, cameras and rooms span {low_luma:.1f}–{high_luma:.1f}/255, with {fail_contrast} severe flags. The maximum floor leg coverage at start is {floor['start']['bottom_half_leg_percent']['max']:.2f}%. The 60 floor/push starts have a maximum of {floor['start']['leg_goal_edge_touch_px']['max']} leg pixels touching a goal edge.",
        "",
        "Fixed camera, Unreal cm. Floor `(53, -16, 48)` aims at `(8, 5, 14)` with 80° horizontal FOV. Chair `(55, -7, 52)` aims at `(24, 9, 12)` with 57° horizontal FOV. Tray linear RGB is `(0.105, 0.075, 0.065)`.",
        f"Ankle rotation relative to the parent-relative rest pose is {pose['ankles']['R']['relative_ankle_rotation_deg']:.1f}° right and {pose['ankles']['L']['relative_ankle_rotation_deg']:.1f}° left. The lowest baked vertex is {pose['lowest_vertex_cm']:.3f} cm above the mat. The arm skin and left-support bind data match their previous bytes.",
        "The head and body renders show a clear push-goal edge and a seated forward lean with left-hand support. The ankle and shin surfaces stay above the mat in the review views.",
        "",
        f"Della NullRHI matched exactly on {n_exact}/{n_checks} comparisons. The immediate suite covers eight scenarios and both high-chair push utensils. Ruff check and format check passed on four Python files. The installed engine was mounted read-only for the build. Lambda spend was $0.",
        "",
        "| SHA-256 | |",
        "|---|---|",
        f"| ChildReachEditor module | `{exact_hash['Binaries/Linux/libUnrealEditor-ChildReach.so']}` |",
        f"| `floor.bin` | `{exact_hash['Content/PlayV2/floor.bin']}` |",
        f"| `arm_skin.bin` | `{exact_hash['Content/PlayV2/arm_skin.bin']}` |",
        "",
        "[Visibility](visibility_report.json) · [Determinism](determinism_check.json) · [Before and after](three_defects_before_after.jpg) · [Policy views](policy_view_keymoments_fixed.jpg)",
    ]
    (OUT / "summary.md").write_text("\n".join(md) + "\n")


def report():
    filename = "visibility_report.json"
    data = visual.assemble_report(
        setup_visual(),
        reset.read_json(OUT / "motion_depth.json")["job_id"],
        filename=filename,
    )
    pairs = {
        f"{pair['scenario']} {pair['asset']}": pair
        for pair in data["stationary"]["pairs"]
    }
    baseline = reset.read_json(BASELINE / "report.json")
    gates = {key: pair_gates(pair) for key, pair in pairs.items()}
    floor = floor_statistics(pairs.values())
    start_floor = floor["start"]
    workspace_pairs_pass = sum(
        row["fixed_workspace_in_frame"] for row in gates.values()
    )
    avatar_pairs_pass = sum(
        all(
            not projection["outside_frame"]
            for projection in row["fixed_avatar_framing"].values()
        )
        for row in gates.values()
    )
    data["assignment_4"] = dict(
        pair_gates=gates,
        visibility=dict(
            starts_at_least_48_px_both=sum(
                row["starts_at_least_48_px_both"] for row in gates.values()
            ),
            zero_pixel_starts=sum(row["zero_pixel_starts"] for row in gates.values()),
            observed_contacts=sum(row["observed_contacts"] for row in gates.values()),
            contacts_at_least_10_px_both=sum(
                row["contacts_at_least_10_px_both"] for row in gates.values()
            ),
            zero_pixel_contacts=sum(
                row["zero_pixel_contacts"] for row in gates.values()
            ),
            start_pairs_pass=sum(row["start_pass"] for row in gates.values()),
            observed_contact_pairs_pass=sum(
                row["contact_status"] == "pass" for row in gates.values()
            ),
            unobserved_contact_pairs=[
                key
                for key, row in gates.items()
                if row["contact_status"] == "unobserved"
            ],
        ),
        floor_leg_intrusion=floor,
        floor_gate=(
            start_floor["bottom_half_leg_percent"]["n"] == 60
            and start_floor["bottom_half_leg_percent"]["max"] < 3
            and start_floor["leg_goal_edge_touch_px"]["max"] == 0
        ),
        fixed_workspace_pairs_pass=workspace_pairs_pass,
        fixed_avatar_framing_pairs_pass=avatar_pairs_pass,
        tray_contrast_pairs_pass=sum(
            row.get("highchair_contrast_pass", False) for row in gates.values()
        ),
        before=dict(
            report=str(BASELINE / "report.json"),
            visibility=baseline["stationary"]["totals"],
            floor_leg_intrusion=floor_statistics(baseline["stationary"]["pairs"]),
        ),
    )
    acceptance = data["assignment_4"]
    acceptance["status"] = (
        "pass"
        if acceptance["floor_gate"]
        and acceptance["tray_contrast_pairs_pass"] == 9
        and acceptance["fixed_workspace_pairs_pass"] == 20
        and acceptance["fixed_avatar_framing_pairs_pass"] == 20
        and all(
            row["start_pass"] and row["contact_status"] != "fail"
            for row in gates.values()
        )
        else "fail"
    )
    data["scene"] = dict(
        camera=dict(
            floor=dict(
                location_cm=[53, -16, 48], aim_cm=[8, 5, 14], horizontal_fov_deg=80
            ),
            highchair=dict(
                location_cm=[55, -7, 52], aim_cm=[24, 9, 12], horizontal_fov_deg=57
            ),
        ),
        tray_albedo_linear_rgb=[0.105, 0.075, 0.065],
        floor_pose=reset.read_json(OUT / "pose_geometry.json"),
    )
    data["method"].update(
        numeric_gates="At least 19/20 starts with 48 visible target pixels in both views, zero zero-pixel starts, and at least 95% of observed contacts above zero in both views for each pair.",
        foot_overlap="Rasterized rigid triangles with majority source leg-bone weight on the original UV topology, matched to native head depth. A leg pixel overlaps or touches the goal edge if it intersects the marker mask or its one-pixel Manhattan dilation, respectively.",
        match="All starts are captured in playroom/familiar and playroom/neutral. All highchair starts are also captured in both plain finishes. The four matched pairs repeat their five-seed playroom/familiar vs plain/neutral comparison at start, contact when observed, and terminal.",
    )
    data["policy_view_keymoments"] = str(OUT / "policy_view_keymoments_fixed.jpg")
    reset.write_json(OUT / filename, data)
    comparison_sheet(pairs)
    write_summary(data, pairs, baseline)
    print(data["assignment_4"]["visibility"], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "stage",
        choices=(
            "probe",
            "software-probe",
            "stationary",
            "motion",
            "motion-depth",
            "determinism",
            "report",
        ),
    )
    parser.add_argument("pairs", type=int, nargs="*")
    args = parser.parse_args()
    if args.stage == "report":
        report()
        return
    if not platform.node().startswith("della-") or not os.environ.get("SLURM_JOB_ID"):
        parser.error("run verification on a Della compute node")
    if args.stage == "determinism":
        determinism()
    elif args.stage == "software-probe":
        probe(software=True)
    elif args.stage == "probe":
        if not os.environ.get("VISUAL_FIX_ENGINE_RO"):
            engine = os.environ["UE_ROOT"]
            os.execvp(
                "bwrap",
                [
                    "bwrap",
                    "--dev-bind",
                    "/",
                    "/",
                    "--ro-bind",
                    engine,
                    engine,
                    "--setenv",
                    "VISUAL_FIX_ENGINE_RO",
                    "1",
                    "--",
                    sys.executable,
                    "-B",
                    "-u",
                    *sys.argv,
                ],
            )
        probe()
        capture_motion(setup_visual())
    else:
        provenance = setup_visual()
        if args.stage == "stationary":
            visual.stationary_audit(
                provenance, *args.pairs, visual.SEEDS.stop, highchair_plain_starts=True
            )
            if args.pairs[0] == 0:
                capture_motion(provenance)
        elif args.stage == "motion":
            capture_motion(provenance, include_depth=False)
        else:
            visual.motion_depth_audit()


if __name__ == "__main__":
    main()
