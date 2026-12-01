"""Capture ChildPlay motion and audit Stationary Core visibility on Della Vulkan.

Run this module from the repository root with Python -B. Run motion,
motion-depth, and stationary in Della A100 srun allocations with Vulkan/Xvfb.
Independent stationary jobs may use disjoint --pairs START STOP slices.
Run report once the captures and all twenty pairs are complete.
"""

import argparse
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
import os
import platform
import subprocess
import struct
import time

from imageio_ffmpeg import get_ffmpeg_exe
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_dilation

from ..benchmark.collect import policy_frame
from .catalog import PROJECT
from .environment import ChildPlay
from .expert import Expert
from .qualify import run, same_trajectory
from .reset_audit import BINARY, FIELDS, file_sha, outcome, read_json, write_json

OUT = PROJECT / "results/motion_visibility_audit"
GALLERY = PROJECT / "results/benchmark_v2"
VIEWS = ("head", "fixed")
MOMENTS = ("start", "contact", "terminal")
RIG_FILES = (
    BINARY,
    PROJECT / "Config/DefaultEngine.ini",
    *(
        PROJECT / "Content/PlayV2" / name
        for name in (
            "floor.bin",
            "chair.bin",
            "stand.bin",
            "stand_stride.bin",
            "arm_skin.bin",
        )
    ),
)
MOTION = (
    ("walk_reach", "walk/reach", "block_2", 64000, True),
    ("highchair_lift", "highchair/lift", "spoon_2", 64000, True),
    ("highchair_push_cup", "highchair/push", "cup_2", 64500, False),
    ("highchair_push_spoon", "highchair/push", "spoon_2", 64500, False),
    ("floor_push", "floor/push", "ring_2", 64000, True),
)


@contextmanager
def world(label, *flags):
    runtime = OUT / "runtime" / label
    with ChildPlay(
        log=OUT / "logs" / f"{label}.log",
        extra_flags=(
            # Skip editor SDK discovery and its project/engine intermediate writes.
            "-Multiprocess",
            f"-UserDir={runtime}",
            f"-ShaderWorkingDir={runtime / 'shaders'}",
            f"-ReachOutput={runtime / 'Reach'}",
            *flags,
        ),
        timeout=120,
    ) as sim:
        yield sim


def same_native(first, second):
    return len(first) == len(second) and all(
        all(left[key] == right[key] for key in FIELDS)
        for left, right in zip(first, second)
    )


def first_contact(state):
    return state["contact_tick"] >= 0 or state["hits"] > 0 or bool(state["grip"])


def encode_video(name, standard, body):
    path = OUT / f"{name}_3view.mp4"
    pending = path.with_suffix(".tmp.mp4")
    command = [
        get_ffmpeg_exe(),
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1152x288",
        "-r",
        "10",
        "-i",
        "pipe:0",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-crf",
        "17",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(pending),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        with encoder.stdin as stream:
            for policy, review in zip(standard, body, strict=True):
                frame = np.concatenate(
                    [policy["head"], policy["fixed"], review["fixed"]], axis=1
                )
                stream.write(frame.tobytes())
        if encoder.wait():
            raise RuntimeError(f"libx264 encoding failed for {path}")
    pending.replace(path)
    return path


def contact_sheet(rows):
    font = ImageFont.truetype("DejaVuSans.ttf", 14)
    column = 224 * 2
    row_height = 168 + 29
    image = Image.new("RGB", (column * 3, len(rows) * row_height), "#1d2932")
    draw = ImageDraw.Draw(image)
    for row, (label, states, frames, indices) in enumerate(rows):
        for col, (event, index) in enumerate(zip(MOMENTS, indices, strict=True)):
            x, y = col * column, row * row_height
            title = (
                f"{event.title()} · no contact"
                if index is None
                else (f"{event.title()} · tick {states[index]['tick']}")
            )
            if not col:
                title = f"{label} · {title}"
            draw.text(
                (x + 7, y + 6), f"{title}   |   Head / Fixed", font=font, fill="white"
            )
            if index is not None:
                for side, view in enumerate(VIEWS):
                    image.paste(
                        Image.fromarray(policy_frame(frames[index][view])),
                        (x + side * 224, y + 29),
                    )
    image.save(OUT / "policy_view_keymoments.jpg", quality=96, subsampling=0)


def motion_audit(provenance):
    rows, sheet = [], []
    with (
        world("motion_standard") as standard,
        world("motion_body", "-PlayBodyReview") as body,
    ):
        for name, scenario, asset, seed, saved in MOTION:
            source = GALLERY / name / "episode.json" if saved else None
            settings = dict(
                split="dev", asset=asset, room="everyday", finish="familiar"
            )
            if source:
                archive = read_json(source)
                actions = archive["actions"]
                for key, value in dict(
                    scenario=scenario, seed=seed, **settings
                ).items():
                    if archive["config"][key] != value:
                        raise RuntimeError(f"{source}: unexpected {key}")
            else:
                generated, actions, _ = run(standard, scenario, seed, **settings)
            states, commands, frames = run(
                standard, scenario, seed, camera="both", actions=actions, **settings
            )
            replay, body_commands, body_frames = run(
                body, scenario, seed, camera="fixed", actions=actions, **settings
            )
            parity = same_trajectory(states, replay)
            exact = same_native(states, replay)
            if (
                commands != actions
                or commands != body_commands
                or not parity
                or not exact
            ):
                raise RuntimeError(f"{name}: synchronized replay mismatch")
            if not saved and not same_native(generated, states):
                raise RuntimeError(f"{name}: expert generation differs from replay")
            contact = next(
                (i for i, state in enumerate(states[1:], 1) if first_contact(state)),
                None,
            )
            indices = (0, contact, len(states) - 1)
            sheet.append((f"{scenario} {asset}", states, frames, indices))
            rows.append(
                dict(
                    scenario=scenario,
                    asset=asset,
                    seed=seed,
                    split="dev",
                    source=str(source)
                    if source
                    else "deterministic expert on current Vulkan simulator",
                    source_sha256=file_sha(source) if source else None,
                    actions=actions,
                    actions_sent=len(commands),
                    rig=dict(
                        pose=standard.spec["pose"],
                        route=standard.spec["route"],
                        use_crawl_rig=False,
                        implementation="procedural mesh with procedural IK",
                        stride_file="stand_stride.bin"
                        if standard.spec["route"] == "walk"
                        else None,
                        standard_argv=standard.process.args,
                        body_review_argv=body.process.args,
                        sha256=provenance,
                    ),
                    standard=outcome(states),
                    body_review=outcome(replay),
                    same_trajectory=parity,
                    exact_native_fields=exact,
                    keyframes=dict(zip(MOMENTS, indices, strict=True)),
                    observation_ticks=[s["tick"] for s in states],
                    video=str(encode_video(name, frames, body_frames)),
                )
            )
            write_json(OUT / "motion.json", rows)
            print(
                name, rows[-1]["standard"], f"parity={parity} exact={exact}", flush=True
            )
    contact_sheet(sheet)


# The installed binary exposes silhouette counts on the socket. This read-only
# probe copies the corresponding buffers before the native visibility loop.
# Addresses below are ELF virtual offsets for this exact build.
DEPTH_BUILD = "50047cd3f8930795416335ad3e00639d28a4b81578c6a8f0047a6dbf6b2d1e91"
DEPTH_PROBE = r"""
import gdb
import os
import struct

inferior = gdb.selected_inferior()
base = int(os.environ["MOTION_AUDIT_MODULE_BASE"], 16)
stream = open(os.environ["MOTION_AUDIT_DEPTH_STREAM"], "wb", buffering=0)

def register(name):
    return int(gdb.parse_and_eval("$" + name))

class CopyDepth(gdb.Breakpoint):
    def __init__(self, offset, copy):
        super().__init__("*" + hex(base + offset), internal=True)
        self.copy = copy

    def stop(self):
        self.copy()
        return False

def camera():
    # MeasureVisibility's View parameter, USceneComponent::ComponentToWorld.
    stream.write(inferior.read_memory(register("rsi") + 0x230, 7 * 8))

def read_array(stack_offset):
    ptr, size = struct.unpack("<Qi", inferior.read_memory(register("rsp") + stack_offset, 12))
    if size != 224 * 168:
        raise RuntimeError("Unexpected native depth array size")
    rgba = bytes(inferior.read_memory(ptr, size * 8))
    # FFloat16Color's red channel (linear scene depth in cm).
    stream.write(memoryview(rgba)[0::8].tobytes())
    stream.write(memoryview(rgba)[1::8].tobytes())

CopyDepth(0x58070, camera)
CopyDepth(0x58295, lambda: read_array(0x50))
CopyDepth(0x5888f, lambda: read_array(0x70))
stream.write(b"READY\n")
"""
WIDTH, HEIGHT = 224, 168
LUMA = np.array([0.2126, 0.7152, 0.0722])
SEEDS = range(64500, 64520)
PAIRS = [
    (scenario, f"{name}_2")
    for scenario, names in (
        ("floor/reach", ("block", "vehicle", "ring")),
        ("floor/lift", ("block", "vehicle", "ring")),
        ("floor/push", ("block", "vehicle", "ring")),
        ("floor/open", ("chest", "snackbox")),
        ("highchair/reach", ("cup", "spoon", "plate", "bowl")),
        ("highchair/lift", ("cup", "spoon")),
        ("highchair/push", ("cup", "spoon")),
        ("highchair/open", ("snackbox",)),
    )
    for name in names
]
MATCHED = {
    ("floor/push", "ring_2"),
    ("highchair/lift", "spoon_2"),
    ("highchair/push", "cup_2"),
    ("highchair/open", "snackbox_2"),
}
FAMILIAR = ("playroom", "familiar")
NEUTRAL = ("playroom", "neutral")
MATCHED_NEUTRAL = ("plain", "neutral")
CONDITIONS = (FAMILIAR, NEUTRAL, MATCHED_NEUTRAL)


def condition_name(condition):
    return "/".join(condition)


def wait_for(sim, check, description, seconds=120):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        value = check()
        if value:
            return value
        if sim.process.poll() is not None:
            break
        time.sleep(0.1)
    raise RuntimeError(f"{description}. See {sim.log}")


def module_base(pid):
    for row in Path(f"/proc/{pid}/maps").read_text().splitlines():
        fields = row.split(maxsplit=5)
        if row.endswith(str(BINARY)) and fields[2] == "00000000":
            return fields[0].split("-")[0]
    return None


@contextmanager
def depth_reader(sim, label, binary_hash):
    if binary_hash != DEPTH_BUILD:
        raise RuntimeError(
            "The read-only probe offsets require the audited ChildReach build"
        )
    directory = OUT / "runtime" / label
    script = directory / "depth_probe.py"
    script.parent.mkdir(parents=True, exist_ok=True)
    script.write_text(DEPTH_PROBE)
    path = directory / "depth_stream.bin"
    path.unlink(missing_ok=True)
    wait_for(
        sim,
        lambda: sim.log.exists()
        and "LoadMap Load map complete" in sim.log.read_text(errors="replace"),
        "Unreal did not finish loading the map",
    )
    base = module_base(sim.process.pid)
    if not base:
        raise RuntimeError(f"Cannot locate {BINARY} in process maps")
    log_path = OUT / "logs" / f"{label}.gdb.log"
    with log_path.open("wb") as log:
        debugger = subprocess.Popen(
            [
                "gdb",
                "-nx",
                "-q",
                "-batch",
                "-iex",
                "set auto-solib-add off",
                "-iex",
                "set debuginfod enabled off",
                "-p",
                str(sim.process.pid),
                "-ex",
                f"source {script}",
                "-ex",
                "continue",
            ],
            stdout=log,
            stderr=subprocess.STDOUT,
            env=dict(
                os.environ,
                MOTION_AUDIT_MODULE_BASE=base,
                MOTION_AUDIT_DEPTH_STREAM=str(path),
            ),
        )
        try:
            wait_for(
                sim,
                lambda: path.exists() or debugger.poll() is not None,
                f"Depth debugger did not attach. See {log_path}",
                seconds=35,
            )
            with path.open("r+b") as stream:
                wait_for(
                    sim,
                    lambda: path.stat().st_size >= 6 or debugger.poll() is not None,
                    f"Depth debugger did not initialize. See {log_path}",
                    seconds=15,
                )
                if stream.read(6) != b"READY\n":
                    raise RuntimeError(
                        f"Depth debugger handshake failed. See {log_path}"
                    )
                yield stream
        finally:
            sim.close()
            try:
                debugger.wait(timeout=20)
            except subprocess.TimeoutExpired:
                debugger.terminate()
                debugger.wait(timeout=10)
            path.unlink(missing_ok=True)


def depth_frames(stream, state, repetitions=1):
    """Decode both views and cross-check every pixel mask against native counts."""
    for _ in range(repetitions):
        result = {}
        for view in VIEWS:
            counts = state[view + "_pixels"]
            labels = (
                ("target", "goal", "foil") if len(counts) == 3 else ("target", "foil")
            )
            pose = np.frombuffer(stream.read(56), "<f8")
            if len(pose) != 7 or not np.isclose(np.linalg.norm(pose[:4]), 1):
                raise RuntimeError(f"Invalid depth camera transform for {view}")
            scene = read_depth(stream)
            groups = {}
            for label, (p, v) in zip(labels, counts, strict=True):
                depth = read_depth(stream)
                projected = np.isfinite(depth) & (depth > 0.1) & (depth < 180)
                visible = projected & (
                    np.abs(np.where(projected, depth, 0) - scene) <= 0.12
                )
                if (p, v) != (projected.sum(), visible.sum()):
                    raise RuntimeError(
                        f"Depth disagrees with native counts at {state['tick']} {view} {label}: "
                        f"socket={(p, v)} buffer={(projected.sum(), visible.sum())}"
                    )
                groups[label] = (projected, visible)
            result[view] = (pose, scene, groups)
    if stream.read(1):
        raise RuntimeError("Unexpected extra bytes in depth stream")
    # Unreal is blocked in ReadAction. The writer keeps its own file position,
    # so retain the consumed offset and avoid touching the live file.
    return result


def read_depth(stream):
    n = WIDTH * HEIGHT
    low = np.frombuffer(stream.read(n), np.uint8)
    high = np.frombuffer(stream.read(n), np.uint8)
    if len(low) != n or len(high) != n:
        raise RuntimeError("Incomplete native depth frame")
    return (
        (low.astype(np.uint16) | (high.astype(np.uint16) << 8))
        .view(np.float16)
        .astype(np.float32)
        .reshape(HEIGHT, WIDTH)
    )


def contrast(rgb, groups):
    projected, visible = groups["target"]
    other = np.logical_or.reduce(
        [mask[0] for name, mask in groups.items() if name != "target"]
    )
    border = binary_dilation(projected, iterations=5) & ~binary_dilation(
        projected, iterations=1
    )
    border &= ~other
    result = dict(
        target_samples=int(visible.sum()), background_samples=int(border.sum())
    )
    if not visible.any() or not border.any():
        return result
    target = rgb[visible].astype(np.float64)
    background = rgb[border].astype(np.float64)
    target_luma = float(np.median(target @ LUMA))
    background_luma = float(np.median(background @ LUMA))
    rgb_distance = float(
        np.linalg.norm(target - np.median(background, axis=0), axis=1).mean()
    )
    delta = target_luma - background_luma
    return dict(
        **result,
        target_median_luma=target_luma,
        background_median_luma=background_luma,
        signed_luma_delta=delta,
        abs_luma_delta=abs(delta),
        mean_rgb_euclidean=rgb_distance,
        severe=bool(len(target) >= 5 and abs(delta) <= 10 and rgb_distance <= 25),
    )


def floor_leg_triangles():
    """Select rigid lower-leg/foot triangles from the audited seated mesh.

    The floor pose bakes the leg positions. The arm skin palette's bone zero
    leaves these points fixed while the torso and arms deform.
    """
    content = PROJECT / "Content/PlayV2"
    mesh = (content / "floor.bin").read_bytes()
    weights = (content / "arm_skin.bin").read_bytes()
    if mesh[:4] != b"CVR1" or weights[:4] != b"CVA1":
        raise RuntimeError("Unrecognized floor rig format")
    offset, skin = 116, 184
    parts = []
    for _ in range(3):
        n, m = struct.unpack_from("<ii", mesh, offset)
        if n != struct.unpack_from("<i", weights, skin)[0]:
            raise RuntimeError("Floor mesh and skin section sizes differ")
        points = np.frombuffer(mesh, "<f4", n * 13, offset + 8).reshape(n, 13)[:, :3]
        faces = np.frombuffer(mesh, "<i4", m, offset + 8 + 52 * n).reshape(-1, 3)
        joints = np.frombuffer(weights, "u1", n * 4, skin + 4).reshape(n, 4)
        influence = np.frombuffer(weights, "<f4", n * 4, skin + 4 + 4 * n).reshape(n, 4)
        rigid = ((joints == 0) | (influence == 0)).all(axis=1)
        # Forward or lateral to the seat. Includes trouser legs and bare feet.
        legs = (
            rigid
            & (points[:, 2] < 13)
            & ((points[:, 0] > 13) | (abs(points[:, 1]) > 12))
        )
        parts.append(points[faces[legs[faces].all(axis=1)]])
        offset += 8 + 52 * n + 4 * m
        skin += 4 + 20 * n
    return np.concatenate(parts).astype(np.float64)


@lru_cache
def leg_triangles():
    return floor_leg_triangles()


def camera_axes(quaternion):
    x, y, z, w = quaternion
    return np.array(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ]
    )


def raster_depth(camera_triangles):
    """Rasterize perspective-correct linear depth at policy pixel centers."""
    depth = np.full((HEIGHT, WIDTH), np.inf)
    for triangle in camera_triangles:
        z = triangle[:, 0]
        if (z <= 0.5).any():
            continue
        x = WIDTH / 2 + (WIDTH / 2) * triangle[:, 1] / z
        y = HEIGHT / 2 - (WIDTH / 2) * triangle[:, 2] / z
        left, right = (
            max(0, int(np.ceil(x.min() - 0.5))),
            min(WIDTH, int(np.floor(x.max() + 0.5))),
        )
        top, bottom = (
            max(0, int(np.ceil(y.min() - 0.5))),
            min(HEIGHT, int(np.floor(y.max() + 0.5))),
        )
        if left >= right or top >= bottom:
            continue
        area = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
        if abs(area) <= 1e-10:
            continue
        xx = np.arange(left, right)[None, :] + 0.5 - x[2]
        yy = np.arange(top, bottom)[:, None] + 0.5 - y[2]
        a = ((y[1] - y[2]) * xx + (x[2] - x[1]) * yy) / area
        b = ((y[2] - y[0]) * xx + (x[0] - x[2]) * yy) / area
        c = 1 - a - b
        inside = (a >= 0) & (b >= 0) & (c >= 0)
        patch = depth[top:bottom, left:right]
        patch[inside] = np.minimum(
            patch[inside], 1 / (a[inside] / z[0] + b[inside] / z[1] + c[inside] / z[2])
        )
    return depth


def foot_overlap(geometry, state, spec):
    pose, scene, groups = geometry
    origin, axes = pose[4:], camera_axes(pose[:4])
    legs = raster_depth((leg_triangles() + state["base"] - origin) @ axes)
    visible = np.isfinite(legs) & (np.abs(legs - scene) <= 0.12)
    xx, yy = np.meshgrid(
        np.arange(WIDTH) + 0.5 - WIDTH / 2, HEIGHT / 2 - np.arange(HEIGHT) - 0.5
    )
    directions = (
        axes[:, 0]
        + xx[..., None] * axes[:, 1] / (WIDTH / 2)
        + yy[..., None] * axes[:, 2] / (WIDTH / 2)
    )
    with np.errstate(divide="ignore", invalid="ignore"):
        distance = (state["goal"][2] - origin[2]) / directions[..., 2]
        relative_xy = (
            origin[:2] + distance[..., None] * directions[..., :2] - state["goal"][:2]
        )
    bounds = np.array(spec["bounds"])
    half = max(4.8, float(np.ptp(bounds[:, :2], axis=0).max()) / 2 + 1.8)
    goal = (distance > 0.5) & np.all(np.abs(relative_xy) <= half, axis=2)
    covered = visible & (legs < distance)
    goal_overlap = int((covered & goal).sum())
    goal_pixels = int(goal.sum())
    bottom = int(visible[HEIGHT // 2 :].sum())
    percent = 100 * goal_overlap / goal_pixels if goal_pixels else None
    edges = groups["goal"][0]
    return dict(
        visible_leg_px=int(visible.sum()),
        bottom_half_leg_px=bottom,
        bottom_half_leg_percent=100 * bottom / (WIDTH * HEIGHT / 2),
        projected_goal_px=goal_pixels,
        leg_goal_overlap_px=goal_overlap,
        leg_goal_overlap_percent=percent,
        projected_goal_edge_px=int(edges.sum()),
        leg_goal_edge_overlap_px=int((covered & edges).sum()),
        leg_goal_edge_touch_px=int((covered & binary_dilation(edges)).sum()),
        severe=bool(percent is not None and percent >= 10),
    ), (visible, goal)


def summarize_capture(
    sim, obs, stream, spec, event, condition, *, evidence, repetitions=1
):
    state = sim.audit
    depths = depth_frames(stream, state, repetitions)
    views = {}
    for view in VIEWS:
        rgb = policy_frame(obs[view])
        pose, _, groups = depths[view]
        views[view] = {
            "camera_transform_xyzw_xyz": pose.tolist(),
            "pixels": {
                label: {
                    "projected": int(projected.sum()),
                    "visible": int(visible.sum()),
                    "frame_boundary_px": int(
                        projected[[0, -1], :].sum() + projected[1:-1, [0, -1]].sum()
                    ),
                }
                for label, (projected, visible) in groups.items()
            },
            "contrast": contrast(rgb, groups),
        }
        overlay = rgb.copy()
        target = groups["target"][1]
        overlay[target] = (
            0.55 * overlay[target] + 0.45 * np.array([255, 45, 70])
        ).astype(np.uint8)
        if (
            spec["scenario"] == "floor/push"
            and view == "head"
            and event != "terminal"
            and condition == FAMILIAR
        ):
            intrusion, (legs, goal) = foot_overlap(depths[view], state, spec)
            views[view]["foot_overlap"] = intrusion
            overlay[goal] = (
                0.65 * overlay[goal] + 0.35 * np.array([60, 170, 255])
            ).astype(np.uint8)
            overlay[legs] = (
                0.55 * overlay[legs] + 0.45 * np.array([255, 210, 45])
            ).astype(np.uint8)
        if evidence:
            folder = OUT / "evidence"
            folder.mkdir(exist_ok=True)
            name = f"{spec['scenario'].replace('/', '_')}_{spec['asset']}_{spec['seed']}_{event}_{view}_{'-'.join(condition)}.png"
            Image.fromarray(np.concatenate((rgb, overlay), axis=1)).save(folder / name)
    return views


def stationary_episode(sim, stream, scenario, asset, seed, *, plain_starts=False):
    matched = (scenario, asset) in MATCHED and seed < 64505
    was_warm = sim._warm_rgb
    obs = sim.reset(
        scenario,
        seed,
        "both",
        asset=asset,
        split="dev",
        room=FAMILIAR[0],
        finish=FAMILIAR[1],
        match_rooms=matched or plain_starts,
    )
    spec = sim.spec
    states = [dict(sim.audit)]
    expert = Expert(spec)
    events = {}

    def capture(event, initial=None, repetitions=1):
        before = dict(sim.audit)
        samples = {}
        conditions = CONDITIONS if matched else CONDITIONS[:2]
        if plain_starts and event == "start":
            conditions = (*CONDITIONS, ("plain", "familiar"))
        for condition in conditions:
            frame = (
                initial
                if condition == FAMILIAR and initial is not None
                else sim.observe(*condition)
            )
            if not same_native([before], [sim.audit]):
                raise RuntimeError(
                    f"Restyling advanced or changed physics at {scenario} {asset} {seed} {event}"
                )
            samples[condition_name(condition)] = summarize_capture(
                sim,
                frame,
                stream,
                spec,
                event,
                condition,
                evidence=seed < SEEDS.start + 2,
                repetitions=repetitions
                if initial is not None and condition == FAMILIAR
                else 1,
            )
        events[event] = dict(
            tick=before["tick"],
            decision=before["step"],
            right_palm_cm=before["palm"],
            right_tip_cm=before["tip"],
            conditions=samples,
        )
        if not sim.ended:
            sim.observe(*FAMILIAR, camera="none")
            if not same_native([before], [sim.audit]):
                raise RuntimeError("Disabling camera capture changed native physics")

    capture("start", obs, repetitions=1 if was_warm else 2)
    while not sim.ended:
        sim.step(expert.action(sim.audit))
        states.append(dict(sim.audit))
        if "contact" not in events and first_contact(sim.audit):
            capture("contact")
        if sim.ended:
            capture("terminal")
    return dict(
        seed=seed,
        foil=spec["foil"],
        slot=spec["slot"],
        outcome=outcome(states),
        events=events,
    )


def stationary_audit(
    provenance, start, stop, stop_seed, *, highchair_plain_starts=False
):
    label = f"stationary_{start:02d}_{stop:02d}"
    path = OUT / f"{label}.json"
    data = (
        read_json(path)
        if path.exists()
        else dict(pairs={}, attempts=[], sha256=provenance)
    )
    if data["sha256"] != provenance:
        raise RuntimeError(f"Cannot resume {path}: simulator files changed")
    with (
        world(label, "-BenchVisibility") as sim,
        depth_reader(
            sim, label, provenance[str(BINARY.relative_to(PROJECT))]
        ) as stream,
    ):
        data["attempts"].append(
            dict(
                host=platform.node(),
                job_id=os.environ["SLURM_JOB_ID"],
                argv=sim.process.args,
                log=str(sim.log),
            )
        )
        for scenario, asset in PAIRS[start:stop]:
            key = f"{scenario} {asset}"
            rows = data["pairs"].setdefault(key, [])
            done = {row["seed"] for row in rows}
            for seed in SEEDS:
                if seed in done or seed >= stop_seed:
                    continue
                rows.append(
                    stationary_episode(
                        sim,
                        stream,
                        scenario,
                        asset,
                        seed,
                        plain_starts=highchair_plain_starts
                        and scenario.startswith("highchair/"),
                    )
                )
                if len(rows) == 1 or len(rows) % 5 == 0 or seed + 1 == stop_seed:
                    write_json(path, data)
                    print(
                        key,
                        f"{len(rows)}/{len(SEEDS)}",
                        f"expert {sum(row['outcome']['success'] for row in rows)}/{len(rows)}",
                        flush=True,
                    )
        write_json(path, data)


def distribution(values):
    if not values:
        return dict(n=0, min=None, p05=None, median=None, max=None)
    return dict(
        n=len(values),
        min=min(values),
        p05=float(np.percentile(values, 5)),
        median=float(np.median(values)),
        max=max(values),
    )


def pixel_distribution(values):
    return dict(
        **distribution(values),
        count_below_48px=sum(value < 48 for value in values),
        count_zero_px=values.count(0),
    )


def samples(rows, event, view, condition=FAMILIAR):
    name = condition_name(condition)
    for row in rows:
        entry = row["events"].get(event)
        if entry is not None and name in entry["conditions"]:
            yield row["seed"], entry["conditions"][name][view]


def visibility_summary(rows):
    result = {}
    entities = {
        view: tuple(next(samples(rows, "start", view))[1]["pixels"]) for view in VIEWS
    }
    for event in MOMENTS:
        result[event] = {}
        for view in VIEWS:
            observations = list(samples(rows, event, view))
            result[event][view] = {
                label: dict(
                    visible_pixels=pixel_distribution(
                        [
                            sample["pixels"][label]["visible"]
                            for _, sample in observations
                        ]
                    ),
                    projected_pixels=distribution(
                        [
                            sample["pixels"][label]["projected"]
                            for _, sample in observations
                        ]
                    ),
                )
                for label in entities[view]
            }
    return result


CONTRAST_METRICS = (
    "target_median_luma",
    "background_median_luma",
    "signed_luma_delta",
    "abs_luma_delta",
    "mean_rgb_euclidean",
)


def contrast_summary(rows, conditions):
    result = {}
    for condition in conditions:
        result[condition_name(condition)] = {}
        for event in MOMENTS:
            result[condition_name(condition)][event] = {}
            for view in VIEWS:
                values = [
                    entry["contrast"]
                    for _, entry in samples(rows, event, view, condition)
                ]
                result[condition_name(condition)][event][view] = dict(
                    **{
                        metric: distribution(
                            [value[metric] for value in values if metric in value]
                        )
                        for metric in CONTRAST_METRICS
                    },
                    count_severe=sum(value.get("severe", False) for value in values),
                    count_unmeasurable=sum(
                        "abs_luma_delta" not in value for value in values
                    ),
                )
    return result


def matched_summary(rows):
    rows = [row for row in rows if row["seed"] < 64505]
    changes = {}
    for event in MOMENTS:
        changes[event] = {}
        for view in VIEWS:
            familiar = dict(samples(rows, event, view))
            neutral = dict(samples(rows, event, view, MATCHED_NEUTRAL))
            entries = []
            for seed in sorted(familiar.keys() & neutral.keys()):
                before, after = familiar[seed]["contrast"], neutral[seed]["contrast"]
                entries.append(
                    dict(
                        seed=seed,
                        **{
                            metric: after[metric] - before[metric]
                            for metric in CONTRAST_METRICS
                            if metric in before and metric in after
                        },
                    )
                )
            changes[event][view] = dict(
                per_seed=entries,
                **{
                    metric: distribution(
                        [entry[metric] for entry in entries if metric in entry]
                    )
                    for metric in CONTRAST_METRICS
                },
            )
    return dict(
        seeds=[row["seed"] for row in rows],
        contrasts=contrast_summary(rows, (FAMILIAR, MATCHED_NEUTRAL)),
        plain_neutral_minus_playroom_familiar=changes,
    )


def foot_summary(rows):
    result = {}
    for event in ("start", "contact"):
        values = {
            seed: entry["foot_overlap"] for seed, entry in samples(rows, event, "head")
        }
        labels = sorted(
            {key for value in values.values() for key in value if key != "severe"}
        )
        result[event] = dict(
            **{
                label: distribution(
                    [
                        value[label]
                        for value in values.values()
                        if value[label] is not None
                    ]
                )
                for label in labels
            },
            seeds_with_any_goal_overlap=[
                seed
                for seed, value in values.items()
                if value["leg_goal_overlap_px"] > 0
            ],
            seeds_with_severe_goal_overlap=[
                seed for seed, value in values.items() if value["severe"]
            ],
        )
    return result


def gates(rows):
    start = {
        view: [
            seed
            for seed, sample in samples(rows, "start", view)
            if sample["pixels"]["target"]["visible"] < 48
        ]
        for view in VIEWS
    }
    contact = {
        view: [
            seed
            for seed, sample in samples(rows, "contact", view)
            if sample["pixels"]["target"]["visible"] == 0
        ]
        for view in VIEWS
    }
    missing = [row["seed"] for row in rows if "contact" not in row["events"]]
    low_contrast = {
        event: {
            view: [
                seed
                for seed, sample in samples(rows, event, view)
                if sample["contrast"].get("severe", False)
            ]
            for view in VIEWS
        }
        for event in ("start", "contact")
    }
    feet = {
        event: [
            seed
            for seed, sample in samples(rows, event, "head")
            if sample.get("foot_overlap", {}).get("severe", False)
        ]
        for event in ("start", "contact")
    }
    visibility_fail = set().union(*start.values(), *contact.values())
    contrast_fail = set().union(
        *(ids for views in low_contrast.values() for ids in views.values())
    )
    foot_fail = set().union(*feet.values())
    failures = visibility_fail | contrast_fail | foot_fail
    return dict(
        start_below_48_px=start,
        contact_zero_px=contact,
        missing_contact=missing,
        severe_contrast=low_contrast,
        severe_foot_goal_overlap=feet,
        visibility_failed_seeds=sorted(visibility_fail),
        visibility_passed_seeds=sorted(set(SEEDS) - visibility_fail - set(missing)),
        failed_seeds=sorted(failures),
        passed_seeds=sorted(set(SEEDS) - failures - set(missing)),
        visibility_status="fail"
        if visibility_fail
        else "incomplete"
        if missing
        else "pass",
        status="fail" if failures else "incomplete" if missing else "pass",
    )


def summarize_pair(scenario, asset, rows):
    failed = gates(rows)
    return dict(
        scenario=scenario,
        asset=asset,
        attempts=len(rows),
        expert_successes=sum(row["outcome"]["success"] for row in rows),
        visibility=visibility_summary(rows),
        contrast=contrast_summary(rows, (FAMILIAR, NEUTRAL)),
        matched_room_finish=matched_summary(rows)
        if (scenario, asset) in MATCHED
        else None,
        floor_leg_intrusion=foot_summary(rows) if scenario == "floor/push" else None,
        gates=failed,
        starts=rows,
    )


def gate_totals(pairs):
    result = dict(
        pairs=len(pairs),
        starts=sum(pair["attempts"] for pair in pairs),
        expert_successes=sum(pair["expert_successes"] for pair in pairs),
        no_contact_starts=sum(len(pair["gates"]["missing_contact"]) for pair in pairs),
    )
    for prefix, key, pass_key, fail_key in (
        (
            "visibility",
            "visibility_status",
            "visibility_passed_seeds",
            "visibility_failed_seeds",
        ),
        ("combined", "status", "passed_seeds", "failed_seeds"),
    ):
        result[prefix] = dict(
            **{
                f"pairs_{status}": sum(pair["gates"][key] == status for pair in pairs)
                for status in ("pass", "fail", "incomplete")
            },
            starts_pass=sum(len(pair["gates"][pass_key]) for pair in pairs),
            starts_fail=sum(len(pair["gates"][fail_key]) for pair in pairs),
        )
        result[prefix]["starts_incomplete"] = (
            result["starts"]
            - result[prefix]["starts_pass"]
            - result[prefix]["starts_fail"]
        )
    for moment, field in (
        ("start", "start_below_48_px"),
        ("contact", "contact_zero_px"),
    ):
        result[moment] = {
            view: dict(
                starts_fail=sum(len(pair["gates"][field][view]) for pair in pairs),
                pairs_with_failures=sum(
                    bool(pair["gates"][field][view]) for pair in pairs
                ),
            )
            for view in VIEWS
        }
        result[moment]["either_view"] = {
            "starts_fail": sum(
                len(set().union(*pair["gates"][field].values())) for pair in pairs
            ),
            "pairs_with_failures": sum(
                any(pair["gates"][field].values()) for pair in pairs
            ),
        }
    return result


def rendered_device(path):
    marker = "LogVulkanRHI: Display: - DeviceName: "
    matches = [
        line.partition(marker)[2].strip()
        for line in path.read_text(errors="replace").splitlines()
        if marker in line
    ]
    if not matches or "NVIDIA A100" not in matches[-1]:
        raise RuntimeError(f"Cannot verify NVIDIA A100 Vulkan in {path}")
    return matches[-1]


def motion_depth_audit():
    rows = read_json(OUT / "motion.json")
    episodes = {}
    with world("motion_depth", "-BenchVisibility") as sim:
        for (name, scenario, asset, seed, _), row in zip(MOTION, rows, strict=True):
            states, commands, _ = run(
                sim,
                scenario,
                seed,
                camera="both",
                split="dev",
                asset=asset,
                room="everyday",
                finish="familiar",
                actions=row["actions"],
            )
            if (
                outcome(states) != row["standard"]
                or len(commands) != row["actions_sent"]
            ):
                raise RuntimeError(
                    f"{name}: depth observations changed the motion outcome"
                )
            episodes[name] = [
                dict(
                    tick=state["tick"],
                    **{
                        view: dict(
                            projected_px=state[view + "_pixels"][0][0],
                            visible_px=state[view + "_pixels"][0][1],
                        )
                        for view in VIEWS
                    },
                )
                for state in states
            ]
            print(name, len(states), "native depth observations", flush=True)
        write_json(
            OUT / "motion_depth.json",
            dict(
                host=platform.node(),
                job_id=os.environ["SLURM_JOB_ID"],
                argv=sim.process.args,
                device=rendered_device(sim.log),
                episodes=episodes,
            ),
        )


def assemble_report(provenance, motion_job, *, filename="report.json"):
    segments, workers = {}, []
    for path in sorted(OUT.glob("stationary_[0-9][0-9]_[0-9][0-9].json")):
        data = read_json(path)
        if data["sha256"] != provenance:
            raise RuntimeError(f"Simulator files differ from {path}")
        for key, runs in data["pairs"].items():
            if key in segments:
                raise RuntimeError(f"Overlapping audit shards for {key}")
            segments[key] = runs
        workers.extend(data["attempts"])
    motion = read_json(OUT / "motion.json")
    motion_depth = read_json(OUT / "motion_depth.json")
    for (name, *_), row in zip(MOTION, motion, strict=True):
        if row["rig"]["sha256"] != provenance:
            raise RuntimeError(f"{name} used different simulator files")
        if row["actions_sent"] != len(row["actions"]):
            raise RuntimeError(f"{name} did not consume its full command stream")
        row["keyframe_ticks"] = {
            event: None if index is None else row["observation_ticks"][index]
            for event, index in row["keyframes"].items()
        }
        row["target_visibility_by_observation"] = motion_depth["episodes"][name]
        if row["observation_ticks"] != [
            entry["tick"] for entry in motion_depth["episodes"][name]
        ]:
            raise RuntimeError(f"{name} depth replay has different observation ticks")
    for worker in workers:
        worker["device"] = rendered_device(Path(worker["log"]))
    pairs = []
    for scenario, asset in PAIRS:
        rows = sorted(segments[f"{scenario} {asset}"], key=lambda row: row["seed"])
        if [row["seed"] for row in rows] != list(SEEDS):
            raise RuntimeError(f"Incomplete or duplicate seeds for {scenario} {asset}")
        pairs.append(summarize_pair(scenario, asset, rows))
    report = dict(
        purpose="ChildPlay v2 policy-camera motion and Stationary Core v2a visibility audit",
        method=dict(
            camera_audit_flag="-BenchVisibility (native DepthView, 224x168)",
            policy_frame="Native 384x288 RGB resized to 224x168 with the benchmark's Pillow bilinear preprocessing",
            native_depth="Unreal scene and per-entity silhouette, 0.1 < z < 180 cm and <= 0.12 cm from scene depth. Native counts checked against the copied buffers.",
            events="Start after simulator warmup, first observation with contact/hit/grip, and terminal. Contact and terminal may share a tick. Contact metrics omit starts without a contact.",
            quantiles="Linear percentile interpolation across observed seeds",
            motion_parity_fields=FIELDS,
            numeric_gates="At least 48 visible target pixels at start and above zero at observed contact in both views on every seed",
            contrast="Rec.709 luma on 8-bit RGB. Use visible target pixels and a local 2-to-5 px Manhattan dilation ring around the projected target, excluding projected foil and goal. RGB distance is the mean target-pixel Euclidean distance to the background ring's channel-wise median RGB.",
            severe_contrast="Audit screening threshold at start or contact: at least five visible target pixels, absolute median luma delta <= 10 on a 0–255 scale, and mean RGB distance <= 25 in 8-bit RGB units",
            foot_overlap="Software reprojection of rigid lower-leg/foot triangles from the installed floor mesh (rest z < 13 cm and either x > 13 cm or |y| > 12 cm). Pixel centers matched against native head scene depth within 0.12 cm. Goal footprint is the projected scoring square at the native marker height, excluding body behind the goal plane. Approximate geometric leg segmentation.",
            severe_foot_overlap="Audit screening threshold at start or contact: visible leg or foot triangles overlap >= 10% of the projected push-goal interior in the head view",
            match="Each audited pose is captured without advancing physics in playroom/familiar and playroom/neutral. The four specified pairs also include plain/neutral on seeds 64500–64504.",
        ),
        provenance=dict(
            project_root=str(PROJECT),
            sha256=provenance,
            motion=dict(
                slurm_job_id=motion_job,
                devices={
                    label: rendered_device(OUT / "logs" / f"motion_{label}.log")
                    for label in ("standard", "body")
                },
                ffmpeg=get_ffmpeg_exe(),
            ),
            motion_depth={
                key: value for key, value in motion_depth.items() if key != "episodes"
            },
            stationary_workers=workers,
        ),
        motion=motion,
        policy_view_keymoments=str(OUT / "policy_view_keymoments.jpg"),
        stationary=dict(
            seeds=list(SEEDS), split="dev", totals=gate_totals(pairs), pairs=pairs
        ),
    )
    write_json(OUT / filename, report)
    print(report["stationary"]["totals"], flush=True)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "stage", choices=("motion", "motion-depth", "stationary", "report")
    )
    parser.add_argument("--pairs", type=int, nargs=2, default=(0, len(PAIRS)))
    parser.add_argument("--stop-seed", type=int, default=SEEDS.stop)
    parser.add_argument("--motion-job-id")
    args = parser.parse_args()
    if not 0 <= args.pairs[0] < args.pairs[1] <= len(PAIRS):
        parser.error("--pairs must specify a nonempty slice of the audit inventory")
    if not SEEDS.start < args.stop_seed <= SEEDS.stop:
        parser.error("--stop-seed is an exclusive end within the audit seed range")
    if args.stage != "report" and (
        not platform.node().startswith("della-") or not os.environ.get("SLURM_JOB_ID")
    ):
        parser.error("launch the audit on Della via srun")
    OUT.mkdir(parents=True, exist_ok=True)
    provenance = {str(path.relative_to(PROJECT)): file_sha(path) for path in RIG_FILES}
    if args.stage == "motion":
        motion_audit(provenance)
    elif args.stage == "motion-depth":
        motion_depth_audit()
    elif args.stage == "stationary":
        stationary_audit(provenance, *args.pairs, args.stop_seed)
    else:
        assemble_report(provenance, args.motion_job_id)
    if provenance != {
        str(path.relative_to(PROJECT)): file_sha(path) for path in RIG_FILES
    }:
        raise RuntimeError("The audited simulator files changed during the run")


if __name__ == "__main__":
    main()
