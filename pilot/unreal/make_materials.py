"""Import the Blender assets and build the materials in the Linux Unreal editor."""

from pathlib import Path
import unreal as ue

DST = "/Game/Reach"
ART = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())) / "Art"
assets = ue.EditorAssetLibrary
tools = ue.AssetToolsHelpers.get_asset_tools()
edit = ue.MaterialEditingLibrary
assets.make_directory(DST)


def imported(filename, name, factory=None, options=None):
    task = ue.AssetImportTask()
    fields = dict(
        filename=str(ART / filename),
        destination_path=DST,
        destination_name=name,
        automated=True,
        replace_existing=True,
        save=True,
    )
    if factory:
        fields.update(factory=factory, options=options)
    for key, value in fields.items():
        task.set_editor_property(key, value)
    tools.import_asset_tasks([task])
    obj = assets.load_asset(f"{DST}/{name}")
    if not obj:
        raise RuntimeError(
            f"Import failed for {filename}: {list(task.imported_object_paths)}"
        )
    return obj


def mesh(name):
    options = ue.FbxImportUI()
    for key, value in dict(
        automated_import_should_detect_type=False,
        import_mesh=True,
        mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH,
        import_as_skeletal=False,
        import_textures=False,
        import_materials=False,
    ).items():
        options.set_editor_property(key, value)
    options.static_mesh_import_data.set_editor_property("combine_meshes", True)
    obj = imported(f"{name}.fbx", name, ue.FbxFactory(), options)
    if not isinstance(obj, ue.StaticMesh):
        raise TypeError(f"Expected a static mesh for {name}")


def material(name, *, color=None, normal=None, tiling=1.0, paint=False):
    path = f"{DST}/{name}"
    if assets.does_asset_exist(path):
        mat = assets.load_asset(path)
    else:
        mat = tools.create_asset(name, DST, ue.Material, ue.MaterialFactoryNew())
    edit.delete_all_material_expressions(mat)
    if color:
        base = edit.create_material_expression(
            mat, ue.MaterialExpressionTextureSample, -250, 0
        )
        base.set_editor_property("texture", imported(color + ".jpg", "T_" + color))
        if tiling != 1:
            uv = edit.create_material_expression(
                mat, ue.MaterialExpressionTextureCoordinate, -550, 0
            )
            uv.set_editor_property("u_tiling", tiling)
            uv.set_editor_property("v_tiling", tiling)
            edit.connect_material_expressions(uv, "", base, "Coordinates")
        edit.connect_material_property(base, "RGB", ue.MaterialProperty.MP_BASE_COLOR)
    elif paint:
        base = edit.create_material_expression(
            mat, ue.MaterialExpressionVectorParameter, -250, 0
        )
        base.set_editor_property("parameter_name", "Paint")
        base.set_editor_property("default_value", ue.LinearColor(0.3, 0.3, 0.3, 1))
        edit.connect_material_property(base, "", ue.MaterialProperty.MP_BASE_COLOR)
    else:
        base = edit.create_material_expression(
            mat, ue.MaterialExpressionVertexColor, -250, 0
        )
        edit.connect_material_property(base, "RGB", ue.MaterialProperty.MP_BASE_COLOR)
    if normal:
        tex = imported(normal + ".jpg", "T_" + normal)
        tex.set_editor_property(
            "compression_settings", ue.TextureCompressionSettings.TC_NORMALMAP
        )
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("flip_green_channel", True)
        assets.save_loaded_asset(tex, only_if_is_dirty=False)
        bump = edit.create_material_expression(
            mat, ue.MaterialExpressionTextureSample, -250, 230
        )
        bump.set_editor_property("texture", tex)
        bump.set_editor_property(
            "sampler_type", ue.MaterialSamplerType.SAMPLERTYPE_NORMAL
        )
        edit.connect_material_property(bump, "RGB", ue.MaterialProperty.MP_NORMAL)
    rough = edit.create_material_expression(
        mat, ue.MaterialExpressionConstant, -250, 120
    )
    rough.set_editor_property("r", 0.72 if name in ("Paint", "SkinSurface") else 0.86)
    edit.connect_material_property(rough, "", ue.MaterialProperty.MP_ROUGHNESS)
    edit.recompile_material(mat)
    if not assets.save_loaded_asset(mat, only_if_is_dirty=False):
        raise RuntimeError("Unable to save " + name)


if __name__ == "__main__":
    ue.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
    mesh("Sofa")
    mesh("Chair")
    material("BodyColor")
    material("Paint", paint=True)
    material("Fabric", color="playmat", tiling=7.0)
    material("SkinSurface", color="SkinAlbedo")
    material("WoodFloor", color="Parquet", tiling=4.0)
    material("SofaCover", color="SofaAlbedo", normal="SofaNormal")
    material("ChairPaint", color="ChairAlbedo", normal="ChairNormal")
    ue.log("ChildReach editor assets ready")
