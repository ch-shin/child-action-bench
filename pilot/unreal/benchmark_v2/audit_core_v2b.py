"""Measure stationary start visibility and assemble the paired-view proof sheet."""

import json
import socket
from collections import Counter
from hashlib import file_digest

from PIL import Image, ImageDraw, ImageFont

from .catalog import SPLITS, eligible_categories
from .environment import ChildPlay
from .qualify_core_v2a import BINARY, MIN_SUCCESS, REPLAY_SEEDS, SEEDS, write_json
from .qualify_core_v2b import ASSET_SPLITS, NEW, SCENARIOS, V2A, fingerprint

MIN_PIXELS = 48
MIN_LUMA_GAP = 0.05
SEED = 64500


def overview(path, images):
    width, height = 384, 288
    margin, title, gap = 18, 37, 12
    card_width = 2 * width + gap
    card_height = title + height + 26
    sheet = Image.new(
        "RGB",
        (3 * margin + 2 * card_width, 2 * margin + 10 * card_height),
        "#141a20",
    )
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=20)
    small = ImageFont.load_default(size=15)
    for index, (scenario, (head, fixed)) in enumerate(images.items()):
        x = margin + (index % 2) * (card_width + margin)
        y = margin + (index // 2) * card_height
        draw.text((x, y), scenario.replace("_", " "), fill="#f4f6fa", font=font)
        for frame, view, offset in ((head, "head", 0), (fixed, "fixed", width + gap)):
            draw.text(
                (x + offset + width - 4, y + 12),
                view,
                fill="#aebbc9",
                font=small,
                anchor="ra",
            )
            sheet.paste(Image.fromarray(frame), (x + offset, y + title))
    sheet.save(path, optimize=True)


def visibility(output, label):
    inputs = fingerprint()
    images = {}
    rows = []
    log = output / "logs" / f"vulkan-{label}.log"
    with ChildPlay(
        log=log, extra_flags=("-BenchVisibility", "-BenchSurfaceContrast")
    ) as world:
        for scenario in NEW:
            sit, skill = scenario.split("/")
            proof_passed = False
            for split in ASSET_SPLITS:
                assets = [
                    f"{category}_{variant}"
                    for category in eligible_categories(sit, skill, split)
                    for variant in SPLITS[split]
                ]
                for asset in assets:
                    for slot in (0, 1):
                        obs = world.reset(
                            scenario, SEED, "both", split=split, asset=asset, slot=slot
                        )
                        views = {}
                        for view in ("head", "fixed"):
                            counts = world.audit[view + "_pixels"]
                            names = (
                                ["target", "goal", "foil"]
                                if skill in ("push", "place")
                                else ["target", "foil"]
                            )
                            values = dict(zip(names, counts))
                            info = {
                                name: dict(
                                    projected_pixels=projected, visible_pixels=visible
                                )
                                for name, (projected, visible) in values.items()
                            }
                            luma = world.audit.get(view + "_luma")
                            info["contrast"] = (
                                None
                                if luma is None
                                else dict(
                                    zip(
                                        (
                                            "target_median",
                                            "surface_median",
                                            "absolute_gap",
                                            "target_samples",
                                            "surface_samples",
                                        ),
                                        luma,
                                    )
                                )
                            )
                            info["passed"] = (
                                info["target"]["visible_pixels"] >= MIN_PIXELS
                                and (
                                    skill != "place"
                                    or info["goal"]["visible_pixels"] >= MIN_PIXELS
                                )
                                and luma is not None
                                and luma[2] >= MIN_LUMA_GAP
                            )
                            views[view] = info
                        row = dict(
                            scenario=scenario,
                            seed=SEED,
                            split=split,
                            asset=asset,
                            slot=slot,
                            views=views,
                        )
                        rows.append(row)
                        passed = all(view["passed"] for view in views.values())
                        if split == "dev" and (
                            scenario not in images or passed and not proof_passed
                        ):
                            images[scenario] = (obs["head"], obs["fixed"])
                            proof_passed = passed
                        if not passed:
                            print(
                                scenario,
                                split,
                                asset,
                                slot,
                                {
                                    view: (
                                        data["target"]["visible_pixels"],
                                        data.get("goal", {}).get("visible_pixels"),
                                        (data["contrast"] or {}).get("absolute_gap"),
                                    )
                                    for view, data in views.items()
                                },
                                flush=True,
                            )
            print(f"Audited {scenario}", flush=True)
    if fingerprint() != inputs:
        raise RuntimeError("Inputs changed during the visibility audit")
    gpu_lines = [
        line.strip()
        for line in log.read_text(errors="replace").splitlines()
        if "LogVulkanRHI" in line and "H200" in line
    ]
    if not gpu_lines:
        raise RuntimeError(f"No H200 Vulkan device in {log}")
    overview(output / "stationary_28_overview.png", images)
    write_json(
        output / "visibility_report.json",
        dict(
            inputs=inputs,
            job_id=label,
            host=socket.gethostname(),
            backend="Vulkan",
            device_log=gpu_lines,
            capture_size=[384, 288],
            visibility_size=[224, 168],
            minimum_target_and_place_goal_pixels=MIN_PIXELS,
            minimum_luma_gap=MIN_LUMA_GAP,
            rows=rows,
        ),
    )


def freeze(output, _label):
    inputs = fingerprint()
    split_reports = {
        split: json.loads((output / f"qualification_{split}.json").read_text())
        for split in ASSET_SPLITS
    }
    negatives = json.loads((output / "negative_controls.json").read_text())
    visual = json.loads((output / "visibility_report.json").read_text())
    if visual["inputs"] != inputs or any(
        report["binary_sha256"] != inputs[BINARY]
        for report in (*split_reports.values(), negatives)
    ):
        raise RuntimeError("Report fingerprints do not match current inputs")
    expert_gates = {
        scenario: {
            split: next(
                item for item in report["scenarios"] if item["scenario"] == scenario
            )
            for split, report in split_reports.items()
        }
        for scenario in SCENARIOS
    }
    visual_fails = Counter(
        row["scenario"]
        for row in visual["rows"]
        if not all(view["passed"] for view in row["views"].values())
    )
    expected_visual = {
        (scenario, split, f"{category}_{variant}", slot)
        for scenario in NEW
        for split in ASSET_SPLITS
        for category in eligible_categories(*scenario.split("/"), split)
        for variant in SPLITS[split]
        for slot in (0, 1)
    }
    actual_visual = [
        (row["scenario"], row["split"], row["asset"], row["slot"])
        for row in visual["rows"]
    ]
    if (
        len(actual_visual) != len(expected_visual)
        or set(actual_visual) != expected_visual
    ):
        raise RuntimeError("Visibility evidence does not cover the planned matrix")
    negative_fails = Counter(
        row["scenario"] for row in negatives["rows"] if row["success"]
    )
    checks = {}
    for scenario, by_split in expert_gates.items():
        checks[scenario] = dict(
            expert={split: row["expert_gate"] for split, row in by_split.items()},
            visibility_failures=visual_fails[scenario] if scenario in NEW else None,
            negative_false_positives=negative_fails[scenario],
        )
    qualified = [
        scenario
        for scenario, check in checks.items()
        if all(check["expert"].values())
        and not check["visibility_failures"]
        and not check["negative_false_positives"]
    ]
    status = "frozen" if len(qualified) == len(SCENARIOS) else "audit_incomplete"
    split_counts = {
        split: sum(item["expert_gate"] for item in report["scenarios"])
        for split, report in split_reports.items()
    }
    starts = sum(
        row["attempts"] for cases in expert_gates.values() for row in cases.values()
    )
    successes = sum(
        row["successes"] for cases in expert_gates.values() for row in cases.values()
    )
    replays = sum(
        row["replay_passes"]
        for cases in expert_gates.values()
        for row in cases.values()
    )
    new_count = sum(scenario in NEW for scenario in qualified)
    old_count = sum(scenario in V2A for scenario in qualified)
    views = [view for row in visual["rows"] for view in row["views"].values()]
    min_target = min(view["target"]["visible_pixels"] for view in views)
    min_goal = min(
        view["goal"]["visible_pixels"]
        for row in visual["rows"]
        if row["scenario"].endswith("/place")
        for view in row["views"].values()
    )
    min_gap = min(
        (view["contrast"]["absolute_gap"] if view["contrast"] else 0) for view in views
    )
    summary = [
        "# ChildPlay Stationary Core v2b",
        "",
        f"Status **{status.replace('_', ' ')}**. Qualified **{len(qualified)}/28** scenarios "
        f"({old_count}/8 inherited and {new_count}/20 added).",
        "",
        f"NullRHI recorded {successes:,}/{starts:,} expert successes and "
        f"{replays}/{len(REPLAY_SEEDS) * len(SCENARIOS) * len(ASSET_SPLITS)} matching action replays.",
        f"The negative controls recorded {negatives['false_positives']}/{negatives['checked']} false positives.",
        f"The H200 audit checked {len(actual_visual)} start configurations in both views "
        f"and found {sum(visual_fails.values())} configurations with a failed view.",
        f"The smallest measurements were {min_target} visible target pixels, "
        f"{min_goal} visible place receiver pixels, and a {min_gap:.3f} target–surface luma gap.",
        "",
        "The added scenarios use a steeper fixed view and darker surfaces where the audit "
        "found low contrast. The expert uses collision-hull contact points for specific scanned "
        "rattles and the held-out animal with failed bounding-box approaches.",
        "",
        "| Scenario | Train | Dev | Instance test | Category test | Vulkan start failures |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for scenario, cases in expert_gates.items():
        scores = [f"{cases[split]['successes']}/{len(SEEDS)}" for split in ASSET_SPLITS]
        visual_score = str(visual_fails[scenario]) if scenario in NEW else "Inherited"
        summary.append("| " + " | ".join((scenario, *scores, visual_score)) + " |")
    summary.extend(
        (
            "",
            f"Each split requires {MIN_SUCCESS}/{len(SEEDS)} expert successes and all five matching replays. "
            "The eight inherited scenarios use the frozen v2a eligible asset pairs.",
            "Visibility uses 224 × 168 depth masks and Rec. 709 luma from 384 × 288 RGB. "
            "The surface sample is limited to depth-verified support pixels near the visible target.",
            "",
            "[Paired views](stationary_28_overview.png) · [Visibility report](visibility_report.json) "
            "· [Negative controls](negative_controls.json)",
        )
    )
    (output / "summary.md").write_text("\n".join(summary) + "\n")
    evidence = {}
    for filename in (
        *(f"qualification_{split}.json" for split in ASSET_SPLITS),
        "negative_controls.json",
        "visibility_report.json",
        "stationary_28_overview.png",
        "summary.md",
    ):
        with (output / filename).open("rb") as stream:
            evidence[filename] = file_digest(stream, "sha256").hexdigest()
    write_json(
        output / "manifest.json",
        dict(
            release="ChildPlay Stationary Core v2b",
            status=status,
            binary_sha256=inputs[BINARY],
            sha256=inputs,
            evidence_sha256=evidence,
            scenarios=list(SCENARIOS),
            qualified_scenarios=qualified,
            split_expert_passes=split_counts,
            scenario_checks=checks,
            inherited_v2a_scenarios=list(V2A),
            new_scenarios=list(NEW),
        ),
    )
    if status != "frozen":
        raise SystemExit(f"Only {len(qualified)}/{len(SCENARIOS)} scenarios qualified")
