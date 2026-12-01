"""Import the weighted crawl avatar and build its multi-contact Control Rig in UE 5.8."""

from pathlib import Path
import unreal as ue

ROOT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()))
DST = "/Game/PlayV2/Crawl"
assets = ue.EditorAssetLibrary
assets.make_directory(DST)
ue.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
options = ue.FbxImportUI()
for key, value in dict(
    automated_import_should_detect_type=False,
    import_mesh=True,
    mesh_type_to_import=ue.FBXImportType.FBXIT_SKELETAL_MESH,
    import_as_skeletal=True,
    import_textures=False,
    import_materials=False,
    import_animations=False,
    create_physics_asset=False,
).items():
    options.set_editor_property(key, value)
if assets.does_asset_exist(DST + "/CrawlAvatar_Skeleton"):
    options.skeleton = assets.load_asset(DST + "/CrawlAvatar_Skeleton")
options.skeletal_mesh_import_data.set_editor_property("update_skeleton_reference_pose", True)
task = ue.AssetImportTask()
for key, value in dict(
    filename=str(ROOT / "Art/CrawlAvatar.fbx"),
    destination_path=DST,
    destination_name="CrawlAvatar",
    automated=True,
    replace_existing=True,
    save=True,
    factory=ue.FbxFactory(),
    options=options,
).items():
    task.set_editor_property(key, value)
ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
mesh = assets.load_asset(DST + "/CrawlAvatar")
assert isinstance(mesh, ue.SkeletalMesh)
assert mesh.skeleton and assets.save_loaded_asset(mesh.skeleton, False)


# Save skeletal shader permutations and editor-preview materials with the pilot.
def skeletal_material(source, name):
    path = DST + "/" + name
    mat = (
        assets.load_asset(path)
        if assets.does_asset_exist(path)
        else assets.duplicate_asset(source, path)
    )
    mat.set_editor_property("used_with_skeletal_mesh", True)
    ue.MaterialEditingLibrary.recompile_material(mat)
    assert assets.save_loaded_asset(mat, False)
    return mat


skin = skeletal_material("/Game/Reach/SkinSurface", "M_CrawlSkin")
cloth = skeletal_material("/Game/Reach/Paint", "M_CrawlCloth")
materials = {"Skin": skin}
for slot, color in [("Shirt", (0.16, 0.34, 0.33)), ("Trousers", (0.045, 0.068, 0.10))]:
    name = "MI_Crawl" + slot
    path = DST + "/" + name
    mi = (
        assets.load_asset(path)
        if assets.does_asset_exist(path)
        else ue.AssetToolsHelpers.get_asset_tools().create_asset(
            name,
            DST,
            ue.MaterialInstanceConstant,
            ue.MaterialInstanceConstantFactoryNew(),
        )
    )
    ue.MaterialEditingLibrary.set_material_instance_parent(mi, cloth)
    ue.MaterialEditingLibrary.set_material_instance_vector_parameter_value(
        mi, "Paint", ue.LinearColor(*color, 1.0)
    )
    assert assets.save_loaded_asset(mi, False)
    materials[slot] = mi
slots = list(mesh.materials)
for slot in slots:
    slot.set_editor_property(
        "material_interface", materials[str(slot.material_slot_name)]
    )
mesh.set_editor_property("materials", slots)
ue.SkeletalMeshEditorSubsystem.set_allow_cpu_access(mesh, True)
for slot in mesh.materials:
    assert (
        slot.material_interface == materials[str(slot.material_slot_name)]
    ), slot.material_slot_name
assert assets.save_loaded_asset(mesh, False)
rig_path = DST + "/CR_Crawl"
if assets.does_asset_exist(rig_path):
    rig = assets.load_asset(rig_path)
else:
    rig = ue.ControlRigBlueprintFactory.create_new_control_rig_asset(rig_path)
hier = rig.hierarchy
hc = rig.get_hierarchy_controller()
rig.set_preview_mesh(mesh)
hc.import_bones_from_skeletal_mesh(mesh, "", True, False, False)
graph = rig.get_controller_by_name()
for node in list(graph.get_graph().get_nodes()):
    graph.remove_node(node)


def unit(path, x, y, name):
    return graph.add_unit_node_from_struct_path(
        path, "Execute", ue.Vector2D(x, y), name
    ).get_name()


begin = unit("/Script/ControlRig.RigUnit_BeginExecution", 0, 0, "ForwardSolve")
solve = unit("/Script/PBIK.RigUnit_PBIK", 670, 0, "CrawlFullBodyIK")


def pin(path, val):
    assert (
        graph.set_pin_default_value(path, val)
        or graph.get_pin_default_value(path) == val
    ), (path, val)


def wire(a, b):
    assert graph.add_link(a, b), (a, b)


wire(begin + ".ExecuteContext", solve + ".ExecuteContext")
pin(solve + ".Root", "root")
pin(solve + ".Settings.Iterations", "80")
pin(solve + ".Settings.RootBehavior", "PinToInput")
# Both shoulders are guided by a moving chest. Head alignment preserves the
# camera mount, while the distal support goals remain in world space.
bones = [
    "wrist_L",
    "wrist_R",
    "lowerleg01_L",
    "lowerleg01_R",
    "foot_L",
    "foot_R",
    "head",
    "spine01",
]
assert graph.set_array_pin_size(solve + ".Effectors", len(bones))
for i, name in enumerate(bones):
    bone = ue.RigElementKey(type=ue.RigElementType.BONE, name=name)
    assert hier.contains(bone), name
    ctrl_name = "goal_" + name
    key = ue.RigElementKey(type=ue.RigElementType.CONTROL, name=ctrl_name)
    settings = ue.RigControlSettings()
    settings.control_type = ue.RigControlType.EULER_TRANSFORM
    identity = hier.make_control_value_from_euler_transform(
        ue.EulerTransform(scale=[1, 1, 1])
    )
    if not hier.contains(key):
        key = hc.add_control(ctrl_name, ue.RigElementKey(), settings, identity)
    rest = hier.get_global_transform(bone, True)
    hier.set_control_offset_transform(key, rest, True)
    get = unit(
        "/Script/ControlRig.RigUnit_GetTransform", 200, 140 * i + 100, "Get_" + name
    )
    pin(get + ".Item", f'(Type=Control,Name="{ctrl_name}")')
    dest = f"{solve}.Effectors.{i}"
    pin(dest + ".Bone", name)
    pin(dest + ".RotationAlpha", "0.0" if name.startswith("lowerleg") else "1.0")
    pin(dest + ".PinRotation", "0.0" if name.startswith("lowerleg") else "1.0")
    wire(get + ".Transform", dest + ".Transform")
    ue.log(f"Crawl bind {name}: {rest.translation}")
# Treat source twist subdivisions as rigid links during the body solve.
excluded = [
    stem + "_" + side
    for side in ("L", "R")
    for stem in ("upperleg02", "lowerleg02", "upperarm02", "lowerarm02")
]
assert graph.set_array_pin_size(solve + ".ExcludedBones", len(excluded))
for i, name in enumerate(excluded):
    pin(f"{solve}.ExcludedBones.{i}", name)
rig.recompile_vm()
assert assets.save_loaded_asset(rig, False)
ue.log("Crawl rig ready " + rig.get_path_name())
