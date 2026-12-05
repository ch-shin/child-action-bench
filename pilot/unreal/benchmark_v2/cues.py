"""Generate canonical target thumbnails from the exact native meshes."""

import struct
import numpy as np
from PIL import Image, ImageDraw
from .catalog import ASSETS, PROJECT


def geometry(path):
    with path.open("rb") as f:
        magic, n, m, h = struct.unpack("<4sIII", f.read(16))
        assert magic == b"CPV2"
        vertices = np.frombuffer(f.read(n * 36), "<f4").reshape(n, 9)
        faces = np.frombuffer(f.read(m * 4), "<u4").reshape(-1, 3)
    return vertices, faces


def main(keys=None):
    base = PROJECT / "Content/PlayV2"
    out = base / "cues"
    out.mkdir(exist_ok=True)
    for key in ASSETS if keys is None else keys:
        info = ASSETS[key]
        if info.get("role") == "fixture" or info["category"] == "drawer":
            continue
        front = np.array([0.60, 0.68, 0.55])
        front /= np.linalg.norm(front)
        right = np.cross([0, 0, 1], front)
        right /= np.linalg.norm(right)
        up = np.cross(front, right)
        verts, faces = geometry(base / (key + ".mesh"))
        if "pivot" in info:
            lid, tri = geometry(base / (key + "_lid.mesh"))
            lid = lid.copy()
            lid[:, :3] += info["pivot"]
            faces = np.vstack([faces, tri + len(verts)])
            verts = np.vstack([verts, lid])
        xyz = verts[:, :3]
        # Backface cull for faster and cleaner rendering on high-poly scans.
        # Note: CPV2 stores clockwise triangles for Unreal, so (v1-v0)x(v2-v0) points inward.
        tri = xyz[faces]
        inward = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        keep = (inward @ front) < 0
        if np.any(keep):
            faces = faces[keep]
        proj = np.column_stack([xyz @ right, -xyz @ up])
        span = np.ptp(proj, axis=0).max()
        proj = (proj - (proj.min(0) + proj.max(0)) * 0.5) * (200 / max(span, 1e-6)) + 112
        order = np.argsort((xyz @ front)[faces].mean(1))
        polys = proj[faces].astype(int)
        shade = 0.62 + 0.38 * np.clip(
            verts[:, 3:6] @ np.array([0.28, -0.25, 0.92]), 0, 1
        )
        for finish in ("neutral", "familiar"):
            color = (
                verts[:, 6:9]
                if finish == "familiar"
                else np.array([[0.56, 0.59, 0.62]])
            )
            rgb = (np.clip((color * shade[:, None])[faces].mean(1), 0, 1) * 255).astype(
                "uint8"
            )
            im = Image.new("RGB", (224, 224), (225, 224, 218))
            draw = ImageDraw.Draw(im)
            for i in order:
                p = polys[i]
                draw.polygon([(int(p[0, 0]), int(p[0, 1])), (int(p[1, 0]), int(p[1, 1])), (int(p[2, 0]), int(p[2, 1]))], fill=(int(rgb[i, 0]), int(rgb[i, 1]), int(rgb[i, 2])))
            im.resize((112, 112), Image.Resampling.LANCZOS).save(
                out / f"{key}_{finish}.png"
            )


if __name__ == "__main__":
    main()
