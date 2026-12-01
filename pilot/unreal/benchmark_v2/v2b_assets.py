"""Generate the optional v2b toddler props without rewriting frozen catalog entries."""

import json

import numpy as np
import trimesh as tm
from scipy.spatial import ConvexHull

from .assets import COLORS, CREAM, ROOT, WOOD, Model

CATEGORIES = ("sippy", "train", "plush")
PLUSH = [(178, 111, 78), (204, 153, 114), (151, 104, 89), (187, 133, 136)]
DARK = (67, 48, 45)


def sippy(model, variant):
    color = COLORS[variant]
    height = (2.65, 2.8, 2.5, 2.95)[variant]
    radius = (1.23, 1.18, 1.33, 1.2)[variant]
    profile = [
        (0, 0),
        (radius * 0.82, 0),
        (radius * 0.92, 0.13),
        (radius, height - 0.25),
        (radius * 0.96, height),
        (0, height),
    ]
    model.add(tm.creation.revolve(profile, sections=32), (0, 0, 0), color)
    model.tube((0, 0, height - 0.16), (0, 0, height + 0.14), radius * 1.04, CREAM)
    model.ellipsoid((-0.35, 0, height + 0.24), (0.89, 0.74, 0.58), CREAM)
    model.ellipsoid((-0.52, 0, height + 0.49), (0.16, 0.22, 0.045), DARK)
    for side in (-1, 1):
        sippy_handle(model, radius, height, side)


def sippy_handle(model, radius, height, side):
    theta = np.linspace(-np.pi / 2, np.pi / 2, 17)[:, None]
    phi = np.arange(12)[None, :] * 2 * np.pi / 12
    bend = 0.72 + 0.18 * np.cos(phi)
    rings = np.stack(
        np.broadcast_arrays(
            0.16 * np.sin(phi),
            side * (radius - 0.12 + bend * np.cos(theta)),
            height * 0.57 + bend * np.sin(theta),
        ),
        axis=-1,
    )
    faces = []
    for i in range(len(rings) - 1):
        for j in range(len(phi[0])):
            a = 12 * i + j
            b = 12 * i + (j + 1) % 12
            faces.extend(((a, a + 12, b), (b, a + 12, b + 12)))
    mesh = tm.Trimesh(rings.reshape(-1, 3), faces, process=False)
    if side < 0:
        mesh.invert()
    model.add(mesh, (0, 0, 0), CREAM, convex=False)
    # Short convex spans preserve the opening for the grasp pads.
    for i in range(0, len(rings) - 1, 4):
        section = rings[i : i + 5].reshape(-1, 3)
        model.hulls.append(section[ConvexHull(section).vertices])


def train(model, variant):
    color = COLORS[variant]
    length = (4.15, 4.4, 3.9, 4.05)[variant]
    wheel = (0.55, 0.58, 0.57, 0.59)[variant]
    model.box((0, 0, 1.11), (length, 1.98, 0.56), WOOD)
    model.box((0.86, 0, 1.96), (1.36, 1.67, 1.35), color)
    model.box(
        (0.86, 0, 2.66 + 0.06 * variant), (1.62, 1.94, 0.28 + 0.12 * variant), CREAM
    )
    model.tube((-length / 2 + 0.065, 0, 1.85), (0.52, 0, 1.85), 0.63, color)
    model.tube((-1.32, 0, 2.36), (-1.32, 0, 2.94 + 0.12 * variant), 0.20, WOOD)
    model.tube(
        (-1.32, 0, 2.87 + 0.12 * variant), (-1.32, 0, 3 + 0.12 * variant), 0.29, CREAM
    )
    axles = (-1.32, 0, 1.32) if variant in (1, 3) else (-1.25, 1.25)
    for x in axles:
        for side in (-1, 1):
            model.tube((x, side * 0.82, wheel), (x, side * 1.14, wheel), wheel, DARK)
            model.tube(
                (x, side * 1.14, wheel), (x, side * 1.19, wheel), wheel * 0.51, CREAM
            )
    for side in (-1, 1):
        model.box((0.85, side * 0.84, 2.22), (0.63, 0.035, 0.51), DARK)


def plush(model, variant):
    color = PLUSH[variant]
    bunny = variant % 2
    torso = tm.creation.icosphere(subdivisions=2)
    torso.apply_scale([1.21, 1.185, 1.13])
    torso.vertices[:, 2] = np.maximum(torso.vertices[:, 2], -0.99)
    model.add(torso, (0.19, 0, 0.99), color)
    model.ellipsoid((-0.77, 0, 1.21), (0.75, 1.32, 1.39), CREAM)
    model.ellipsoid((-0.12, 0, 2.62), (2.08, 2.42, 1.82), color)
    for side in (-1, 1):
        foot = tm.creation.icosphere(subdivisions=2)
        foot.apply_scale([0.815, 0.61, 0.48])
        foot.vertices[:, 2] = np.maximum(foot.vertices[:, 2], -0.38)
        model.add(foot, (-0.66, side * 0.73, 0.38), color)
        model.ellipsoid((0.19, side * 1.17, 1.35), (0.93, 1.02, 1.26), color)
        ear_height = (0.81, 1.47, 0.92, 1.63)[variant]
        z = 3.28 + ear_height * 0.27
        y = side * (0.68 if bunny else 0.87)
        model.ellipsoid((0.01, y, z), (0.64, 0.76 - 0.12 * bunny, ear_height), color)
        model.ellipsoid((-0.28, y, z), (0.21, 0.45, ear_height * 0.69), CREAM)
        model.ellipsoid((-1.03, side * 0.45, 2.83), (0.24, 0.20, 0.22), DARK)
    model.ellipsoid((-1.02, 0, 2.4), (0.72, 1.01, 0.57), CREAM)
    model.ellipsoid((-1.36, 0, 2.53), (0.20, 0.32, 0.19), DARK)
    if bunny:
        model.ellipsoid((1.24, 0, 0.77), (0.72, 0.72, 0.72), CREAM)


def main():
    path = ROOT / "assets.json"
    manifest = json.loads(path.read_text())
    added = []
    for category, build in zip(CATEGORIES, (sippy, train, plush)):
        source = f"procedural:{category}"
        for variant, split in enumerate(("train", "train", "dev", "instance_test")):
            key = f"{category}_{variant}"
            model = Model()
            build(model, variant)
            manifest[key] = dict(
                bounds=model.save(ROOT / f"{key}.mesh"),
                category=category,
                split=split,
                source=source,
                lineage=source,
                role="catalog",
                license="Project-authored geometry; public redistribution license unspecified",
            )
            added.append(key)
    path.write_text(json.dumps(manifest, indent=2) + "\n")

    from .cues import main as render_cues

    render_cues(added)


if __name__ == "__main__":
    main()
