"""CPU triangle rasterization on the same pixel-center grid as SceneCapture2D."""

import numpy as np
from numba import njit

NEAR_CM = 0.5


def clip_triangle(vertices, normals):
    """Clip a single triangle to Unreal's configured near plane."""
    points, directions = [], []
    for i, (end, normal) in enumerate(zip(vertices, normals)):
        start = vertices[i - 1]
        if (start[2] >= NEAR_CM) != (end[2] >= NEAR_CM):
            alpha = (NEAR_CM - start[2]) / (end[2] - start[2])
            point = start + alpha * (end - start)
            point[2] = NEAR_CM
            points.append(point)
            directions.append(normals[i - 1] + alpha * (normal - normals[i - 1]))
        if end[2] >= NEAR_CM:
            points.append(end)
            directions.append(normal)
    for i in range(1, len(points) - 1):
        yield (
            np.array([points[0], points[i], points[i + 1]]),
            np.array([directions[0], directions[i], directions[i + 1]]),
        )


@njit(cache=True)
def draw_triangles(pixels, inv_depth, normals, labels, depth, instance, surface):
    height, width = depth.shape
    for i in range(len(pixels)):
        (ax, ay), (bx, by), (cx, cy) = pixels[i]
        left = max(0, int(np.ceil(min(ax, bx, cx) - 0.5)))
        right = min(width - 1, int(np.floor(max(ax, bx, cx) - 0.5)))
        top = max(0, int(np.ceil(min(ay, by, cy) - 0.5)))
        bottom = min(height - 1, int(np.floor(max(ay, by, cy) - 0.5)))
        area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        if abs(area) < 1e-10:
            continue
        p, q, r = inv_depth[i]
        for y in range(top, bottom + 1):
            dy = y + 0.5 - ay
            for x in range(left, right + 1):
                dx = x + 0.5 - ax
                b = (dx * (cy - ay) - dy * (cx - ax)) / area
                c = ((bx - ax) * dy - (by - ay) * dx) / area
                a = 1 - b - c
                if min(a, b, c) < -1e-8:
                    continue
                z = 1 / (a * p + b * q + c * r)
                if z >= depth[y, x]:
                    continue
                depth[y, x] = z
                instance[y, x] = labels[i]
                for j in range(3):
                    surface[y, x, j] = z * (
                        a * p * normals[i, 0, j]
                        + b * q * normals[i, 1, j]
                        + c * r * normals[i, 2, j]
                    )


def rasterize(vertices, normals, faces, labels, intrinsic, height, width):
    triangles = vertices[faces]
    z = triangles[:, :, 2]
    front = (z >= NEAR_CM).all(axis=1)
    crossings = np.flatnonzero(~front & (z >= NEAR_CM).any(axis=1))
    directions = normals[faces[front]]
    visible_labels = labels[front]
    if len(crossings):
        clipped = [
            (*part, labels[i])
            for i in crossings
            for part in clip_triangle(triangles[i], normals[faces[i]])
        ]
        xyz, n, ids = zip(*clipped)
        directions = np.concatenate((directions, n))
        visible_labels = np.concatenate((visible_labels, ids))
        triangles = np.concatenate((triangles[front], xyz))
    else:
        triangles = triangles[front]
    inv_depth = 1 / triangles[..., 2]
    pixels = (
        triangles[..., :2] * inv_depth[..., None] * intrinsic.diagonal()[:2]
        + intrinsic[:2, 2]
    )
    depth = np.full((height, width), np.inf, dtype=np.float32)
    instance = np.zeros((height, width), dtype=np.uint8)
    surface = np.zeros((height, width, 3), dtype=np.float32)
    draw_triangles(
        pixels, inv_depth, directions, visible_labels, depth, instance, surface
    )
    depth[~np.isfinite(depth)] = 0
    norm = np.linalg.norm(surface, axis=-1, keepdims=True)
    np.divide(surface, norm, where=norm > 0, out=surface)
    return depth, instance, surface


def conditioning_edges(depth, labels, normals):
    """Combine instance boundaries, 1 cm depth jumps and 25 degree normal jumps."""
    edges = np.zeros(labels.shape, dtype=np.uint8)
    for axis in (0, 1):
        dst = edges.swapaxes(0, axis)
        z = depth.swapaxes(0, axis)
        ids = labels.swapaxes(0, axis)
        n = normals.swapaxes(0, axis)
        foreground = (ids[:-1] != 0) & (ids[1:] != 0)
        jump = (ids[1:] != ids[:-1]) | (
            foreground
            & (
                (abs(z[1:] - z[:-1]) > 1)
                | (np.einsum("ijk,ijk->ij", n[1:], n[:-1]) < np.cos(np.deg2rad(25)))
            )
        )
        dst[:-1][jump] = 255
        dst[1:][jump] = 255
    return edges
