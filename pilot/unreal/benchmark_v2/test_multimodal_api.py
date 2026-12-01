"""Regression coverage for multimodal ChildPlay and the native NullRHI contract."""

import json
import os
from hashlib import sha256
from itertools import product
from pathlib import Path

import numpy as np
from PIL import Image
import pytest

from pilot.unreal.benchmark_v2.catalog import (
    ASSETS,
    CLASSIC_SKILLS,
    PROJECT,
    ROUTES,
    SPLITS,
    eligible_categories,
    resolve,
    scenario_ids,
)
from pilot.unreal.benchmark_v2.environment import ChildPlay
from pilot.unreal.benchmark_v2.goals import (
    GOAL_MODES,
    describe,
    in_scene_goal,
    instructions,
)
from pilot.unreal.benchmark_v2.gym_wrapper import (
    ChildPlayGymEnv,
    export_episode_metadata,
)
from pilot.unreal.benchmark_v2.qualify import run, same_trajectory
from pilot.unreal.benchmark_v2.scenery import furnish
from pilot.unreal.benchmark_v2.verify_multimodal import reference_spec
from pilot.unreal.benchmark_v2.visual_randomization import (
    CLUTTER,
    CLEARANCE,
    luma,
    parameters,
    randomize_pieces,
    target_luma,
)

SCENARIOS = tuple(scenario_ids())
CASES = tuple(product(SCENARIOS, SPLITS))


@pytest.mark.parametrize(("scenario", "split"), CASES)
def test_language_and_reference_provenance(scenario, split):
    route, skill = scenario.split("/")
    situation = ROUTES.get(route, route)
    categories = eligible_categories(situation, skill, split)
    if not categories:
        with pytest.raises(ValueError, match="no independently sourced holdout"):
            resolve(scenario, 0, split=split)
        return
    for i, (category, variant, finish) in enumerate(
        product(categories, SPLITS[split], ("familiar", "neutral"))
    ):
        asset = f"{category}_{variant}"
        spec = resolve(scenario, i, split=split, asset=asset, finish=finish)
        instruction, alternatives = instructions(spec)
        assert instructions(spec) == (instruction, alternatives)
        assert len({instruction, *alternatives}) == 4
        assert all(
            describe(asset, finish) in line for line in (instruction, *alternatives)
        )
        if skill in CLASSIC_SKILLS:
            assert ("farther" if spec["slot"] else "nearer") in instruction
        crop, provenance = in_scene_goal(spec)
        assert crop.shape == (112, 112, 3) and crop.dtype == np.uint8
        assert np.ptp(crop) > 0
        assert provenance["cell"] == f"{situation}/{asset}/{finish}"
        if provenance["source_split"] == "studio_fallback":
            assert skill in ("pull_drawer", "bimanual_lift") or skill in (
                "stack",
                "insert",
            )
            with Image.open(
                PROJECT / "Content/PlayV2/cues" / f"{asset}_{finish}.png"
            ) as image:
                np.testing.assert_array_equal(
                    crop, image.convert("RGB").resize((112, 112))
                )
            continue
        assert provenance["source_split"] == "cue_reference"
        assert (
            provenance["source_seed"] is None
            and provenance["source_seed"] != spec["seed"]
        )
        assert provenance["frame"] == 0
        ref = reference_spec(situation, asset)
        assert ref["start"][:2] != spec["start"][:2]
        assert (
            sha256(
                json.dumps(ref, separators=(",", ":"), allow_nan=False).encode()
            ).hexdigest()
            == provenance["source_spec_sha256"]
        )
        same_asset = dict(spec, seed=2**31 - 1, slot=1 - spec["slot"], room="playroom")
        other_crop, other_provenance = in_scene_goal(same_asset)
        assert provenance == other_provenance
        np.testing.assert_array_equal(crop, other_crop)
    if skill in ("reach", "lift"):
        spec = resolve(scenario, 23, split=split)
        swapped = resolve(scenario, 23, split=split, swap_cue=True)
        assert swapped["asset"] == spec["foil"] and swapped["slot"] != spec["slot"]
        assert instructions(swapped) != instructions(spec)
        assert describe(swapped["asset"], swapped["finish"]) in instructions(swapped)[0]
        assert in_scene_goal(swapped)[1]["cell"].split("/")[1] == spec["foil"]


@pytest.mark.parametrize("clutter", CLUTTER)
def test_palette_and_clearance(clutter):
    for asset, data in ASSETS.items():
        if data["category"] in ("basket", "bin"):
            continue
        for situation in ("floor", "table", "highchair", "patio"):
            spec = dict(resolve(f"{situation}/reach", 7), asset=asset)
            original = furnish(spec)
            config = parameters(9, clutter)
            result = randomize_pieces(spec, furnish(spec), config)
            assert result == randomize_pieces(spec, furnish(spec), config)
            assert [p for p in result if p[10]] == [p for p in original if p[10]]
            assert (
                len(result)
                == len(original) + sum(p[10] for p in original) + CLUTTER[clutter]
            )
            assert all(not p[10] for p in result[len(original) :])
            for index, p in enumerate(result):
                if (
                    index >= len(original)
                    and p[6] == 0.012
                    or (index in (1, 2) and p[6] == 190)
                ):
                    for finish in ("neutral", "familiar"):
                        assert abs(luma(p[7:10]) - target_luma(asset, finish)) >= 30
            if CLUTTER[clutter]:
                for p in result[-CLUTTER[clutter] :]:
                    assert any(
                        center + size / 2 < low or center - size / 2 > high
                        for center, size, (low, high) in zip(p[1:4], p[4:7], CLEARANCE)
                    )


@pytest.fixture(scope="module")
def native_options(tmp_path_factory):
    root = os.environ.get("UE_ROOT")
    if not root:
        pytest.skip("UE_ROOT is required for native NullRHI integration")
    assert (Path(root) / "Engine/Binaries/Linux/UnrealEditor").is_file()
    assert (PROJECT / "Binaries/Linux/libUnrealEditor-ChildReach.so").is_file()
    return dict(engine=root, log=tmp_path_factory.mktemp("native") / "unreal.log")


@pytest.mark.parametrize(
    ("scenario", "dimensions"),
    [("floor/reach", 7), ("crawl/reach", 9), ("floor/bimanual_lift", 8)],
)
def test_gymnasium_nullrhi(native_options, scenario, dimensions):
    gym = pytest.importorskip("gymnasium")
    env = ChildPlayGymEnv(scenario, **native_options)
    try:
        assert isinstance(env, gym.Env) and env.action_space.shape == (dimensions,)
        for mode in GOAL_MODES:
            obs, info = env.reset(
                seed=17, options={"goal_mode": mode, "swap_cue": dimensions != 8}
            )
            assert env.observation_space.contains(obs)
            assert info["episode_metadata"] == export_episode_metadata(env.world)
            assert json.loads(json.dumps(info)) == info
            assert info["episode_metadata"]["goal_mode"] == mode
            assert env.world.goal
            a = np.zeros(dimensions, dtype=np.float32)
            a[[3, 7] if dimensions == 8 else [6]] = 1
            obs, reward, terminated, truncated, info = env.step(a)
            assert env.observation_space.contains(obs)
            assert type(reward) is float and type(terminated) is type(truncated) is bool
            assert isinstance(info, dict)
    finally:
        env.close()


def test_legacy_and_native_physics_invariance(native_options):
    with ChildPlay(render=False, **native_options) as world:
        for scenario in (
            "floor/reach",
            "highchair/lift",
            "floor/push",
            "table/place",
            "floor/open",
            "crawl/reach",
            "walk/lift",
        ):
            seed = 23
            spec = resolve(scenario, seed)
            obs = world.reset(scenario, seed, "none")
            assert world.spec == dict(spec, views=0, pieces=furnish(spec))
            with Image.open(
                PROJECT / "Content/PlayV2/cues" / f"{spec['asset']}_familiar.png"
            ) as image:
                np.testing.assert_array_equal(obs["goal_rgb"], image.convert("RGB"))
            np.testing.assert_array_equal(obs["goal_rgb"], obs["studio_cue"])
            baseline, actions, _ = run(world, scenario, seed, split="train")
            assert actions
            for i, clutter in enumerate(CLUTTER):
                states, _, _ = run(
                    world,
                    scenario,
                    seed,
                    split="train",
                    actions=actions,
                    domain_rand_seed=100 + i,
                    visual_preset={"clutter": clutter, "camera": "child_nod_jitter"},
                )
                assert same_trajectory(baseline, states), (scenario, clutter)
                assert baseline == states, (scenario, clutter)
