"""Convert the local Poly Haven living-room assets to the Unreal import inputs."""

import argparse
import json
from pathlib import Path
import shutil

import bpy
from PIL import Image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assets", type=Path, help="The egogen assets/bes directory")
    parser.add_argument("art", type=Path)
    args = parser.parse_args()
    args.art.mkdir(parents=True, exist_ok=True)
    names = {"Sofa": "sofa_02", "Chair": "painted_wooden_chair_01"}
    for name, slug in names.items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        root = args.assets / "polyhaven" / slug
        gltf = root / f"{slug}.gltf"
        bpy.ops.import_scene.gltf(filepath=str(gltf.resolve()))
        parts = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
        if not parts:
            raise ValueError(f"No meshes in {gltf}")
        bpy.ops.object.select_all(action="DESELECT")
        for part in parts:
            part.select_set(True)
        bpy.context.view_layer.objects.active = parts[0]
        bpy.ops.export_scene.fbx(
            filepath=str((args.art / f"{name}.fbx").resolve()),
            use_selection=True,
            object_types={"MESH"},
            bake_anim=False,
            use_triangles=True,
            mesh_smooth_type="FACE",
            path_mode="STRIP",
        )
        js = json.loads(gltf.read_text())
        material = js["materials"][0]
        for channel, ref in [
            ("Albedo", material["pbrMetallicRoughness"]["baseColorTexture"]),
            ("Normal", material["normalTexture"]),
        ]:
            entry = js["images"][js["textures"][ref["index"]]["source"]]
            shutil.copyfile(root / entry["uri"], args.art / f"{name}{channel}.jpg")
    with Image.open(args.assets / "textures/herringbone_parquet.jpg") as image:
        image.thumbnail((1024, 1024))
        image.convert("RGB").save(args.art / "Parquet.jpg", quality=92)


if __name__ == "__main__":
    main()
