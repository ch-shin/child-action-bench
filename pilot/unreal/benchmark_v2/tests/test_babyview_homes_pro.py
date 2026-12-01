import ast
import json

import pytest

from pilot.unreal.benchmark_v2.babyview_envs import (
    LIGHT_PRESETS,
    PRO_PROGRAMS,
    compile_scene,
    export_blender_py,
    home_options,
    load_program,
)
from pilot.unreal.benchmark_v2.catalog import SITUATIONS, resolve
from pilot.unreal.benchmark_v2.scenery import CLUTTER, HOME_SURFACES, furnish


HOMES = [home["id"] for homes in home_options().values() for home in homes]


def test_complete_catalog():
    assert set(home_options()) == set(SITUATIONS)
    assert len(HOMES) == len(set(HOMES)) == 35
    for homes in home_options().values():
        programs = [load_program(home["id"]) for home in homes]
        assert {p["palette_style"] for p in programs} == set(HOME_SURFACES)
        assert {p["light_preset"] for p in programs} == set(LIGHT_PRESETS)
    assert sum(map(len, home_options(legacy=True).values())) == 20


@pytest.mark.parametrize("env_id", HOMES)
def test_colliders_and_blender_export(env_id, tmp_path):
    program = load_program(env_id)
    spec = resolve(f"{program['situation']}/reach", 64000, "plain", split="dev")
    baseline = [p[1:7] + p[10:] for p in furnish(spec) if p[10]]
    counts = []
    for density in CLUTTER:
        scene = compile_scene(program, spec, density)
        assert [p[1:7] + p[10:] for p in scene if p[10]] == baseline
        assert len(json.dumps(dict(spec, pieces=scene), separators=(",", ":"))) < 32_000
        counts.append(len(scene))
    assert counts[0] < counts[1] < counts[2]
    out = tmp_path / f"{env_id}.py"
    export_blender_py(program, out)
    assert out.read_bytes() == (PRO_PROGRAMS / "blender" / out.name).read_bytes()
    source = ast.parse(out.read_text())
    assert any(
        isinstance(node, ast.Assign) and node.targets[0].id == "PIECES"
        for node in source.body
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
    )
