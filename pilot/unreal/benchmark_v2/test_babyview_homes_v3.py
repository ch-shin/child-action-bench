"""Qualify HD compilation independently of the native Vulkan replays."""

import json

import pytest

from pilot.unreal.benchmark_v2.babyview_envs import (
    compile_scene,
    home_options,
    load_program,
    visual_pieces,
)
from pilot.unreal.benchmark_v2.babyview_homes_v3 import STYLES, task_surface_inlays
from pilot.unreal.benchmark_v2.catalog import resolve
from pilot.unreal.benchmark_v2.verify_babyview_homes_pro import SCENARIOS

CASES = [
    (scenario, asset, home["id"])
    for scenario, asset in SCENARIOS.items()
    for home in home_options(hd=True)[scenario.split("/")[0]]
]


def test_hd_catalog_covers_every_style_and_situation():
    assert len(CASES) == len({home for _, _, home in CASES}) == 35
    for homes in home_options(hd=True).values():
        assert {load_program(home["id"])["palette_style"] for home in homes} == set(
            STYLES
        )
    assert all(
        not row["id"].startswith("bv_hd_")
        for rows in home_options().values()
        for row in rows
    )


@pytest.mark.parametrize(("scenario", "asset", "home"), CASES)
def test_hd_preserves_colliders_and_has_layered_visual_surfaces(scenario, asset, home):
    spec = resolve(scenario, 64000, "plain", "familiar", "dev", asset)
    candidate_program = load_program(home)
    baseline = compile_scene(load_program(home.replace("bv_hd_", "bv_", 1)), spec)
    candidate = compile_scene(candidate_program, spec)
    assert [p[:7] + p[10:] for p in candidate if p[10]] == [
        p[:7] + p[10:] for p in baseline if p[10]
    ]
    props = list(visual_pieces(candidate_program))
    assert any(group == "Head-view domestic details" for group, _, _ in props)
    assert all(piece[10] == 0 for _, _, piece in props)
    supports = [p for p in candidate if p[10] and abs(p[3] + p[6] / 2) < 1e-6]
    inlays = task_surface_inlays(candidate_program, candidate)
    assert candidate[-len(inlays) :] == inlays
    assert len({tuple(p[7:10]) for p in inlays}) >= 4
    for piece in inlays:
        assert piece[10] == 0
        assert any(
            abs(piece[1] - support[1]) + piece[4] / 2 <= support[4] / 2 + 1e-5
            and abs(piece[2] - support[2]) + piece[5] / 2 <= support[5] / 2 + 1e-5
            for support in supports
        )
        assert 0 < piece[3] + piece[6] / 2 < 0.06
        x, y = spec["start"][:2]
        assert abs(piece[1] - x) >= piece[4] / 2 or abs(piece[2] - y) >= piece[5] / 2
    command = json.dumps(
        dict(spec, pieces=candidate), separators=(",", ":"), allow_nan=False
    )
    assert len(command) < 64_000
