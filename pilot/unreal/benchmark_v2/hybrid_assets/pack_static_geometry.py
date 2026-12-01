"""Pack LOD0 data exported by Unreal's StaticMeshExporterOBJ (no Blender dependency)."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

NAMES = ("cube", "sphere", "cylinder", "chair", "sofa")


def pack(source, destination):
    data = {}
    hashes = {}
    for name in NAMES:
        obj = source / f"{name}.obj"
        hashes[name] = hashlib.sha256(obj.read_bytes()).hexdigest()
        vertices, triangles = [], []
        for line in obj.read_text().splitlines():
            if line.startswith("v "):
                x, z, y = map(float, line.split()[1:])
                vertices.append((x, y, z))
            if line.startswith("f "):
                face = [int(token.split("/")[0]) - 1 for token in line.split()[1:]]
                if len(face) != 3:
                    raise ValueError(f"Expected triangulated export in {obj}")
                triangles.append(face)
        data[f"{name}_vertices"] = np.asarray(vertices, dtype=np.float32)
        data[f"{name}_faces"] = np.asarray(triangles, dtype=np.int32)
    np.savez_compressed(destination, **data)
    destination.with_suffix(".json").write_text(json.dumps(hashes, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("obj_directory", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    pack(args.obj_directory, args.destination)
