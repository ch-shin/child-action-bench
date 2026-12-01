"""Reconstruct one exported decision from a hybrid bundle in Blender."""

import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix

PALETTE = (
    (0.32, 0.32, 0.32),
    (0.47, 0.40, 0.30),
    (0.03, 0.53, 0.70),
    (0.37, 0.76, 0.89),
    (0.96, 0.34, 0.20),
    (0.89, 0.62, 0.49),
    (0.19, 0.64, 0.21),
    (0.45, 0.52, 0.54),
)


def build(bundle, frame_index, view):
    graph = json.loads((bundle / "scene_graph.json").read_text())
    frame = graph["frames"][frame_index]["views"][view]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 0.01
    materials = []
    for index, color in enumerate(PALETTE):
        material = bpy.data.materials.new(graph["class_ids"][str(index)])
        material.diffuse_color = (*color, 1)
        materials.append(material)
    with np.load(bundle / "scene_meshes.npz") as geometry:
        for prefix in ("static", "dynamic"):
            vertices = geometry[f"{prefix}_vertices"]
            if prefix == "dynamic":
                vertices = vertices[frame_index]
            vertices = vertices * [1, -1, 1]
            faces = geometry[f"{prefix}_faces"]
            ids = geometry[f"{prefix}_instance"]
            for index in np.unique(ids):
                info = graph["instances"][str(index)]
                if view == "head" and info["name"] == "child_head":
                    continue
                subset = faces[ids == index]
                unique, inverse = np.unique(subset, return_inverse=True)
                mesh = bpy.data.meshes.new(info["name"])
                mesh.from_pydata(
                    vertices[unique].tolist(), [], inverse.reshape(-1, 3).tolist()
                )
                mesh.update()
                mesh.materials.append(materials[info["class_id"]])
                obj = bpy.data.objects.new(info["name"], mesh)
                scene.collection.objects.link(obj)
    for name, info in frame["keypoints"].items():
        marker = bpy.data.objects.new(f"keypoint_{name}", None)
        marker.location = np.asarray(info["world_cm"]) * [1, -1, 1]
        marker.empty_display_size = 0.8
        scene.collection.objects.link(marker)

    camera = bpy.data.objects.new(view, bpy.data.cameras.new(view))
    scene.collection.objects.link(camera)
    # Reflect Unreal world Y and convert OpenCV local coordinates into Blender axes.
    camera.matrix_world = (
        Matrix.Diagonal((1, -1, 1, 1))
        @ Matrix(frame["T_world_cam"])
        @ Matrix.Diagonal((1, -1, -1, 1))
    )
    height, width = graph["resolution_hw"]
    camera.data.sensor_fit = "HORIZONTAL"
    camera.data.lens = camera.data.sensor_width * frame["K"][0][0] / width
    camera.data.clip_start = 0.5
    camera.data.clip_end = 10000
    scene.camera = camera
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.resolution_percentage = 100
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.color_type = "MATERIAL"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--frame", type=int, default=0)
    parser.add_argument("--view", choices=("head", "fixed"), default="fixed")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(
        sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    )
    build(args.bundle, args.frame, args.view)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))


if __name__ == "__main__":
    main()
