"""Public synthetic previews and an independent live v2b episode."""

from functools import lru_cache

from . import eval_harness as evaluation
from .babyview_envs import LIGHT_PRESETS, load_program

RESULTS = evaluation.RESULTS
MEDIA = {
    "release.webm": evaluation.KIT / "release.webm",
    "release.png": RESULTS / "childplay_v2b_release/childplay_v2b_hero.png",
    "new-skills.png": RESULTS / "v2b_new_skills/new_skills_keymoments.png",
    "locomotion.webm": evaluation.KIT / "locomotion.webm",
    "bimanual.png": RESULTS / "v2b_bimanual/bimanual_keymoments.png",
    "multi-step.webm": evaluation.KIT / "multi-step.webm",
    "homes.webm": evaluation.KIT / "homes.webm",
    "qa-previews.png": evaluation.KIT / "studio_read_previews.png",
}
GROUP_MEDIA = dict(
    zip(
        evaluation.GROUPS,
        (
            "release.webm",
            "release.webm",
            "new-skills.png",
            "locomotion.webm",
            "bimanual.png",
            "multi-step.webm",
        ),
        strict=True,
    )
)
CHANNELS = ("rgb", *evaluation.CHANNELS[:-1])


@lru_cache
def examples():
    picks = {}
    for split, row in evaluation.read_items():
        if split == "dev":
            picks.setdefault(row["family"], row)
    first = picks["Q1"]
    picks["Q5"] = next(
        dict(row, family="Q5")
        for split, row in evaluation.read_items()
        if split == "dev"
        and row["pair_id"] == first["pair_id"]
        and row["camera"] != first["camera"]
        and (row["room"], row["finish"]) == (first["room"], first["finish"])
    )
    return dict(sorted(picks.items()))


def metadata():
    return {
        "groups": evaluation.groups(),
        "group_media": GROUP_MEDIA,
        "homes": [
            dict(home, clutter=load_program(home["id"])["clutter_density"])
            for home in evaluation.homes()
        ],
        "lights": LIGHT_PRESETS,
        "clutter": evaluation.CLUTTER,
        "channels": CHANNELS,
        "qa": [
            {
                name: row[name]
                for name in ("id", "family", "question", "options", "camera")
            }
            | {"preview": index, "frames": len(row["indices"])}
            for index, row in enumerate(examples().values())
        ],
    }


@lru_cache(maxsize=1)
def home_sheet():
    from PIL import Image

    report = evaluation.load(RESULTS / "babyview_homes_pro_v2b/audit_report.json")
    image = Image.open(
        RESULTS / "babyview_homes_pro_v2b/babyview_homes_pro_showcase.png"
    )
    image.load()
    columns = {}
    for row in report["homes"]:
        columns.setdefault(row["scenario"].split("/")[0], []).append(row["env_id"])
    boxes = {
        item: (28 + x * 414, 178 + y * 624)
        for y, group in enumerate(columns.values())
        for x, item in enumerate(group, start=1)
    }
    return image, boxes


def home_frame(home, view):
    import numpy as np

    image, boxes = home_sheet()
    left, top = boxes[home]
    top += 273 * ("head", "fixed").index(view)
    return np.asarray(image.crop((left, top, left + 360, top + 270)))


@lru_cache(maxsize=1)
def hybrid_bundle():
    import numpy as np

    with np.load(
        evaluation.BUNDLE / "hybrid_bundle.npz", allow_pickle=False
    ) as archive:
        return {channel: archive[channel] for channel in CHANNELS}


def hybrid_frame(channel, view, frame):
    import numpy as np

    if type(frame) is not int or not 0 <= frame < 12:
        raise ValueError("Unknown hybrid frame")
    pixels = hybrid_bundle()[channel][frame, ("head", "fixed").index(view)]
    if channel == "rgb":
        return pixels
    if channel == "depth_cm":
        ratio = np.clip(pixels / 300, 0, 1)
        return np.round(
            255 * np.stack((1 - ratio, 0.75 * (1 - ratio), ratio), axis=-1)
        ).astype("uint8")
    if channel == "instance":
        return np.stack(
            [(pixels.astype("uint16") * c) % 256 for c in (59, 131, 193)], axis=-1
        ).astype("uint8")
    return np.round(np.clip((pixels + 1) * 127.5, 0, 255)).astype("uint8")


class LiveSuite:
    def __init__(self):
        self.world = self.controller = None

    def close(self):
        if self.world is not None:
            self.world.close()
            self.world = self.controller = None

    def reset(self, data):
        from .expert import Expert
        from .multistep import MultiStep
        from .verify_multistep_v2b import Script

        selected = [
            row
            for row in evaluation.cases()
            if row["pillar"] == data.get("pillar")
            and row["id"] == data.get("id")
            and row["pillar"] in ("write", "homes")
        ]
        if not selected:
            raise ValueError("Unknown live episode")
        self.close()
        self.world, obs = evaluation.open_episode(selected[0])
        self.controller = (
            Script(self.world, "expert")
            if isinstance(self.world, MultiStep)
            else Expert(self.world.spec)
        )
        return self.response(obs)

    def step(self, data):
        from .multistep import MultiStep

        if self.world is None or self.world.ended:
            raise ValueError("Reset a live episode first")
        action = data.get("action")
        if action is None:
            action = (
                self.controller.action()
                if isinstance(self.world, MultiStep)
                else self.controller.action(self.world.audit)
            )
        obs, reward, _, _ = self.world.step(action)
        return self.response(obs, reward)

    def response(self, obs, reward=0):
        from .interactive_demo import jpeg

        return {
            "images": {view: jpeg(obs[view]) for view in ("head", "fixed")},
            "tick": self.world.audit["tick"],
            "instruction": obs.get("stage_instruction", obs.get("instruction", "")),
            "success": bool(reward),
            "ended": self.world.ended,
        }
