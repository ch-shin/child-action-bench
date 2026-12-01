"""Measure matched target visibility and render the locomotion review on H200."""

from contextlib import ExitStack
import os
import runpy
import subprocess

from imageio_ffmpeg import get_ffmpeg_exe
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .qualify import run, same_trajectory
from .qualify_core_v2a import ASSET_SPLITS, EXPECTED_BINARY, write_json
from .qualify_locomotion_v2b import (
    BASELINE,
    LOCOMOTION,
    OUT,
    PROJECT,
    REPLAYS,
    binary_sha,
    world,
)
from .sanity_v2a import vulkan_log_device

VIEWS = ("head", "fixed")
MOMENTS = ("Start", "Approach", "Contact", "Terminal")
CAPTURES = ("Head", "Fixed", "Body Review")
SHOWCASE_SEED = {"crawl": 64500, "walk": 64503}


def pixels(state):
    return {view: state[view + "_pixels"][0] for view in VIEWS}


def moments(states):
    approach = min(
        range(len(states)),
        key=lambda i: abs(states[i]["base"][0] - states[0]["base"][0] / 2),
    )
    contact = next(
        (
            i
            for i, state in enumerate(states)
            if state["contact_tick"] >= 0 or state["hits"] or state["grip"]
        ),
        None,
    )
    return (0, approach, contact, len(states) - 1)


def counts(rows, stage, view):
    values = [row[stage]["observations"][0]["pixels"][view][1] for row in rows]
    return dict(
        min=min(values),
        median=float(np.median(values)),
        max=max(values),
        below_36=sum(px < 36 for px in values),
        below_48=sum(px < 48 for px in values),
        start_zero=values.count(0),
        zero_observations=sum(
            point["pixels"][view][1] == 0
            for row in rows
            for point in row[stage]["observations"]
        ),
        observations=sum(len(row[stage]["observations"]) for row in rows),
    )


def sample(states):
    return dict(
        success=bool(states[-1]["success"]),
        observations=[dict(tick=s["tick"], pixels=pixels(s)) for s in states],
    )


def panel(name, policy, review):
    image = Image.new("RGB", (1152, 320), "#16232e")
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype("DejaVuSans.ttf", 16)
    for i, (label, frame) in enumerate(
        zip(CAPTURES, (policy["head"], policy["fixed"], review["fixed"]), strict=True)
    ):
        x = i * 384
        draw.text((x + 10, 6), f"{name}  |  {label}", font=font, fill="white")
        image.paste(Image.fromarray(frame), (x, 32))
    return image


def baseline_episode(sim, scenario, seed, expert_class):
    frames = [sim.reset(scenario, seed, "both", split="train")]
    states, actions = [dict(sim.audit)], []
    expert = expert_class(sim.spec)
    while not sim.ended:
        action = expert.action(sim.audit)
        frames.append(sim.step(action)[0])
        actions.append(action.tolist())
        states.append(dict(sim.audit))
    return states, actions, frames


def add_keymoments(sheet, row, label, states, policy, review):
    for col, (name, index) in enumerate(zip(MOMENTS, moments(states), strict=True)):
        x, y = col * 576, row * 160
        if index is None:
            ImageDraw.Draw(sheet).text(
                (x + 5, y + 3), f"{label} | no contact", fill="white"
            )
        else:
            strip = panel(f"{label} | {name}", policy[index], review[index])
            sheet.paste(strip.resize((576, 160), Image.Resampling.LANCZOS), (x, y))


def main():
    if binary_sha(BASELINE) != EXPECTED_BINARY:
        raise RuntimeError("Frozen Core v2a editor binary has changed")
    before_expert = runpy.run_path(str(BASELINE / "benchmark_v2/expert.py"))["Expert"]
    out_video = OUT / "locomotion_v2b_showcase.mp4"
    temporary = OUT / "runtime" / "locomotion_v2b_showcase.mp4"
    ffmpeg = get_ffmpeg_exe()
    command = [
        ffmpeg,
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1152x320",
        "-r",
        "10",
        "-i",
        "pipe:0",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(temporary),
    ]
    sheet = Image.new("RGB", (576 * len(MOMENTS), 320 * len(LOCOMOTION)), "#16232e")
    provenance = dict(
        job_id=os.environ["SLURM_JOB_ID"],
        attempt=os.environ.get("CHILD_VISUAL_ATTEMPT", "initial"),
        ffmpeg=ffmpeg,
        baseline_sha256=EXPECTED_BINARY,
        candidate_sha256=binary_sha(PROJECT),
    )
    report = dict(
        provenance=provenance,
        method="Native 224x168 depth-based target silhouette pixel counts [projected, visible]. "
        "Baseline start for all matched seeds and full rollout for the showcase seed. "
        "Candidate sampled at every policy observation.",
        pairs=[],
    )
    with ExitStack() as stack:

        def start(label, *, baseline=False, flags=()):
            return stack.enter_context(
                world(
                    f"{provenance['attempt']}-{label}",
                    baseline=baseline,
                    render=True,
                    flags=flags,
                )
            )

        # Baseline uses the then-current skeletal crawl/reach setting.
        before = start(
            "visual-before", baseline=True, flags=("-BenchVisibility", "-PlayCrawlRig")
        )
        before_body = start(
            "visual-before-body",
            baseline=True,
            flags=("-PlayBodyReview", "-PlayCrawlRig"),
        )
        after = start("visual-after", flags=("-BenchVisibility",))
        after_body = start("visual-after-body", flags=("-PlayBodyReview",))
        sims = (before, before_body, after, after_body)
        for sim in sims:
            sim.reset("crawl/reach", REPLAYS.start, "both", split="train")
        examples = {}
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            with encoder.stdin as stream:
                split = "train"
                for i, scenario in enumerate(LOCOMOTION):
                    seed = SHOWCASE_SEED[scenario.split("/")[0]]
                    old_states, old_actions, old_policy = baseline_episode(
                        before, scenario, seed, before_expert
                    )
                    states, actions, frames = run(
                        after, scenario, seed, camera="both", split=split
                    )
                    for row, label, sim, original, commands, policy in (
                        (
                            2 * i,
                            "before",
                            before_body,
                            old_states,
                            old_actions,
                            old_policy,
                        ),
                        (2 * i + 1, "after", after_body, states, actions, frames),
                    ):
                        replay, _, body = run(
                            sim,
                            scenario,
                            seed,
                            camera="fixed",
                            split=split,
                            actions=commands,
                        )
                        if not same_trajectory(original, replay):
                            raise RuntimeError(
                                f"{scenario}: {label} body replay diverged"
                            )
                        add_keymoments(
                            sheet, row, f"{scenario} {label}", original, policy, body
                        )
                    for index, (policy, review) in enumerate(
                        zip(frames, body, strict=True)
                    ):
                        frame = panel(scenario, policy, review).tobytes()
                        repeats = 7 if index in (0, len(frames) - 1) else 1
                        stream.write(frame * repeats)
                    if before.spec["asset"] != after.spec["asset"]:
                        raise RuntimeError(f"{scenario}: unmatched showcase target")
                    examples[scenario] = dict(
                        split=split,
                        seed=seed,
                        asset=after.spec["asset"],
                        before=sample(old_states),
                        after=sample(states),
                    )
                    print(scenario, "showcase captured", flush=True)
            if encoder.wait():
                raise RuntimeError("libx264 failed")
        provenance["devices"] = {
            sim.log.parent.name: vulkan_log_device(sim.log, "ailab") for sim in sims
        }
        sheet.save(OUT / "locomotion_keymoments.png")
        temporary.replace(out_video)
        for scenario in LOCOMOTION:
            rows = [examples[scenario]]
            for split in ASSET_SPLITS:
                for seed in REPLAYS:
                    if split == "train" and seed == examples[scenario]["seed"]:
                        continue
                    before.reset(scenario, seed, "both", split=split)
                    old_states = [dict(before.audit)]
                    states, _, _ = run(
                        after, scenario, seed, camera="both", split=split
                    )
                    if before.spec["asset"] != after.spec["asset"]:
                        raise RuntimeError(f"{scenario}: unmatched target")
                    rows.append(
                        dict(
                            split=split,
                            seed=seed,
                            asset=after.spec["asset"],
                            before=sample(old_states),
                            after=sample(states),
                        )
                    )
            rows.sort(
                key=lambda item: (ASSET_SPLITS.index(item["split"]), item["seed"])
            )
            summary = {
                stage: {view: counts(rows, stage, view) for view in VIEWS}
                for stage in ("before", "after")
            }
            report["pairs"].append(
                dict(scenario=scenario, starts=len(rows), visibility=summary, rows=rows)
            )
            write_json(OUT / "visibility_report.json", report)
            print(scenario, summary, flush=True)
    report["preferred_48_px_gate"] = all(
        stats["min"] >= 48
        for pair in report["pairs"]
        for stats in pair["visibility"]["after"].values()
    )
    report["zero_free_in_both_views"] = all(
        not stats["zero_observations"]
        for pair in report["pairs"]
        for stats in pair["visibility"]["after"].values()
    )
    report["passed"] = report["zero_free_in_both_views"] and all(
        stats["min"] >= 36
        for pair in report["pairs"]
        for stats in pair["visibility"]["after"].values()
    )
    write_json(OUT / "visibility_report.json", report)


if __name__ == "__main__":
    main()
