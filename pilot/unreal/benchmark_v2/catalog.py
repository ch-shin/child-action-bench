"""Scene, task, split and matched-condition definitions shared by all v2 clients."""

import json
from pathlib import Path
import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
ASSETS = json.loads((PROJECT / "Content/PlayV2/assets.json").read_text())
CLASSIC_SKILLS = ("reach", "lift", "push", "place", "open")
NEW_SKILLS = ("stack", "insert", "pull_drawer")
SKILLS = CLASSIC_SKILLS + NEW_SKILLS
NEW_SCENARIOS = {
    "floor": NEW_SKILLS,
    "highchair": ("stack", "insert"),
    "table": ("pull_drawer",),
}
# Counts are overlapping caption matches within 580,967 active-hand clips.
SITUATIONS = {
    "floor": (
        "floor",
        CLASSIC_SKILLS + NEW_SCENARIOS["floor"],
        143416,
        50,
        ["block", "vehicle", "ring", "rattle"],
    ),
    "highchair": (
        "chair",
        CLASSIC_SKILLS + NEW_SCENARIOS["highchair"],
        19323,
        40,
        ["cup", "spoon", "plate", "bowl"],
    ),
    "table": (
        "stand",
        CLASSIC_SKILLS + NEW_SCENARIOS["table"],
        801,
        37,
        ["block", "book", "vehicle", "ring"],
    ),
    "shelf": (
        "stand",
        ("reach", "lift", "place", "open"),
        556,
        32,
        ["book", "rattle", "block"],
    ),
    "book_nook": ("chair", ("reach", "lift", "place"), 14655, 41, ["book"]),
    "patio": (
        "floor",
        ("reach", "lift", "push", "place"),
        10701,
        40,
        ["vehicle", "block", "cup"],
    ),
    "stroller": ("chair", ("reach", "lift"), 1416, 25, ["rattle", "ring"]),
}
BIMANUAL_SCENARIOS = {
    "floor/bimanual_lift": "wide_bin",
    "table/bimanual_lift": "wide_bin",
    "floor/hold_and_open": "chest",
    "highchair/hold_and_open": "snackbox",
}
CORE = ("floor", "highchair", "table")
# Explicit targets only, so frozen Core sampling and qualification stay unchanged.
ADDITIONAL_TARGETS = {
    "floor": ("sippy", "train", "plush"),
    "highchair": ("sippy", "train", "plush"),
    "patio": ("sippy", "train", "plush"),
}
ROUTES = {"crawl": "floor", "walk": "shelf"}
SPLITS = {
    "train": (0, 1),
    "dev": (2,),
    "instance_test": (3,),
    "family_test": (3,),
    "novel_start": (0, 1),
    "layout_test": (0, 1),
    "category_test": (0, 1, 2, 3),
}


def scenario_ids():
    for situation, (_, skills, *_) in SITUATIONS.items():
        for skill in skills:
            yield f"{situation}/{skill}"
    for route in ROUTES:
        for skill in ("reach", "lift"):
            yield f"{route}/{skill}"
    yield from BIMANUAL_SCENARIOS


def eligible_categories(sit, skill, split):
    bimanual_category = BIMANUAL_SCENARIOS.get(f"{sit}/{skill}")
    if bimanual_category:
        return [bimanual_category] if set(SPLITS[split]) <= {0, 1} else []
    categories = SITUATIONS[sit][4]
    cats = categories
    if skill == "open":
        cats = ["snackbox"] if sit == "highchair" else ["chest", "snackbox"]
    if skill == "lift" or skill == "place":
        cats = [c for c in cats if c not in ("bowl", "plate")]
    if skill in NEW_SKILLS:
        cats = [{"stack": "block", "insert": "ring", "pull_drawer": "drawer"}[skill]]
    elif split == "category_test":
        cats = ["case"] if skill == "open" else ["animal"]
    if split == "family_test":
        cats = [
            cat
            for cat in cats
            if ASSETS[f"{cat}_3"]["lineage"]
            not in {ASSETS[f"{cat}_{v}"]["lineage"] for v in (0, 1)}
        ]
    return cats


def resolve(
    scenario_id,
    seed,
    room="everyday",
    finish="familiar",
    split="train",
    asset=None,
    geometry="catalog",
    slot=None,
    swap_cue=False,
):
    if scenario_id not in set(scenario_ids()):
        raise ValueError(f"unknown scenario {scenario_id}")
    if not isinstance(seed, (int, np.integer)) or not 0 <= seed < 2**31:
        raise ValueError("seed outside int32")
    if (
        room not in ("plain", "playroom", "everyday")
        or finish not in ("neutral", "familiar")
        or split not in SPLITS
    ):
        raise ValueError("invalid visual condition or split")
    route, skill = scenario_id.split("/")
    bimanual = scenario_id in BIMANUAL_SCENARIOS
    sit = ROUTES.get(route, route)
    pose, _, _, _, categories = SITUATIONS[sit]
    if route == "crawl":
        pose = "crawl"
    rng = np.random.default_rng(seed)
    cats = eligible_categories(sit, skill, split)
    if not cats:
        raise ValueError(f"{scenario_id} has no independently sourced holdout family")
    if geometry not in ("catalog", "cuboid", "cylinder") or (
        geometry != "catalog" and (bimanual or skill in ("open", *NEW_SKILLS))
    ):
        raise ValueError("simple reference geometry requires a rigid-object skill")
    variant = int(rng.choice(SPLITS[split]))
    target = f"{rng.choice(cats)}_{variant}"
    if asset:
        extra = (
            asset.rsplit("_", 1)[0] in ADDITIONAL_TARGETS.get(sit, ())
            and route == sit
            and skill in ("reach", "lift", "push")
            and split in ("train", "dev", "instance_test", "novel_start", "layout_test")
        )
        if (
            asset not in ASSETS
            or (ASSETS[asset]["category"] not in cats and not extra)
            or int(asset.rsplit("_", 1)[1]) not in SPLITS[split]
        ):
            raise ValueError("asset incompatible with skill, situation or split")
        target = asset
    if geometry != "catalog":
        if asset is not None:
            raise ValueError("choose an asset or a geometry reference")
        target = geometry + "_0"
    receiver = ("bin" if split == "category_test" else "basket") + f"_{variant}"
    layout = (
        int(rng.choice([0, 1]))
        if split
        in ("train", "novel_start", "category_test", "instance_test", "family_test")
        else (2 if split == "dev" else 3)
    )
    angle = int(rng.choice([0, 1, 2, 3])) * np.pi / 2
    floor_support = pose == "floor"
    spots = [
        np.array([rng.uniform(21.5, 23.0), rng.uniform(1.5, 3.0)]),
        np.array(
            [
                rng.uniform(24.6, 25.6) if floor_support else rng.uniform(27.0, 28.5),
                rng.uniform(10.0, 11.4),
            ]
        ),
    ]
    chosen = int(rng.integers(2))
    if slot is not None:
        if slot not in (0, 1):
            raise ValueError("target slot must be zero or one")
        chosen = slot
    xy = spots[chosen]
    other = spots[1 - chosen]
    foil_cats = [c for c in cats if c != ASSETS[target]["category"]]
    if not foil_cats:
        foil_cats = [
            "chest"
            if skill == "open"
            else "ring"
            if ASSETS[target]["category"] != "ring"
            else "block"
        ]
    foil = f"{rng.choice(foil_cats)}_{variant}"
    if foil == target:
        foil = f"block_{variant}"
    if swap_cue:
        if skill not in ("reach", "lift") or geometry != "catalog":
            raise ValueError("cue reversal requires a rigid reach or lift")
        if skill == "lift" and ASSETS[foil]["category"] in ("plate", "bowl"):
            raise ValueError("foil is outside the lift inventory")
        target, foil = foil, target
        xy, other = other, xy
        chosen = 1 - chosen
    foil_at = [*other, 0.06]
    goal = xy + np.array([np.cos(angle), np.sin(angle)]) * 7.8
    if skill == "push":
        half = np.ptp(np.asarray(ASSETS[target]["bounds"]), axis=0)[:2] / 2
        marker = max(4.8, max(half) + 1.8)
        tray = sit in ("highchair", "book_nook", "stroller")
        limits = (
            (13.0, 43.0, 20.0)
            if tray
            else (14.0, 58.0, 33.0)
            if sit in ("table", "shelf")
            else (-45.0, 100.0, 64.0)
        )
        directions = [angle + i * np.pi / 2 for i in (0, 1, -1, 2)]
        options = [xy + np.array([np.cos(a), np.sin(a)]) * 7.8 for a in directions]
        safe = [
            p
            for p in options
            if max(16.0, limits[0] + marker) <= p[0] <= min(33.0, limits[1] - marker)
            and -7 <= p[1] <= min(17.0, limits[2] - marker)
            and p[1] >= -limits[2] + marker
        ]
        if not safe:
            raise ValueError("no reachable supported push goal")
        goal = next(
            (p for p in safe if np.linalg.norm(p - other) >= marker + 2),
            max(safe, key=lambda p: np.linalg.norm(p - other)),
        )
    if skill == "place":
        goal = np.array([25.0, -6.8])
    goal_z = 0.02
    start_z = 0.06
    if skill in ("stack", "insert"):
        goal = np.array([23.0 + rng.uniform(-0.5, 0.5), -6.6 + rng.uniform(-0.6, 0.6)])
        goal_z = 2.6 if skill == "stack" else 1.15
    if skill == "pull_drawer":
        xy = np.array([34 + rng.uniform(-0.5, 0.5), -7.5 + rng.uniform(-0.7, 0.7)])
        goal = xy - [10, 0]
        start_z = goal_z = 0.45
    d = ASSETS[target]
    extras = {}
    if bimanual:
        xy = np.array([rng.uniform(21.8, 23.1), rng.uniform(-0.65, 0.65)])
        if chosen == 1:
            xy[0] += 0.35
        foil = f"block_{variant}"
        foil_at = [float(xy[0] - 2.0), float(xy[1] + 15.9), 0.06]
        goal = xy.copy()
        if skill == "hold_and_open":
            lo, hi = d["bounds"]
            zones = [
                [lo[0] - 0.5 - d["pivot"][0], 0, 0.45],
                [-0.3, lo[1] + 0.19, hi[2]],
            ]
        else:
            zones = d["hand_zones"]
        extras = dict(bimanual=True, hand_zones=zones)
    result = dict(
        scenario=scenario_id,
        situation=sit,
        pose=pose,
        skill=skill,
        route=route if route in ROUTES else "",
        hand=[
            rng.uniform(18.2, 20.2),
            rng.uniform(8.5, 10.5),
            rng.uniform(10, 11.5) + (0 if pose == "floor" else 9),
        ],
        slot=chosen,
        swapped_cue=bool(swap_cue),
        geometry=geometry,
        foil=foil,
        foil_pivot=ASSETS[foil].get("pivot", []),
        foil_at=foil_at,
        room=room,
        finish=finish,
        seed=int(seed),
        split=split,
        asset=target,
        receiver=receiver,
        layout=layout,
        start=[*xy, start_z],
        goal=[*goal, goal_z],
        bounds=d["bounds"],
        pivot=d.get("pivot", [0, 0, 0]),
        interior=ASSETS[receiver]["interior"],
        distance=float(rng.uniform(60, 120)),
        yaw_jitter=float(rng.uniform(-2, 2)),
        pitch_jitter=float(rng.uniform(-1.5, 1.5)),
        horizon={
            "reach": 42,
            "push": 85,
            "lift": 65,
            "place": 105,
            "open": 85,
            "stack": 130,
            "insert": 150,
            "pull_drawer": 100,
            "bimanual_lift": 85,
            "hold_and_open": 85,
        }[skill]
        + (150 if route in ROUTES else 0),
        **extras,
    )
    if route in ROUTES:
        result["distance"] = float(rng.uniform(34, 46))
        result["lateral_start"] = float(rng.uniform(-9, -5))
    return result


def core_conditions():
    for sit in CORE:
        for skill in CLASSIC_SKILLS:
            for room in ("plain", "playroom"):
                for finish in ("neutral", "familiar"):
                    for view in ("head", "fixed"):
                        yield f"{sit}/{skill}", room, finish, view
