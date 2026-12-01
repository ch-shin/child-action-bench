"""Capture paired native Vulkan RGB and audit telemetry and verify geometry alignment."""

import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path

import numpy as np

from .catalog import PROJECT
from .environment import ChildPlay

SCENARIOS = ("floor/push", "floor/open", "highchair/lift", "highchair/reach")
VIEWS = ("head", "fixed")


def capture(out):
    demos = PROJECT / "benchmark_data/v2a/demos"
    hardware = subprocess.check_output(
        ["nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader"],
        text=True,
    ).strip()
    if "H200" not in hardware:
        raise RuntimeError(f"Expected H200 Vulkan capture, got {hardware}")
    log = out / "unreal.log"
    with ChildPlay(log=log, extra_flags=("-BenchVisibility",)) as world:
        for scenario in SCENARIOS:
            demo = min(
                (demos / scenario).glob("*/episode.json"),
                key=lambda p: int(p.parent.name),
            )
            episode = json.loads(demo.read_text())
            with np.load(demo.with_name("controls.npz")) as controls:
                actions = controls["action"]
            if (
                hashlib.sha256(actions.tobytes()).hexdigest()
                != episode["action_sha256"]
            ):
                raise ValueError(f"Invalid actions for {demo}")
            obs = world.reset(
                scenario, episode["seed"], "both", room="plain", finish="familiar"
            )
            states = [dict(world.audit)]
            frames = {view: [obs[view]] for view in VIEWS}
            for action in actions:
                obs, *_ = world.step(action)
                states.append(dict(world.audit))
                for view in VIEWS:
                    frames[view].append(obs[view])
            if (
                not world.audit["success"]
                or world.audit["tick"] != episode["terminal_tick"]
            ):
                raise RuntimeError(f"Frozen replay diverged for {scenario}")
            dest = out / scenario
            dest.mkdir(parents=True, exist_ok=True)
            (dest / "episode.json").write_text(
                json.dumps({"config": world.spec, "states": states})
            )
            np.savez_compressed(
                dest / "rgb.npz", **frames, tick=[s["tick"] for s in states]
            )
            print(
                f"{scenario} seed {episode['seed']}, {len(states)} frames", flush=True
            )
    renderer = [
        line.strip()
        for line in log.read_text(errors="replace").splitlines()
        if "LogVulkanRHI" in line and ("H200" in line or "Driver" in line)
    ]
    if not renderer:
        raise RuntimeError("Missing Vulkan device evidence")
    (out / "capture.json").write_text(
        json.dumps(
            {
                "hardware": hardware,
                "renderer": renderer,
                "slurm": {
                    key: os.environ[key]
                    for key in (
                        "SLURM_JOB_ID",
                        "SLURM_JOB_PARTITION",
                        "SLURM_JOB_NODELIST",
                    )
                },
                "log_sha256": hashlib.sha256(log.read_bytes()).hexdigest(),
            },
            indent=2,
        )
        + "\n"
    )


GROUPS = {"target": (2, 3), "foil": (4,), "hand_arm": (5,)}
PALETTE = np.array(
    [
        [27, 30, 43],
        [106, 123, 153],
        [24, 193, 207],
        [108, 233, 230],
        [239, 126, 52],
        [224, 72, 135],
        [144, 223, 91],
        [180, 155, 125],
    ],
    dtype=np.uint8,
)


def mask_metrics(prediction, reference):
    predicted_yx = np.column_stack(np.nonzero(prediction))
    reference_yx = np.column_stack(np.nonzero(reference))
    intersection = int(np.count_nonzero(prediction & reference))
    union = int(np.count_nonzero(prediction | reference))
    centroid_error = None
    if len(predicted_yx) and len(reference_yx):
        centroid_error = float(
            np.linalg.norm(predicted_yx.mean(0) - reference_yx.mean(0))
        )
    return {
        "iou": intersection / union if union else None,
        "centroid_error_px": centroid_error,
        "predicted_pixels": len(predicted_yx),
        "reference_pixels": len(reference_yx),
        "intersection_pixels": intersection,
        "union_pixels": union,
        "predicted_frame_fraction": len(predicted_yx) / prediction.size,
        "reference_frame_fraction": len(reference_yx) / reference.size,
    }


def reference_masks(annotation, width, height):
    from PIL import Image, ImageDraw

    labels = annotation["polygons"]
    if set(labels) != set(GROUPS):
        raise ValueError("Annotation must explicitly provide target, foil and hand_arm")
    for group, polygons in labels.items():
        canvas = Image.new("1", (width, height))
        pen = ImageDraw.Draw(canvas)
        for polygon in polygons:
            pen.polygon([tuple(point) for point in polygon], fill=1)
        for polygon in annotation.get("holes", {}).get(group, []):
            pen.polygon([tuple(point) for point in polygon], fill=0)
        yield group, np.asarray(canvas, dtype=bool)


def summarize(rows):
    summary = {}
    for group in GROUPS:
        metrics = [row["metrics"][group] for row in rows]
        errors = [
            m["centroid_error_px"]
            for m in metrics
            if m["centroid_error_px"] is not None
        ]
        union = sum(m["union_pixels"] for m in metrics)
        summary[group] = {
            "pooled_iou": sum(m["intersection_pixels"] for m in metrics) / union
            if union
            else None,
            "mean_centroid_error_px": float(np.mean(errors)) if errors else None,
            "max_centroid_error_px": max(errors, default=None),
            "centroid_pairs": len(errors),
            "reference_visible_views": sum(m["reference_pixels"] > 0 for m in metrics),
        }
    return summary


def draw_showcase(rows, output):
    import matplotlib
    from PIL import Image, ImageDraw, ImageFont

    width, height = rows[0]["rgb"].shape[1::-1]
    gutter, margin, row_label = 12, 16, 27
    columns = (
        "Unreal Vulkan RGB",
        "Metric depth (cm)",
        "Instance segmentation",
        "Surface normals + keypoints",
    )
    canvas = Image.new(
        "RGB",
        (
            2 * margin + 4 * width + 3 * gutter,
            2 * margin + 69 + len(rows) * (height + row_label + gutter),
        ),
        "#151c27",
    )
    pen = ImageDraw.Draw(canvas)
    regular = ImageFont.truetype("DejaVuSans.ttf", 16)
    small = ImageFont.truetype("DejaVuSans.ttf", 13)
    title = ImageFont.truetype("DejaVuSans-Bold.ttf", 22)
    pen.text((margin, margin), "ChildPlay geometry buffers", fill="white", font=title)
    for index, label in enumerate(columns):
        pen.text(
            (margin + index * (width + gutter), margin + 44),
            label,
            fill="#e6edf4",
            font=regular,
        )

    for index, row in enumerate(rows):
        top = margin + 69 + index * (height + row_label + gutter)
        pen.text((margin, top + 3), row["label"], fill="#b9cedd", font=regular)
        depth = row["depth"]
        turbo = matplotlib.colormaps["turbo"]
        color = turbo(np.clip(depth / 110, 0, 1), bytes=True)[..., :3]
        color[depth == 0] = 0
        rgb = Image.fromarray(row["rgb"])
        metric = Image.fromarray(color)
        depth_pen = ImageDraw.Draw(metric)
        bar_width = 110
        bar_left = width - bar_width - 8
        scale = turbo(np.linspace(0, 1, bar_width), bytes=True)[:, :3]
        metric.paste(
            Image.fromarray(np.broadcast_to(scale, (8, bar_width, 3))),
            (bar_left, height - 15),
        )
        depth_pen.text(
            (bar_left - 12, height - 20),
            "0",
            fill="white",
            font=small,
            stroke_width=1,
            stroke_fill="black",
        )
        depth_pen.text(
            (width - 55, height - 33),
            "110+",
            fill="white",
            font=small,
            stroke_width=1,
            stroke_fill="black",
        )

        # Retain consistent semantic colors and vary brightness by instance.
        palette = row["instance_colors"]
        seg = Image.fromarray(palette[row["instance"]])
        normal_rgb = ((row["normals"] + 1) * 127.5).clip(0, 255).astype(np.uint8)
        normal_rgb[depth == 0] = 0
        normals = Image.fromarray(normal_rgb)
        marker = ImageDraw.Draw(normals, "RGBA")
        points = {
            "target": "#56e2ff",
            "target_lid": "#b6fffb",
            "foil": "#ffab63",
            "palm": "#ff83c7",
            "tip": "#fff28b",
            "goal": "#a6f47b",
        }
        points = {
            name: color for name, color in points.items() if name in row["keypoints"]
        }
        marker.rounded_rectangle(
            (8, 8, 162, 34 + 16 * len(points)), radius=5, fill=(18, 24, 34, 225)
        )
        marker.text((15, 13), "Camera XYZ (cm)", fill="white", font=small)
        for line, (name, color) in enumerate(points.items()):
            keypoint = row["keypoints"][name]
            y_label = 32 + 16 * line
            marker.ellipse((15, y_label + 4, 20, y_label + 9), fill=color)
            coords = "  ".join(f"{coord:.0f}" for coord in keypoint["camera_cm"])
            marker.text((27, y_label), name.replace("_", " "), fill="white", font=small)
            marker.text((154, y_label), coords, fill="white", font=small, anchor="rt")
            if keypoint["pixel_xy"] is not None:
                x, y = np.asarray(keypoint["pixel_xy"]) - 0.5
                if 3 <= x < width - 3 and 3 <= y < height - 3:
                    bounds = (x - 4, y - 4, x + 4, y + 4)
                    if name == "goal":
                        marker.rectangle(bounds, outline=color)
                    else:
                        marker.ellipse(bounds, fill=color, outline="black")
        for column, panel in enumerate((rgb, metric, seg, normals)):
            canvas.paste(panel, (margin + column * (width + gutter), top + row_label))
    canvas.save(output)


def visibility_counts(spec, states, semantic):
    rows = []
    for i, state in enumerate(states):
        for j, view in enumerate(VIEWS):
            native = state[f"{view}_pixels"]
            labels = ((2, 3), (6,), (4,)) if len(native) == 3 else ((2, 3), (4,))
            names = (
                ("target", "goal", "foil") if len(native) == 3 else ("target", "foil")
            )
            for name, ids, (projected, visible) in zip(names, labels, native):
                count = int(np.isin(semantic[i, j], ids).sum())
                rows.append(
                    {
                        "step": state["step"],
                        "tick": state["tick"],
                        "view": view,
                        "group": name,
                        "native_projected_pixels": projected,
                        "native_visible_pixels": visible,
                        "export_visible_pixels": count,
                    }
                )
    return {"scenario": spec["scenario"], "seed": spec["seed"], "rows": rows}


def summarize_visibility(episodes):
    summary = {}
    for group in ("target", "foil", "goal"):
        rows = [
            row
            for episode in episodes
            for row in episode["rows"]
            if row["group"] == group
        ]
        native = sum(row["native_visible_pixels"] for row in rows)
        error = sum(
            abs(row["export_visible_pixels"] - row["native_visible_pixels"])
            for row in rows
        )
        summary[group] = {
            "view_frames": len(rows),
            "native_visible_pixels": native,
            "sum_absolute_count_error": error,
            "relative_absolute_count_error": error / native if native else None,
        }
    return summary


def verify(capture_dir, annotations_path, output):
    from .hybrid_export import (
        build_episode,
        read_live_episode,
        save_bundle,
        verify_frozen_replay,
    )

    truth = json.loads(annotations_path.read_text())
    evidence = json.loads((capture_dir / "capture.json").read_text())
    if (
        hashlib.sha256((capture_dir / "unreal.log").read_bytes()).hexdigest()
        != evidence["log_sha256"]
    ):
        raise ValueError("Vulkan log digest mismatch")
    if (
        "H200" not in evidence["hardware"]
        or not any(
            "LogVulkanRHI" in row and "H200" in row for row in evidence["renderer"]
        )
        or evidence["slurm"]["SLURM_JOB_PARTITION"] != "ailab"
    ):
        raise ValueError("Expected paired H200 Vulkan evidence from ailab")
    output.mkdir(parents=True, exist_ok=True)
    rows, panels, counts = [], [], []
    for scenario in SCENARIOS:
        source = capture_dir / scenario
        spec, states, rgb = read_live_episode(
            source / "episode.json", source / "rgb.npz", "native"
        )
        demo = PROJECT / "benchmark_data/v2a/demos" / scenario / str(spec["seed"])
        episode = json.loads((demo / "episode.json").read_text())
        with np.load(demo / "controls.npz") as frozen:
            verify_frozen_replay(
                episode, states, frozen["tick"], frozen["proprio"], frozen["state"]
            )
        _, policy, _ = build_episode(spec, states)
        counts.append(visibility_counts(spec, states, policy["semantic"]))
        sample = scenario == "highchair/reach"
        end = (
            len(states)
            if sample
            else 1 + max(ann["step"] for view in VIEWS for ann in truth[scenario][view])
        )
        graph, data, geometry = build_episode(
            spec,
            states[:end],
            rgb={view: rgb[view][:end] for view in VIEWS},
            resolution="native",
            provenance={
                "source": "H200 Vulkan live replay",
                "capture": evidence,
                "frozen_replay_verified": True,
                "audit_sha256": hashlib.sha256(
                    (source / "episode.json").read_bytes()
                ).hexdigest(),
            },
        )
        if sample:
            save_bundle(output / "sample_bundle", graph, data, geometry)
        semantic, instance = data["semantic"], data["instance"]
        depth, normals = data["depth_cm"], data["normals_camera"]
        for j, view in enumerate(VIEWS):
            for annotation in truth[scenario][view]:
                i = annotation["step"]
                image = rgb[view][i]
                digest = hashlib.sha256(image.tobytes()).hexdigest()
                if digest != annotation["rgb_sha256"]:
                    raise ValueError(
                        f"Annotation RGB digest mismatch for {scenario} {view}"
                    )
                metrics = {}
                for group, mask in reference_masks(
                    annotation, image.shape[1], image.shape[0]
                ):
                    metrics[group] = mask_metrics(
                        np.isin(semantic[i, j], GROUPS[group]), mask
                    )
                row = {
                    "scenario": scenario,
                    "seed": spec["seed"],
                    "view": view,
                    "step": i,
                    "tick": states[i]["tick"],
                    "rgb_sha256": digest,
                    "nonzero_depth_fraction": float(
                        np.count_nonzero(depth[i, j]) / depth[i, j].size
                    ),
                    "nonzero_semantic_fraction": float(
                        np.count_nonzero(semantic[i, j]) / semantic[i, j].size
                    ),
                    "metrics": metrics,
                }
                rows.append(row)
            # Showcase the last annotated decision for each camera.
            palette = np.zeros((256, 3), dtype=np.uint8)
            for index, info in graph["instances"].items():
                variation = 0.85 + (int(index) % 5) * 0.065
                palette[int(index)] = (PALETTE[info["class_id"]] * variation).clip(
                    0, 255
                )
            panels.append(
                {
                    "label": f"{scenario}   /   {view}   ·   seed {spec['seed']}   ·   step {i}",
                    "rgb": image,
                    "depth": depth[i, j],
                    "instance": instance[i, j],
                    "instance_colors": palette,
                    "normals": normals[i, j],
                    "keypoints": graph["frames"][i]["views"][view]["keypoints"],
                }
            )
    draw_showcase(panels, output / "hybrid_buffers_showcase.png")
    summary = summarize(rows)
    report = {
        "capture": evidence,
        "raw_capture_directory": str(capture_dir.resolve()),
        "frozen_replay_verified": True,
        "reference": "Manual polygons traced on native RGB, bound to raw RGB SHA-256",
        "native_resolution_hw": [288, 384],
        "policy_resolution_hw": [168, 224],
        "rgb_reference_frame_count": len(rows),
        "rgb_reference": rows,
        "rgb_reference_summary": summary,
        "depth_coverage_range": [
            min(row["nonzero_depth_fraction"] for row in rows),
            max(row["nonzero_depth_fraction"] for row in rows),
        ],
        "engine_reference": "BenchVisibility scene-depth comparison at policy grid, .12 cm tolerance",
        "engine_pixel_counts": counts,
        "engine_pixel_count_summary": summarize_visibility(counts),
    }
    (output / "alignment_report.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n"
    )
    print(json.dumps(summary, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="mode", required=True)
    recording = subcommands.add_parser("capture")
    recording.add_argument("directory", type=Path)
    comparison = subcommands.add_parser("verify")
    comparison.add_argument("directory", type=Path)
    comparison.add_argument("annotations", type=Path)
    comparison.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.mode == "capture":
        capture(args.directory)
    else:
        verify(args.directory, args.annotations, args.output)


if __name__ == "__main__":
    main()
