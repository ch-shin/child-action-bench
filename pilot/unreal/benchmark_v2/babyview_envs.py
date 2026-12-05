"""Compile editable home scene programs for the frozen ChildPlay protocol."""

import argparse
import json
import math
import time
from functools import lru_cache
from pathlib import Path

import numpy as np

from ..benchmark.environment import VIEWS
from .babyview_homes_v3 import task_surface_inlays, upgrade
from .catalog import ASSETS, resolve
from .scenery import CLUTTER, HOME_SURFACES, drawer_frame, furnish, home_groups

PROGRAMS = Path(__file__).with_name("scene_programs")
SURFACES = {"tile", "carpet", "foam_mat", "plaster", "cabinet_wood", "grass"}
PRIMITIVES = {"cube", "wood", "linen", "sphere", "cylinder", "sofa", "chair"} | SURFACES
LIGHT_PRESETS = (
    "morning_window",
    "midday_bright",
    "warm_lamp_evening",
    "overcast_diffused",
    "golden_afternoon",
)
PRO_PROGRAMS = PROGRAMS / "homes_pro"


@lru_cache
def load_program(env_id):
    if not env_id.startswith("bv_") or not env_id.replace("_", "").isalnum():
        raise ValueError("Invalid BabyView home ID")
    if env_id.startswith("bv_hd_"):
        source_id = env_id.replace("bv_hd_", "bv_", 1)
        if not (PRO_PROGRAMS / f"{source_id}.json").is_file():
            raise ValueError(f"Unknown HD home {env_id}")
        return upgrade(load_program(source_id))
    path = PRO_PROGRAMS / f"{env_id}.json"
    if not path.is_file():
        path = PROGRAMS / f"{env_id}.json"
    if not path.is_file():
        raise ValueError(f"Unknown BabyView home {env_id}")
    program = json.loads(path.read_text())
    if program["schema"] != "scene_program_v1" or program["id"] != env_id:
        raise ValueError(f"Invalid scene program {env_id}")
    return program


@lru_cache
def home_options(*, legacy=False, hd=False):
    if hd:
        if legacy:
            raise ValueError("HD requires the Homes Pro catalog")
        return {
            situation: [
                {
                    **home,
                    "id": home["id"].replace("bv_", "bv_hd_", 1),
                    "title": f"{home['title']} HD",
                }
                for home in homes
            ]
            for situation, homes in home_options().items()
        }
    directory = PROGRAMS if legacy else PRO_PROGRAMS
    options = {}
    for path in sorted(directory.glob("bv_*.json")):
        program = load_program(path.stem)
        options.setdefault(program["situation"], []).append(
            {"id": path.stem, "title": program["title"], "order": program["order"]}
        )
    return {
        key: sorted(homes, key=lambda row: row["order"])
        for key, homes in options.items()
    }


def visual_pieces(program, clutter_density=None):
    palette = program["palette"]
    groups = program.get("groups", {})
    if program.get("clutter_density") is not None:
        density = (
            program["clutter_density"] if clutter_density is None else clutter_density
        )
        if density not in CLUTTER:
            raise ValueError("Unknown clutter density")
        groups = {**home_groups(program, density), **groups}
    for group, parts in groups.items():
        for name, shape, xyz, size, swatch, *orientation in parts:
            if shape not in PRIMITIVES and shape not in ASSETS:
                raise ValueError(f"Unknown mesh {shape} in {group}/{name}")
            angles = orientation[0] if orientation else [0, 0, 0]
            color = palette[swatch]
            if not all(len(v) == 3 for v in (xyz, size, color, angles)):
                raise ValueError(f"Invalid vectors in {group}/{name}")
            if not (
                all(math.isfinite(n) for n in (*xyz, *size, *color, *angles))
                and min(size) > 0
                and min(color) >= 0
                and max(color) <= 1
            ):
                raise ValueError(f"Invalid transform or color in {group}/{name}")
            if shape in ASSETS:
                bounds = np.asarray(ASSETS[shape]["bounds"])
                radius = float(np.linalg.norm(np.max(np.abs(bounds), axis=0) * size))
            elif shape in {"sofa", "chair"}:
                radius = size[0] * math.sqrt(2) / 2
            else:
                radius = None
            # Protect the entire central task box. Exact AABBs keep axis-aligned
            # walls and furniture panels out; rotating meshes use a bounding sphere.
            if radius is None:
                extent = (
                    np.linalg.norm(size) / 2 if any(angles) else np.asarray(size) / 2
                )
            else:
                extent = radius
            lo, hi = np.asarray(xyz) - extent, np.asarray(xyz) + extent
            if not (
                hi[0] < -43
                or lo[0] > 69
                or hi[1] < -49
                or lo[1] > 49
                or hi[2] < -0.04
                or lo[2] > 88
            ):
                raise ValueError(
                    f"Decoration enters task clearance box: {group}/{name}"
                )
            yield group, name, [shape, *xyz, *size, *color, 0, *angles]


def compile_scene(program, spec, clutter_density=None):
    """Keep the frozen support and its order, and substitute the backdrop."""
    if spec["situation"] != program["situation"]:
        raise ValueError("Home does not match the active situation")
    base = furnish(dict(spec, room="plain"))
    # The indoor plain stage has four background wall/baseboard actors after
    # its floor slab. Book nook also has a large background sofa at the end.
    retained = base[:1] + base[5:]
    if spec["situation"] == "book_nook":
        retained = retained[:-1]
    if "support_swatch" in program:
        if spec["situation"] not in {"floor", "patio"}:
            raise ValueError("A painted mat requires a floor-height situation")
        # Paint is independent of the original shape, transform and collision.
        color = program["palette"][program["support_swatch"]]
        if len(color) != 3 or not all(0 <= channel <= 1 for channel in color):
            raise ValueError("Invalid support swatch")
        retained[1][7:10] = color
    if program.get("clutter_density") is not None:
        floor, mat = HOME_SURFACES[program["palette_style"]]
        retained[0][0] = floor
        retained[0][7:10] = program["palette"]["floor"]
        situation = spec["situation"]
        if situation == "shelf":
            # The legacy shelf surround crosses the fixed camera ray. Keep the
            # work shelf and legs, and use the room's bookcase for upper shelves.
            retained = retained[:-3]
        for piece in retained[1:]:
            if not piece[10]:
                continue
            piece[0] = (
                mat
                if situation in {"floor", "patio"}
                else (
                    "cabinet_wood"
                    if situation in {"table", "shelf", "book_nook"}
                    else "cube"
                )
            )
            piece[7:10] = program["palette"]["support"]
    details = [piece for _, _, piece in visual_pieces(program, clutter_density)]
    if program["id"].startswith("bv_hd_"):
        details.extend(task_surface_inlays(program, retained))
    return retained + details


def reset_babyview_env(
    world,
    scenario,
    seed,
    env_id,
    camera="head",
    *,
    other_room=None,
    finish="familiar",
    split="train",
    asset=None,
    geometry="catalog",
    slot=None,
    swap_cue=False,
    primary_room=None,
    clutter_density=None,
    light_preset=None,
    goal_mode="studio",
):
    """Reset using a home and optionally one native, same-tick alternate stage."""
    if camera not in VIEWS or (not world.render and camera != "none"):
        raise ValueError("Requested camera is unavailable")
    spec = resolve(
        scenario, seed, "plain", finish, split, asset, geometry, slot, swap_cue
    )
    stages = (env_id, other_room) if primary_room is None else (primary_room, env_id)
    if primary_room is not None and other_room is not None:
        raise ValueError("The native protocol supports one alternate room")
    if stages[0] == stages[1]:
        raise ValueError("Choose different primary and alternate rooms")

    def pieces(room):
        if room in ("plain", "playroom"):
            return furnish(dict(spec, room=room))
        return compile_scene(load_program(room), spec, clutter_density)

    spec.update(room=stages[0], pieces=pieces(stages[0]), views=VIEWS[camera])
    if stages[1]:
        spec.update(other_room=stages[1], other_pieces=pieces(stages[1]))
    if light_preset is not None and light_preset not in LIGHT_PRESETS:
        raise ValueError("Unknown light preset")
    for room, field in zip(stages, ("light_preset", "other_light_preset")):
        if room and room.startswith("bv_"):
            preset = (
                light_preset
                if room == env_id and light_preset
                else load_program(room).get("light_preset")
            )
            if preset:
                spec[field] = preset
    if spec["skill"] == "pull_drawer":
        spec["fixture"] = drawer_frame(spec)
    command = json.dumps(spec, separators=(",", ":"), allow_nan=False)
    if len(command) > 64000:
        raise ValueError("Scene program exceeds the native command limit")
    world.spec = spec
    world.goal_mode = goal_mode
    world.visual_config = None
    world._set_goals(world._load_goals(spec, finish), finish)
    obs = world._exchange(command)
    if camera != "none" and not world._warm_rgb:
        # Wait once per worker for async Vulkan PropColor shader compilation so episode #1 has full materials.
        time.sleep(1.5)
        obs = world.observe(spec["room"], finish, camera)
        world._warm_rgb = True
    world.ended |= bool(world.audit["wrong_target"])
    return world._with_goals(obs)


BLENDER_IMPORTS = """\
import math
from pathlib import Path
import struct

import bpy
from mathutils import Matrix

"""


BLENDER_TEMPLATE = r"""
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
assets = next(
    (parent / "Content/PlayV2" for parent in Path(__file__).resolve().parents
     if (parent / "Content/PlayV2/assets.json").is_file()),
    None,
)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"


def material(name, rgb):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    shader = nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*rgb, 1)
    shader.inputs["Roughness"].default_value = 0.82
    if name.split()[0] in ("wood", "linen", "tile", "carpet", "foam_mat", "plaster", "cabinet_wood", "grass") and len(nodes) == 2:
        texture = nodes.new("ShaderNodeTexNoise")
        texture.inputs["Scale"].default_value = 45 if name.startswith("linen") else 7
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.2
        mat.node_tree.links.new(texture.outputs["Fac"], bump.inputs["Height"])
        mat.node_tree.links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return mat


def catalog_mesh(shape):
    if assets is None:
        raise RuntimeError("Run this script inside a checkout containing Content/PlayV2")
    data = (assets / (shape + ".mesh")).read_bytes()
    magic, vertices, indices, _ = struct.unpack_from("<4sIII", data)
    if magic != b"CPV2":
        raise ValueError(shape)
    records = list(struct.iter_unpack("<9f", data[16:16 + vertices * 36]))
    triangles = struct.iter_unpack("<III", data[16 + vertices * 36:16 + vertices * 36 + indices * 4])
    mesh = bpy.data.meshes.new(shape)
    mesh.from_pydata([(r[0] / 100, -r[1] / 100, r[2] / 100) for r in records],
                     [], list(triangles))
    mesh.update()
    colors = mesh.color_attributes.new(name="Catalog", type="FLOAT_COLOR", domain="POINT")
    for color, record in zip(colors.data, records):
        color.color = (*record[6:9], 1)
    mesh.materials.append(material("Catalog colors", (0.5, 0.5, 0.5)))
    mat = mesh.materials[0]
    if len(mat.node_tree.nodes) == 2:
        attribute = mat.node_tree.nodes.new("ShaderNodeVertexColor")
        attribute.layer_name = "Catalog"
        mat.node_tree.links.new(attribute.outputs["Color"], mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"])
    return bpy.data.objects.new(shape, mesh)


def box(location, dimensions):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.scale = dimensions
    return obj


def upholstered(shape, width, mat):
    # The native upholstery meshes are Unreal assets. Rebuild their main forms
    # as editable seats, backs and arms in the Blender preview.
    root = bpy.data.objects.new(shape, None)
    for label, position, size in (
        ("seat", (0, 0, .23), (.94, .53, .21)),
        ("back", (-.36, 0, .48), (.18, .55, .54)),
        ("arm L", (0, -.25, .38), (.73, .09, .32)),
        ("arm R", (0, .25, .38), (.73, .09, .32)),
    ):
        if shape == "chair":
            position = (position[0], position[1] * .8, position[2])
        piece = box(tuple(v * width for v in position), tuple(v * width for v in size))
        piece.name = label
        piece.data.materials.append(mat)
        piece.parent = root
    return root


for group, name, piece in PIECES:
    collection = bpy.data.collections.get(group)
    if collection is None:
        collection = bpy.data.collections.new(group)
        scene.collection.children.link(collection)
    shape, x, y, z, sx, sy, sz, r, g, b, collide, yaw, pitch, roll = piece
    dimensions = (sx / 100, sy / 100, sz / 100)
    mat = material(f"{shape} {r:.3f} {g:.3f} {b:.3f}", (r, g, b))
    if shape in ("cube", "wood", "linen", "tile", "carpet", "foam_mat", "plaster", "cabinet_wood", "grass"):
        obj = box((0, 0, 0), dimensions)
    elif shape in ("sofa", "chair"):
        obj = upholstered(shape, sx / 100, mat)
        collection.objects.link(obj)
        for child in obj.children:
            for previous in tuple(child.users_collection):
                previous.objects.unlink(child)
            collection.objects.link(child)
    elif shape in ("sphere", "cylinder"):
        if shape == "sphere":
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5)
        else:
            bpy.ops.mesh.primitive_cylinder_add(radius=0.5, depth=1)
        obj = bpy.context.object
        obj.scale = dimensions
    else:
        obj = catalog_mesh(shape)
        obj.scale = (sx, sy, sz)
        collection.objects.link(obj)
    if collection not in obj.users_collection:
        for previous in tuple(obj.users_collection):
            previous.objects.unlink(obj)
        collection.objects.link(obj)
    if obj.type == "MESH" and not obj.data.materials:
        obj.data.materials.append(mat)
    obj.name = name
    obj.location = (x / 100, -y / 100, z / 100)
    obj.rotation_euler = (
        Matrix.Rotation(math.radians(-yaw), 4, "Z")
        @ Matrix.Rotation(math.radians(-pitch), 4, "Y")
        @ Matrix.Rotation(math.radians(roll), 4, "X")
    ).to_euler()
    obj["unreal_collision"] = bool(collide)
"""


def export_blender_py(program, out_path):
    """Write a standalone bpy entry point using catalog mesh files in the checkout."""
    spec = {"situation": program["situation"], "layout": 0, "room": "plain"}
    visual = list(visual_pieces(program))
    compiled = compile_scene(program, spec)
    if program["id"].startswith("bv_hd_"):
        visual.extend(
            ("Head-view surface inlays", f"Inlay {index}", piece)
            for index, piece in enumerate(
                task_surface_inlays(program, compiled), start=1
            )
        )
    retained = compiled[: len(compiled) - len(visual)]
    pieces = [
        ("Benchmark support", f"Support {i + 1}", piece)
        for i, piece in enumerate(retained)
    ] + visual
    source = f'"""Blender preview for {program["title"]}."""\n\n'
    source += BLENDER_IMPORTS + "PIECES = [\n"
    source += "".join(f"    {piece!r},\n" for piece in pieces)
    source += "]\n" + BLENDER_TEMPLATE
    out_path = Path(out_path)
    compile(source, str(out_path), "exec")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(source)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export-blender", action="store_true", required=True)
    parser.parse_args()
    for homes in home_options().values():
        for home in homes:
            export_blender_py(
                load_program(home["id"]), PRO_PROGRAMS / "blender" / f"{home['id']}.py"
            )


if __name__ == "__main__":
    main()
