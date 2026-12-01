"""Regression tests for camera geometry, visibility and the bundle contract."""

import json

import numpy as np
import pytest

from pilot.unreal.benchmark_v2.catalog import resolve
from pilot.unreal.benchmark_v2.hybrid_export import (
    CONTENT,
    actor_poses,
    camera_matrices,
    export_episode,
    floor_trunks,
    frozen_manifest,
    project,
    read_rig,
    validate_states,
)
from pilot.unreal.benchmark_v2.hybrid_raster import (
    NEAR_CM,
    conditioning_edges,
    rasterize,
)
from pilot.unreal.benchmark_v2.verify_hybrid_buffers import mask_metrics


def audit(spec):
    base = np.array([0, 0, -9 if spec["pose"] == "chair" else 0])
    hand = np.array(spec["hand"])
    tip = hand + [0, 2.5, 0]
    return {
        "step": 0,
        "tick": 0,
        "base": base.tolist(),
        "base_yaw": 0,
        "palm": (hand + base).tolist(),
        "tip": (tip + base).tolist(),
        "hand_state": [*tip, *hand, 0, 0, 0, 5, 0, 0],
        "grip": 0,
        "object": spec["start"],
        "object_rotation": [0, 0, 0],
        "foil_position": spec["foil_at"],
        "foil_rotation": [0, 0, 0],
        "goal": spec["goal"],
        "lid_rotation": [0, 0, 0],
    }


@pytest.mark.parametrize("scenario", ["floor/push", "highchair/reach"])
def test_camera_projection(scenario):
    spec = resolve(scenario, 0)
    state = audit(spec)
    cameras = frozen_manifest()["cameras"]
    rig = read_rig(CONTENT, spec["pose"])
    (trunk,) = floor_trunks(spec, [state])
    spine = np.array([1.5, 0, 10])
    for view in ("head", "fixed"):
        matrix, transform = camera_matrices(
            spec, state, rig, view, trunk, spine, 384, 288, cameras
        )
        scaled, other = camera_matrices(
            spec, state, rig, view, trunk, spine, 224, 168, cameras
        )
        np.testing.assert_allclose(matrix[:2] * 7 / 12, scaled[:2])
        np.testing.assert_array_equal(other, transform)
        axes = transform[:3, :3]
        np.testing.assert_allclose(axes.T @ axes, np.eye(3), atol=1e-12)
        point = transform[:3, 3] + axes[:, 2] * 10
        xyz, pixels = project(point, matrix, transform)
        np.testing.assert_allclose(xyz, [0, 0, 10], atol=1e-12)
        np.testing.assert_allclose(pixels, [192, 144])
        place = spec["situation"]
        if view == "head":
            np.testing.assert_allclose(
                transform[:3, 3], cameras["head"]["mounts"][place]["reset_eye_world_cm"]
            )
        else:
            _, pixels = project(cameras["fixed"][place]["aim_cm"], matrix, transform)
            np.testing.assert_allclose(pixels, [192, 144])


def test_lean_uses_native_tick_count():
    spec = resolve("floor/reach", 0)
    first = audit(spec)
    second = dict(first, step=1, tick=3, hand_state=first["hand_state"].copy())
    second["hand_state"][3] += 3
    _, trunk = floor_trunks(spec, [first, second])
    alpha = 1 - np.exp(-3 / (30 * 0.16))
    np.testing.assert_allclose(
        trunk.as_euler("ZYX", degrees=True),
        [-0.3 * 3 * alpha, 0.58 * 3 * alpha, 0],
        atol=1e-12,
    )
    with pytest.raises(ValueError, match="Missing or repeated"):
        validate_states(spec, [first, dict(second, tick=4)])


def test_raster_depth_and_coverage():
    vertices = np.array(
        [[-2, -2, 2], [2, -2, 2], [0, 2, 2], [-1, -1, 1], [1, -1, 1], [0, 1, 1]],
        dtype=float,
    )
    normals = np.tile([0, 0, -1.0], (6, 1))
    faces = np.array([[0, 1, 2], [3, 4, 5]])
    intrinsic = np.array([[4, 0, 4], [0, 4, 4], [0, 0, 1]])
    depth, instance, normal = rasterize(
        vertices, normals, faces, np.array([2, 5]), intrinsic, 8, 8
    )
    assert depth[3, 3] == 1
    assert instance[3, 3] == 5
    np.testing.assert_array_equal(normal[3, 3], [0, 0, -1])
    assert instance[7, 0] == depth[7, 0] == 0
    assert set(np.unique(conditioning_edges(depth, instance, normal))) == {0, 255}
    vertices[3, 2] = 0
    depth, _, _ = rasterize(vertices, normals, faces, np.array([2, 5]), intrinsic, 8, 8)
    assert depth[3, 3] < 1 and np.min(depth[depth > 0]) >= NEAR_CM


def test_mask_metrics():
    a = np.eye(3, dtype=bool)
    b = np.roll(a, 1, axis=1)
    row = mask_metrics(a, b)
    assert row["iou"] == 0
    assert row["centroid_error_px"] == 0
    assert row["reference_frame_fraction"] == pytest.approx(1 / 3)
    assert mask_metrics(a & b, a & b)["iou"] is None


def test_complete_bundle(tmp_path):
    spec = resolve("floor/open", 0, "plain")
    state = audit(spec)
    poses, _ = actor_poses(spec, state)
    np.testing.assert_allclose(
        poses["target_lid"], np.add(spec["start"], spec["pivot"])
    )
    graph = export_episode(spec, [state], tmp_path)
    assert json.loads((tmp_path / "scene_graph.json").read_text())["view_order"] == [
        "head",
        "fixed",
    ]
    assert "target_lid" in graph["frames"][0]["views"]["head"]["keypoints"]
    with np.load(tmp_path / "hybrid_bundle.npz") as bundle:
        assert bundle["depth_cm"].dtype == np.float32
        assert bundle["instance"].dtype == bundle["semantic"].dtype == np.uint8
        assert bundle["depth_cm"].shape == (1, 2, 168, 224)
        assert np.isfinite(bundle["normals_camera"]).all()
        assert np.count_nonzero(bundle["instance"]) > 0
        assert not np.isin(10, bundle["instance"][0, 0])
    with np.load(tmp_path / "scene_meshes.npz") as geometry:
        assert geometry["dynamic_vertices"].shape[0] == 1
    assert (tmp_path / "reconstruct_blender.py").is_file()
