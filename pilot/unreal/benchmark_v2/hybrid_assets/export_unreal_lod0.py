import os
import unreal

for name, path in {
    "cube": "/Engine/BasicShapes/Cube",
    "sphere": "/Engine/BasicShapes/Sphere",
    "cylinder": "/Engine/BasicShapes/Cylinder",
    "chair": "/Game/Reach/Chair",
    "sofa": "/Game/Reach/Sofa",
}.items():
    task = unreal.AssetExportTask()
    task.object = unreal.load_asset(path)
    task.exporter = unreal.StaticMeshExporterOBJ()
    task.filename = os.path.join(os.path.dirname(__file__), name + ".obj")
    task.automated = True
    if not unreal.Exporter.run_asset_export_task(task):
        raise RuntimeError(task.errors)
