"""Export the seated Blender bind pose to the native Unreal reach fixture."""

import argparse
import json
from pathlib import Path
import struct

import numpy as np
from PIL import Image


def unreal(points):
    # Blender metres, +Y forward. Unreal centimetres, +X forward, +Y right.
    return (np.asarray(points)[..., [1, 0, 2]] * 100).astype("<f4")


def export_head(child, source, destination):
    parts = [part for part in child["meshes"] if part["head"]]
    with (destination / "view_head.bin").open("wb") as out:
        out.write(b"CVH1" + struct.pack("<I", len(parts)))
        for part in parts:
            data = np.load(source / part["file"])
            vertices, faces = data["vertices"], data["faces"]
            normals = np.zeros_like(vertices)
            triangles = np.cross(
                vertices[faces[:, 1]] - vertices[faces[:, 0]],
                vertices[faces[:, 2]] - vertices[faces[:, 0]],
            )
            for column in faces.T:
                np.add.at(normals, column, triangles)
            _, ids = np.unique(vertices.round(6), axis=0, return_inverse=True)
            welded = np.zeros((ids.max() + 1, 3))
            np.add.at(welded, ids, normals)
            normals = welded[ids]
            normals /= np.maximum(1e-9, np.linalg.norm(normals, axis=1, keepdims=True))
            uv = data["uv"].copy()
            uv[:, 1] = 1 - uv[:, 1]
            out.write(
                struct.pack(
                    "<III3f",
                    len(vertices),
                    faces.size,
                    int(part["body_surface"]),
                    *part["rgba"][:3],
                )
            )
            out.write(
                np.column_stack([unreal(vertices), normals[:, [1, 0, 2]], uv])
                .astype("<f4")
                .tobytes()
            )
            out.write(faces.astype("<u4").tobytes())


def play_skin(child, source, destination, parts, bones):
    # CVR1 shares a coarse four-part arm rig with the original reach fixture.
    # V2 also retains each finger's source bone influences across UV seams.
    palette = ["", "upperarm01.R", "lowerarm01.R", "wrist.R"] + [
        f"finger{digit}-{joint}.R" for digit in range(1, 6) for joint in range(1, 4)
    ]
    # Descendants inherit their nearest listed spine transform. The same skin
    # weights then couple the shirt, left arm and neck to the upper torso.
    palette.extend(["spine01", "spine02", "spine03", "spine04", "spine05",
                    "upperarm01.L", "lowerarm01.L", "wrist.L"])
    groups = []
    for b in child["bones"]:
        name = b["name"]
        while name and name not in palette:
            name = bones[name]["parent"]
        groups.append(palette.index(name or ""))
    with (destination / "arm_skin.bin").open("wb") as f:
        f.write(b"CVA1")
        for name in palette[4:19]:
            f.write(unreal(np.asarray(bones[name]["matrix"])[:3, 3]).tobytes())
        for part in parts:
            with np.load(source / part["file"]) as data:
                indices = np.asarray(groups, dtype=np.uint8)[data["indices"]]
                f.write(struct.pack("<I", len(indices)))
                f.write(indices.tobytes())
                f.write(data["weights"].astype("<f4").tobytes())
        # These joints must come from the newly authored seated pose.
        import bpy
        rig = bpy.data.objects[child["blender_rig"]]
        for name in palette[24:]:
            f.write(unreal(rig.matrix_world @ rig.pose.bones[name].head).tobytes())


def mesh_normals(v, f):
    normal = np.zeros_like(v)
    tri = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for k in range(3):
        np.add.at(normal, f[:, k], tri)
    _, ids = np.unique(v.round(6), axis=0, return_inverse=True)
    welded = np.zeros((ids.max() + 1, 3))
    np.add.at(welded, ids, normal)
    normal = welded[ids]
    return normal / np.maximum(1e-9, np.linalg.norm(normal, axis=1, keepdims=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--art-dir", type=Path)
    parser.add_argument("--head-only", action="store_true")
    parser.add_argument(
        "--floor-pose",
        action="store_true",
        help="export the revised floor-sitting body using Blender's bpy",
    )
    parser.add_argument("--posture", choices=["floor", "chair", "stand", "crawl"])
    args = parser.parse_args()
    if args.posture:
        args.floor_pose = True
    if args.floor_pose and args.head_only:
        parser.error(
            "--floor-pose exports the body and cannot be combined with --head-only"
        )
    child = next(
        a
        for a in json.loads((args.source / "actors.json").read_text())["actors"]
        if a["name"] == "child"
    )
    args.destination.mkdir(exist_ok=True, parents=True)
    if not args.floor_pose:
        export_head(child, args.source, args.destination)
    if args.head_only:
        return
    bones = {b["name"]: b for b in child["bones"]}
    groups = []
    for bone in child["bones"]:
        name = bone["name"]
        while name and name not in ("upperarm01.R", "lowerarm01.R", "wrist.R"):
            name = bones[name]["parent"]
        groups.append(
            {None: 0, "": 0, "upperarm01.R": 1, "lowerarm01.R": 2, "wrist.R": 3}[name]
        )
    joints = [
        np.array(bones[n]["matrix"])[:3, 3]
        for n in ("upperarm01.R", "lowerarm01.R", "wrist.R")
    ]
    joints += [bones[f"finger{i}-3.R"]["tail"] for i in range(1, 6)]
    head = np.asarray(bones["head"]["tail"]) + np.array([0, 0.015, -0.005])
    parts = [p for p in child["meshes"] if not p["head"]]
    positions = {}
    body_file = args.destination / "seated.bin"
    if args.floor_pose:
        from seated_floor_pose import floor_vertices

        pose = "play_floor" if args.posture == "floor" else args.posture or "floor"
        positions = floor_vertices(child, args.source, pose)
        if args.posture == "floor":
            play_skin(child, args.source, args.destination, parts, bones)
        if args.posture in ("stand", "crawl"):
            with (args.destination / f"{pose}_stride.bin").open("wb") as stream:
                samples = 8
                stream.write(b"CVG1" + struct.pack("<I", samples))
                for phase in np.arange(samples) * (2 * np.pi / samples):
                    posed = floor_vertices(child, args.source, pose, phase)
                    for part in parts:
                        name = part["file"]
                        with np.load(args.source / name) as data:
                            base = positions[name]
                            delta = unreal(posed[name] - base)
                            normals = mesh_normals(posed[name], data["faces"])
                            bind_normals = mesh_normals(base, data["faces"])
                            dn = (normals - bind_normals)[:, [1, 0, 2]]
                            ids = np.flatnonzero(
                                (abs(delta).max(axis=1) > 0.0001)
                                | (abs(dn).max(axis=1) > 0.0001)
                            )
                            stream.write(struct.pack("<I", len(ids)))
                            stream.write(ids.astype("<u4").tobytes())
                            stream.write(
                                np.column_stack([delta[ids], dn[ids]])
                                .astype("<f4")
                                .tobytes()
                            )
        body_file = args.destination / (
            f"{args.posture}.bin" if args.posture else "seated_floor.bin"
        )
    with body_file.open("wb") as out:
        out.write(b"CVR1")
        out.write(unreal([*joints, head]).tobytes())
        out.write(struct.pack("<I", len(parts)))
        for part in parts:
            data = np.load(args.source / part["file"])
            v = positions[part["file"]] if args.floor_pose else data["vertices"]
            f, uv = data["faces"], data["uv"]
            w = np.zeros((len(v), 4), dtype="<f4")
            for k in range(4):
                w[:, k] = np.sum(
                    data["weights"] * (np.asarray(groups)[data["indices"]] == k), axis=1
                )
            np.testing.assert_allclose(w.sum(axis=1), 1, atol=1e-5)
            normal = mesh_normals(v, f)
            if part["texture"]:
                with Image.open(args.source / part["texture"]) as im:
                    image = np.asarray(im.convert("RGB"))
                px = np.clip(
                    (uv[:, 0] * image.shape[1]).astype(int), 0, image.shape[1] - 1
                )
                py = np.clip(
                    ((1 - uv[:, 1]) * image.shape[0]).astype(int), 0, image.shape[0] - 1
                )
                colors = image[py, px] / 255.0
                colors = np.where(
                    colors < 0.04045, colors / 12.92, ((colors + 0.055) / 1.055) ** 2.4
                )
            else:
                colors = np.broadcast_to(part["rgba"][:3], v.shape)
            out.write(struct.pack("<II", len(v), f.size))
            out.write(
                np.column_stack([unreal(v), normal[:, [1, 0, 2]], w, colors])
                .astype("<f4")
                .tobytes()
            )
            out.write(f.astype("<u4").tobytes())
    print(
        f"{len(parts)} child mesh sections, {body_file}, {body_file.stat().st_size:,} bytes"
    )
    if args.floor_pose:
        return
    with (args.destination / "seated_uv.bin").open("wb") as out:
        out.write(b"CVU1")
        for part in parts:
            uv = np.load(args.source / part["file"])["uv"].copy()
            uv[:, 1] = 1 - uv[:, 1]
            out.write(struct.pack("<I", len(uv)))
            out.write(uv.astype("<f4").tobytes())
    if args.art_dir:
        args.art_dir.mkdir(parents=True, exist_ok=True)
        skin = next(part for part in parts if part["body_surface"] and part["texture"])
        with Image.open(args.source / skin["texture"]) as atlas:
            atlas.thumbnail((2048, 2048))
            atlas.convert("RGB").save(args.art_dir / "SkinAlbedo.jpg", quality=94)


if __name__ == "__main__":
    main()
