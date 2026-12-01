"""Capture the same crawl-to-reach commands with the two avatar rigs."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .capture import pair
from .catalog import PROJECT
from .environment import ChildPlay
from .qualify import run, same_trajectory


VIEWS = {
    "baseline": ["-PlayBodyReview"],
    "body": ["-PlayCrawlRig", "-PlayBodyReview", "-PlayMotionAudit"],
    "fixed": ["-PlayCrawlRig", "-PlayMotionAudit"],
}
EPISODE = PROJECT / "results/benchmark_v2/crawl_reach/episode.json"


def provenance():
    files = [PROJECT / "Binaries/Linux/libUnrealEditor-ChildReach.so", EPISODE]
    files.extend(sorted((PROJECT / "Content/PlayV2/Crawl").glob("*.uasset")))
    return {
        str(path.relative_to(PROJECT)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in files
    }


def capture(cache, episode):
    for name, flags in VIEWS.items():
        dest = cache / name
        dest.mkdir(parents=True, exist_ok=True)
        inputs = provenance()
        with ChildPlay(extra_flags=flags, log=dest / "unreal.log") as world:
            states, commands, frames = run(
                world,
                "crawl/reach",
                episode["config"]["seed"],
                camera="both",
                actions=episode["actions"],
            )
        if commands != episode["actions"]:
            raise RuntimeError(f"{name} ended before the saved command stream")
        (dest / "states.json").write_text(json.dumps(states))
        for i, frame in enumerate(frames):
            pair(frame).save(dest / f"{i:03}.png")
        (dest / "capture.json").write_text(json.dumps(inputs))


def max_distance(states, other, key):
    return max(
        float(np.linalg.norm(np.subtract(s[key], t[key])))
        for s, t in zip(states, other)
    )


def report(cache, episode):
    states = {
        name: json.loads((cache / name / "states.json").read_text()) for name in VIEWS
    }
    fixed, body, earlier = (states[name] for name in ("fixed", "body", "baseline"))
    inputs = json.loads((cache / "fixed/capture.json").read_text())
    if any(
        json.loads((cache / view / "capture.json").read_text()) != inputs
        for view in VIEWS
    ):
        raise ValueError("The three replays have different build inputs")
    if (
        hashlib.sha256(EPISODE.read_bytes()).hexdigest()
        != inputs[str(EPISODE.relative_to(PROJECT))]
    ):
        raise ValueError("The archived reference episode changed after capture")
    if any(len(s) != 1 + len(episode["actions"]) for s in states.values()):
        raise ValueError("Incomplete replay")
    if not same_trajectory(earlier, episode["states"]):
        raise ValueError("The baseline no longer reproduces the archived replay")
    if not same_trajectory(fixed, body) or any(
        a["crawl_rig"] != b["crawl_rig"] for a, b in zip(fixed, body)
    ):
        raise ValueError("Camera replays have different physics or body poses")
    events = [
        "step",
        "tick",
        "contact_tick",
        "hits",
        "success",
        "wrong_target",
        "dwell",
        "arrived",
        "timeout",
    ]
    matched = [
        key for key in events if all(a[key] == b[key] for a, b in zip(earlier, fixed))
    ]
    rigs = [s["crawl_rig"] for s in fixed]
    first = next(i for i, r in enumerate(rigs) if r["release"] > 0)
    raised = next(i for i, r in enumerate(rigs) if r["release"] == 1)
    seen = next(s for s in fixed if s["contact_tick"] >= 0)
    handoff = rigs[first : raised + 1]
    support = rigs[first : seen["step"] + 1]
    evidence = {
        "scenario": episode["config"]["scenario"],
        "asset": episode["config"]["asset"],
        "seed": episode["config"]["seed"],
        "commands": len(episode["actions"]),
        "archived_episode": str(EPISODE.relative_to(PROJECT)),
        "capture_inputs_sha256": inputs,
        "matched_events_at_every_decision": matched,
        "baseline_reproduces_archive": True,
        "pilot_body_and_fixed_replays_agree": True,
        "max_target_center_difference_cm": max_distance(fixed, earlier, "object"),
        "max_base_center_difference_cm": max_distance(fixed, earlier, "base"),
        "handoff_decisions": [first, raised],
        "left_planted_at_handoff_samples": all(r["left_planted"] for r in handoff),
        "left_planted_through_contact": all(r["left_planted"] for r in support),
        "max_palm_displacement_from_release_through_contact_cm": max(
            float(np.linalg.norm(np.subtract(r["left_palm"], support[0]["left_palm"])))
            for r in support
        ),
        "max_palm_displacement_from_first_handoff_sample_cm": max(
            float(np.linalg.norm(np.subtract(r["left_palm"], handoff[0]["left_palm"])))
            for r in handoff
        ),
        "max_palm_landmark_height_at_handoff_samples_cm": max(
            r["left_palm"][2] for r in handoff
        ),
        "max_thumb_marker_to_pad_cm": max(r["thumb_error_cm"] for r in rigs),
        "max_index_marker_to_pad_cm": max(r["index_error_cm"] for r in rigs),
        "first_contact_tick": seen["contact_tick"],
        "first_postcontact_observation_tick": seen["tick"],
        "contact_decision": seen["step"],
        "success": bool(fixed[-1]["success"]),
        "first_postcontact_index_skin_to_ring_cm": seen["crawl_rig"][
            "index_skin_target_cm"
        ],
        "index_skin_vertex_count": seen["crawl_rig"]["index_skin_vertices"],
        "distance_method": "Minimum distance from sampled skinned distal index vertices to rendered target triangles.",
        "sample_rate": "One sample per returned decision. Native contact events retain their physics tick.",
    }
    if "foot_clearance_cm" in rigs[0]:
        feet = np.asarray([r["foot_clearance_cm"] for r in rigs])
        knees = np.asarray([r["knee_flex_deg"] for r in rigs])
        evidence["minimum_sampled_foot_clearance_cm"] = feet.min(axis=0).tolist()
        evidence["knee_flexion_range_deg"] = [knees.min(axis=0).tolist(), knees.max(axis=0).tolist()]
        # This recorded crawl includes several full steps on each side. Catch
        # the locked-knee and below-floor mesh regressions seen in that replay.
        if feet.min() < -.2 or np.min(np.ptp(knees, axis=0)) < 10.:
            raise ValueError("Knee motion or rendered foot clearance failed on the reference crawl")
    return evidence, fixed


def compose(cache, output, evidence, states):
    ffmpeg = os.environ.get("FFMPEG") or shutil.which("ffmpeg")
    if not ffmpeg:
        from imageio_ffmpeg import get_ffmpeg_exe

        ffmpeg = get_ffmpeg_exe()
    font = ImageFont.truetype("DejaVuSans.ttf", 16)
    bold = ImageFont.truetype("DejaVuSans-Bold.ttf", 17)
    first, raised = evidence["handoff_decisions"]
    size = (768, 674)

    def page(i, replay):
        images = {}
        for view in VIEWS:
            with Image.open(cache / view / f"{i:03}.png") as im:
                images[view] = im.copy()
        sheet = Image.new("RGB", size, "#16212a")
        draw = ImageDraw.Draw(sheet)
        for view, crop_x, x, y, label in [
            ("baseline", 384, 0, 0, "Earlier avatar"),
            ("body", 384, 384, 0, "Unreal skeletal rig"),
            ("fixed", 0, 0, 316, "Head camera"),
            ("fixed", 384, 384, 316, "Fixed benchmark camera"),
        ]:
            sheet.paste(images[view].crop((crop_x, 0, crop_x + 384, 288)), (x, y + 28))
            draw.text((x + 10, y + 4), label, font=bold, fill="white")
        phase = (
            "Crawl"
            if i < first
            else (
                "Transfer onto left palm"
                if i <= raised
                else (
                    "Reaching for ring"
                    if states[i]["contact_tick"] < 0
                    else "Ring contact"
                )
            )
        )
        speed = "Half speed" if replay else "Real time"
        draw.text(
            (10, 645),
            f"{phase}    /    decision {i}    /    {speed}",
            font=font,
            fill="white",
        )
        return sheet

    ffargs = [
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
        f"{size[0]}x{size[1]}",
        "-r",
        "10",
        "-i",
        "pipe:0",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output / "crawl_to_reach.mp4"),
    ]
    with subprocess.Popen(ffargs, stdin=subprocess.PIPE) as enc:
        for i in range(len(states)):
            enc.stdin.write(page(i, False).tobytes())
        for i in range(max(0, first - 3), len(states)):
            frame = page(i, True).tobytes()
            for _ in range(12 if i == len(states) - 1 else 2):
                enc.stdin.write(frame)
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("ffmpeg failed")

    # Keep both close views at the exact same three decisions for still inspection.
    picks = [max(0, first - 4), first, evidence["contact_decision"]]
    sheet = Image.new("RGB", (768, 3 * 324), "#16212a")
    draw = ImageDraw.Draw(sheet)
    for row, (i, label) in enumerate(
        zip(picks, ["Approach", "Weight transfer", "Ring contact"])
    ):
        tile = page(i, False)
        sheet.paste(tile.crop((0, 28, 768, 316)), (0, row * 324 + 36))
        draw.text(
            (10, row * 324 + 8),
            f"Earlier avatar   ·   {label} ({i})",
            font=font,
        )
        draw.text((394, row * 324 + 8), "Unreal skeletal rig", font=bold)
    sheet.save(output / "transition.jpg", quality=94)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=PROJECT / "Saved/crawl_rig")
    parser.add_argument(
        "--output", type=Path, default=PROJECT / "results/crawl_rig_pilot"
    )
    parser.add_argument(
        "--from-captures",
        action="store_true",
        help="Assemble existing native frames and logs",
    )
    args = parser.parse_args()
    episode = json.loads(EPISODE.read_text())
    if not args.from_captures:
        capture(args.cache, episode)
    evidence, states = report(args.cache, episode)
    args.output.mkdir(exist_ok=True, parents=True)
    compose(args.cache, args.output, evidence, states)
    (args.output / "audit.json").write_text(json.dumps(evidence, indent=2) + "\n")


if __name__ == "__main__":
    main()
