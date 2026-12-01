"""Run in the Unreal editor Python commandlet."""

import unreal as ue

path = "/Game/PlayV2"
ue.EditorAssetLibrary.make_directory(path)
name = "PropColor"
asset = (
    ue.load_asset(path + "/" + name)
    if ue.EditorAssetLibrary.does_asset_exist(path + "/" + name)
    else ue.AssetToolsHelpers.get_asset_tools().create_asset(
        name, path, ue.Material, ue.MaterialFactoryNew()
    )
)
edit = ue.MaterialEditingLibrary
edit.delete_all_material_expressions(asset)
color = edit.create_material_expression(
    asset, ue.MaterialExpressionVertexColor, -200, 0
)
if not edit.connect_material_property(color, "", ue.MaterialProperty.MP_BASE_COLOR):
    raise RuntimeError("Could not bind vertex colors")
edit.recompile_material(asset)
ue.EditorAssetLibrary.save_loaded_asset(asset, False)
