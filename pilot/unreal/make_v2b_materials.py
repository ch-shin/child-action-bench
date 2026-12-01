"""Generate periodic surface maps, then import them with the Unreal Python commandlet."""

import os
from pathlib import Path

SURFACES = ("tile", "carpet", "foam_mat", "plaster", "cabinet_wood", "grass")
DESTINATION = "/Game/PlayV2/Surfaces"


def generate(directory):
    import numpy as np
    from PIL import Image

    directory.mkdir(parents=True, exist_ok=True)
    size = 512
    y, x = np.mgrid[:size, :size] / size
    rng = np.random.default_rng(72)
    white = rng.normal(size=(size, size))
    spectrum = np.fft.rfft2(white)
    fy = np.fft.fftfreq(size)[:, None] * size
    fx = np.fft.rfftfreq(size)[None, :] * size

    def noise(horizontal, vertical):
        field = np.fft.irfft2(
            spectrum * np.exp(-((fx / horizontal) ** 2 + (fy / vertical) ** 2)),
            s=(size, size),
            axes=(0, 1),
        )
        return np.clip(field / field.std(), -3, 3)

    broad, grain, fine = noise(7, 7), noise(36, 36), noise(135, 135)
    tx, ty = x * 2 % 1, y * 2 % 1
    edge = np.minimum.reduce([tx, 1 - tx, ty, 1 - ty])
    ceramic = np.clip((edge - 0.013) / 0.021, 0, 1)
    tile_tone = np.array([[0.94, 0.85], [0.89, 1.0]])[
        (y * 2).astype(int), (x * 2).astype(int)
    ]
    weave = np.cos(2 * np.pi * 32 * x) * np.cos(2 * np.pi * 32 * y)
    tuft = weave + 0.45 * grain + 0.4 * fine
    seam_x = x + 0.022 * np.sin(2 * np.pi * 4 * y)
    seam_y = y + 0.022 * np.sin(2 * np.pi * 4 * x)
    seam = np.minimum(abs(seam_x - 0.5), abs(seam_y - 0.5))
    foam = np.clip(seam / 0.008, 0, 1)
    pebble = np.maximum(noise(60, 60), 0) + 0.25 * fine
    grain_lines = np.sin(2 * np.pi * 32 * y + 2.4 * noise(3, 17))
    wood = 0.55 * grain_lines + noise(4, 62) * 0.65
    turf = noise(80, 110) + 0.35 * broad

    maps = (
        (
            0.62 + ceramic * (tile_tone - 0.62) + fine * 0.007,
            ceramic * 2.4 + grain * 0.035,
            0.85 - ceramic * 0.17,
        ),
        (0.84 + 0.065 * tuft + 0.018 * broad, 0.55 * tuft, 0.9 + 0.023 * tuft),
        (
            0.89 + 0.035 * pebble - 0.14 * (1 - foam),
            foam + 0.43 * pebble,
            0.83 + 0.035 * pebble,
        ),
        (
            0.94 + 0.025 * broad + 0.012 * grain,
            0.18 * fine + 0.2 * grain,
            0.87 + 0.025 * grain,
        ),
        (
            0.86 + 0.085 * wood + 0.021 * broad,
            0.57 * wood + 0.1 * fine,
            0.72 + 0.05 * wood,
        ),
        (0.78 + 0.105 * turf + 0.045 * broad, 0.92 * turf, 0.87 + 0.035 * turf),
    )
    for key, (albedo, height, roughness) in zip(SURFACES, maps):
        dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) / 2
        dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) / 2
        normal = np.stack([-dx, -dy, np.ones_like(height)], axis=-1)
        normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
        for channel, data in (
            ("Albedo", np.repeat(albedo[..., None], 3, axis=-1)),
            ("Normal", normal * 0.5 + 0.5),
            ("Roughness", np.repeat(roughness[..., None], 3, axis=-1)),
        ):
            pixels = (np.clip(data, 0, 1) * 255).round().astype(np.uint8)
            Image.fromarray(pixels).save(directory / f"T_{key}_{channel}.png")


def import_materials(ue, directory):
    assets = ue.EditorAssetLibrary
    tools = ue.AssetToolsHelpers.get_asset_tools()
    edit = ue.MaterialEditingLibrary
    assets.make_directory(DESTINATION)
    for key in SURFACES:
        name = f"M_{key}"
        path = f"{DESTINATION}/{name}"
        material = (
            assets.load_asset(path)
            if assets.does_asset_exist(path)
            else tools.create_asset(
                name, DESTINATION, ue.Material, ue.MaterialFactoryNew()
            )
        )
        edit.delete_all_material_expressions(material)
        color = edit.create_material_expression(
            material, ue.MaterialExpressionVectorParameter, -500, -200
        )
        color.set_editor_property("parameter_name", "Color")
        color.set_editor_property("default_value", ue.LinearColor(1, 1, 1, 1))
        uv = edit.create_material_expression(
            material, ue.MaterialExpressionTextureCoordinate, -800, 100
        )
        repeats = 1.0 if key in ("tile", "foam_mat") else 3.0
        uv.set_editor_property("u_tiling", repeats)
        uv.set_editor_property("v_tiling", repeats)
        for row, (channel, prop, sampler, compression) in enumerate(
            (
                ("Albedo", ue.MaterialProperty.MP_BASE_COLOR, "COLOR", "DEFAULT"),
                ("Normal", ue.MaterialProperty.MP_NORMAL, "NORMAL", "NORMALMAP"),
                ("Roughness", ue.MaterialProperty.MP_ROUGHNESS, "MASKS", "MASKS"),
            )
        ):
            texture_name = f"T_{key}_{channel}"
            task = ue.AssetImportTask()
            task.filename = str(directory / f"{texture_name}.png")
            task.destination_path = DESTINATION
            task.automated = True
            task.replace_existing = True
            tools.import_asset_tasks([task])
            texture = assets.load_asset(f"{DESTINATION}/{texture_name}")
            if texture is None:
                raise RuntimeError(f"Unable to import {texture_name}")
            texture.set_editor_property(
                "compression_settings",
                getattr(ue.TextureCompressionSettings, f"TC_{compression}"),
            )
            texture.set_editor_property("srgb", channel == "Albedo")
            if not assets.save_loaded_asset(texture, only_if_is_dirty=False):
                raise RuntimeError(f"Unable to save {texture_name}")
            node = edit.create_material_expression(
                material, ue.MaterialExpressionTextureSample, -500, row * 260
            )
            node.set_editor_property("texture", texture)
            node.set_editor_property(
                "sampler_type",
                getattr(ue.MaterialSamplerType, f"SAMPLERTYPE_{sampler}"),
            )
            edit.connect_material_expressions(uv, "", node, "Coordinates")
            if channel == "Albedo":
                multiply = edit.create_material_expression(
                    material, ue.MaterialExpressionMultiply, -180, 0
                )
                edit.connect_material_expressions(node, "RGB", multiply, "A")
                edit.connect_material_expressions(color, "", multiply, "B")
                node, output = multiply, ""
            else:
                output = "R" if channel == "Roughness" else "RGB"
            if not edit.connect_material_property(node, output, prop):
                raise RuntimeError(f"Unable to connect {key} {channel}")
        edit.recompile_material(material)
        if not assets.save_loaded_asset(material, only_if_is_dirty=False):
            raise RuntimeError(f"Unable to save {name}")


if __name__ == "__main__":
    directory = Path(os.environ["V2B_RUNTIME"]) / "textures"
    try:
        import unreal
    except ImportError:
        generate(directory)
    else:
        import_materials(unreal, directory)
