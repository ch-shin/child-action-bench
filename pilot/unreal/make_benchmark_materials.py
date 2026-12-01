"""Import the calibrated play surface and three matched toy finishes into the Unreal project."""

from pathlib import Path
import runpy
import unreal

root = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
material = runpy.run_path(str(root / "make_materials.py"))["material"]
material("BenchWeave", color="WovenMat", tiling=3.0)
material("FineWeave", color="LinenMat", tiling=18.0)
for i in range(3):
    material(f"ToyPrint{i}", color=f"ToyFace{i}")
