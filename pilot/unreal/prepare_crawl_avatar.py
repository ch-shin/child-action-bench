"""Build the crawl Skeletal Mesh interchange file from the calibrated Blender character."""

import argparse
import json
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from seated_floor_pose import floor_vertices


def bone_name(name):
    return name.replace(".", "_").replace("-", "_")


def fbx_point(point):
    # Author in centimetres, X forward. FBX import reflects Y into Unreal space.
    x, y, z = point
    return Vector((100 * y, -100 * x, 100 * z))


def export(source, destination):
    child = next(
        a
        for a in json.loads((source / "actors.json").read_text())["actors"]
        if a["name"] == "child"
    )
    vertices = floor_vertices(child, source, "crawl")
    source_rig = bpy.data.objects[child["blender_rig"]]
    bones = []
    for item in child["bones"]:
        b = source_rig.pose.bones[item["name"]]
        pos = source_rig.matrix_world @ b.head
        end = source_rig.matrix_world @ b.tail
        bones.append(
            (
                bone_name(b.name),
                bone_name(item["parent"] or ""),
                fbx_point(pos),
                fbx_point(end),
            )
        )
    # Named end markers allow the simulator to measure the actual rendered chain.
    for side in ("L", "R"):
        for digit in (1, 2):
            name = f"finger{digit}_3_{side}"
            end = next(row[3] for row in bones if row[0] == name)
            bones.append((f"tip{digit}_{side}", name, end, end + Vector((0.5, 0, 0))))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 0.01
    collection = bpy.context.collection
    arm = bpy.data.armatures.new("ChildSkeleton")
    rig = bpy.data.objects.new("Armature", arm)
    collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for name, parent, head, tail in bones:
        b = arm.edit_bones.new(name)
        b.head, b.tail = head, tail
        if parent:
            b.parent = arm.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")

    # These are the original Blender UV triangles and four strongest source
    # influences used by the existing avatar, including the clothing weights.
    verts, faces, weights, uvs, material_for_face = [], [], [], [], []
    parts = [part for part in child["meshes"] if not part["head"]]
    slots = ["Skin", "Shirt", "Trousers"]
    assert len(parts) == len(slots)
    for slot, part in enumerate(parts):
        with np.load(source / part["file"]) as data:
            faces.extend(data["faces"] + len(verts))
            verts.extend(fbx_point(v) for v in vertices[part["file"]])
            weights.extend(zip(data["indices"], data["weights"]))
            uvs.extend(data["uv"])
            material_for_face.extend([slot] * len(data["faces"]))
    mesh = bpy.data.meshes.new("CrawlAvatar")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new("CrawlAvatar", mesh)
    collection.objects.link(obj)
    for slot in slots:
        mesh.materials.append(bpy.data.materials.new(slot))
    uv = mesh.uv_layers.new(name="UVMap")
    for p in mesh.polygons:
        p.material_index = material_for_face[p.index]
        p.use_smooth = True
        for index in p.loop_indices:
            uv.data[index].uv = uvs[mesh.loops[index].vertex_index]
    groups = [obj.vertex_groups.new(name=bone_name(b["name"])) for b in child["bones"]]
    for i, (indices, values) in enumerate(weights):
        for j, weight in zip(indices, values):
            if weight > 0:
                groups[j].add([i], float(weight), "REPLACE")
    obj.parent = rig
    mod = obj.modifiers.new("Skin", "ARMATURE")
    mod.object = rig
    destination.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.fbx(
        filepath=str(destination.resolve()),
        add_leaf_bones=False,
        bake_anim=False,
        mesh_smooth_type="FACE",
        axis_forward="-Y",
        axis_up="Z",
        object_types={"MESH", "ARMATURE"},
        apply_scale_options="FBX_SCALE_UNITS",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("fbx", type=Path)
    args = p.parse_args()
    export(args.source, args.fbx)
