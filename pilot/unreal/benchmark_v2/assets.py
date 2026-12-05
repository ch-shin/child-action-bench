"""Author native centimetre-scale meshes and convex collisions for ChildPlay v3.

Hybrid BabyView-grounded catalog:
- Real laser-scanned 3D objects from Google Scanned Objects (CC BY 4.0) and
  Poly Haven (CC0), curated against empirical BabyView hand-touch data.
- Clean multi-part procedural toddler objects for categories underrepresented in
  GSO (sippy cups, toddler spoons/forks, jumbo crayons/markers, stacking rings,
  blocks, puzzle pieces, balls, remotes, toothbrushes, hinged boxes, drawers).
- 6 variants per category: 0..3 train, 4 dev, 5 instance_test / family_test
  (with a distinct lineage on variant 5 across every category).
"""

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

COLORS = [
    (210, 93, 54),    # 0 coral red
    (64, 151, 148),   # 1 teal
    (216, 169, 66),   # 2 mustard gold
    (104, 132, 178),  # 3 periwinkle blue
    (124, 164, 114),  # 4 sage green
    (186, 118, 144),  # 5 dusty rose
]
COLOR_NAMES = ["coral", "teal", "yellow", "blue", "sage", "rose"]
PLUSH_COLORS = [
    (178, 111, 78),
    (204, 153, 114),
    (151, 104, 89),
    (187, 133, 136),
    (138, 148, 156),
    (198, 172, 134),
]
CREAM = (239, 217, 167)
WOOD = (161, 110, 69)
LIGHT_WOOD = (212, 176, 128)
DARK = (58, 46, 44)
WHITE = (242, 240, 234)
CHARCOAL = (48, 52, 58)
SILVER = (182, 188, 194)
GREEN = (78, 156, 86)
ORANGE = (232, 132, 54)
RED = (204, 62, 56)
BLUE = (68, 118, 196)
PINK = (224, 128, 158)
YELLOW = (234, 196, 62)

# Curated real 3D scan slots: (kind, folder_name, target_max_cm, appearance)
# kind is "gso" (under scans/gso) or "polyhaven" (under scans/polyhaven).
SCAN_SLOTS = {
    "vehicle": {
        0: ("gso", "BABY_CAR", 5.6, "pastel wooden"),
        1: ("gso", "BUNNY_RACER", 5.6, "wooden bunny"),
        2: ("gso", "FIRE_TRUCK", 5.6, "red"),
        3: ("gso", "Vtech_Roll_Learn_Turtle", 5.6, "green turtle"),
        4: ("gso", "Fisher_price_Classic_Toys_Buzzy_Bee", 5.6, "yellow bee"),
        5: ("gso", "My_First_Rolling_Lion", 5.6, "wooden lion"),
    },
    "train": {
        0: ("gso", "SORTING_TRAIN", 5.8, "colorful wooden"),
        1: ("gso", "Thomas_Friends_Woodan_Railway_Henry", 5.8, "green"),
        5: ("gso", "CAR_CARRIER_TRAIN", 5.8, "black"),
    },
    "cup": {
        0: ("gso", "Cole_Hardware_Mug_Classic_Blue", 4.6, "blue"),
        1: ("gso", "ACE_Coffee_Mug_Kristen_16_oz_cup", 5.4, "red patterned"),
        2: ("gso", "Room_Essentials_Mug_White_Yellow", 5.2, "white and yellow"),
        3: ("gso", "Ecoforms_Cup_B4_SAN", 4.5, "sand"),
        4: ("gso", "BIA_Porcelain_Ramekin_With_Glazed_Rim_35_45_oz_cup", 4.5, "white fluted"),
        5: ("gso", "Threshold_Porcelain_Coffee_Mug_All_Over_Bead_White", 4.85, "white beaded"),
    },
    "bowl": {
        0: ("gso", "Cole_Hardware_Bowl_Scirocco_YellowBlue", 6.8, "yellow ceramic"),
        1: ("gso", "Bradshaw_International_11642_7_Qt_MP_Plastic_Bowl", 6.8, "red"),
        2: ("gso", "Cole_Hardware_Deep_Bowl_Good_Earth_1075", 6.8, "brown terracotta"),
        3: ("gso", "Ecoforms_Plant_Bowl_Turquoise_7", 6.8, "turquoise"),
        4: ("gso", "Footed_Bowl_Sand", 6.8, "sand"),
        5: ("polyhaven", "wooden_bowl_01", 6.8, "wooden"),
    },
    "plate": {
        0: ("gso", "Ecoforms_Plate_S20Avocado", 7.2, "avocado green"),
        1: ("gso", "Room_Essentials_Salad_Plate_Turquoise", 7.2, "turquoise"),
        5: ("gso", "Chef_Style_Round_Cake_Pan_9_inch_pan", 7.2, "gray"),
    },
    "plush": {
        0: ("gso", "Sootheze_Cold_Therapy_Elephant", 5.0, "gray elephant"),
        1: ("polyhaven", "rubber_duck_toy", 4.6, "yellow duck"),
        4: ("gso", "Elephant", 4.8, "dark gray elephant"),
        5: ("gso", "Dog", 5.0, "beige puppy"),
    },
    "rattle": {
        0: ("gso", "BIRD_RATTLE", 4.6, "wooden bird"),
        1: ("gso", "BUNNY_RATTLE", 4.6, "wooden bunny"),
        4: ("gso", "Kong_Puppy_Teething_Rubber_Small_Pink", 4.6, "pink ribbed"),
        5: ("gso", "STACKING_BEAR", 4.8, "colorful bear"),
    },
    "box": {
        0: ("gso", "Crayola_Crayons_Washable_24_crayons", 4.8, "yellow crayon"),
        1: ("gso", "Crayola_Crayons_120_crayons", 5.0, "green crayon"),
        2: ("gso", "KS_Chocolate_Cube_Box_Assortment_By_Neuhaus_2010_Ounces", 4.6, "patterned"),
        3: ("gso", "Olive_Kids_Birdie_Lunch_Box", 5.0, "blue bird"),
        4: ("gso", "Pass_The_Popcorn_Movie_Guessing_Game", 4.8, "red striped"),
        5: ("gso", "Paul_Frank_Dot_Lunch_Box", 5.0, "red polka-dot"),
    },
    "toy_food": {
        0: ("polyhaven", "food_apple_01", 4.4, "red apple"),
    },
    "snack_cup": {
        5: ("gso", "Snack_Catcher_Snack_Dispenser", 4.8, "blue and green"),
    },
    "doll": {
        0: ("gso", "OWL_SORTER", 4.7, "white owl"),
        4: ("gso", "Great_Dinos_Triceratops_Toy", 4.7, "green robot"),
        5: ("gso", "Circo_Fish_Toothbrush_Holder_14995988", 4.8, "green turtle"),
    },
    "book": {
        5: ("gso", "Eat_to_Live_The_Amazing_NutrientRich_Program_for_Fast_and_Sustained_Weight_Loss_Revised_Edition_Book", 5.0, "white printed"),
    },
    # Strictly held-out category_test categories (no animal!)
    "shoe": {
        0: ("gso", "Reebok_VERSA_TRAIN", 12.6, "black and white"),
        1: ("gso", "Mens_Striper_Sneaker_in_White_rnp8HUli59Y", 12.6, "white"),
        2: ("gso", "Reebok_FUELTRAIN", 12.6, "red"),
        3: ("gso", "NAPA_VALLEY_NAVAJO_SANDAL", 12.6, "brown"),
        4: ("gso", "Timberland_Mens_Classic_2Eye_Boat_Shoe", 12.6, "navy"),
        5: ("gso", "Womens_Suede_Bahama_in_Graphite_Suede_t22AJSRjBOX", 12.6, "charcoal"),
    },
}

CATEGORIES = (
    # Core & upgraded toddler catalog
    "book",
    "block",
    "vehicle",
    "train",
    "rattle",
    "ring",
    "cup",
    "sippy",
    "bottle",
    "bowl",
    "plate",
    "spoon",
    "fork",
    "plush",
    "doll",
    "ball",
    "toy_food",
    "snack_cup",
    "crayon",
    "box",
    "puzzle_piece",
    # Held-out novel categories (category_test)
    "shoe",
    "remote",
    "toothbrush",
    # Containers, hinged openables & drawers
    "basket",
    "bin",
    "chest",
    "snackbox",
    "case",
    "drawer",
)
RESERVED = {"shoe", "remote", "toothbrush", "bin", "case"}
VARIANTS_PER_CATEGORY = 6
SPLIT_BY_VARIANT = ["train", "train", "train", "train", "dev", "instance_test"]

# Explicit object-affordance schema (each category declares which skills it supports).
AFFORDANCES = {
    "block": ["reach", "lift", "place", "push", "stack"],
    "box": ["reach", "lift", "place", "push", "stack"],
    "book": ["reach", "lift", "place", "push", "stack", "open_book"],
    "vehicle": ["reach", "lift", "place", "push", "roll"],
    "train": ["reach", "lift", "place", "push", "roll"],
    "ball": ["reach", "lift", "place", "roll"],
    "ring": ["reach", "lift", "place", "insert"],
    "rattle": ["reach", "lift", "place"],
    "plush": ["reach", "lift", "place"],
    "doll": ["reach", "lift", "place"],
    "puzzle_piece": ["reach", "lift", "place", "push"],
    "cup": ["reach", "lift", "place", "push", "pour"],
    "sippy": ["reach", "lift", "place", "pour"],
    "bottle": ["reach", "lift", "place", "pour"],
    "snack_cup": ["reach", "lift", "place"],
    "spoon": ["reach", "lift", "place"],
    "fork": ["reach", "lift", "place"],
    "crayon": ["reach", "lift", "place"],
    "toy_food": ["reach", "lift", "place"],
    "bowl": ["reach", "push"],
    "plate": ["reach", "push"],
    "basket": ["reach", "bimanual_lift"],
    "bin": ["reach"],
    "wide_bin": ["bimanual_lift"],
    "chest": ["open", "hold_and_open"],
    "snackbox": ["open", "hold_and_open"],
    "case": ["open", "hold_and_open"],
    "drawer": ["pull_drawer"],
    # Held-out category_test categories
    "shoe": ["reach", "lift", "place", "push"],
    "remote": ["reach", "lift", "place", "push"],
    "toothbrush": ["reach", "lift", "place"],
}


class Model:
    def __init__(self):
        self.parts = []
        self.hulls = []

    def add(self, mesh, at, color, convex=True):
        mesh = mesh.copy()
        mesh.apply_translation(at)
        col = np.asarray(color, dtype=np.float64)
        if col.ndim == 1:
            col = np.broadcast_to(col, (len(mesh.vertices), 3)).copy()
        self.parts.append((mesh, col))
        if convex:
            self.hulls.append(mesh.vertices[ConvexHull(mesh.vertices).vertices])

    def box(self, at, size, color, convex=True):
        raw = tm.creation.box(extents=size)
        vertices = raw.vertices[raw.faces].reshape(-1, 3)
        mesh = tm.Trimesh(
            vertices,
            np.arange(len(vertices)).reshape(-1, 3),
            vertex_normals=np.repeat(raw.face_normals, 3, axis=0),
            process=False,
        )
        self.add(mesh, at, color, convex=convex)

    def ellipsoid(self, at, size, color, subdivisions=2, convex=True):
        mesh = tm.creation.icosphere(subdivisions=subdivisions)
        mesh.apply_scale(np.array(size) / 2)
        self.add(mesh, at, color, convex=convex)

    def tube(self, bottom, top, radius, color, sections=20, convex=True):
        segment = np.array([bottom, top], dtype=np.float64)
        mesh = tm.creation.cylinder(radius=radius, segment=segment, sections=sections)
        self.add(mesh, (0, 0, 0), color, convex=convex)

    def cone(self, at, radius, height, color, sections=20, convex=True):
        mesh = tm.creation.cone(radius=radius, height=height, sections=sections)
        self.add(mesh, at, color, convex=convex)

    def cup(self, r0, r1, h, wall, sides, color):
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


def _add_hollow_vessel_hulls(model, vertices, n_sectors=12):
    """Build hollow bowl/plate collision: flat bottom disc + angular rim wedges."""
    z_max = float(vertices[:, 2].max())
    r_xy = np.linalg.norm(vertices[:, :2], axis=1)
    r_outer = float(np.percentile(r_xy, 98))
    r_base = float(np.percentile(r_xy[vertices[:, 2] <= max(0.35, z_max * 0.25)], 95))
    r_base = max(r_base, r_outer * 0.55)
    wall = 0.28
    # Flat bottom disc for rock-solid resting on highchair tray
    base_cyl = tm.creation.cylinder(radius=r_base, height=wall, sections=n_sectors)
    base_cyl.apply_translation((0, 0, wall / 2))
    model.hulls.append(base_cyl.vertices[ConvexHull(base_cyl.vertices).vertices])
    # Hollow perimeter rim sectors
    for k in range(n_sectors):
        ang = 2 * np.pi * np.array([k, k + 1]) / n_sectors
        xy = np.column_stack([np.cos(ang), np.sin(ang)])
        pts = np.vstack(
            [
                np.column_stack([r * xy, np.full(2, z)])
                for r, z in [
                    (r_base, 0.0),
                    (max(0.2, r_base - wall), wall),
                    (r_outer, z_max),
                    (max(0.2, r_outer - wall), z_max),
                ]
            ]
        )
        model.hulls.append(pts[ConvexHull(pts).vertices])
def _add_convex_slices(model, vertices, n_slices=5):
    order = np.argsort(vertices[:, 0])
    for chunk in np.array_split(vertices[order], n_slices):
        if len(chunk) >= 4:
            model.hulls.append(chunk[ConvexHull(chunk).vertices])


def _load_gso(model, scans_root, name, target_max_cm, cat=""):
    folder = scans_root / "gso" / name
    mc = folder / "mesh_cache.npz"
    if mc.exists():
        d = np.load(mc)
        v = d["v"].astype(np.float64).copy()
        normals = d["n"].astype(np.float64).copy()
        faces = d["f"].astype(np.int64).copy()
        uv = d["uv"].astype(np.float64).copy()
    else:
        raw = tm.load(folder / "model.obj", force="mesh", process=False)
        v = np.asarray(raw.vertices, dtype=np.float64).copy()
        normals = np.asarray(raw.vertex_normals, dtype=np.float64).copy()
        faces = np.asarray(raw.faces, dtype=np.int64).copy()
        uv = np.asarray(raw.visual.uv, dtype=np.float64).copy()

    # Lay tall thin books & boxes flat on their broad face with det=+1 rotation (never invert winding).
    ext0 = np.ptp(v, axis=0)
    if name.startswith("Eat_to_Live") or (
        cat == "box" and ext0[2] > 1.35 * min(ext0[0], ext0[1])
    ):
        if ext0[0] < ext0[1]:
            # [2, 1, 0] has det=-1 -> negate new Y to make det=+1
            v = v[:, [2, 1, 0]].copy()
            v[:, 1] *= -1
            normals = normals[:, [2, 1, 0]].copy()
            normals[:, 1] *= -1
        else:
            # [2, 0, 1] is cyclic -> det=+1 directly!
            v = v[:, [2, 0, 1]].copy()
            normals = normals[:, [2, 0, 1]].copy()
        ext_flat = np.ptp(v, axis=0)
        if ext_flat[2] < 0.28 * ext_flat.max():
            v[:, 2] *= (0.28 * ext_flat.max()) / max(ext_flat[2], 1e-6)

    # Only align elongated categories along X; keep v2b rattles in their native frame
    # so REACH_POINTS / PINCH_POINTS match exactly.
    orient_x = cat in ("vehicle", "train", "shoe", "box", "book")
    if orient_x and np.ptp(v[:, 1]) > np.ptp(v[:, 0]):
        v = v[:, [1, 0, 2]].copy()
        v[:, 1] *= -1
        normals = normals[:, [1, 0, 2]].copy()
        normals[:, 1] *= -1

    # Orient mugs with handles so the handle faces +Y (toward the child's right hand for pour!).
    has_handle = False
    if cat == "cup":
        v_c = v - np.r_[(v.max(0)[:2] + v.min(0)[:2]) / 2, v.min(0)[2]]
        r_xy = np.linalg.norm(v_c[:, :2], axis=1)
        r_med = float(np.median(r_xy))
        idx_far = int(np.argmax(r_xy))
        if r_xy[idx_far] > r_med * 1.24:
            has_handle = True
            ang_h = np.arctan2(v_c[idx_far, 1], v_c[idx_far, 0])
            # Rotate around Z so handle points to +Y (pi/2)
            da = (np.pi / 2) - ang_h
            ca, sa = np.cos(da), np.sin(da)
            rot_z = np.array([[ca, -sa, 0], [sa, ca, 0], [0, 0, 1]])
            v = v @ rot_z.T
            normals = normals @ rot_z.T

    v -= np.r_[(v.max(0)[:2] + v.min(0)[:2]) / 2, v.min(0)[2]]
    scale = target_max_cm / max(np.ptp(v, axis=0).max(), 1e-6)
    v *= scale

    # Ensure plates have sturdy toddler rim thickness (>= 1.05 cm) and clean hollow collision.
    if cat == "plate":
        h = np.ptp(v[:, 2])
        if h < 1.05:
            v[:, 2] *= 1.05 / max(h, 1e-6)
    if cat in ("bowl", "plate"):
        v[:, 2] = np.maximum(v[:, 2] - 0.10, 0.0)
    if name == "Great_Dinos_Triceratops_Toy":
        # Give the standing robot figure a small flat wooden toy pedestal so it slides cleanly.
        v[:, 2] *= 0.85
        v[:, 2] += 0.30

    mesh = tm.Trimesh(v, faces, vertex_normals=normals, process=False)
    with Image.open(folder / "texture.png") as im:
        pix = np.array(im.convert("RGB"), dtype=np.float64)
        # Gentle chroma boost (+22%) so scanned colors stay rich under soft indoor fill lighting.
        gray = pix.mean(axis=2, keepdims=True)
        pix = np.clip(gray + (pix - gray) * 1.22, 0, 255).astype(np.uint8)
        color = pix[
            ((1 - uv[:, 1]) * len(pix)).astype(int).clip(0, len(pix) - 1),
            (uv[:, 0] * pix.shape[1]).astype(int).clip(0, pix.shape[1] - 1),
        ]
    model.add(mesh, (0, 0, 0), color, convex=False)
    if name == "Great_Dinos_Triceratops_Toy":
        model.tube((0, 0, 0.0), (0, 0, 0.34), 1.65, LIGHT_WOOD, sections=20)
    if cat in ("bowl", "plate"):
        _add_hollow_vessel_hulls(model, v, n_sectors=12)
    else:
        _add_convex_slices(model, v, 5)
    meta = dict(
        source=name,
        lineage=f"gso:{name}",
        author="Google LLC",
        source_url="https://scanned-objects.google-research.com/",
        texture_sha256=hashlib.sha256((folder / "texture.png").read_bytes()).hexdigest(),
        license="Google Scanned Objects, CC BY 4.0",
        source_sha256=hashlib.sha256((folder / "model.obj").read_bytes()).hexdigest(),
    )
    if cat == "bowl":
        r_xy = np.linalg.norm(v[:, :2], axis=1)
        r_outer = float(np.percentile(r_xy, 98))
        z_max = float(v[:, 2].max())
        meta["hand_zones"] = [
            [0.0, round(r_outer - 0.14, 3), round(z_max - 0.18, 3)],
            [0.0, round(-(r_outer - 0.14), 3), round(z_max - 0.18, 3)],
        ]
    if cat == "cup" and has_handle:
        y_hi = float(v[:, 1].max())
        z_hi = float(v[:, 2].max())
        # Straddle outer handle & mug wall on +Y side (~1.2 cm span -> firm handle grip, zero fingers in top rim!)
        meta["handle_point"] = [0.0, round(y_hi - 0.78, 3), round(z_hi * 0.45, 3)]
    return meta


def _load_polyhaven(model, scans_root, name, target_max_cm, cat=""):
    folder = scans_root / "polyhaven" / name
    gltf = folder / f"{name}.gltf"
    scene = tm.load(gltf)
    if name == "bananas" and isinstance(scene, tm.Scene):
        # Extract a single ripe banana via scipy connected_components (no networkx needed).
        from scipy.sparse import csr_matrix
        from scipy.sparse.csgraph import connected_components

        mesh = scene.to_geometry()
        e0, e1 = mesh.edges_unique[:, 0], mesh.edges_unique[:, 1]
        n = len(mesh.vertices)
        adj = csr_matrix((np.ones(len(e0)), (e0, e1)), shape=(n, n))
        _, labels = connected_components(adj, directed=False)
        comp = int(np.bincount(labels).argmax())
        keep_f = (labels[mesh.faces] == comp).all(axis=1)
        f_sub = mesh.faces[keep_f]
        uniq, inv = np.unique(f_sub, return_inverse=True)
        mesh = tm.Trimesh(
            mesh.vertices[uniq],
            inv.reshape(-1, 3),
            vertex_normals=mesh.vertex_normals[uniq],
            visual=tm.visual.TextureVisuals(uv=np.asarray(mesh.visual.uv)[uniq]),
            process=False,
        )
    else:
        mesh = scene.to_geometry() if isinstance(scene, tm.Scene) else scene
    v = np.asarray(mesh.vertices, dtype=np.float64).copy()
    normals = np.asarray(mesh.vertex_normals, dtype=np.float64).copy()
    faces = np.asarray(mesh.faces, dtype=np.int64).copy()

    # glTF is Y-up; rotate to Z-up: (x, y, z)_gltf -> (x, -z, y)_ue
    v = np.column_stack([v[:, 0], -v[:, 2], v[:, 1]])
    normals = np.column_stack([normals[:, 0], -normals[:, 2], normals[:, 1]])
    if name == "rubber_duck_toy":
        # Rotate 180 deg around Z so beak faces forward toward studio & child camera.
        v[:, 0] *= -1
        v[:, 1] *= -1
        normals[:, 0] *= -1
        normals[:, 1] *= -1
    if np.ptp(v[:, 1]) > np.ptp(v[:, 0]):
        v = v[:, [1, 0, 2]].copy()
        v[:, 1] *= -1
        normals = normals[:, [1, 0, 2]].copy()
        normals[:, 1] *= -1
    v -= np.r_[(v.max(0)[:2] + v.min(0)[:2]) / 2, v.min(0)[2]]
    scale = target_max_cm / max(np.ptp(v, axis=0).max(), 1e-6)
    v *= scale
    if name in ("food_apple_01", "bananas", "wooden_bowl_01"):
        # Gentle flat contact underside so fruit/bowls sit stably on highchair trays without rolling.
        v[:, 2] = np.maximum(v[:, 2] - 0.16, 0.0)

    diff_candidates = sorted((folder / "textures").glob("*_diff_*.jpg")) + sorted(
        (folder / "textures").glob("*_diff_*.png")
    )
    tex_path = diff_candidates[0]
    with Image.open(tex_path) as im:
        pix = np.array(im.convert("RGB"))
    uv = np.asarray(mesh.visual.uv, dtype=np.float64)
    u = np.mod(uv[:, 0], 1.0)
    vv = np.mod(uv[:, 1], 1.0)
    color = pix[
        ((1.0 - vv) * len(pix)).astype(int).clip(0, len(pix) - 1),
        (u * pix.shape[1]).astype(int).clip(0, pix.shape[1] - 1),
    ]
    out_mesh = tm.Trimesh(v, faces, vertex_normals=normals, process=False)
    model.add(out_mesh, (0, 0, 0), color, convex=False)
    if cat == "bowl":
        _add_hollow_vessel_hulls(model, v, n_sectors=12)
    else:
        _add_convex_slices(model, v, 5)
    meta = dict(
        source=f"polyhaven:{name}",
        lineage=f"polyhaven:{name}",
        author="Poly Haven",
        source_url=f"https://polyhaven.com/a/{name}",
        texture_sha256=hashlib.sha256(tex_path.read_bytes()).hexdigest(),
        license="Poly Haven, CC0 1.0",
        source_sha256=hashlib.sha256(gltf.read_bytes()).hexdigest(),
    )
    if cat == "bowl":
        r_xy = np.linalg.norm(v[:, :2], axis=1)
        r_outer = float(np.percentile(r_xy, 98))
        z_max = float(v[:, 2].max())
        meta["hand_zones"] = [
            [0.0, round(r_outer - 0.14, 3), round(z_max - 0.18, 3)],
            [0.0, round(-(r_outer - 0.14), 3), round(z_max - 0.18, 3)],
        ]
    if cat == "cup" and has_handle:
        y_hi = float(v[:, 1].max())
        z_hi = float(v[:, 2].max())
        # Straddle outer handle & mug wall on +Y side (~1.2 cm span -> firm handle grip, zero fingers in top rim!)
        meta["handle_point"] = [0.0, round(y_hi - 0.78, 3), round(z_hi * 0.45, 3)]
    return meta


def _sippy_handle(model, radius, height, side, color):
    theta = np.linspace(-np.pi / 2, np.pi / 2, 15)[:, None]
    phi = np.arange(10)[None, :] * 2 * np.pi / 10
    bend = 0.68 + 0.16 * np.cos(phi)
    rings = np.stack(
        np.broadcast_arrays(
            0.16 * np.sin(phi),
            side * (radius - 0.10 + bend * np.cos(theta)),
            height * 0.56 + bend * np.sin(theta),
        ),
        axis=-1,
    )
    faces = []
    for i in range(len(rings) - 1):
        for j in range(10):
            a = 10 * i + j
            b = 10 * i + (j + 1) % 10
            faces.extend(((a, b, a + 10), (b, b + 10, a + 10)))
    mesh = tm.Trimesh(rings.reshape(-1, 3), faces, process=False)
    if side < 0:
        mesh.invert()
    mesh.fix_normals()
    model.add(mesh, (0, 0, 0), color, convex=False)
    for i in range(0, len(rings) - 1, 4):
        sec = rings[i : i + 5].reshape(-1, 3)
        model.hulls.append(sec[ConvexHull(sec).vertices])


def _build_sippy(m, i):
    c = COLORS[i]
    if i == 5:
        # Hourglass trainer sippy (distinct family_test lineage)
        profile = [
            (0, 0),
            (1.18, 0),
            (1.26, 0.7),
            (1.02, 1.85),
            (1.22, 2.95),
            (1.15, 3.15),
            (0, 3.15),
        ]
        m.add(tm.creation.revolve(profile, sections=28), (0, 0, 0), c)
        m.tube((0, 0, 3.05), (0, 0, 3.38), 1.24, WHITE)
        m.tube((0.25, 0, 3.35), (0.35, 0, 4.10), 0.24, CREAM)
        return "procedural:sippy_hourglass", f"{COLOR_NAMES[i]} trainer"
    if i in (2, 4):
        # Flip-straw toddler cup
        h = 3.25 if i == 2 else 3.45
        r = 1.22
        m.tube((0, 0, 0), (0, 0, h), r, c)
        m.tube((0, 0, h - 0.12), (0, 0, h + 0.28), r * 1.06, CREAM)
        m.tube((0.22, 0, h + 0.22), (0.55, 0, h + 0.92), 0.19, WHITE)
        return "procedural:sippy_straw", f"{COLOR_NAMES[i]} straw"
    # Classic twin-handle spout sippy
    h = 2.85 + 0.12 * i
    r = 1.24 - 0.03 * i
    profile = [
        (0, 0),
        (r * 0.85, 0),
        (r * 0.94, 0.18),
        (r, h - 0.2),
        (r * 0.96, h),
        (0, h),
    ]
    m.add(tm.creation.revolve(profile, sections=28), (0, 0, 0), c)
    m.tube((0, 0, h - 0.14), (0, 0, h + 0.18), r * 1.05, CREAM)
    m.ellipsoid((0.35, 0, h + 0.30), (0.85, 0.72, 0.56), CREAM)
    for side in (-1, 1):
        _sippy_handle(m, r, h, side, CREAM)
    return "procedural:sippy_spout", f"{COLOR_NAMES[i]} twin-handle"


def _build_train(m, i):
    c = COLORS[i]
    length = 4.5 + 0.15 * (i % 3)
    wheel = 0.58
    m.box((0, 0, 1.12), (length, 2.05, 0.56), WOOD)
    m.box((-0.95, 0, 2.00), (1.42, 1.75, 1.38), c)
    m.box((-0.95, 0, 2.74), (1.68, 2.00, 0.30), CREAM)
    m.tube((-0.25, 0, 1.88), (length / 2 - 0.15, 0, 1.88), 0.66, c)
    m.tube((1.35, 0, 2.38), (1.35, 0, 3.05), 0.24, WOOD)
    m.tube((1.35, 0, 2.95), (1.35, 0, 3.16), 0.34, CREAM)
    for x in (-1.35, 0.0, 1.35):
        for side in (-1, 1):
            m.tube((x, side * 0.84, wheel), (x, side * 1.16, wheel), wheel, DARK)
    for side in (-1, 1):
        m.box((-0.95, side * 0.89, 2.25), (0.64, 0.06, 0.52), DARK, convex=False)
    return f"procedural:train_{i % 2}", f"{COLOR_NAMES[i]} wooden"


def _build_plush(m, i):
    c = PLUSH_COLORS[i]
    bunny = i % 2 == 1
    torso = tm.creation.icosphere(subdivisions=2)
    torso.apply_scale([1.22, 1.20, 1.16])
    torso.vertices[:, 2] = np.maximum(torso.vertices[:, 2], -0.98)
    m.add(torso, (-0.15, 0, 0.98), c)
    m.ellipsoid((0.75, 0, 1.22), (0.76, 1.32, 1.40), CREAM)
    m.ellipsoid((0.10, 0, 2.66), (2.10, 2.40, 1.85), c)
    for side in (-1, 1):
        foot = tm.creation.icosphere(subdivisions=2)
        foot.apply_scale([0.82, 0.62, 0.48])
        foot.vertices[:, 2] = np.maximum(foot.vertices[:, 2], -0.38)
        m.add(foot, (0.66, side * 0.74, 0.38), c)
        m.ellipsoid((-0.18, side * 1.18, 1.36), (0.94, 1.02, 1.26), c)
        ear_h = 1.55 if bunny else 0.85
        m.ellipsoid((-0.02, side * (0.66 if bunny else 0.88), 3.30 + ear_h * 0.28),
                    (0.62, 0.70, ear_h), c)
        m.ellipsoid((0.98, side * 0.46, 2.86), (0.24, 0.22, 0.22), DARK, convex=False)
    m.ellipsoid((1.04, 0, 2.42), (0.72, 1.00, 0.58), CREAM)
    m.ellipsoid((1.38, 0, 2.55), (0.22, 0.32, 0.20), DARK, convex=False)
    return ("procedural:plush_bunny" if bunny else "procedural:plush_bear"), (
        "tan bunny" if bunny else "brown teddy"
    )


def _build_ball(m, i):
    r = [2.12, 2.15, 2.10, 2.14, 2.12, 2.08][i]
    # Split vertices per face so beach-ball & soccer-ball panels have razor-sharp vivid seams (no gray vertex blending!).
    raw = tm.creation.uv_sphere(radius=r, count=[18, 24]) if i in (0, 2, 3, 4) else tm.creation.icosphere(subdivisions=3 if i == 1 else 2)
    if i in (1, 5):
        raw.apply_scale(r)
    verts = raw.vertices[raw.faces].reshape(-1, 3)
    norms = raw.vertex_normals[raw.faces].reshape(-1, 3)
    faces = np.arange(len(verts)).reshape(-1, 3)
    fc = raw.triangles_center
    fcols = np.zeros((len(fc), 3), dtype=np.float64)
    if i == 0:
        # Vivid 6-panel bright toddler beach ball with laser-straight meridian seams & small pole caps
        ang = np.arctan2(fc[:, 1], fc[:, 0])
        seg = np.floor((ang + np.pi) / (2 * np.pi / 6)).astype(int) % 6
        pal = np.array([(225, 45, 45), (245, 200, 30), (35, 115, 220), (45, 175, 75), (240, 125, 30), (245, 245, 245)])
        fcols = pal[seg]
        fcols[np.abs(fc[:, 2]) > r * 0.94] = (248, 248, 248)
        lineage, app = "procedural:ball_beach", "colorful beach"
    elif i == 1:
        dirs = np.array([
            [0, 0, 1], [0, 0, -1],
            [0.89, 0, 0.45], [-0.89, 0, -0.45],
            [0.28, 0.85, 0.45], [-0.28, -0.85, -0.45],
            [-0.72, 0.53, 0.45], [0.72, -0.53, -0.45],
            [-0.72, -0.53, 0.45], [0.72, 0.53, -0.45],
            [0.28, -0.85, 0.45], [-0.28, 0.85, -0.45],
        ])
        fn = fc / np.linalg.norm(fc, axis=1, keepdims=True)
        dots = (fn @ dirs.T).max(axis=1)
        fcols[:] = WHITE
        fcols[dots > 0.87] = CHARCOAL
        lineage, app = "procedural:ball_soccer", "black and white soccer"
    elif i == 2:
        band = ((fc[:, 2] / r + 1.0) * 3.0).astype(int) % 2
        fcols[:] = (36, 156, 152)
        fcols[band == 1] = (246, 224, 148)
        lineage, app = "procedural:ball_striped", "teal striped"
    elif i == 3:
        fcols[:] = (224, 72, 52)
        fcols[fc[:, 2] > 0.15 * r] = (242, 198, 42)
        fcols[np.abs(fc[:, 2]) <= 0.18 * r] = WHITE
        lineage, app = "procedural:ball_twotone", "coral and yellow"
    elif i == 4:
        ang = np.arctan2(fc[:, 1], fc[:, 0])
        seg = np.floor((ang + np.pi) / (2 * np.pi / 4)).astype(int) % 4
        pal = np.array([(225, 72, 52), (46, 162, 156), (240, 188, 44), (72, 122, 204)])
        fcols = pal[seg]
        lineage, app = "procedural:ball_rainbow", "multicolor"
    else:
        fcols[:] = (196, 98, 142)
        sphere = tm.Trimesh(verts, faces, vertex_normals=norms, process=False)
        m.add(sphere, (0, 0, r), np.repeat(fcols, 3, axis=0), convex=True)
        ico = tm.creation.icosphere(subdivisions=1).vertices
        for p in ico:
            n = p / np.linalg.norm(p)
            m.ellipsoid(n * r + np.array([0, 0, r]), (0.62, 0.62, 0.62), (248, 224, 152), subdivisions=1, convex=False)
        return "procedural:ball_sensory", "rose knobby sensory"
    sphere = tm.Trimesh(verts, faces, vertex_normals=norms, process=False)
    m.add(sphere, (0, 0, r), np.repeat(fcols, 3, axis=0), convex=True)
    return lineage, app


def _build_bottle(m, i):
    c = COLORS[i]
    if i == 5:
        # Insulated stainless/pastel toddler thermos flask (distinct family_test lineage)
        r = 1.24
        m.tube((0, 0, 0), (0, 0, 1.15), r, SILVER)
        m.tube((0, 0, 1.15), (0, 0, 3.65), r, c)
        m.tube((0, 0, 3.65), (0, 0, 4.35), r * 0.88, CHARCOAL)
        m.tube((0.25, 0, 4.35), (0.50, 0, 4.98), 0.22, CREAM)
        return "procedural:thermos_bottle", f"{COLOR_NAMES[i]} thermos"
    if i in (0, 2):
        # Wide-neck baby bottle with non-overlapping color band & silicone nipple
        r = 1.18 if i == 0 else 1.12
        h = 3.55 if i == 0 else 3.70
        m.tube((0, 0, 0), (0, 0, h * 0.28), r, WHITE)
        m.tube((0, 0, h * 0.28), (0, 0, h * 0.48), r * 1.02, c)
        m.tube((0, 0, h * 0.48), (0, 0, h), r, WHITE)
        m.tube((0, 0, h), (0, 0, h + 0.48), r * 1.06, c)
        m.cone((0, 0, h + 0.48), r * 0.62, 0.92, CREAM)
        m.ellipsoid((0, 0, h + 1.38), (0.56, 0.56, 0.52), CREAM)
        return "procedural:baby_bottle", f"{COLOR_NAMES[i]} baby"
    # Toddler water bottle with non-overlapping label band & flip-top spout cap
    r = 1.15
    h = 3.95 + 0.15 * (i % 2)
    m.tube((0, 0, 0), (0, 0, h * 0.52), r, c)
    m.tube((0, 0, h * 0.52), (0, 0, h * 0.74), r * 1.02, WHITE)
    m.tube((0, 0, h * 0.74), (0, 0, h), r, c)
    m.tube((0, 0, h), (0, 0, h + 0.55), r * 0.92, DARK)
    m.box((0.28, 0, h + 0.78), (0.65, 0.44, 0.52), CREAM)
    return "procedural:water_bottle", f"{COLOR_NAMES[i]} water"


def _build_snack_cup(m, i):
    c = COLORS[i]
    r0, r1, h = 1.25, 1.55, 2.75 + 0.1 * (i % 3)
    profile = [(0, 0), (r0, 0), (r1, h - 0.15), (r1 * 0.96, h), (0, h)]
    m.add(tm.creation.revolve(profile, sections=28), (0, 0, 0), c)
    # Soft-petal snack lid ring
    m.tube((0, 0, h - 0.05), (0, 0, h + 0.34), r1 * 1.06, WHITE)
    m.tube((0, 0, h + 0.20), (0, 0, h + 0.38), r1 * 0.78, CREAM, convex=False)
    for side in (-1, 1) if i % 2 == 0 else (1,):
        _sippy_handle(m, (r0 + r1) * 0.5, h, side, WHITE)
    return f"procedural:snack_cup_{'twin' if i % 2 == 0 else 'single'}", f"{COLOR_NAMES[i]}"


def _build_toy_food(m, i):
    if i == 1:
        # Chocolate-chip cookie (chunky toddler wooden cookie)
        m.tube((0, 0, 0), (0, 0, 1.25), 2.05, (206, 158, 96))
        for ang, rad in [(0.3, 0.9), (1.6, 1.1), (2.9, 0.8), (4.2, 1.2), (5.3, 0.7), (0.0, 0.0)]:
            m.ellipsoid((rad * np.cos(ang), rad * np.sin(ang), 1.26), (0.48, 0.48, 0.24), DARK, subdivisions=1, convex=False)
        return "procedural:food_cookie", "chocolate-chip cookie"
    if i == 2:
        # Pink glazed wooden donut
        r = 1.45
        for j in range(18):
            a, b = 2 * np.pi * j / 18, 2 * np.pi * (j + 1) / 18
            m.tube((r * np.cos(a), r * np.sin(a), 0.72), (r * np.cos(b), r * np.sin(b), 0.72), 0.72, (214, 168, 108), sections=12)
            m.tube((r * np.cos(a), r * np.sin(a), 1.02), (r * np.cos(b), r * np.sin(b), 1.02), 0.58, PINK, sections=10, convex=False)
        return "procedural:food_donut", "pink glazed donut"
    if i == 3:
        # Chunky wooden cheese wedge
        pts = np.array([
            [-2.2, -1.6, 0.0], [2.2, 0.0, 0.0], [-2.2, 1.6, 0.0],
            [-2.2, -1.6, 1.9], [2.2, 0.0, 1.9], [-2.2, 1.6, 1.9],
        ])
        m.add(tm.convex.convex_hull(pts), (0, 0, 0), YELLOW)
        return "procedural:food_cheese", "yellow cheese"
    if i == 5:
        # Smooth sculpted bright golden-yellow toddler play banana (~9.6 cm long, ~2.3 cm thick — real banana scale!)
        n_u, n_v = 22, 14
        u = np.linspace(0.0, 1.0, n_u)
        cx = -4.80 + 9.60 * u
        cy = 1.85 * np.sin(np.pi * u) - 0.65
        cz = 1.15 - 0.22 * np.sin(np.pi * u)
        rad = np.where(u < 0.12, 0.34 + 0.14 * (u / 0.12), 0.26 + 0.92 * np.sin(np.pi * np.clip((u - 0.08) / 0.92, 0, 1)) ** 0.65)
        rad[-1] = 0.20
        spine = np.column_stack([cx, cy, cz])
        tang = np.gradient(spine, axis=0)
        tang /= np.linalg.norm(tang, axis=1, keepdims=True)
        up = np.array([0.0, 0.0, 1.0])
        side = np.cross(tang, up)
        side /= np.linalg.norm(side, axis=1, keepdims=True)
        binorm = np.cross(side, tang)
        phi = np.linspace(0, 2 * np.pi, n_v, endpoint=False)
        rings = []
        vcols = []
        banana_yellow = np.array([248, 206, 24], dtype=np.float64)
        banana_tip = np.array([72, 46, 22], dtype=np.float64)
        for k in range(n_u):
            # Subtle 5-sided banana ridge profile
            ridge = 1.0 + 0.04 * np.cos(5 * phi)
            ring = spine[k] + (rad[k] * ridge)[:, None] * (np.cos(phi)[:, None] * side[k] + np.sin(phi)[:, None] * binorm[k])
            rings.append(ring)
            col = banana_tip if (k <= 2 or k >= n_u - 2) else banana_yellow
            vcols.append(np.broadcast_to(col, (n_v, 3)))
        verts = np.vstack(rings)
        colors = np.vstack(vcols)
        # Keep bottom cleanly >= 0
        verts[:, 2] -= verts[:, 2].min()
        faces = []
        for k in range(n_u - 1):
            for j in range(n_v):
                a = k * n_v + j
                b = k * n_v + (j + 1) % n_v
                c_i = (k + 1) * n_v + j
                d_i = (k + 1) * n_v + (j + 1) % n_v
                faces.extend(((a, c_i, b), (b, c_i, d_i)))
        # Cap ends
        c0 = len(verts)
        c1 = len(verts) + 1
        verts = np.vstack([verts, rings[0].mean(0) - [0, 0, verts[:, 2].min() * 0], rings[-1].mean(0)])
        verts[-2, 2] = verts[:n_v, 2].mean()
        verts[-1, 2] = verts[(n_u - 1) * n_v : n_u * n_v, 2].mean()
        colors = np.vstack([colors, banana_tip, banana_tip])
        for j in range(n_v):
            faces.append((c0, (j + 1) % n_v, j))
            faces.append((c1, (n_u - 1) * n_v + j, (n_u - 1) * n_v + (j + 1) % n_v))
        bmesh = tm.Trimesh(verts, np.array(faces), process=False)
        if bmesh.volume < 0:
            bmesh.invert()
        m.add(bmesh, (0, 0, 0), colors, convex=False)
        _add_convex_slices(m, verts, 4)
        return "procedural:food_banana", "yellow banana"
    # i == 4: Bright wooden play tangerine / orange with stable flat underside
    orange = tm.creation.icosphere(subdivisions=3)
    orange.apply_scale([1.85, 1.85, 1.72])
    orange.vertices[:, 2] = np.maximum(orange.vertices[:, 2], -1.35)
    m.add(orange, (0, 0, 1.35), ORANGE)
    m.ellipsoid((0.45, 0, 3.18), (1.10, 0.55, 0.22), GREEN, subdivisions=1, convex=False)
    m.tube((0, 0, 2.98), (0, 0, 3.35), 0.14, WOOD, convex=False)
    return "procedural:food_orange", "orange fruit"


def _build_fork(m, i):
    c = COLORS[i]
    handle_col = LIGHT_WOOD if i == 4 else c
    tip_col = LIGHT_WOOD if i == 4 else SILVER
    if i == 5:
        # Flat-bottom chunky ergonomic toddler fork (stable on tray & balanced for place)
        m.box((-1.15, 0, 0.48), (2.85, 1.26, 0.96), handle_col)
        lineage, app = "procedural:fork_ergonomic", f"{COLOR_NAMES[i]} chunky"
    elif i == 4:
        m.box((-1.15, 0, 0.45), (2.95, 1.05, 0.82), handle_col)
        lineage, app = "procedural:fork_wood", "wooden"
    else:
        m.ellipsoid((-1.20, 0, 0.48), (3.20, 1.02 + 0.05 * i, 0.80), handle_col)
        lineage, app = "procedural:fork_classic", f"{COLOR_NAMES[i]}"
    m.box((0.55, 0, 0.44), (1.15, 1.38, 0.56), tip_col)
    for ty in (-0.48, 0.0, 0.48):
        m.box((1.55, ty, 0.44), (1.30, 0.28, 0.48), tip_col)
    return lineage, app


def _build_spoon(m, i):
    c = COLORS[i]
    if i == 5:
        # Flat-bottom chunky ergonomic toddler spoon (matches fork_5, never rolls!)
        m.box((-1.10, 0, 0.48), (2.85, 1.28, 0.96), c)
        m.ellipsoid((1.35, 0, 0.48), (2.30, 1.68, 0.78), WHITE)
        return "procedural:spoon_ergonomic", f"{COLOR_NAMES[i]} chunky"
    if i == 4:
        m.box((-1.05, 0, 0.44), (3.00, 1.02, 0.78), LIGHT_WOOD)
        m.ellipsoid((1.45, 0, 0.46), (2.35, 1.64, 0.78), LIGHT_WOOD)
        return "procedural:spoon_wood", "wooden"
    m.ellipsoid((1.6, 0, 0.48), (2.5, 1.6 + 0.08 * i, 0.78), CREAM)
    m.ellipsoid((-1.1, 0, 0.42), (3.9, 0.75 + 0.08 * i, 0.60), c)
    if i in (1, 3):
        m.ellipsoid((-2.45, 0, 0.46), (0.98, 1.45, 0.68), CREAM)
    return "procedural:spoon_classic", f"{COLOR_NAMES[i]}"


def _build_crayon(m, i):
    pal = [RED, BLUE, YELLOW, GREEN, (148, 92, 182), ORANGE]
    names = ["red", "blue", "yellow", "green", "purple", "orange"]
    c = pal[i]
    if i == 5:
        # Chunky square-beveled anti-roll toddler marker resting cleanly at z=0
        h = 1.56
        m.box((-1.88, 0, h / 2), (0.95, 1.52, h), WHITE)
        m.box((-0.28, 0, h / 2), (2.25, 1.56, h + 0.04), c)
        m.box((1.12, 0, h / 2), (0.55, 1.52, h), WHITE)
        m.box((1.95, 0, h / 2), (1.12, 1.62, h + 0.08), c)
        return "procedural:marker", f"{names[i]} marker"
    # Anti-roll chunky toddler crayon (flat bottom at exact z=0, tapered tip at +X)
    h = 1.44
    wrap = tuple(min(255, int(v * 0.78 + 55)) for v in c)
    m.box((-2.05, 0, h / 2), (0.72, 1.40, h), c)
    m.box((-1.54, 0, h / 2), (0.30, 1.44, h + 0.02), wrap)
    m.box((-1.27, 0, h / 2), (0.24, 1.46, h + 0.03), CHARCOAL)
    m.box((-0.18, 0, h / 2), (1.94, 1.44, h + 0.02), wrap)
    m.box((0.91, 0, h / 2), (0.24, 1.46, h + 0.03), CHARCOAL)
    m.box((1.34, 0, h / 2), (0.62, 1.40, h), c)
    # Tapered crayon tip along +X with flat base >= 0
    tip_pts = np.array([
        [1.65, -0.70, 0.0], [1.65, 0.70, 0.0], [1.65, 0.70, h], [1.65, -0.70, h],
        [2.65, -0.18, h * 0.38], [2.65, 0.18, h * 0.38], [2.65, 0.18, h * 0.62], [2.65, -0.18, h * 0.62],
    ])
    m.add(tm.convex.convex_hull(tip_pts), (0, 0, 0), c)
    return "procedural:crayon", f"{names[i]} jumbo"


def _build_puzzle_piece(m, i):
    c = COLORS[i]
    if i in (3, 5):
        # Framed magnetic tile (square for 3, triangle for 5)
        if i == 3:
            m.box((0, 0, 0.68), (4.2, 4.2, 1.36), c)
            m.box((0, 0, 0.72), (3.2, 3.2, 1.40), tuple(min(255, int(x * 0.65 + 90)) for x in c), convex=False)
            return "procedural:mag_tile_square", f"{COLOR_NAMES[i]} magnetic tile"
        pts = np.array([
            [-2.2, -2.0, 0.0], [2.4, 0.0, 0.0], [-2.2, 2.0, 0.0],
            [-2.2, -2.0, 1.36], [2.4, 0.0, 1.36], [-2.2, 2.0, 1.36],
        ])
        m.add(tm.convex.convex_hull(pts), (0, 0, 0), c)
        return "procedural:mag_tile_tri", f"{COLOR_NAMES[i]} triangle tile"
    # Chunky wooden peg puzzle pieces with wooden grasp knob
    h = 1.25
    if i == 0:
        # House shape
        m.box((-0.4, 0, h / 2), (2.8, 3.2, h), c)
        roof = np.array([
            [1.0, -1.9, 0], [2.4, 0, 0], [1.0, 1.9, 0],
            [1.0, -1.9, h], [2.4, 0, h], [1.0, 1.9, h],
        ])
        m.add(tm.convex.convex_hull(roof), (0, 0, 0), RED)
        app = "red house"
    elif i == 1:
        # Thick wooden star/cross puzzle piece
        m.box((0, 0, h / 2), (4.4, 1.9, h), c)
        m.box((0, 0, h / 2), (1.9, 4.4, h), c)
        app = "teal star"
    elif i == 2:
        # Thick wooden cloud/clover piece
        m.tube((0, 0, 0), (0, 0, h), 1.95, c, sections=24)
        for dx, dy in [(-1.0, 0.7), (1.0, 0.7), (0.0, -0.9)]:
            m.tube((dx, dy, 0), (dx, dy, h), 1.15, c, sections=16)
        app = "yellow cloud"
    else:
        # Hexagon peg piece
        m.tube((0, 0, 0), (0, 0, h), 2.15, c, sections=6)
        app = f"{COLOR_NAMES[i]} hexagon"
    # Center wooden peg knob
    m.tube((0, 0, h), (0, 0, h + 0.65), 0.42, WOOD)
    m.ellipsoid((0, 0, h + 0.80), (1.10, 1.10, 0.72), LIGHT_WOOD)
    return "procedural:wooden_puzzle", app


def _build_doll(m, i):
    c = COLORS[i]
    # Painted wooden Waldorf peg doll (chunky, stable flat base, easy grasp)
    m.tube((0, 0, 0), (0, 0, 2.75), 1.18, c)
    m.tube((0, 0, 2.40), (0, 0, 2.75), 1.24, CREAM, convex=False)
    m.ellipsoid((0, 0, 3.65), (1.95, 1.95, 1.90), LIGHT_WOOD)
    # Painted cap / hair dome
    cap = tm.creation.icosphere(subdivisions=2)
    cap.apply_scale([1.02, 1.02, 0.65])
    cap.vertices[:, 2] = np.maximum(cap.vertices[:, 2], 0.0)
    m.add(cap, (0, 0, 4.02), c, convex=False)
    for side in (-1, 1):
        m.ellipsoid((0.92, side * 0.34, 3.72), (0.16, 0.16, 0.16), DARK, subdivisions=1, convex=False)
    return "procedural:peg_doll", f"{COLOR_NAMES[i]} wooden peg"


def _build_remote(m, i):
    if i == 5:
        # Chunky toddler game controller (distinct family_test lineage, zero wire)
        m.box((0, 0, 0.68), (5.0, 2.55, 1.36), WHITE)
        for side in (-1, 1):
            m.ellipsoid((side * 2.15, -0.35, 0.68), (1.55, 2.65, 1.36), WHITE)
        # D-pad on left, colored buttons on right
        m.box((-1.45, 0.25, 1.44), (0.95, 0.34, 0.16), CHARCOAL, convex=False)
        m.box((-1.45, 0.25, 1.44), (0.34, 0.95, 0.16), CHARCOAL, convex=False)
        for dx, dy, col in [(1.15, 0.55, RED), (1.75, 0.25, BLUE), (1.15, -0.05, YELLOW), (1.75, -0.35, GREEN)]:
            m.tube((dx, dy, 1.36), (dx, dy, 1.54), 0.24, col, convex=False)
        return "procedural:game_controller", "white game controller"
    if i in (3, 4):
        # Chunky smartphone / mini handheld tablet
        body_col = CHARCOAL if i == 3 else WHITE
        m.box((0, 0, 0.60), (5.2, 2.75, 1.20), body_col)
        m.box((0.10, 0, 1.22), (4.35, 2.25, 0.08), (42, 74, 128), convex=False)
        app_cols = [RED, YELLOW, GREEN, BLUE, ORANGE, PINK]
        idx = 0
        for rx in (-1.3, -0.35, 0.6, 1.55):
            for ry in (-0.68, 0.0, 0.68):
                m.box((rx, ry, 1.28), (0.58, 0.48, 0.08), app_cols[idx % len(app_cols)], convex=False)
                idx += 1
        return "procedural:smartphone", ("black phone" if i == 3 else "white phone")
    # TV / toddler media remote with physical buttons
    body_col = [CHARCOAL, SILVER, BLUE][i % 3]
    m.box((0, 0, 0.68), (5.5, 2.25, 1.36), body_col)
    # Red power button
    m.tube((2.10, 0.55, 1.36), (2.10, 0.55, 1.54), 0.28, RED, convex=False)
    # Directional ring
    m.tube((0.95, 0.0, 1.36), (0.95, 0.0, 1.52), 0.62, SILVER if i != 1 else CHARCOAL, convex=False)
    m.tube((0.95, 0.0, 1.50), (0.95, 0.0, 1.60), 0.26, BLUE if i != 2 else YELLOW, convex=False)
    # Number pad grid
    btn_col = YELLOW if i == 2 else (112, 118, 126)
    for rx in (-0.45, -1.15, -1.85):
        for ry in (-0.58, 0.0, 0.58):
            m.box((rx, ry, 1.44), (0.42, 0.36, 0.16), btn_col, convex=False)
    return (
        "procedural:toy_remote" if i == 2 else "procedural:tv_remote",
        ["black TV", "silver streaming", "blue toy"][i % 3],
    )


def _build_toothbrush(m, i):
    c = COLORS[i]
    # Thick toddler soft-grip handle along X so opposed_grasp (1.0-4.5 cm) grips easily
    if i in (4, 5):
        # Chunky electric-style toddler toothbrush
        m.tube((-2.6, 0, 0.72), (0.85, 0, 0.72), 0.72, c)
        m.tube((0.85, 0, 0.72), (2.25, 0, 0.72), 0.44, WHITE)
        m.tube((2.25, 0, 0.72), (2.25, 0, 1.48), 0.52, WHITE)
        m.tube((2.25, 0, 1.48), (2.25, 0, 1.62), 0.44, c, convex=False)
        return "procedural:toothbrush_electric", f"{COLOR_NAMES[i]} electric"
    # Classic chunky toddler manual toothbrush (non-overlapping segments)
    m.box((-2.15, 0, 0.62), (1.15, 1.18, 1.15), c)
    m.box((-0.75, 0, 0.62), (1.65, 1.24, 1.20), WHITE)
    m.box((0.55, 0, 0.62), (0.95, 1.16, 1.14), c)
    m.box((1.70, 0, 0.55), (1.45, 0.74, 0.74), c)
    # Bristle tuft block
    m.box((2.05, 0, 1.24), (1.10, 0.74, 0.64), WHITE)
    m.box((2.05, 0, 1.62), (0.96, 0.64, 0.12), c, convex=False)
    return "procedural:toothbrush_manual", f"{COLOR_NAMES[i]}"


def make(cat, i, scans_root):
    m = Model()
    c = COLORS[i % len(COLORS)]
    info = {}
    lid = None

    slot = SCAN_SLOTS.get(cat, {}).get(i)
    if slot is not None:
        kind, folder_name, target_cm, appearance = slot
        if kind == "gso":
            info.update(_load_gso(m, scans_root, folder_name, target_cm, cat=cat))
        elif kind == "polyhaven":
            info.update(_load_polyhaven(m, scans_root, folder_name, target_cm, cat=cat))
        info["appearance"] = appearance
        return m, lid, info

    if cat == "sippy":
        lineage, app = _build_sippy(m, i)
        info.update(source=lineage, lineage=lineage, appearance=app)
    elif cat == "train":
        lineage, app = _build_train(m, i)
        info.update(source=lineage, lineage=lineage, appearance=app)
    elif cat == "plush":
        lineage, app = _build_plush(m, i)
        info.update(source=lineage, lineage=lineage, appearance=app)
    elif cat == "ball":
        lineage, app = _build_ball(m, i)
        info.update(source=lineage, lineage=lineage, appearance=app)
    elif cat == "bottle":
        lineage, app = _build_bottle(m, i)
        info.update(source=lineage, lineage=lineage, appearance=app)
    elif cat == "snack_cup":
        lineage, app = _build_snack_cup(m, i)
        info.update(source=lineage, lineage=lineage, appearance=app)
    elif cat == "toy_food":
        lineage, app = _build_toy_food(m, i)
        info.update(source=lineage, lineage=lineage, appearance=app)
    elif cat == "fork":
        lineage, app = _build_fork(m, i)
        info.update(source=lineage, lineage=lineage, appearance=app)
    elif cat == "spoon":
        lineage, app = _build_spoon(m, i)
        info.update(source=lineage, lineage=lineage, appearance=app)
    elif cat == "crayon":
        lineage, app = _build_crayon(m, i)
        info.update(source=lineage, lineage=lineage, appearance=app)
    elif cat == "puzzle_piece":
        lineage, app = _build_puzzle_piece(m, i)
        info.update(source=lineage, lineage=lineage, appearance=app)
    elif cat == "doll":
        lineage, app = _build_doll(m, i)
        info.update(source=lineage, lineage=lineage, appearance=app)
    elif cat == "remote":
        lineage, app = _build_remote(m, i)
        info.update(source=lineage, lineage=lineage, appearance=app)
    elif cat == "toothbrush":
        lineage, app = _build_toothbrush(m, i)
        info.update(source=lineage, lineage=lineage, appearance=app)
    elif cat == "plate":
        r = 3.7 + 0.14 * (i % 3)
        m.cup(r * 0.72, r, 1.25 + 0.08 * (i % 2), 0.30, 24, c)
        info.update(source="procedural:plate", lineage="procedural:plate", appearance=COLOR_NAMES[i])
    elif cat == "drawer":
        m.box((0, 0, 0.28), (8.8, 8.5, 0.56), c)
        for side in (-1, 1):
            m.box((0, side * 4.02, 1.9), (8.8, 0.46, 3.8), c)
        m.box((4.17, 0, 1.9), (0.46, 7.58, 3.8), c)
        m.box((-4.55, 0, 2.2), (0.65, 8.85, 4.4), c)
        m.box((-5.49, 0, 2.6), (1.24, 1.0, 0.85), WOOD)
        m.box((-6.25, 0, 2.6), (0.65, 2.75, 1.35), CREAM)
        lin = "procedural:drawer_alt" if i == 5 else "procedural:drawer"
        info.update(source=lin, lineage=lin, appearance=COLOR_NAMES[i])
    elif cat == "cuboid":
        m.box((0, 0, 1.5), (3.3, 3, 3), CREAM)
        info.update(source="procedural:cuboid", lineage="procedural:cuboid", appearance="cream")
    elif cat == "cylinder":
        m.add(tm.creation.cylinder(radius=1.55, height=3.2, sections=32), (0, 0, 1.6), CREAM)
        info.update(source="procedural:cylinder", lineage="procedural:cylinder", appearance="cream")
    elif cat == "wide_bin":
        width = 20.0 + (i % 3) * 0.6
        depth = 10.0 + (i % 2) * 0.8
        container(m, depth, width, 5.6, 0.45, c)
        for side in (1, -1):
            y = side * (width / 2 + 1.0)
            for x in (-2.2, 2.2):
                m.box((x, (y + side * width / 2) / 2, 5.35), (0.8, 1.6, 0.9), CREAM)
            m.box((0, y, 5.35), (5.2, 0.85, 0.9), CREAM)
        info["hand_zones"] = [[0, width / 2 + 1.0, 5.35], [0, -(width / 2 + 1.0), 5.35]]
        lin = "procedural:wide_bin_alt" if i == 5 else "procedural:wide_bin"
        info.update(source=lin, lineage=lin, appearance=COLOR_NAMES[i])
    elif cat in ("basket", "bin", "chest", "snackbox", "case"):
        j = i % 4
        x, y, h = (
            (11.4 + j * 0.35, 14.8 + j * 0.35, 5.8 + j * 0.16)
            if cat == "basket"
            else (14.8 + j * 0.35, 10.4 + j * 0.35, 5.8 + j * 0.16)
            if cat == "bin"
            else (6.5 + j * 0.45, 5 + j * 0.4, 3.2 + j * 0.18)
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
                    lid.box((-x * 0.68, side * y * 0.32, 0.57), (x * 0.34, 0.32, 0.43), CREAM)
            lid.box((-x - 0.5, 0, 0.45), (1.35, 2.6, 0.65), CREAM)
            info["pivot"] = [x / 2, 0, h + 0.15]
        else:
            for s in [-1, 1]:
                m.box((0, s * y / 2, h), (x + 0.3, 0.55, 0.55), WOOD if cat == "basket" else CREAM)
                if cat == "basket":
                    # Outward side carry handles at toddler shoulder width (~+-8.4 cm) for natural bimanual lift!
                    hy = s * (y / 2 + 0.95)
                    for hx in (-2.0, 2.0):
                        m.box((hx, (hy + s * y / 2) / 2, h - 0.15), (0.75, 1.5, 0.85), WOOD)
                    m.box((0, hy, h - 0.15), (4.8, 0.82, 0.85), WOOD)
                    for k in range(8):
                        m.box(((k - 3.5) * x / 8, s * (y / 2 + 0.04), h * 0.5), (0.18, 0.12, h), CREAM)
            if cat == "basket":
                info["hand_zones"] = [[0.0, round(y / 2 + 0.95, 3), round(h - 0.15, 3)], [0.0, round(-(y / 2 + 0.95), 3), round(h - 0.15, 3)]]
        lin = f"procedural:{cat}_alt" if i == 5 else f"procedural:{cat}"
        info.update(source=lin, lineage=lin, appearance=COLOR_NAMES[i])
    elif cat == "book":
        dims = [
            (7.2, 4.1, 1.30),
            (7.6, 4.1, 1.20),
            (6.8, 4.2, 1.35),
            (7.4, 4.2, 1.45),
            (7.2, 4.1, 1.30),
        ]
        x, y, h = dims[i]
        m.box((0, 0, h / 2), (x, y, h), CREAM)
        for z in [0.1, h]:
            m.box((0, 0, z), (x + 0.18, y + 0.18, 0.20), c)
        m.box((0, -y / 2, h * 0.5), (x, 0.26, h), c)
        if i in (1, 3):
            for j in range(3):
                m.box((x * (j - 1) * 0.30, y / 2 + 0.14, h * (j + 1) / 4), (0.85, 0.45, 0.16), COLORS[j])
        m.ellipsoid((0.45, 0, h + 0.11), (x * 0.46, y * 0.50, 0.05), CREAM, convex=False)
        info.update(source="procedural:book", lineage="procedural:book", appearance=f"{COLOR_NAMES[i]} board")
    elif cat == "block":
        sizes = [
            (3.0, 3.0, 3.0),
            (3.7, 2.8, 3.1),
            (3.3, 3.3, 2.5),
            (3.2, 2.6, 3.6),
            (3.1, 3.1, 3.1),
            (3.2, 3.2, 3.2),
        ]
        x, y, h = sizes[i]
        body_col = LIGHT_WOOD if i == 5 else c
        m.box((0, 0, h / 2), (x, y, h), body_col)
        if i == 5:
            # Embossed birch ABC wooden block (distinct family_test lineage, still flat-top stackable!)
            for s in (-1, 1):
                m.box((s * (x / 2 + 0.03), 0, h / 2), (0.06, y * 0.72, h * 0.72), COLORS[0], convex=False)
                m.box((0, s * (y / 2 + 0.03), h / 2), (x * 0.72, 0.06, h * 0.72), COLORS[1], convex=False)
            lin, app = "procedural:block_abc", "wooden ABC"
        else:
            for s in [-1, 1]:
                m.ellipsoid((s * x / 2, 0, h / 2), (0.05, y * 0.51, h * 0.51), CREAM, convex=False)
            lin, app = "procedural:block", COLOR_NAMES[i]
        info.update(source=lin, lineage=lin, appearance=app)
    elif cat == "ring":
        r = [1.55, 1.65, 1.75, 1.82, 1.68, 2.15][i]
        sides = [16, 8, 20, 6, 12, 4][i]
        tube_r = 0.46 if i == 5 else 0.55
        for j in range(sides):
            a, b = np.pi * 2 * j / sides, np.pi * 2 * (j + 1) / sides
            if i == 5:
                a += np.pi / 4
                b += np.pi / 4
            m.tube(
                (r * np.cos(a), r * np.sin(a), tube_r),
                (r * np.cos(b), r * np.sin(b), tube_r),
                tube_r,
                c,
            )
        lin = "procedural:ring_square" if i == 5 else "procedural:ring"
        info.update(source=lin, lineage=lin, appearance=COLOR_NAMES[i])
    elif cat == "rattle":
        # Flat-bottomed chunky dumbbell rattle (doesn't roll uncontrollably on push)
        m.box((0, 0, 0.85), (4.2, 1.05, 1.05), CREAM)
        for s in [-1, 1]:
            bell = tm.creation.icosphere(subdivisions=2)
            bell.apply_scale([0.95, 1.05 + 0.05 * (i % 3), 1.10])
            bell.vertices[:, 2] = np.maximum(bell.vertices[:, 2], -0.95)
            m.add(bell, (1.85 * s, 0, 0.95), c)
        info.update(source="procedural:rattle", lineage="procedural:rattle", appearance=f"{COLOR_NAMES[i]} dumbbell")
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
    # Compact tabletop/floor place-receiver baskets (11.4 x 9.6 cm) so they stay completely clear
    # of both slot 0 (Y >= +1.5) and the toddler's resting left hand (Y <= -13.3).
    for i in range(VARIANTS_PER_CATEGORY):
        j = i % 4
        x, y, h, w = 11.4 + j * 0.25, 9.6 + j * 0.25, 5.8 + j * 0.16, 0.36
        pb = Model()
        c = COLORS[i]
        container(pb, x, y, h, w, c)
        for s in (-1, 1):
            pb.box((0, s * y / 2, h), (x + 0.28, 0.50, 0.50), WOOD)
            for k in range(6):
                pb.box(((k - 2.5) * x / 6, s * (y / 2 + 0.04), h * 0.5), (0.16, 0.10, h), CREAM)
        key = f"place_basket_{i}"
        manifest[key] = dict(
            bounds=pb.save(ROOT / f"{key}.mesh"),
            interior=[x / 2 - w, y / 2 - w, w, h],
            category="place_basket",
            appearance=COLOR_NAMES[i],
            split="shared",
            source="procedural:place_basket",
            lineage="procedural:place_basket",
            role="fixture",
            license="Project-authored geometry; public redistribution license unspecified",
        )
    return manifest


def save_drawer_cues(model, key):
    """Project the moving drawer mesh into a matched pair of catalog cues."""
    size = (112, 112)
    scale = min(size) * 0.065
    right, up, eye = np.array(
        [[0.48, 0.88, 0], [0.46, -0.25, 0.85], [-0.75, 0.41, 0.53]]
    )
    (ROOT / "cues").mkdir(exist_ok=True)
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


def _build_hinged_book(key, bounds, cover_color):
    """Author a realistic toddler-sized (~9.4x7.4 cm) hinged picture book opening RIGHT-TO-LEFT."""
    x = 9.4
    y = 7.4
    base_h = 1.05
    base = Model()
    # Back cover + thick cream page block + colored spine along the LEFT edge (-y/2)
    base.box((0, 0, 0.12), (x, y, 0.24), cover_color)
    base.box((0, 0.10, 0.24 + (base_h - 0.24) / 2), (x - 0.26, y - 0.30, base_h - 0.24), WHITE)
    base.box((0, -y / 2 + 0.14, base_h / 2), (x, 0.28, base_h), cover_color)
    # Right-page colorful picture-book illustration (green hill, red house, golden sun on white page!)
    base.box((-2.2, 0.3, base_h + 0.015), (2.2, 5.4, 0.03), GREEN, convex=False)
    base.box((0.2, -0.4, base_h + 0.015), (2.4, 2.4, 0.03), RED, convex=False)
    base.ellipsoid((2.6, 1.5, base_h + 0.02), (1.8, 1.8, 0.04), YELLOW, subdivisions=1, convex=False)

    cover = Model()
    # Front cover sits flush on base_h (zero sag!) and pivots at left spine [0, -y/2, base_h + 0.05].
    # Underside is crisp white inside left page with a colorful illustration visible once flipped open!
    cover.box((0, y / 2, 0.05), (x - 0.24, y - 0.24, 0.10), WHITE, convex=False)
    cover.box((0.5, y * 0.52, 0.01), (3.6, 3.8, 0.03), BLUE, convex=False)
    cover.ellipsoid((-2.0, y * 0.48, 0.01), (2.2, 2.4, 0.03), ORANGE, subdivisions=1, convex=False)
    # Colored front cover + decorative cream title medallion on top
    cover.box((0, y / 2, 0.18), (x, y, 0.26), cover_color)
    cover.box((1.2, y * 0.50, 0.32), (2.6, 4.4, 0.05), CREAM, convex=False)
    cover.ellipsoid((-1.5, y * 0.50, 0.32), (2.8, 2.8, 0.05), YELLOW, subdivisions=1, convex=False)
    # Chunky graspable page-turn tab resting ON the right edge (Y-width=1.55cm for clean Y-pinch!)
    cover.box((0, y - 0.35, 0.56), (2.6, 1.55, 0.56), CREAM)

    base_bounds = base.save(ROOT / f"{key}_base.mesh")
    lid_bounds = cover.save(ROOT / f"{key}_lid.mesh")
    return dict(
        book_base_bounds=base_bounds,
        book_lid_bounds=lid_bounds,
        book_pivot=[0.0, round(-y / 2, 4), round(base_h + 0.05, 4)],
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "scans",
        type=Path,
        help="Path to egogen/assets/bes directory containing gso/ and polyhaven/",
    )
    args = parser.parse_args()
    ROOT.mkdir(parents=True, exist_ok=True)
    output = ROOT / "assets.json"
    manifest = {}
    manifest.update(save_skill_fixtures())

    for cat in (*CATEGORIES, "cuboid", "cylinder", "wide_bin"):
        count = {"cuboid": 1, "cylinder": 1}.get(cat, VARIANTS_PER_CATEGORY)
        for i in range(count):
            key = f"{cat}_{i}"
            m, lid, info = make(cat, i, args.scans)
            info["bounds"] = m.save(ROOT / f"{key}.mesh")
            if cat == "book":
                cover_col = WHITE if i == 5 else COLORS[i % len(COLORS)]
                info.update(_build_hinged_book(key, info["bounds"], cover_col))
            if cat == "drawer":
                save_drawer_cues(m, key)
            if lid:
                info["lid_bounds"] = lid.save(ROOT / f"{key}_lid.mesh")
            info.update(
                category=cat,
                affordances=list(AFFORDANCES.get(cat, ["reach", "lift", "place", "push"])),
                split="category_test"
                if cat in RESERVED
                else (SPLIT_BY_VARIANT[i] if count == VARIANTS_PER_CATEGORY else "train"),
                source=info.get("source", f"procedural:{cat}"),
            )
            info.setdefault("lineage", info["source"])
            info["role"] = (
                "geometry_reference" if cat in ("cuboid", "cylinder") else "catalog"
            )
            if info["source"].startswith("procedural:"):
                info["license"] = (
                    "Project-authored geometry; public redistribution license unspecified"
                )
            manifest[key] = info
    output.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Wrote {len(manifest)} assets to {output}")


if __name__ == "__main__":
    main()
