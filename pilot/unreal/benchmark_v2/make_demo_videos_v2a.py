"""Render and verify the Stationary Core v2a presentation suite."""

import argparse
from contextlib import nullcontext
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import os
from tempfile import TemporaryDirectory
from unittest.mock import patch

import imageio.v2 as imageio
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import learning
from . import run_efficiency_transfer_v2a as task8
from . import run_factorial_v2a as factorial
from . import run_web_dinov3_v2a as task9
from . import sanity_v2a as base
from .demonstrations import CONDITIONS
from .environment import ChildPlay

OUT = base.PROJECT / "results/demo_videos_v2a"
DEMOS = base.DATA / "demos"
REPO = base.PROJECT.parents[1]
FPS = 15
SIZE = (1920, 1080)
FILES = (
    "demo_01_task_demonstrations.mp4",
    "demo_02_visual_factorial_cells.mp4",
    "demo_03_learning_progression.mp4",
    "demo_04_encoder_comparison_bv_vs_dv3_vs_dv2.mp4",
    "demo_05_studio_vs_inscene_cue.mp4",
)
TITLES = (
    "The eight core tasks",
    "Same-tick visual factorial",
    "Learning with 5 to 100 demonstrations",
    "Three encoders, matched starts",
    "Changing the target cue",
)
MODE_LABELS = {
    "babyview": "BabyView DINOv3",
    "web-dinov3": "Web DINOv3",
    "web-dinov2": "Web DINOv2",
}
CHECK_FIELDS = (
    "success",
    "wrong_target",
    "decisions",
    "scenario",
    "reset",
    "policy_seed",
    "split",
    "room",
    "finish",
    "view",
    "mode",
    "budget",
    "asset",
    "foil",
    "target_slot",
    "action_head",
)
FONT_DIR = Path("/usr/share/fonts/dejavu")
if not FONT_DIR.is_dir():
    FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
if not FONT_DIR.is_dir():
    from matplotlib import get_data_path

    FONT_DIR = Path(get_data_path()) / "fonts/ttf"


def font(size, bold=False):
    return ImageFont.truetype(
        str(FONT_DIR / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")), size
    )


TITLE, SUBTITLE, PANEL, SMALL = font(47, True), font(27), font(27, True), font(21)
BG, HEADER, CARD, WHITE, MUTED = "#111922", "#182532", "#233342", "#f3f6fa", "#c8d5e2"


def relative(path):
    return str(path.relative_to(REPO))


def scenario_title(scenario):
    posture, skill = scenario.split("/")
    return f"{posture.title()} / {skill.title()}"


def receipt_for(policy):
    if isinstance(policy, task9.Policy):
        return policy.rollout, policy.receipt
    if policy.reused_rollout:
        return policy.historical.rollout, policy.historical.receipt
    return policy.rollout, policy.receipt


def paired_candidates(policies):
    """Join complete, independently verified policy populations by reset."""
    tables = []
    for policy in policies:
        rollout, receipt_path = receipt_for(policy)
        receipt = base.read(receipt_path)
        base.require(
            receipt["rollout_sha256"] == base.digest(rollout),
            f"Changed rollout: {rollout}",
        )
        base.require(
            receipt["checkpoint_sha256"] == base.digest(policy.checkpoint),
            f"Changed checkpoint: {policy.checkpoint}",
        )
        rows = base.jsonl(rollout)
        table = {row["reset"]: row for row in rows}
        base.require(
            len(table) == len(rows) == base.COUNT, f"Incomplete rollout: {rollout}"
        )
        tables.append(table)
    for reset, first in tables[0].items():
        rows = [table[reset] for table in tables]
        base.require(
            all(
                all(
                    row[k] == first[k]
                    for k in ("asset", "foil", "target_slot", "policy_seed")
                )
                and all(
                    row["start"][k] == first["start"][k]
                    for k in (*factorial.PHYSICAL, "frame_sha256")
                )
                for row in rows
            ),
            f"Unmatched saved start: {first['scenario']}/{reset}",
        )
        yield list(zip(policies, rows, strict=True))


def is_timeout(row):
    return not (row["success"] or row["wrong_target"])


def progression(scenario):
    candidates = []
    for seed in base.SEEDS:
        policies = [
            task8.Policy(scenario, "babyview", seed, budget)
            for budget in (5, 10, 25, 100)
        ]
        for candidate in paired_candidates(policies):
            early, few, middle, final = [row for _, row in candidate]
            if is_timeout(early) and is_timeout(few) and final["success"]:
                # A slower successful 25-demo policy gives verifiable progress.
                # Otherwise judge near-miss from the live native progress trace.
                delay = middle["decisions"] - final["decisions"]
                candidates.append(
                    (
                        (
                            bool(middle["success"] and delay >= 5),
                            bool(middle["success"]),
                            not middle["wrong_target"],
                            delay,
                        ),
                        candidate,
                    )
                )
    base.require(
        candidates, f"No matched early-failure/final-success progression for {scenario}"
    )
    return [
        candidate
        for _, candidate in sorted(candidates, key=lambda pair: pair[0], reverse=True)
    ]


def comparison(scenarios, budget, split):
    candidates = []
    for scenario in scenarios:
        for seed in base.SEEDS:
            policies = [
                task8.Policy(scenario, "babyview", seed, budget, split),
                task9.Policy(scenario, factorial.REFERENCE, seed, budget, split),
                task8.Policy(scenario, "web-dinov2", seed, budget, split),
            ]
            for candidate in paired_candidates(policies):
                babyview, web3, web2 = [row for _, row in candidate]
                if babyview["success"] and not (web3["success"] or web2["success"]):
                    candidates.append(
                        (
                            (
                                is_timeout(web3) + is_timeout(web2),
                                -babyview["decisions"],
                            ),
                            candidate,
                        )
                    )
    base.require(candidates, f"No three-way candidate for {split}/{budget}")
    return [
        candidate
        for _, candidate in sorted(candidates, key=lambda pair: pair[0], reverse=True)
    ]


def cue_recovery():
    candidates = []
    for scenario in ("highchair/lift", "highchair/reach"):
        for seed in base.SEEDS:
            policies = [
                task8.Policy(scenario, "babyview", seed, in_scene=scene)
                for scene in (False, True)
            ]
            for candidate in paired_candidates(policies):
                studio, scene = [row for _, row in candidate]
                if is_timeout(studio) and scene["success"]:
                    candidates.append(
                        ((scenario.endswith("/lift"), -scene["decisions"]), candidate)
                    )
    base.require(candidates, "No matched timeout-to-success in-scene cue episode")
    return [
        candidate
        for _, candidate in sorted(candidates, key=lambda pair: pair[0], reverse=True)
    ]


def frozen_capture(episode, room, finish):
    path = DEMOS / episode["scenario"] / str(episode["seed"]) / f"{room}-{finish}.npz"
    checksum = base.digest(path)
    base.require(
        checksum == episode["file_sha256"][path.name], f"Changed capture: {path}"
    )
    with np.load(path, allow_pickle=False) as archive:
        capture = dict(archive)
    return capture, {"path": relative(path), "sha256": checksum}


@dataclass
class Panel:
    title: str
    frames: list
    outcome: str
    cue: np.ndarray | None = None
    cue_label: str = ""


@dataclass
class Clip:
    subtitle: str
    rows: list
    provenance: dict
    ticks: np.ndarray | None = None

    @property
    def frame_count(self):
        return max(len(panel.frames) for row in self.rows for panel in row)


def expert_examples():
    manifest = base.read(DEMOS / "manifest.json")
    demos = []
    for scenario in base.SCENARIOS:
        episodes = manifest["scenarios"][scenario]["episodes"]
        episode = sorted(episodes, key=lambda e: e["n"])[len(episodes) // 2]
        base.require(episode["replay_verified"], f"Unverified expert: {scenario}")
        demos.append(episode)
    return demos


def expert_clip(episode, grid=False):
    scenario = episode["scenario"]
    conditions = CONDITIONS if grid else [("playroom", "familiar")]
    captures = [frozen_capture(episode, *cell) for cell in conditions]
    tick = captures[0][0]["tick"]
    root = DEMOS / scenario / str(episode["seed"])
    with np.load(root / "controls.npz", allow_pickle=False) as controls:
        base.require(
            len(tick) == episode["n"]
            and all(np.array_equal(tick, c["tick"]) for c, _ in captures)
            and np.array_equal(tick, controls["tick"])
            and sha256(controls["action"].tobytes()).hexdigest()
            == episode["action_sha256"],
            f"Unpaired expert frames or actions: {scenario}",
        )
    panels = [
        [
            Panel(
                f"{room.title()} / {finish.title()}" if grid else label,
                capture[view],
                "Success",
                capture["cue"][:, 28:196] if not grid and view == "head" else None,
                "Target cue",
            )
            for (room, finish), (capture, _) in zip(conditions, captures, strict=True)
        ]
        for view, label in (
            ("head", "Head (Child-View)"),
            ("fixed", "Fixed (Third-Person)"),
        )
    ]
    subtitle = f"{scenario_title(scenario)}  •  " + (
        "One trajectory, four room × finish conditions"
        if grid
        else "Playroom / Familiar"
    )
    provenance = dict(
        scenario=scenario,
        split="train",
        start_seed=episode["seed"],
        policy_seed=None,
        mode="expert",
        asset=episode["asset"],
        source="frozen_expert_capture",
        saved_replay_verified=True,
        captures=[ref for _, ref in captures],
        terminal_tick=episode["terminal_tick"],
        last_captured_tick=int(tick[-1]),
        outcome="Success",
        exact_same_ticks=True,
    )
    return Clip(
        subtitle,
        panels if grid else [[panel[0] for panel in panels]],
        provenance,
        tick if grid else None,
    )


class RecordingWorld(factorial.RecordingWorld):
    def reset(self, *args, **kwargs):
        observation = super().reset(*args, **kwargs)
        self.cue = observation["goal_rgb"].copy()
        self.progress = [self.audit["progress"]]
        return observation

    def step(self, action):
        result = super().step(action)
        self.progress.append(self.audit["progress"])
        return result


def record(world, features, policy, saved, folder):
    rollout, receipt = receipt_for(policy)
    draft = folder / "episode.jsonl"
    draft.unlink(missing_ok=True)
    cue_world = (
        task8.InSceneCueWorld(world, policy.scenario) if policy.in_scene else world
    )
    recorded = RecordingWorld(cue_world)
    encoder = features[policy.mode]
    cue_transform = (
        patch.object(learning, "cue_frame", lambda rgb: rgb)
        if policy.in_scene
        else nullcontext()
    )
    with (
        cue_transform,
        patch.object(
            learning,
            "evaluation_starts",
            return_value=[(saved["reset"], saved["asset"])],
        ),
    ):
        learning.evaluate(
            argparse.Namespace(
                model=policy.checkpoint,
                output=draft,
                device="cuda",
                eligibility=task8.eligibility_file(policy.split),
                count=1,
                split=policy.simulator_split,
                initial_frame=False,
                swap_cue=policy.swapped,
            ),
            features=task8.InSceneFeatures(encoder) if policy.in_scene else encoder,
            world=recorded,
        )
    (live,) = base.jsonl(draft)
    fields = [k for k in CHECK_FIELDS if live[k] != saved[k]]
    start_fields = [
        k
        for k in (*factorial.PHYSICAL, "cue_sha256", "frame_sha256")
        if live["start"][k] != saved["start"][k]
    ]
    if policy.in_scene and saved["cue_exemplar"] != cue_world.used[saved["reset"]]:
        start_fields.append("cue_exemplar")
    if fields or start_fields:
        raise ReplayMismatch(
            f"{policy.name} reset {saved['reset']}: fields {fields}, start {start_fields}"
        )
    status = (
        "Success"
        if live["success"]
        else ("Wrong target" if live["wrong_target"] else "Timeout")
    )
    base.require(
        status != "Timeout" or world.audit["timeout"], "Expected native timeout"
    )
    base.require(len(recorded.frames) == live["decisions"] + 1, "Missed live frames")
    provenance = dict(
        scenario=policy.scenario,
        split=policy.split,
        start_seed=saved["reset"],
        policy_seed=policy.seed,
        mode=policy.mode,
        budget=policy.budget,
        room=live["room"],
        finish=live["finish"],
        view=live["view"],
        asset=live["asset"],
        foil=live["foil"],
        target_slot=live["target_slot"],
        cue="in_scene" if policy.in_scene else "studio",
        checkpoint=relative(policy.checkpoint),
        saved_rollout=relative(rollout),
        integrity_receipt=relative(receipt),
        checkpoint_sha256=base.digest(policy.checkpoint),
        saved_rollout_sha256=base.digest(rollout),
        live_matches_saved=True,
        saved_outcome={k: saved[k] for k in ("success", "wrong_target", "decisions")},
        live_outcome={k: live[k] for k in ("success", "wrong_target", "decisions")},
        status=status,
        max_native_progress=max(recorded.progress),
        saved_initial_frame_sha256=saved["start"]["frame_sha256"],
        live_initial_frame_sha256=live["start"]["frame_sha256"],
        cue_sha256=live["start"]["cue_sha256"],
        saved_execution=saved["execution"],
    )
    if policy.in_scene:
        provenance["cue_exemplar"] = saved["cue_exemplar"]
    return Panel(
        MODE_LABELS[policy.mode], recorded.frames, status, recorded.cue
    ), provenance


class ReplayMismatch(RuntimeError):
    pass


def record_clip(world, features, candidates, folder, style, context):
    warmed = None
    for candidate in candidates[:8]:
        first, saved = candidate[0]
        scope = (first.scenario, first.split)
        if scope != warmed:
            task8.warm(world, first)
            warmed = scope
        try:
            recordings = [
                record(world, features, policy, row, folder)
                for policy, row in candidate
            ]
            panels, rows = map(list, zip(*recordings, strict=True))
            if len({row["live_initial_frame_sha256"] for row in rows}) != 1:
                raise ReplayMismatch(
                    "Live comparison panels differ at the matched start"
                )
        except ReplayMismatch as error:
            print(
                f"Trying next matched start after replay mismatch: {error}", flush=True
            )
            continue
        if style == "progression":
            for panel, title in zip(
                panels,
                (
                    "5 demos (Initial)",
                    "10 demos (Few)",
                    "25 demos (Mid)",
                    "100 demos (Final)",
                ),
                strict=True,
            ):
                panel.title = title
                panel.cue = None
            grid = [panels[:2], panels[2:]]
        elif style == "cue":
            for panel, label in zip(
                panels,
                ("Studio Thumbnail Cue", "In-Scene Target Crop Cue"),
                strict=True,
            ):
                panel.title = label
                panel.cue_label = "Policy cue"
            grid = [panels]
        else:
            for panel in panels:
                panel.cue = None
            grid = [panels]
        print(
            f"Verified {style}: {scope} reset={saved['reset']} policy seed={first.seed} "
            f"{[(p.outcome, r['max_native_progress']) for p, r in zip(panels, rows)]}",
            flush=True,
        )
        subtitle = (
            f"{scenario_title(first.scenario)}  •  {context}  •  Start {saved['reset']}"
        )
        return Clip(
            subtitle,
            grid,
            dict(
                scenario=first.scenario,
                split=first.split,
                start_seed=saved["reset"],
                policy_seed=first.seed,
                source="live_closed_loop",
                live_matches_saved=True,
                panels=rows,
            ),
        )
    raise RuntimeError(f"No outcome-matched live candidate for {style}: {context}")


def contain(frame, size):
    im = Image.fromarray(frame)
    width, height = size
    scale = min(width / im.width, height / im.height)
    return im.resize(
        (round(im.width * scale), round(im.height * scale)), Image.Resampling.LANCZOS
    )


def canvas_frame(number, clip, step):
    image = Image.new("RGB", SIZE, BG)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, SIZE[0], 125), fill=HEADER)
    draw.text((32, 16), TITLES[number], font=TITLE, fill=WHITE)
    draw.text((34, 78), clip.subtitle, font=SUBTITLE, fill=MUTED)
    grid = number == 1
    rows, columns = len(clip.rows), len(clip.rows[0])
    gap = 14
    w = {2: 584 if rows == 2 else 918, 3: 608, 4: 454}[columns]
    h = 448 if rows == 2 else 790
    left = (SIZE[0] - w * columns - gap * (columns - 1)) // 2
    top = 143 if rows == 2 else 157
    label_height = 47
    for row_index, row in enumerate(clip.rows):
        y = top + row_index * (h + gap)
        for col_index, panel in enumerate(row):
            x = left + col_index * (w + gap)
            draw.rectangle((x, y, x + w - 1, y + h - 1), fill=HEADER)
            draw.rectangle((x, y, x + w - 1, y + label_height), fill=CARD)
            index = min(step, len(panel.frames) - 1)
            terminal = step >= len(panel.frames) - (0 if number <= 1 else 1)
            scene = contain(panel.frames[index], (w, h - label_height))
            frame_x = x + (w - scene.width) // 2
            frame_y = y + label_height + (h - label_height - scene.height) // 2
            image.paste(scene, (frame_x, frame_y))
            label = panel.title
            if grid:
                label = f"{'Head' if row_index == 0 else 'Fixed'}  ·  {label}"
            draw.text((x + 13, y + 7), label, font=PANEL, fill=WHITE)
            if not grid:
                display_step = min(step, len(panel.frames)) if number == 0 else index
                draw.text(
                    (x + w - 14, y + 12),
                    f"Step {display_step:02d}",
                    anchor="rt",
                    font=SMALL,
                    fill=MUTED,
                )
            if terminal and not grid:
                badge_x, badge_y = frame_x + 14, frame_y + 14
                width = draw.textlength(panel.outcome, font=SMALL) + 30
                fill = {
                    "Success": "#065844",
                    "Timeout": "#793c17",
                    "Wrong target": "#832e43",
                }[panel.outcome]
                draw.rounded_rectangle(
                    (badge_x, badge_y, badge_x + width, badge_y + 40),
                    radius=9,
                    fill=fill,
                )
                draw.text(
                    (badge_x + 15, badge_y + 7), panel.outcome, font=SMALL, fill=WHITE
                )
            if panel.cue is not None:
                cue = contain(panel.cue, (124, 124))
                inset_x, inset_y = frame_x + scene.width - 174, frame_y + 12
                draw.rounded_rectangle(
                    (inset_x, inset_y, inset_x + 160, inset_y + 160),
                    radius=8,
                    fill=HEADER,
                )
                draw.text(
                    (inset_x + 80, inset_y + 5),
                    panel.cue_label,
                    anchor="mt",
                    font=SMALL,
                    fill=WHITE,
                )
                image.paste(cue, (inset_x + (160 - cue.width) // 2, inset_y + 29))
    if grid:
        tick = clip.ticks[min(step, len(clip.ticks) - 1)]
        footer = (
            f"Physics tick {tick}  •  Action step {min(step, clip.frame_count)}"
            if step < clip.frame_count
            else f"Success at tick {clip.provenance['terminal_tick']}  •  Last saved image at tick {tick}"
        )
        draw.text((SIZE[0] - 30, 82), footer, anchor="rt", font=SUBTITLE, fill=WHITE)
    elif rows == 1:
        footer = (
            "Verified expert replay  •  Final saved view held at success"
            if number == 0
            else "Policies start from the same reset  •  Each panel holds at its terminal decision"
        )
        draw.text((SIZE[0] // 2, 1000), footer, anchor="mt", font=SUBTITLE, fill=MUTED)
    return image


def render(number, clips):
    path = OUT / FILES[number]
    temp = path.with_suffix(".partial.mp4")
    count = 0
    preview = None
    records = []
    # Resolve the bundled encoder explicitly, independent of Della's system ffmpeg.
    os.environ["IMAGEIO_FFMPEG_EXE"] = imageio_ffmpeg.get_ffmpeg_exe()
    try:
        with imageio.get_writer(
            temp,
            fps=FPS,
            codec="libx264",
            pixelformat="yuv420p",
            macro_block_size=2,
            ffmpeg_params=[
                "-crf",
                "19",
                "-preset",
                "fast",
                "-threads",
                "4",
                "-movflags",
                "+faststart",
            ],
        ) as writer:
            for clip in clips:
                start = count
                for step in range(clip.frame_count):
                    writer.append_data(np.asarray(canvas_frame(number, clip, step)))
                    count += 1
                held = np.asarray(canvas_frame(number, clip, clip.frame_count))
                for _ in range(FPS):
                    writer.append_data(held)
                    count += 1
                if (
                    preview is None
                    or number == 0
                    and clip.provenance["scenario"] == "highchair/lift"
                ):
                    preview = count - 1
                records.append(
                    dict(clip.provenance, first_frame=start, last_frame=count - 1)
                )
        with imageio.get_reader(temp) as reader:
            meta = reader.get_meta_data()
            decoded = 0
            for frame in reader:
                base.require(
                    frame.shape == (SIZE[1], SIZE[0], 3),
                    f"Unexpected decoded dimensions for {path}",
                )
                if decoded == preview:
                    Image.fromarray(frame).load()
                decoded += 1
            base.require(
                decoded == count
                and meta["fps"] == FPS
                and meta["codec"] == "h264"
                and "yuv420p" in meta["pix_fmt"],
                f"Encoding verification failed: {path}",
            )
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
    return dict(
        file=path.name,
        title=TITLES[number],
        fps=FPS,
        resolution=list(SIZE),
        duration_seconds=count / FPS,
        frame_count=count,
        sha256=base.digest(path),
        preview_frame=preview,
        clips=records,
        **(
            {"live_matches_saved": all(c["live_matches_saved"] for c in records)}
            if number >= 2
            else {}
        ),
    )


def contact_sheet(videos):
    sheet = Image.new("RGB", (1480, 1400), BG)
    draw = ImageDraw.Draw(sheet)
    draw.text((24, 18), "ChildPlay Stationary Core v2a", font=TITLE, fill=WHITE)
    for index, video in enumerate(videos):
        x, y = 24 + (index % 2) * 728, 90 + (index // 2) * 428
        draw.text((x, y), video["title"], font=PANEL, fill=WHITE)
        with imageio.get_reader(OUT / video["file"]) as reader:
            frame = reader.get_data(video["preview_frame"])
            sheet.paste(contain(frame, (704, 396)), (x, y + 31))
    path = OUT / "demo_videos_preview.png"
    sheet.save(path)
    with Image.open(path) as saved:
        saved.load()


def live_specs():
    return [
        ("floor push progression", progression("floor/push")),
        ("highchair lift progression", progression("highchair/lift")),
        (
            "category transfer",
            comparison(("floor/push", "highchair/push"), 50, "category_test"),
        ),
        ("few demos", comparison(("floor/push", "highchair/reach"), 10, "novel_start")),
        ("cue recovery", cue_recovery()),
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("plan", "frozen", "live"))
    args = parser.parse_args()
    if args.stage == "plan":
        for name, candidates in live_specs():
            print(
                name,
                len(candidates),
                [
                    (
                        p.name,
                        r["reset"],
                        r["success"],
                        r["wrong_target"],
                        r["decisions"],
                    )
                    for p, r in candidates[0]
                ],
            )
        return
    OUT.mkdir(parents=True, exist_ok=True)
    partial_manifest = OUT / "frozen_videos.json"
    if args.stage == "frozen":
        episodes = expert_examples()
        videos = [
            render(0, [expert_clip(e) for e in episodes]),
            render(
                1,
                [
                    expert_clip(
                        next(e for e in episodes if e["scenario"] == "floor/push"),
                        grid=True,
                    )
                ],
            ),
        ]
        base.write_json(partial_manifest, videos)
        return
    evidence = factorial.gpu_execution()
    base.require(
        os.environ["CHILD_VULKAN_RENDER_FLAGS"]
        == task8.parity_evidence()["render_flags"],
        "Vulkan flags differ from verified H200 parity",
    )
    features = {mode: base.Features(mode, "cuda") for mode in MODE_LABELS}
    specs = live_specs()
    logfile = OUT / "runtime" / f"unreal-{os.environ['SLURM_JOB_ID']}.log"
    with (
        ChildPlay(render=True, log=logfile, timeout=300) as world,
        TemporaryDirectory(dir=OUT) as temp,
    ):
        folder = Path(temp)
        clips = [
            record_clip(world, features, candidates, folder, style, context)
            for (_, candidates), style, context in zip(
                specs,
                ("progression", "progression", "comparison", "comparison", "cue"),
                (
                    "BabyView DINOv3 / Novel start",
                    "BabyView DINOv3 / Novel start",
                    "Unseen object category / 50 demos",
                    "Novel start / 10 demos",
                    "BabyView DINOv3 / Novel start / 50 demos",
                ),
                strict=True,
            )
        ]
    evidence.update(base.simulator_evidence(logfile, True))
    videos = base.read(partial_manifest)
    for video in videos:
        base.require(
            base.digest(OUT / video["file"]) == video["sha256"],
            "Frozen MP4 changed since decoding",
        )
    videos += [render(2, clips[:2]), render(3, clips[2:4]), render(4, clips[4:])]
    contact_sheet(videos)
    base.write_json(
        OUT / "video_manifest.json",
        dict(
            release="ChildPlay Stationary Core v2a",
            videos=videos,
            live_execution=evidence,
            expert_capture_note="Frozen expert frames stop before the terminal action. The verified terminal result is displayed over the final saved view.",
            verified_parity=dict(
                path=relative(task8.PARITY), sha256=base.digest(task8.PARITY)
            ),
        ),
    )


if __name__ == "__main__":
    main()
