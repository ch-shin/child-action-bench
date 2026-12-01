"""Export stationary ChildPlay trajectories to a camera-aligned 3D geometry bundle."""

import argparse
import hashlib
import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from shutil import copyfile

import numpy as np

from .catalog import ASSETS, PROJECT
from .hybrid_raster import NEAR_CM, conditioning_edges, rasterize
from .hybrid_rig import Reader, euler_xyz, read_head, read_rig, rotator, skin_meshes
from .scenery import furnish

VIEWS = ("head", "fixed")
CLASSES = (
    "background",
    "support_surface",
    "target_object",
    "target_lid",
    "foil_object",
    "child_hand_arm",
    "goal_marker",
    "room_furniture_clutter",
)
CONTENT = PROJECT / "Content/PlayV2"
FREEZE = PROJECT / "results/core_v2a_freeze/manifest.json"
DIRECTORY = Path(__file__).resolve().parent


@lru_cache
def frozen_manifest():
    manifest = json.loads(FREEZE.read_text())
    for filename, digest in manifest["sha256"].items():
        # The camera reconstruction relies on unchanged rigs and engine
        # configuration. The catalog is additive and replay validates telemetry.
        if filename.startswith("Config/") or filename.endswith(".bin"):
            if hashlib.sha256((PROJECT / filename).read_bytes()).hexdigest() != digest:
                raise ValueError(f"Frozen asset SHA-256 mismatch for {filename}")
    return manifest


@lru_cache
def prop(key):
    if (
        key != Path(key).name
        or key not in ASSETS
        and not (key.endswith("_lid") and key.removesuffix("_lid") in ASSETS)
    ):
        raise ValueError(f"Unknown render mesh {key!r}")
    mesh = Reader(CONTENT / f"{key}.mesh", b"CPV2")
    n, m, _ = mesh.ints(3)
    vertices = mesh.floats(n, 9)
    faces = mesh.ints(m).reshape(-1, 3)
    return vertices[:, :3], vertices[:, 3:6], faces


@lru_cache
def static_mesh(key):
    with np.load(DIRECTORY / "hybrid_assets/static_lod0.npz") as data:
        vertices = data[f"{key}_vertices"][data[f"{key}_faces"]].reshape(-1, 3)
    faces = np.arange(len(vertices), dtype=np.int32).reshape(-1, 3)
    a, b, c = vertices[faces].transpose(1, 0, 2)
    # Unreal stores clockwise exterior faces in its world coordinate system.
    normals = np.repeat(np.cross(c - a, b - a), 3, axis=0)
    length = np.linalg.norm(normals, axis=-1, keepdims=True)
    np.divide(normals, length, where=length > 0, out=normals)
    return vertices, normals, faces


@dataclass
class Mesh:
    vertices: np.ndarray
    normals: np.ndarray
    faces: np.ndarray
    ids: np.ndarray


def transform(mesh, instance, location, rotation, scale=1):
    vertices, normals, faces = mesh
    return Mesh(
        rotation.apply(vertices * scale) + location,
        rotation.apply(normals / scale),
        faces,
        np.broadcast_to(np.uint8(instance), (len(faces),)),
    )


def pack_meshes(meshes):
    vertices, normals, faces, ids = [], [], [], []
    offset = 0
    for mesh in meshes:
        vertices.append(mesh.vertices)
        normals.append(mesh.normals)
        faces.append(mesh.faces + offset)
        ids.append(mesh.ids)
        offset += len(mesh.vertices)
    return Mesh(*(np.concatenate(items) for items in (vertices, normals, faces, ids)))


def build_room(spec, instances):
    pieces = spec["pieces"] if "pieces" in spec else furnish(spec)
    meshes = []
    for number, piece in enumerate(pieces):
        shape = piece[0]
        location, size = np.array(piece[1:4]), np.array(piece[4:7])
        yaw, pitch, roll = piece[11:14]
        rotation = rotator(pitch, yaw, roll)
        if shape in ("chair", "sofa"):
            mesh = static_mesh(shape)
            vertices = mesh[0]
            scale = size[0] / np.ptp(vertices, axis=0).max()
            location[2] -= scale * vertices[:, 2].min()
        elif shape in ("cube", "wood", "linen", "cylinder", "sphere"):
            mesh = static_mesh("cube" if shape in ("wood", "linen") else shape)
            scale = size / 100
        else:
            mesh, scale = prop(shape), size
        instance = len(instances)
        instances.append(
            {"name": f"room_{number}_{shape}", "class_id": 1 if piece[10] else 7}
        )
        meshes.append(transform(mesh, instance, location, rotation, scale))
    return meshes


def goal_meshes(spec):
    skill = spec["skill"]
    goal = np.asarray(spec["goal"])
    identity = rotator(0, 0, 0)
    if skill == "place":
        yield transform(prop(spec["receiver"]), 6, goal, identity)
    if skill == "push":
        lower, upper = np.asarray(spec["bounds"])
        half = max(4.8, (upper - lower)[:2].max() / 2 + 1.8)
        for axis in (0, 1):
            for sign in (-1, 1):
                center = goal.copy()
                center[axis] += sign * half
                size = np.array([2 * half, 2 * half, 0.08])
                size[axis] = 0.35
                yield transform(static_mesh("cube"), 6, center, identity, size / 100)


def actor_poses(spec, state):
    positions = {
        "target": np.asarray(state["object"]),
        "foil": np.asarray(state["foil_position"]),
        "palm": np.asarray(state["palm"]),
        "tip": np.asarray(state["tip"]),
        "goal": np.asarray(state["goal"]),
    }
    angles = {
        "target": state["object_rotation"],
        "foil": state["foil_rotation"],
        "palm": state["hand_state"][6:9],
    }
    rotations = {name: euler_xyz(euler) for name, euler in angles.items()}
    if "base_yaw" in state:
        rotations["palm"] = rotator(0, state["base_yaw"], 0) * rotations["palm"]
    if spec["skill"] == "open":
        positions["target_lid"] = positions["target"] + rotations["target"].apply(
            spec["pivot"]
        )
        rotations["target_lid"] = euler_xyz(state["lid_rotation"])
    if spec["foil_pivot"]:
        positions["foil_lid"] = positions["foil"] + rotations["foil"].apply(
            spec["foil_pivot"]
        )
        rotations["foil_lid"] = rotations["foil"]
    return positions, rotations


def dynamic_meshes(spec, state, rig, trunk, spine, positions, rotations):
    assets = {"target": (spec["asset"], 2), "foil": (spec["foil"], 4)}
    if "target_lid" in positions:
        assets["target_lid"] = (spec["asset"] + "_lid", 3)
    if "foil_lid" in positions:
        assets["foil_lid"] = (spec["foil"] + "_lid", 8)
    for name, (key, instance) in assets.items():
        yield transform(prop(key), instance, positions[name], rotations[name])
    for vertices, normals, faces, arm in skin_meshes(
        rig, state, trunk, spine, spec["pose"] == "floor"
    ):
        yield Mesh(vertices, normals, faces, np.where(arm, 5, 9).astype(np.uint8))
    facing = rotator(0, state["base_yaw"], 0)
    offset = facing.apply(spine - trunk.apply(spine)) + state["base"]
    for mesh in read_head(PROJECT / "Content/Reach/view_head.bin"):
        yield transform(mesh, 10, offset, facing * trunk)


def floor_trunks(spec, states):
    """Integrate exactly the Control() calls represented by successive decisions."""
    lean = np.zeros(3)
    previous = 0
    for state in states:
        tick = state["tick"]
        if spec["pose"] == "floor":
            x, y, z = np.asarray(state["hand_state"][3:6]) - spec["hand"]
            desired = np.clip(
                [0.58 * x - 0.24 * z, 0.48 * y, 0.3 * x], [-3, -5, -2], [8, 5, 4]
            )
            lean += (desired - lean) * (-np.expm1(-(tick - previous) / (30 * 0.16)))
        yield rotator(-lean[0], -lean[2], lean[1])
        previous = tick


def camera_matrices(spec, state, rig, view, trunk, spine, width, height, cameras):
    head = cameras["head"]
    if view == "head":
        facing = rotator(0, state["base_yaw"], 0)
        position = facing.apply(spine + trunk.apply(rig[0][8] - spine)) + state["base"]
        rotation = (
            facing * trunk * rotator(-82 + spec["pitch_jitter"], spec["yaw_jitter"], 0)
        )
        fov = head["horizontal_fov_deg"]
    else:
        landmark = "highchair" if spec["pose"] == "chair" else "floor"
        fixed = cameras["fixed"][landmark]
        position = fixed["location_cm"]
        rotation = rotator(*fixed["unreal_rotator_pitch_yaw_roll_deg"])
        fov = (
            fixed["horizontal_fov_deg"]
            if spec["pose"] in ("chair", "floor")
            else head["horizontal_fov_deg"]
        )
    ue = rotation.as_matrix()
    basis = np.column_stack((ue[:, 1], -ue[:, 2], ue[:, 0]))
    focal = width / (2 * np.tan(np.deg2rad(fov / 2)))
    intrinsic = np.array([[focal, 0, width / 2], [0, focal, height / 2], [0, 0, 1]])
    extrinsic = np.eye(4)
    extrinsic[:3, :3], extrinsic[:3, 3] = basis, position
    return intrinsic, extrinsic


def project(point, intrinsic, extrinsic):
    xyz = (point - extrinsic[:3, 3]) @ extrinsic[:3, :3]
    uv = (intrinsic @ xyz)[:2] / xyz[2] if xyz[2] >= NEAR_CM else None
    return xyz, uv


def mesh_bbox(mask):
    y, x = np.nonzero(mask)
    if not len(x):
        return None
    return [int(x.min()), int(y.min()), int(x.max() + 1), int(y.max() + 1)]


def frame_view(mesh, intrinsic, extrinsic, height, width, view):
    faces = mesh.ids != 10 if view == "head" else np.ones(len(mesh.ids), dtype=bool)
    basis = extrinsic[:3, :3]
    vertices = np.einsum("ij,jk->ik", mesh.vertices - extrinsic[:3, 3], basis)
    return rasterize(
        vertices,
        np.einsum("ij,jk->ik", mesh.normals, basis),
        mesh.faces[faces],
        mesh.ids[faces],
        intrinsic,
        height,
        width,
    )


def scene_keypoints(positions, rotations, intrinsic, extrinsic, instance):
    actor_ids = {
        "target": 2,
        "target_lid": 3,
        "foil": 4,
        "foil_lid": 8,
        "palm": 5,
        "tip": 5,
        "goal": 6,
    }
    result = {}
    for name, point in positions.items():
        xyz, uv = project(point, intrinsic, extrinsic)
        local = rotations[name].as_matrix() if name in rotations else None
        result[name] = {
            "world_cm": point.tolist(),
            "camera_cm": xyz.tolist(),
            "pixel_xy": uv.tolist() if uv is not None else None,
            "rotation_world": local.tolist() if local is not None else None,
            "rotation_camera": (extrinsic[:3, :3].T @ local).tolist()
            if local is not None
            else None,
            "visible_bbox_xyxy": mesh_bbox(instance == actor_ids[name]),
        }
    return result


def validate_states(spec, states):
    if spec["route"]:
        raise ValueError(
            "The frozen stationary exporter does not support locomotion rigs"
        )
    if not states or states[0]["step"] != 0 or states[0]["tick"] != 0:
        raise ValueError("Export needs the complete ordered audit history from reset")
    for i, state in enumerate(states[1:], 1):
        if state["step"] != i or not 1 <= state["tick"] - states[i - 1]["tick"] <= 3:
            raise ValueError("Missing or repeated decisions in the audit history")


def build_episode(spec, states, *, rgb=None, resolution="policy", provenance=None):
    """Build both camera views from an ordered sequence of ChildPlay.audit dictionaries."""
    validate_states(spec, states)
    manifest = frozen_manifest()
    cameras = manifest["cameras"]
    width, height = cameras[f"{resolution}_frame_width_height_px"]
    if rgb is not None:
        for view in VIEWS:
            if (
                np.shape(rgb[view]) != (len(states), height, width, 3)
                or rgb[view].dtype != np.uint8
            ):
                raise ValueError(
                    f"{view} RGB does not match the requested frame grid or audit count"
                )
    instances = [
        {"name": "background", "class_id": 0},
        {"name": "reserved_support_surface", "class_id": 1},
        {"name": "target", "class_id": 2},
        {"name": "target_lid", "class_id": 3},
        {"name": "foil", "class_id": 4},
        {"name": "child_hand_arm", "class_id": 5},
        {"name": "goal_marker", "class_id": 6},
        {"name": "reserved_room_furniture_clutter", "class_id": 7},
        {"name": "foil_lid", "class_id": 4},
        {"name": "child_body", "class_id": 0},
        {"name": "child_head", "class_id": 0},
    ]
    static = pack_meshes([*build_room(spec, instances), *goal_meshes(spec)])
    class_lut = np.array([r["class_id"] for r in instances], dtype=np.uint8)
    rig = read_rig(CONTENT, spec["pose"])
    spine = np.asarray(
        cameras["head"]["floor_episode_extrinsics"]["spine_pivot_in_rig_cm"]
    )
    buffers = {
        key: []
        for key in ("depth_cm", "instance", "semantic", "normals_camera", "edges")
    }
    frames, dynamic_vertices = [], []
    for state, trunk in zip(states, floor_trunks(spec, states)):
        positions, rotations = actor_poses(spec, state)
        moving = pack_meshes(
            dynamic_meshes(spec, state, rig, trunk, spine, positions, rotations)
        )
        dynamic_vertices.append(moving.vertices.astype(np.float32))
        mesh = pack_meshes([static, moving])
        frame = {"tick": state["tick"], "step": state["step"], "views": {}}
        per_view = {key: [] for key in buffers}
        for view in VIEWS:
            intrinsic, extrinsic = camera_matrices(
                spec, state, rig, view, trunk, spine, width, height, cameras
            )
            depth, instance, normals = frame_view(
                mesh, intrinsic, extrinsic, height, width, view
            )
            per_view["depth_cm"].append(depth)
            per_view["instance"].append(instance)
            per_view["semantic"].append(class_lut[instance])
            per_view["normals_camera"].append(normals)
            per_view["edges"].append(conditioning_edges(depth, instance, normals))
            frame["views"][view] = {
                "K": intrinsic.tolist(),
                "T_world_cam": extrinsic.tolist(),
                "keypoints": scene_keypoints(
                    positions, rotations, intrinsic, extrinsic, instance
                ),
            }
        for key in buffers:
            buffers[key].append(np.stack(per_view[key]))
        frames.append(frame)
    graph = {
        "schema_version": 1,
        "scenario": spec["scenario"],
        "seed": spec["seed"],
        "scene": {
            key: spec[key]
            for key in ("room", "finish", "asset", "foil", "pose", "layout", "slot")
        },
        "resolution_hw": [height, width],
        "view_order": VIEWS,
        "world": "Unreal X-forward Y-right Z-up, cm",
        "camera": "OpenCV X-right Y-down Z-forward, cm",
        "pixel_convention": "origin at upper-left image edge, centers at x+0.5/y+0.5",
        "T_world_cam_convention": "maps camera coordinates to Unreal world coordinates",
        "bbox_convention": "visible mask bounds, upper xy exclusive",
        "class_ids": dict(enumerate(CLASSES)),
        "instances": {i: row for i, row in enumerate(instances)},
        "frozen_binary_sha256": manifest["binary_sha256"],
        "provenance": provenance or {},
        "inferred": [
            "thumb pad from commanded aperture and index",
            "target lid translation from the hinge",
            "foil lid transform from the closed hinge",
        ],
        "frames": frames,
    }
    packed = {key: np.stack(value) for key, value in buffers.items()}
    packed["tick"] = np.array([state["tick"] for state in states], dtype=np.int64)
    if rgb is not None:
        packed["rgb"] = np.stack([rgb[view] for view in VIEWS], axis=1)
    geometry = {
        "static_vertices": static.vertices.astype(np.float32),
        "static_faces": static.faces,
        "static_instance": static.ids,
        "dynamic_vertices": np.stack(dynamic_vertices),
        "dynamic_faces": moving.faces,
        "dynamic_instance": moving.ids,
    }
    return graph, packed, geometry


def save_bundle(output, graph, buffers, geometry):
    output.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(output / "hybrid_bundle.npz", **buffers)
    np.savez_compressed(output / "scene_meshes.npz", **geometry)
    (output / "scene_graph.json").write_text(
        json.dumps(graph, indent=2, allow_nan=False) + "\n"
    )
    copyfile(
        DIRECTORY / "hybrid_assets/reconstruct_blender.py",
        output / "reconstruct_blender.py",
    )


def export_episode(
    spec, states, output, *, rgb=None, resolution="policy", provenance=None
):
    """Write a complete hybrid bundle for a recorded ChildPlay episode."""
    graph, buffers, geometry = build_episode(
        spec, states, rgb=rgb, resolution=resolution, provenance=provenance
    )
    save_bundle(output, graph, buffers, geometry)
    return graph


def read_frozen_demo(directory, room, finish):
    from .environment import ChildPlay

    frozen_manifest()
    episode = json.loads((directory / "episode.json").read_text())
    with np.load(directory / "controls.npz") as controls:
        actions, ticks = controls["action"], controls["tick"]
        proprio, state = controls["proprio"], controls["state"]
    if (
        not episode["replay_verified"]
        or len(actions) != episode["n"]
        or (hashlib.sha256(actions.tobytes()).hexdigest() != episode["action_sha256"])
    ):
        raise ValueError("Demo failed its frozen action verification")
    with np.load(directory / f"{room}-{finish}.npz") as frames:
        rgb = {view: frames[view] for view in VIEWS}
        if not np.array_equal(frames["tick"], ticks):
            raise ValueError("Demo RGB and control ticks disagree")
    with ChildPlay(render=False) as world:
        world.reset(
            episode["scenario"], episode["seed"], "none", room=room, finish=finish
        )
        spec = world.spec
        for key, value in (
            ("asset", episode["asset"]),
            ("layout", episode["layout"]),
            ("slot", episode["target_slot"]),
        ):
            if spec[key] != value:
                raise ValueError(f"Demo reset differs at {key}")
        states = [dict(world.audit)]
        for action in actions:
            world.step(action)
            states.append(dict(world.audit))
    verify_frozen_replay(episode, states, ticks, proprio, state)
    return spec, states[:-1], rgb, episode


def verify_frozen_replay(episode, states, ticks, proprio, state):
    from .demonstrations import privileged

    if not states[-1]["success"] or states[-1]["tick"] != episode["terminal_tick"]:
        raise ValueError("Demo terminal state failed replay")
    replay_ticks = [sample["tick"] for sample in states[:-1]]
    if not np.array_equal(replay_ticks, ticks):
        raise ValueError("Replayed ticks disagree with frozen demo")
    replay_proprio = np.asarray([sample["hand_state"] for sample in states[:-1]])
    replay_state = np.stack([privileged(sample) for sample in states[:-1]])
    for replayed, frozen, angles in (
        (replay_proprio, proprio, [6, 7, 8]),
        (replay_state, state, [3, 4, 5, 15, 17, 18, 19]),
    ):
        delta = replayed - frozen
        angular_error = abs((delta[:, angles] + 180) % 360 - 180)
        delta[:, angles] = 0
        if np.any(angular_error > 0.15) or np.any(abs(delta) > 0.02):
            raise ValueError("Replayed telemetry disagrees with frozen demo")


def read_live_episode(path, rgb_path, resolution):
    data = json.loads(path.read_text())
    rgb = None
    if rgb_path is not None:
        with np.load(rgb_path) as frames:
            rgb = {view: frames[view] for view in VIEWS}
            if not np.array_equal(frames["tick"], [s["tick"] for s in data["states"]]):
                raise ValueError("Live RGB and audit ticks disagree")
        if resolution == "policy" and rgb["head"].shape[1:3] == (288, 384):
            from ..benchmark.collect import policy_frame

            rgb = {
                view: np.stack([policy_frame(frame) for frame in rgb[view]])
                for view in VIEWS
            }
    return data["config"], data["states"], rgb


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_subparsers(dest="source", required=True)
    demo = source.add_parser("demo", help="export a verified frozen demo directory")
    demo.add_argument("directory", type=Path)
    demo.add_argument("output", type=Path)
    demo.add_argument("--room", choices=("plain", "playroom"), default="plain")
    demo.add_argument("--finish", choices=("neutral", "familiar"), default="familiar")
    live = source.add_parser(
        "live", help="export a recorded native episode with full audit history"
    )
    live.add_argument("episode", type=Path)
    live.add_argument("output", type=Path)
    live.add_argument("--rgb", type=Path)
    live.add_argument("--resolution", choices=("native", "policy"), default="native")
    args = parser.parse_args()
    if args.source == "demo":
        spec, states, rgb, episode = read_frozen_demo(
            args.directory, args.room, args.finish
        )
        export_episode(
            spec,
            states,
            args.output,
            rgb=rgb,
            provenance={
                "source": "frozen_demo",
                "episode": episode,
                "room": args.room,
                "finish": args.finish,
            },
        )
    else:
        spec, states, rgb = read_live_episode(args.episode, args.rgb, args.resolution)
        export_episode(
            spec,
            states,
            args.output,
            rgb=rgb,
            resolution=args.resolution,
            provenance={"source": "live_audit", "episode": str(args.episode)},
        )


if __name__ == "__main__":
    main()
