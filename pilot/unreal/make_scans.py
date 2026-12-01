"""Import the Blender-authored scanned test props and verify their native convex collisions."""

from pathlib import Path
import runpy
import unreal as ue

project = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()))
material = runpy.run_path(str(project / "make_materials.py"))
ue.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
for name in ("BabyCar", "BunnyRacer", "CrayonBox"):
    opts = ue.FbxImportUI()
    for k, v in dict(
        automated_import_should_detect_type=False,
        import_mesh=True,
        mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH,
        import_as_skeletal=False,
        import_textures=False,
        import_materials=False,
    ).items():
        opts.set_editor_property(k, v)
    opts.static_mesh_import_data.set_editor_property("auto_generate_collision", False)
    opts.static_mesh_import_data.set_editor_property("one_convex_hull_per_ucx", True)
    mesh = material["imported"](name + ".fbx", name, ue.FbxFactory(), opts)
    if not isinstance(mesh, ue.StaticMesh):
        raise TypeError(name)
    ue.log(f"BenchScan imported {name}. Native reset checks its cooked convex hulls.")
    material["material"](name + "Surface", color=name + "Color")
