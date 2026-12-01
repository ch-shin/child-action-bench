"""Author native centimetre-scale meshes and convex collisions for ChildPlay v2."""

import argparse
import hashlib
import json
import struct
from pathlib import Path

import numpy as np
import trimesh as tm
from PIL import Image, ImageDraw
from scipy.spatial import ConvexHull

PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT / "Content/PlayV2"
SCAN = {
    "vehicle": ["BABY_CAR", "BUNNY_RACER", "FIRE_TRUCK", "SORTING_BUS"],
    "animal": [
        "Schleich_African_Black_Rhino",
        "Schleich_Bald_Eagle",
        "Schleich_Hereford_Bull",
        "Schleich_Lion_Action_Figure",
    ],
    "cup": [
        "Cole_Hardware_Mug_Classic_Blue",
        "ACE_Coffee_Mug_Kristen_16_oz_cup",
        "Room_Essentials_Mug_White_Yellow",
        "Threshold_Porcelain_Coffee_Mug_All_Over_Bead_White",
    ],
    "rattle": ["BIRD_RATTLE", "BUNNY_RATTLE"],
}
CATEGORIES = (
    "book",
    "block",
    "vehicle",
    "animal",
    "rattle",
    "ring",
    "cup",
    "bowl",
    "plate",
    "spoon",
    "basket",
    "bin",
    "chest",
    "snackbox",
    "case",
    "drawer",
)
RESERVED = {"animal", "bin", "case"}
COLORS = [(210, 93, 54), (64, 151, 148), (216, 169, 66), (104, 132, 178)]
CREAM = (239, 217, 167)
WOOD = (161, 110, 69)


class Model:
    def __init__(self):
        self.parts = []
        self.hulls = []

    def add(self, mesh, at, color, convex=True):
        mesh.apply_translation(at)
        self.parts.append((mesh, np.broadcast_to(color, (len(mesh.vertices), 3))))
        if convex:
            self.hulls.append(mesh.vertices[ConvexHull(mesh.vertices).vertices])

    def box(self, at, size, color):
        raw = tm.creation.box(extents=size)
        vertices = raw.vertices[raw.faces].reshape(-1, 3)
        mesh = tm.Trimesh(
            vertices,
            np.arange(len(vertices)).reshape(-1, 3),
            vertex_normals=np.repeat(raw.face_normals, 3, axis=0),
            process=False,
        )
        self.add(mesh, at, color)

    def ellipsoid(self, at, size, color):
        mesh = tm.creation.icosphere(subdivisions=2)
        mesh.apply_scale(np.array(size) / 2)
        self.add(mesh, at, color)

    def tube(self, bottom, top, radius, color):
        segment = np.array([bottom, top])
        mesh = tm.creation.cylinder(radius=radius, segment=segment, sections=20)
        self.add(mesh, (0, 0, 0), color)

    def cup(self, r0, r1, h, wall, sides, color):
        # Each rim segment is a separate convex wall; the centre stays hollow.
        self.add(
            tm.creation.cylinder(radius=r0, height=wall, sections=sides),
            (0, 0, wall / 2),
            color,
        )
        for i in range(sides):
            angle = 2 * np.pi * np.array([i, i + 1]) / sides
            xy = np.column_stack([np.cos(angle), np.sin(angle)])
            vertices = np.vstack(
                [
                    np.column_stack([r * xy, np.full(2, z)])
                    for r, z in [(r0, 0), (r0 - wall, wall), (r1, h), (r1 - wall, h)]
                ]
            )
            self.add(tm.convex.convex_hull(vertices), (0, 0, 0), color)

    def save(self, path):
        vs = []
        ns = []
        fs = []
        cs = []
        offset = 0
        for mesh, color in self.parts:
            vs.extend(mesh.vertices)
            ns.extend(mesh.vertex_normals)
            fs.extend(mesh.faces + offset)
            cs.extend(color)
            offset += len(mesh.vertices)
        vertices = np.array(vs)
        with path.open("wb") as f:
            f.write(
                struct.pack("<4sIII", b"CPV2", len(vs), len(fs) * 3, len(self.hulls))
            )
            f.write(
                np.column_stack([vs, ns, np.array(cs) / 255]).astype("<f4").tobytes()
            )
            # Unreal procedural meshes use clockwise triangles.
            f.write(np.asarray(fs, dtype="<u4")[:, ::-1].tobytes())
            for hull in self.hulls:
                f.write(struct.pack("<I", len(hull)))
                f.write(np.asarray(hull, dtype="<f4").tobytes())
        return [
            vertices.min(axis=0).round(4).tolist(),
            vertices.max(axis=0).round(4).tolist(),
        ]


def container(model, x, y, h, w, color):
    model.box((0, 0, w / 2), (x, y, w), color)
    for s in [-1, 1]:
        model.box((s * (x - w) / 2, 0, h / 2), (w, y, h), color)
        model.box((0, s * (y - w) / 2, h / 2), (x - 2 * w, w, h), color)


def make(cat, i, source):
    m = Model()
    c = COLORS[i]
    info = {}
    lid = None
    if i < len(SCAN.get(cat, [])):
        name = SCAN[cat][i]
        folder = source / name
        d = np.load(folder / "mesh_cache.npz")
        v = d["v"].copy()
        normals = d["n"].copy()
        if cat == "vehicle" and np.ptp(v[:, 1]) > np.ptp(v[:, 0]):
            v = v[:, [1, 0, 2]].copy()
            v[:, 1] *= -1
            normals = normals[:, [1, 0, 2]].copy()
            normals[:, 1] *= -1
        v -= np.r_[(v.max(0)[:2] + v.min(0)[:2]) / 2, v.min(0)[2]]
        v *= (5.8 if cat == "vehicle" else 4.6) / np.ptp(v, axis=0).max()
        mesh = tm.Trimesh(v, d["f"], vertex_normals=normals, process=False)
        with Image.open(folder / "texture.png") as im:
            pix = np.array(im.convert("RGB"))
            uv = d["uv"]
            color = pix[
                ((1 - uv[:, 1]) * len(pix)).astype(int).clip(0, len(pix) - 1),
                (uv[:, 0] * pix.shape[1]).astype(int).clip(0, pix.shape[1] - 1),
            ]
        m.add(mesh, (0, 0, 0), color, False)
        # Convex slices bound the grip surface more tightly than one enclosing hull.
        for chunk in np.array_split(v[np.argsort(v[:, 0])], 5):
            m.hulls.append(chunk[ConvexHull(chunk).vertices])
        info.update(
            source=name,
            author="Google LLC",
            source_url="https://scanned-objects.google-research.com/",
            texture_sha256=hashlib.sha256(
                (folder / "texture.png").read_bytes()
            ).hexdigest(),
            license="Google Scanned Objects, CC BY 4.0",
            source_sha256=hashlib.sha256(
                (folder / "model.obj").read_bytes()
            ).hexdigest(),
        )
    elif cat == "drawer":
        m.box((0, 0, 0.28), (8.8, 8.5, 0.56), c)
        for side in (-1, 1):
            m.box((0, side * 4.02, 1.9), (8.8, 0.46, 3.8), c)
        m.box((4.17, 0, 1.9), (0.46, 7.58, 3.8), c)
        m.box((-4.55, 0, 2.2), (0.65, 8.85, 4.4), c)
        m.box((-5.49, 0, 2.6), (1.24, 1.0, 0.85), WOOD)
        m.box((-6.25, 0, 2.6), (0.65, 2.75, 1.35), CREAM)
    elif cat == "cuboid":
        m.box((0, 0, 1.5), (3.3, 3, 3), CREAM)
    elif cat == "cylinder":
        m.add(
            tm.creation.cylinder(radius=1.55, height=3.2, sections=32),
            (0, 0, 1.6),
            CREAM,
        )
    elif cat == "wide_bin":
        width = 20.0 + i
        container(m, 10 + i, width, 5.6, 0.45, c)
        for side in (1, -1):
            y = side * (width / 2 + 1.0)
            for x in (-2.2, 2.2):
                m.box((x, (y + side * width / 2) / 2, 5.35), (0.8, 1.6, 0.9), CREAM)
            m.box((0, y, 5.35), (5.2, 0.85, 0.9), CREAM)
        info["hand_zones"] = [[0, width / 2 + 1.0, 5.35], [0, -(width / 2 + 1.0), 5.35]]
    elif cat in ("basket", "bin", "chest", "snackbox", "case"):
        x, y, h = (
            (12 + i * 0.5, 10.4 + i * 0.4, 6.2 + i * 0.2)
            if cat in ("basket", "bin")
            else (6.5 + i * 0.5, 5 + i * 0.45, 3.2 + i * 0.2)
        )
        if cat == "snackbox":
            x *= 0.81
            h *= 0.84
        if cat == "case":
            y *= 0.88
            x *= 1.12
        w = 0.38
        container(m, x, y, h, w, c)
        info["interior"] = [x / 2 - w, y / 2 - w, w, h]
        if cat in ("chest", "snackbox", "case"):
            lid = Model()
            lid.box((-x / 2, 0, 0.2), (x, y, 0.4), c)
            if cat == "chest":
                for frac in (0.25, 0.75):
                    lid.box((-x * frac, 0, 0.47), (0.40, y + 0.08, 0.18), WOOD)
            if cat == "case":
                for side in (-1, 1):
                    lid.box(
                        (-x * 0.68, side * y * 0.32, 0.57),
                        (x * 0.34, 0.32, 0.43),
                        CREAM,
                    )
            lid.box((-x - 0.5, 0, 0.45), (1.35, 2.6, 0.65), CREAM)
            info["pivot"] = [x / 2, 0, h + 0.15]
        else:
            for s in [-1, 1]:
                m.box(
                    (0, s * y / 2, h),
                    (x + 0.3, 0.55, 0.55),
                    WOOD if cat == "basket" else CREAM,
                )
                if cat == "basket":
                    for j in range(8):
                        m.box(
                            ((j - 3.5) * x / 8, s * (y / 2 + 0.04), h * 0.5),
                            (0.18, 0.12, h),
                            CREAM,
                        )
    elif cat in ("bowl", "plate"):
        r = (4.3 if cat == "bowl" else 4.9) + 0.16 * i
        m.cup(
            r * 0.65,
            r,
            (3.0 if cat == "bowl" else 0.85) + i * 0.12,
            0.25,
            [20, 24, 12, 32][i],
            c,
        )
    elif cat == "book":
        x, y, h = [
            (4.5, 3.3, 1.1),
            (5.1, 3.3, 0.85),
            (4.1, 4.0, 1.25),
            (4.8, 3.8, 1.5),
        ][i]
        m.box((0, 0, h / 2), (x, y, h), CREAM)
        for z in [0.1, h]:
            m.box((0, 0, z), (x + 0.15, y + 0.15, 0.18), c)
        m.box((0, -y / 2, h * 0.5), (x, 0.22, h), c)
        if i in (1, 3):
            for j in range(3):
                m.box(
                    (x * (j - 1) * 0.30, y / 2 + 0.13, h * (j + 1) / 4),
                    (0.65, 0.42, 0.14),
                    COLORS[j],
                )
        m.ellipsoid((0.35, 0, h + 0.095), (x * 0.45, y * 0.48, 0.045), CREAM)
    elif cat == "block":
        sizes = [(3, 3, 3), (3.8, 2.8, 3.1), (3.3, 3.3, 2.4), (3.2, 2.5, 3.7)]
        x, y, h = sizes[i]
        m.box((0, 0, h / 2), (x, y, h), c)
        for s in [-1, 1]:
            m.ellipsoid((s * x / 2, 0, h / 2), (0.04, y * 0.51, h * 0.51), CREAM)
    elif cat == "ring":
        r = 1.55 + 0.1 * i
        sides = [16, 8, 20, 6][i]
        for j in range(sides):
            a, b = np.pi * 2 * j / sides, np.pi * 2 * (j + 1) / sides
            m.tube(
                (r * np.cos(a), r * np.sin(a), 0.55),
                (r * np.cos(b), r * np.sin(b), 0.55),
                0.55,
                c,
            )
    elif cat == "spoon":
        m.ellipsoid((1.6, 0, 0.45), (2.5, 1.6 + 0.1 * i, 0.75), CREAM)
        m.ellipsoid((-1.1, 0, 0.38), (3.9, 0.65 + 0.1 * i, 0.52), c)
        if i in (1, 3):
            m.ellipsoid((-2.45, 0, 0.42), (0.95, 1.45, 0.63), CREAM)
    elif cat == "rattle":
        m.ellipsoid((0, 0, 1), (4.8, 0.95, 0.95), CREAM)
        for s in [-1, 1]:
            m.ellipsoid((2 * s, 0, 1.15), (1.9, 2.1 + 0.15 * i, 2.3), c)
    else:
        raise ValueError(cat)
    return m, lid, info


def save_skill_fixtures():
    stack = Model()
    stack.box((0, 0, 1.3), (5.4, 5.4, 2.6), WOOD)
    peg = Model()
    peg.tube((0, 0, 0), (0, 0, 1.15), 3.1, WOOD)
    peg.tube((0, 0, 1.12), (0, 0, 5.9), 0.72, CREAM)
    manifest = {}
    for key, model in (("stack_base", stack), ("ring_peg", peg)):
        source = f"procedural:{key}"
        manifest[key] = dict(
            bounds=model.save(ROOT / f"{key}.mesh"),
            category=key,
            split="shared",
            source=source,
            lineage=source,
            role="fixture",
            license="Project-authored geometry; public redistribution license unspecified",
        )
    return manifest


def save_drawer_cues(model, key):
    """Project the moving drawer mesh into a matched pair of catalog cues."""
    with Image.open(ROOT / "cues/block_0_familiar.png") as reference:
        size = reference.size
    scale = min(size) * 0.065
    right, up, eye = np.array(
        [[0.48, 0.88, 0], [0.46, -0.25, 0.85], [-0.75, 0.41, 0.53]]
    )
    for finish in ("familiar", "neutral"):
        image = Image.new("RGB", size, (242, 239, 231))
        draw = ImageDraw.Draw(image)
        triangles = []
        for mesh, colors in model.parts:
            for face, normal in zip(mesh.faces, mesh.face_normals):
                if normal @ eye <= 0:
                    continue
                pos = mesh.vertices[face] - [0, 0, 1.5]
                xy = scale * (pos @ np.stack([right, -up], axis=1)) + np.array(size) / 2
                color = colors[face[0]] if finish == "familiar" else [132, 143, 152]
                shade = 0.70 + 0.27 * max(0, normal @ [-0.48, -0.35, 0.8])
                triangles.append(
                    ((pos @ eye).mean(), xy, tuple(int(c * shade) for c in color))
                )
        for _, xy, color in sorted(triangles, key=lambda row: row[0]):
            draw.polygon(list(map(tuple, xy)), fill=color)
        image.save(ROOT / f"cues/{key}_{finish}.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scans", type=Path)
    args = parser.parse_args()
    ROOT.mkdir(exist_ok=True)
    output = ROOT / "assets.json"
    existing = json.loads(output.read_text()) if output.exists() else {}
    manifest = {
        key: info
        for key, info in existing.items()
        if info["category"] in ("sippy", "train", "plush")
    }
    manifest.update(save_skill_fixtures())
    for cat in (*CATEGORIES, "cuboid", "cylinder", "wide_bin"):
        count = {"cuboid": 1, "cylinder": 1, "wide_bin": 2}.get(cat, 4)
        for i in range(count):
            key = f"{cat}_{i}"
            m, lid, info = make(cat, i, args.scans)
            info["bounds"] = m.save(ROOT / (key + ".mesh"))
            if cat == "drawer":
                save_drawer_cues(m, key)
            if lid:
                info["lid_bounds"] = lid.save(ROOT / (key + "_lid.mesh"))
            info.update(
                category=cat,
                split="category_test"
                if cat in RESERVED
                else ["train", "train", "dev", "instance_test"][i],
                source=info.get("source", "procedural:" + cat),
            )
            info["lineage"] = info["source"]
            info["role"] = (
                "geometry_reference" if cat in ("cuboid", "cylinder") else "catalog"
            )
            if info["source"].startswith("procedural:"):
                info["license"] = (
                    "Project-authored geometry; public redistribution license unspecified"
                )
            manifest[key] = info
    output.write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    main()
