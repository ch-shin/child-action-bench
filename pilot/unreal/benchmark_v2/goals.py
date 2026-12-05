"""Language goals and verified RGB crops from dedicated reference resets."""

import json
from functools import lru_cache
from hashlib import sha256

import numpy as np
from PIL import Image

from .catalog import ASSETS, PROJECT

GOAL_MODES = ("studio", "in_scene", "language", "all")
BANK = PROJECT / "results/v2b_multimodal_api"
SURFACES = {
    "floor": "floor mat",
    "highchair": "highchair tray",
    "table": "tabletop",
    "shelf": "low shelf",
    "book_nook": "reading tray",
    "stroller": "stroller tray",
}
CATEGORY = {
    "cuboid": "rectangular block",
    "cylinder": "cylinder",
    "snackbox": "snack box",
    "snack_cup": "snack cup",
    "sippy": "sippy cup",
    "vehicle": "toy vehicle",
    "train": "toy train",
    "plush": "plush toy",
    "doll": "toy figure",
    "toy_food": "play food",
    "puzzle_piece": "puzzle piece",
    "wide_bin": "wide bin",
    "remote": "remote control",
}


def describe(asset, finish):
    info = ASSETS[asset]
    category = CATEGORY.get(info["category"], info["category"])
    appearance = "matte gray" if finish == "neutral" else info.get("appearance", "")
    return f"{appearance} {category}".strip()


def instructions(spec, finish=None):
    """Return the canonical instruction and three deterministic phrasings."""
    finish = spec["finish"] if finish is None else finish
    surface = SURFACES[spec["situation"]]
    side = ("nearer", "farther")[spec["slot"]]
    target = f"the {describe(spec['asset'], finish)}"
    where = f"in the {side} spot on the {surface}"
    receiver = describe(spec["receiver"], finish) if spec["skill"] in ("place", "pour") else ""
    commands = {
        "reach": (
            f"Touch {target} {where}",
            f"Reach out and touch {target} {where}",
            f"Put your finger on {target} {where}",
            f"Make contact with {target} {where}",
        ),
        "lift": (
            f"Lift {target} from the {side} spot on the {surface}",
            f"Pick up {target} {where}",
            f"Raise {target} off the {surface} from the {side} spot",
            f"Take {target} {where} and hold it up",
        ),
        "push": (
            f"Push {target} {where} into the outlined square",
            f"Slide {target} from the {side} spot into the square on the {surface}",
            f"Move {target} {where} by pushing it inside the square",
            f"Give {target} {where} a push until it is inside the marked square",
        ),
        "roll": (
            f"Roll {target} {where} across the marked line",
            f"Give {target} {where} a push so it rolls past the line",
            f"Send {target} rolling across the {surface} past the line",
            f"Roll {target} from the {side} spot over the finish line",
        ),
        "place": (
            f"Put {target} {where} into the {receiver}",
            f"Pick up {target} {where} and set it inside the {receiver}",
            f"Place {target} from the {side} spot on the {surface} in the {receiver}",
            f"Lift {target} {where} and set it down inside the {receiver}",
        ),
        "pour": (
            f"Pick up {target} {where} and pour into the {receiver}",
            f"Lift {target} over the {receiver} and tilt it to pour",
            f"Hold {target} above the {receiver} and tip it to pour",
            f"Take {target} {where}, move it over the {receiver}, and pour",
        ),
        "open": (
            f"Open the lid of {target} {where}",
            f"Lift the lid on {target} {where}",
            f"Flip open the lid of {target} {where}",
            f"Raise the lid of {target} {where}",
        ),
        "open_book": (
            f"Open the cover of {target} {where}",
            f"Flip open {target} on the {surface}",
            f"Lift the front cover of {target} {where}",
            f"Turn open {target} from the {side} spot on the {surface}",
        ),
        "stack": (
            f"Stack {target} on the base",
            f"Set {target} on top of the base",
            f"Lift {target} and place it on the base",
            f"Build a stack with {target} on the base",
        ),
        "insert": (
            f"Insert the peg through {target}",
            f"Put {target} over the peg",
            f"Thread {target} onto the peg",
            f"Lower {target} around the peg",
        ),
        "pull_drawer": (
            f"Pull {target} open",
            f"Slide {target} out by its handle",
            f"Grasp the handle and pull {target} forward",
            f"Open {target} by pulling the handle",
        ),
        "bimanual_lift": (
            f"Lift {target} with both hands",
            f"Pick up {target} using two hands",
            f"Hold both sides of {target} and raise it",
            f"Raise {target} level with both hands",
        ),
        "hold_and_open": (
            f"Hold {target} with one hand and open its lid with the other",
            f"Steady {target} while lifting its lid with your other hand",
            f"Keep {target} still with one hand and flip its lid open",
            f"Use one hand to hold {target} and the other to raise the lid",
        ),
    }[spec["skill"]]
    route = {"crawl": "Crawl over and ", "walk": "Walk over and "}.get(spec["route"])
    if route:
        commands = tuple(route + line[0].lower() + line[1:] for line in commands)
    return commands[0] + ".", tuple(line + "." for line in commands[1:])


@lru_cache(maxsize=1)
def _bank():
    index = json.loads((BANK / "reference_cues.json").read_text())
    archive = BANK / "reference_cues.npz"
    if index["protocol"] != "childplay-reference-v1":
        raise ValueError("Unknown in-scene cue bank protocol")
    if sha256(archive.read_bytes()).hexdigest() != index["archive_sha256"]:
        raise ValueError("Invalid in-scene cue archive checksum")
    with np.load(archive, allow_pickle=False) as saved:
        crops = dict(saved)
    if crops.keys() != index["crops"].keys():
        raise ValueError("In-scene cue archive and index keys differ")
    return index["crops"], crops


def in_scene_goal(spec, finish=None, *, studio=None):
    finish = spec["finish"] if finish is None else finish
    key = f"{spec['situation']}/{spec['asset']}/{finish}"
    references, crops = _bank()
    if key not in references:
        if studio is None:
            with Image.open(
                PROJECT / "Content/PlayV2/cues" / f"{spec['asset']}_{finish}.png"
            ) as im:
                studio = np.asarray(im.convert("RGB"))
        return np.asarray(Image.fromarray(studio).resize((112, 112))).copy(), {
            "cell": key,
            "source_split": "studio_fallback",
        }
    provenance, crop = references[key], crops[key]
    if (
        provenance["cell"] != key
        or provenance["source_split"] != "cue_reference"
        or provenance["source_seed"] is not None
        or provenance["frame"] != 0
        or crop.shape != (112, 112, 3)
        or crop.dtype != np.uint8
        or sha256(crop.tobytes()).hexdigest() != provenance["rgb_sha256"]
    ):
        raise ValueError(f"Invalid in-scene cue reference for {key}")
    return crop.copy(), {**provenance, "box_xyxy": list(provenance["box_xyxy"])}
