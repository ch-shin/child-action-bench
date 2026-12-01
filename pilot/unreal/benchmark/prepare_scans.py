"""Build rigid test props from Google Scanned Objects with Blender and CoACD."""

import argparse
import hashlib
import json
from pathlib import Path

import bpy
import coacd
import numpy as np
from PIL import Image
import trimesh

ASSETS = [
    ("BabyCar", "BABY_CAR", 0.060),
    ("BunnyRacer", "BUNNY_RACER", 0.065),
    ("CrayonBox", "Crayola_Crayons_Washable_24_crayons", 0.068),
]


def mesh_object(name, v, f):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(v.tolist(), [], f.tolist())
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "assets", type=Path, help="Directory with the egogen GSO mesh caches"
    )
    p.add_argument("art", type=Path)
    args = p.parse_args()
    args.art.mkdir(exist_ok=True, parents=True)
    manifest = []
    for name, source, size in ASSETS:
        root = args.assets / source
        bpy.ops.wm.read_factory_settings(use_empty=True)
        data = np.load(root / "mesh_cache.npz")
        vertices, faces = data["v"].astype(np.float64), data["f"]
        if name == "CrayonBox":
            vertices = vertices[:, [0, 2, 1]].copy()
            vertices[:, 1] *= -1
        bounds = np.ptp(vertices, axis=0)
        scale = size / max(bounds)
        v = (vertices - (vertices.max(0) + vertices.min(0)) / 2) * scale
        obj = mesh_object(name, v, faces)
        tex = obj.data.uv_layers.new(name="UVMap")
        uv = data["uv"]
        for loop in obj.data.loops:
            tex.data[loop.index].uv = uv[loop.vertex_index]
        for face in obj.data.polygons:
            face.use_smooth = True
        source_mesh = trimesh.Trimesh(vertices=v, faces=faces, process=True)
        coacd.set_log_level("warn")
        hulls = coacd.run_coacd(
            coacd.Mesh(source_mesh.vertices, source_mesh.faces),
            threshold=0.07,
            max_convex_hull=10,
            preprocess_resolution=45,
            resolution=2000,
            mcts_nodes=12,
            mcts_iterations=45,
            mcts_max_depth=3,
            decimate=True,
            max_ch_vertex=48,
            seed=23,
        )
        for i, (hull_v, hull_f) in enumerate(hulls):
            mesh_object(f"UCX_{name}_{i:02d}", hull_v, hull_f)
        bpy.ops.export_scene.fbx(
            filepath=str((args.art / f"{name}.fbx").resolve()),
            object_types={"MESH"},
            bake_anim=False,
            use_triangles=True,
            mesh_smooth_type="FACE",
            path_mode="STRIP",
        )
        with Image.open(root / "texture.png") as img:
            img.thumbnail((1024, 1024))
            img.convert("RGB").save(args.art / f"{name}Color.jpg", quality=94)
        manifest.append(
            {
                "asset": name,
                "source_id": source,
                "author": "Google LLC",
                "license": "CC BY 4.0",
                "source": "https://scanned-objects.google-research.com/",
                "license_url": "https://creativecommons.org/licenses/by/4.0/",
                "source_obj_sha256": hashlib.sha256(
                    (root / "model.obj").read_bytes()
                ).hexdigest(),
                "source_texture_sha256": hashlib.sha256(
                    (root / "texture.png").read_bytes()
                ).hexdigest(),
                "source_extent_cm": (bounds * 100).tolist(),
                "uniform_scale": scale,
                "hulls": len(hulls),
                "transforms": "Centered and scaled to the seated workspace. CrayonBox laid flat.",
                "collision": "CoACD 1.0.14 convex decomposition of scaled visible mesh.",
            }
        )
    (args.art / "Scans.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    main()
