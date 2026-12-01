"""Tests for distributional distances, matched resampling and privacy checks."""

import numpy as np
from PIL import Image
from scipy.linalg import sqrtm

from pilot.unreal.benchmark_v2 import babyview_realism_audit as audit
from pilot.unreal.benchmark_v2.check_babyview_privacy import scan


def test_frechet_matches_covariance_formula():
    rng = np.random.default_rng(4)
    x = rng.normal(size=(30, 5))
    y = rng.normal(loc=1, size=(24, 5))
    cov_x = np.cov(x.T)
    cov_y = np.cov(y.T)
    root_x = sqrtm(cov_x)
    expected = np.sum((x.mean(axis=0) - y.mean(axis=0)) ** 2) + np.trace(
        cov_x + cov_y - 2 * sqrtm(root_x @ cov_y @ root_x)
    )
    assert np.isclose(audit.frechet(x, y), expected)
    assert np.isclose(audit.frechet(x, y), audit.frechet(y, x))
    assert audit.frechet(x, x) < 1e-6
    shift = np.ones((1, x.shape[1]))
    assert np.isclose(audit.frechet(x, x + shift), np.sum(shift**2), atol=1e-6)


def test_histogram_emd_and_kernel():
    a = np.array([1.0, 0, 0])
    b = np.array([0.0, 0, 1])
    assert audit.histogram_emd(a, b, 2) == 4
    x, y = np.arange(5)[:, None], np.arange(8, 13)[:, None]
    xx = audit.kernel(x, x, 2)
    yy = audit.kernel(y, y, 2)
    assert audit.mmd(xx, xx, xx) == 0
    assert audit.mmd(xx, yy, audit.kernel(x, y, 2)) > 0


def test_photometry_direction_and_normalization():
    y, x = np.indices((168, 224))
    coarse = np.broadcast_to(0.5 + 0.5 * np.sin(2 * np.pi * x / 28), y.shape)
    fine = 0.5 + 0.5 * np.sin(2 * np.pi * x / 3.5)
    assert audit.spectrum(fine)[2] > audit.spectrum(coarse)[2]
    red = np.broadcast_to(np.array([255, 0, 0], dtype=np.uint8), (288, 384, 3))
    rgb = audit.prepare(Image.fromarray(red))
    assert rgb.shape == (168, 224, 3)
    hist, sliced, curve, scalars = audit.photometry(rgb)
    assert np.allclose(hist.sum(axis=1), 1)
    assert np.allclose(sliced.sum(axis=1), 1)
    assert np.isfinite(curve).all()
    assert scalars["canny_density"] == 0
    assert scalars["dynamic_range"] == 0
    np.testing.assert_allclose(
        audit.lab_color(np.array([[1, 0, 0]]))[0],
        [53.2408, 80.0925, 67.2032],
        atol=1e-4,
    )
    summary = audit.summarize([audit.photometry(rgb)])
    assert all(v == 0 for v in audit.distances(summary, summary).values())


def test_bootstrap_resamples_whole_subjects_and_preserves_situation_sizes():
    groups = {"a": [np.arange(3), np.arange(3, 6)], "b": [np.arange(6, 9)]}
    first = list(audit.paired_bootstrap(groups, ("floor", "table"), repeats=4))
    second = list(audit.paired_bootstrap(groups, ("floor", "table"), repeats=4))
    for (ref, sim), (other_ref, other_sim) in zip(first, second, strict=True):
        np.testing.assert_array_equal(ref, other_ref)
        np.testing.assert_array_equal(sim, other_sim)
        for group in ref.reshape(-1, 3):
            np.testing.assert_array_equal(np.diff(group), [1, 1])
        np.testing.assert_array_equal(ref[-3:], np.arange(6, 9))
        assert len(sim) == 2 * audit.RESETS
        assert np.all(sim[: audit.RESETS] < audit.RESETS)
        assert np.all(sim[audit.RESETS :] >= audit.RESETS)


def test_privacy_scan_counts_restricted_text_without_returning_it(tmp_path):
    source = tmp_path / "source"
    cohort = source / "BV"
    cohort.mkdir(parents=True)
    (source / "BVPreschool").mkdir()
    subject = "S" + "98761234"
    session = cohort / subject
    session.mkdir()
    (session / "synthetic-test-frame.jpg").touch()
    artifact = tmp_path / "report.md"
    artifact.write_text("Aggregate subject count 25.")
    assert scan(source, [artifact]) == {
        "files_scanned": 1,
        "raw_path_matches": 0,
        "source_image_name_matches": 0,
        "session_id_matches": 0,
    }
    artifact.write_text(
        f"/{'BabyView' + 'Images'}/BV/{subject}/synthetic-test-frame.jpg"
    )
    assert scan(source, [artifact]) == {
        "files_scanned": 1,
        "raw_path_matches": 1,
        "source_image_name_matches": 1,
        "session_id_matches": 1,
    }
