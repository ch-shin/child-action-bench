"""Assemble the Stationary Core v2a figures, metrics and final report."""

import argparse
from hashlib import file_digest
import json
import os
from pathlib import Path
import re
import subprocess

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from matplotlib.lines import Line2D
import numpy as np
from PIL import Image

from . import run_web_dinov3_v2a as task9

PROJECT = Path(__file__).resolve().parents[1]
RESULTS = PROJECT / "results"
OUT = RESULTS / "core_v2a_report"
VIDEOS = RESULTS / "demo_videos_v2a"
REFERENCE = "playroom/familiar/head"
MODES = ("state", "babyview", "web-dinov3", "web-dinov2", "random", "rgb", "blind")
LABELS = dict(
    zip(
        MODES,
        (
            "State",
            "BabyView DINOv3",
            "Web DINOv3",
            "Web DINOv2",
            "Random DINOv3",
            "Raw RGB",
            "Blind",
        ),
        strict=True,
    )
)
COLORS = dict(
    zip(
        MODES,
        ("#1B7F5A", "#0072B2", "#D55E00", "#E69F00", "#7B61FF", "#B6538C", "#7A7A7A"),
        strict=True,
    )
)
MARKERS = dict(zip(MODES, ("s", "o", "D", "^", "v", "P", "X"), strict=True))
SCENARIOS = task9.base.SCENARIOS
CELLS = tuple(
    f"{room}/{finish}/{view}"
    for view in ("head", "fixed")
    for room in ("plain", "playroom")
    for finish in ("neutral", "familiar")
)
FACTORS = ("Camera", "Finish", "Room")
GROUPS = ("overall", "cue_matching", "cue_free")
GROUP_LABELS = ("Overall", "Cue matching · reach and lift", "Cue free · push and open")
BUDGETS = (5, 10, 25, 50, 100)
SPLITS = ("novel_start", "instance_test", "category_test", "layout_test")
BV3, BV2, W3R = "babyview - web-dinov3", "babyview - web-dinov2", "web-dinov3 - random"
FIGURES = (
    "fig1_factorial_and_interactions.png",
    "fig2_sample_efficiency_curves.png",
    "fig3_heldout_transfer.png",
    "fig4_cue_grounding_mechanism.png",
    "fig5_cell_skill_heatmap.png",
)
SOURCES = {
    "factorial": "factorial_v2a/paired_analysis.json",
    "efficiency": "efficiency_transfer_v2a/efficiency_analysis.json",
    "transfer": "efficiency_transfer_v2a/transfer_analysis.json",
    "probes": "efficiency_transfer_v2a/representation_probes.json",
    "ablation": "efficiency_transfer_v2a/in_scene_cue_ablation.json",
    "web": "web_dinov3_v2a/paired_analysis.json",
    "web_probes": "web_dinov3_v2a/representation_probes_web_dinov3.json",
    "task8_status": "efficiency_transfer_v2a/finish_status.json",
    "task9_status": "web_dinov3_v2a/finish_status.json",
    "reset": "reset_audit_v2/report.json",
    "visual_before": "motion_visibility_audit/report.json",
    "visual": "visual_fix_v2a/visibility_report.json",
    "determinism": "visual_fix_v2a/determinism_check.json",
    "freeze": "core_v2a_freeze/manifest.json",
    "sanity": "sanity_v2a/report.json",
    "cuefix": "sanity_v2a_cuefix/report.json",
    "review": "benchmark_v2/annotation_review.json",
    "cost": "benchmark_v1/cloud_cost.json",
    "jobs7": "factorial_v2a/slurm_submissions.json",
    "jobs8": "efficiency_transfer_v2a/slurm_submissions.json",
    "jobs9": "web_dinov3_v2a/slurm_submissions.json",
    "parity": "sanity_v2a/work/vulkan-parity-ailab.json",
    "demos": "../benchmark_data/v2a/demos/manifest.json",
}


def read(path):
    return json.loads(path.read_text())


def checksum(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def relative(path):
    return os.path.relpath(path, OUT)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def json_write(path, value):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")
    temp.replace(path)


def effect(stat, interval="paired_interval"):
    return {"estimate": stat["estimate"], "ci95": stat[interval]}


def rates(source, web):
    return {
        **{
            mode: {
                "success": {
                    "estimate": stat["success_rate"],
                    "ci95": stat["success_interval"],
                },
                "wrong_target": {"estimate": stat["wrong_target_rate"], "ci95": None},
                "rollouts": stat["rollouts"],
                "visual_cells": stat["visual_cells"],
            }
            for mode, stat in source.items()
        },
        "web-dinov3": {
            metric: web[metric]["modes"]["web-dinov3"]
            for metric in ("success", "wrong_target")
        },
    }


def factorial_metrics(data):
    old, web = data["factorial"], data["web"]["7A"]
    groups = {}
    for name, source in old["rates"].items():
        target = web["groups"]["overall" if name == "macro" else name]
        comparisons = {
            key: {
                "pooled": effect(values[name]["pooled"]),
                "cells": {
                    cell: effect(stat) for cell, stat in values[name]["by_cell"].items()
                },
                "interactions": {
                    factor: effect(stat["marginal"])
                    for factor, stat in values[name]["interactions"].items()
                },
            }
            for key, values in old["contrasts"].items()
        }
        groups[name] = {
            "pooled": rates(source["pooled"], target["pooled"]),
            "cells": {
                cell: rates(source["by_cell"][cell], target["cells"][cell])
                for cell in CELLS
            },
            "pairwise_success": comparisons,
            "task9_paired": target,
        }
    return {
        "groups": groups,
        "protocol": old["protocol"],
        "bootstrap": {"task7": old["bootstrap"], "task9": data["web"]["bootstrap"]},
        "scope": "Four encoders cross all eight cells. RGB covers two playroom/familiar camera cells. State and Blind are camera-independent controls.",
    }


def web_subgroup_draws(data):
    """Restore the published Task 9 resampling design for the two cue subgroups."""
    receipts = {}
    subsets = {
        "cue_matching": [sc for sc in SCENARIOS if sc.endswith(("/reach", "/lift"))],
        "cue_free": [sc for sc in SCENARIOS if sc.endswith(("/push", "/open"))],
    }
    conditions = {(budget, "novel_start") for budget in BUDGETS} | {
        (50, split) for split in SPLITS
    }
    for budget, split in sorted(conditions):
        for sc in SCENARIOS:
            for seed in task9.base.SEEDS:
                policy = task9.Policy(sc, task9.REF, seed, budget, split)
                receipt = read(policy.receipt)
                require(
                    checksum(policy.rollout) == receipt["rollout_sha256"],
                    f"Changed {policy.rollout}",
                )
                rows = task9.base.jsonl(policy.rollout)
                require(
                    len(rows) == task9.base.COUNT
                    and all(row["policy_seed"] == seed for row in rows),
                    f"Incomplete {policy.rollout}",
                )
                receipts[policy] = rows
    analysis = task9.RolloutAnalysis(receipts)

    def aggregate(scenarios, budget, split):
        return np.mean(
            [
                analysis.get(sc, "web-dinov3", task9.REF, budget, split, False)
                for sc in scenarios
            ],
            axis=0,
        )

    overall = aggregate(SCENARIOS, 10, "novel_start")
    frozen = data["web"]["8A"]["groups"]["overall"]["budgets"]["10"]["success"][
        "modes"
    ]["web-dinov3"]
    require(
        np.allclose(
            task9.describe_rollouts({"web-dinov3": overall})["success"]["modes"][
                "web-dinov3"
            ]["ci95"],
            frozen["ci95"],
        ),
        "Task 9 resampling does not reproduce frozen intervals",
    )
    span = np.log(BUDGETS)
    widths = np.diff(span) / (span[-1] - span[0])
    trapezoid = np.r_[widths[0], widths[:-1] + widths[1:], widths[-1]] / 2
    result = {}
    for name, scenarios in subsets.items():
        draws = {
            (budget, split): aggregate(scenarios, budget, split)
            for budget, split in conditions
        }
        auc = (
            np.stack([draws[budget, "novel_start"][:, 0] for budget in BUDGETS], axis=1)
            @ trapezoid
        )

        def stats(budget, split):
            desc = task9.describe_rollouts({"web-dinov3": draws[budget, split]})
            return {
                metric: value["modes"]["web-dinov3"] for metric, value in desc.items()
            }

        result[name] = {
            "budgets": {
                str(budget): stats(budget, "novel_start") for budget in BUDGETS
            },
            "auc": task9.describe({"web-dinov3": auc})["modes"]["web-dinov3"],
            "splits": {split: stats(50, split) for split in SPLITS},
        }
    return result


def efficiency_metrics(data, subgroups):
    old, web = data["efficiency"], data["web"]["8A"]
    groups = {}
    for name, source in old["groups"].items():
        target = web["groups"].get(name)
        if target is not None:
            budgets = {
                budget: {
                    metric: value["modes"]["web-dinov3"]
                    for metric, value in desc.items()
                }
                for budget, desc in target["budgets"].items()
            }
            auc = target["normalized_log_budget_auc"]["modes"]["web-dinov3"]
        else:
            budgets, auc = (subgroups[name][k] for k in ("budgets", "auc"))
        groups[name] = {
            "modes": {
                **source["modes"],
                "web-dinov3": {"budgets": budgets, "log_budget_auc": auc},
            },
            "task8_contrasts": {
                k: source[k] for k in ("budget_contrasts", "auc_contrasts")
            },
            "task9_paired": target,
        }
    return {
        "groups": groups,
        "budgets": old["budgets"],
        "split": old["split"],
        "nested_all_budgets": old["nested_all_budgets"],
        "budget_50_reused": old["budget_50_reused"],
        "auc_definition": web["auc"],
        "bootstrap": old["bootstrap"],
    }


def transfer_metrics(data, subgroups):
    old, web = data["transfer"], data["web"]["8B"]
    groups = {}
    for name, source in old["groups"].items():
        target = {split: web[split][name] for split in SPLITS if name in web[split]}
        web_mode = (
            {
                split: {
                    metric: value["modes"]["web-dinov3"]
                    for metric, value in desc.items()
                }
                for split, desc in target.items()
            }
            if target
            else subgroups[name]["splits"]
        )
        groups[name] = {
            "modes": {**source["modes"], "web-dinov3": web_mode},
            "task8_contrasts": {
                k: source[k] for k in ("drop_contrasts", "success_contrasts")
            },
            "task9_paired": target or None,
        }
    return {
        "groups": groups,
        "splits": old["splits"],
        "budget": old["budget"],
        "bootstrap": old["bootstrap"],
        "transfer_drop": old["transfer_drop"],
        "transfer_retention": old["transfer_retention"],
    }


def probe_metrics(data):
    old, web = data["probes"], data["web_probes"]
    sets = {**web["cells"], "full_reference": web["full_reference"]}
    old_sets = {**old["cells"], "full_reference": old["full_reference"]}
    groups = {}
    use_modes = ("babyview", "web-dinov3", "web-dinov2", "random", "rgb")
    for name, target in sets.items():
        source = old_sets[name]
        joined = {**source["modes"], **target["modes"]}
        extended = task9.localization_intervals(
            {"modes": joined}, [m for m in use_modes if m in joined]
        )
        published = target["paired_bootstrap"]
        for cue, metrics in extended["overall"].items():
            for metric, stats in metrics.items():
                original = published["localization"]["overall"][cue][metric]["modes"]
                require(
                    all(
                        stats["modes"][mode] == value
                        for mode, value in original.items()
                    ),
                    f"Offline aggregate changed for {name}/{cue}/{metric}",
                )
        groups[name] = {
            "cached_demonstrations": sum(
                map(len, target["cached_episode_ids"].values())
            ),
            "localization": extended,
            "ridge": published["ridge"],
            "rgb_ridge": (
                {k: joined["rgb"]["ridge"][k] for k in ("macro", "per_scenario")}
                if "rgb" in joined
                else None
            ),
        }
    return {
        "groups": groups,
        "protocol": web["protocol"],
        "bootstrap": web["bootstrap"],
        "unavailable": {
            "state": "Offline probe requires a visual feature grid.",
            "blind": "Offline probe requires a visual feature grid.",
        },
    }


def ablation_metrics(data):
    old, web = data["ablation"], data["web"]["8D"]
    groups = {}
    for name, target in web["groups"].items():
        values = {}
        for split, conditions in target["splits"].items():
            values[split] = {
                "conditions": conditions,
                "task8": old["splits"][split]["groups"].get(name),
            }
        groups[name] = {
            "splits": values,
            "cue_swing_swap_minus_novel": target["cue_swing_swap_minus_novel"],
        }
    reference = data["transfer"]["groups"]["cue_matching"]["modes"]
    baseline = groups["overall"]["splits"]["novel_start"]
    baseline["additional_studio_reference"] = {
        mode: {
            k: reference[mode]["novel_start"][k] for k in ("success", "wrong_target")
        }
        for mode in ("state", "rgb", "blind")
    }
    return {
        "groups": groups,
        "protocol": old["protocol"],
        "cell": old["cell"],
        "budget": old["budget"],
        "bootstrap": {"task8": old["bootstrap"], "task9": data["web"]["bootstrap"]},
        "scope": "Three in-scene encoders. Random has both studio controls. State, RGB and Blind have reused novel-start reference rates; they have no full in-scene comparison.",
    }


def counts(data):
    a = data["factorial"]["integrity"]
    b = data["task8_status"]
    c = data["task9_status"]
    n = data["web"]["protocol"]["starts_per_policy"]
    require(
        b["complete"] and c["complete"] and b["scope"] == "full",
        "Frozen studies incomplete",
    )
    result = {
        "7A_six_modes": a["rollouts_total"],
        "8A_six_modes_including_reuse": b["efficiency"] * n,
        "8B_six_modes_heldout_splits": b["transfer"] * n,
        "8A_reference_reused_from_7A": b["efficiency"] // len(BUDGETS) * n,
        "8D_six_mode_study_additional_in_scene": b["ablation_rollout_shards"] * n,
        "web_dinov3_all_new_closed_loop": c["verified_rollouts"],
    }
    result["headline_reporting_count"] = sum(
        result[k]
        for k in (
            "7A_six_modes",
            "8A_six_modes_including_reuse",
            "8B_six_modes_heldout_splits",
            "web_dinov3_all_new_closed_loop",
        )
    )
    return result


def metrics(data):
    subgroups = web_subgroup_draws(data)
    return {
        "release": "ChildPlay Stationary Core v2a",
        "mode_labels": LABELS,
        "units": "Rates and differences are fractions. CIs are percentile 95% intervals.",
        "sources": {
            key: {"path": relative(RESULTS / path), "sha256": checksum(RESULTS / path)}
            for key, path in SOURCES.items()
        },
        "derivations": {
            "web_dinov3_cue_subgroups": "Task 9 crossed policy-seed and within-scenario reset bootstrap, using SHA-256-verified frozen rollout JSONLs. Aggregate reach/lift and push/open with equal scenario weights.",
            "rgb_localization_intervals": "Task 9 paired-query bootstrap applied to the frozen Task 8 RGB per-episode scores, stratified by scenario.",
        },
        "rollout_accounting": counts(data),
        "7A": factorial_metrics(data),
        "8A": efficiency_metrics(data, subgroups),
        "8B": transfer_metrics(data, subgroups),
        "8C": probe_metrics(data),
        "8D": ablation_metrics(data),
    }


def interval_text(stat, *, signed=False, decimals=2):
    pattern = f"{{:{'+' if signed else ''}.{decimals}f}}"
    point = pattern.format(stat["estimate"] * 100)
    low, high = (pattern.format(value * 100) for value in stat["ci95"])
    return f"{point} [{low}, {high}]".replace("-", "−")


def percent(stat, decimals=1):
    return f"{stat['estimate'] * 100:.{decimals}f}%"


def yerr(stats):
    points = np.array([s["estimate"] for s in stats]) * 100
    ends = np.array([s["ci95"] for s in stats]).T * 100
    return points, np.maximum(0, np.array([points - ends[0], ends[1] - points]))


def dots(ax, x, stats, mode, **kwargs):
    points, error = yerr(stats)
    ax.errorbar(
        x,
        points,
        yerr=error,
        fmt=MARKERS[mode],
        color=COLORS[mode],
        markersize=4.7,
        elinewidth=1.15,
        capsize=2,
        **kwargs,
    )


def rule(ax, axis="y"):
    ax.grid(axis=axis, color="#E3E8EE", linewidth=0.75)
    ax.set_axisbelow(True)
    for edge in ("top", "right"):
        ax.spines[edge].set_visible(False)


def heading(fig, title, subtitle):
    fig.text(0.055, 0.955, title, fontsize=18, weight="bold", color="#162839")
    fig.text(0.055, 0.905, subtitle, fontsize=11, color="#425469")


def legend(fig, modes=MODES, y=0.05):
    handles = [
        Line2D(
            [], [], label=LABELS[m], color=COLORS[m], marker=MARKERS[m], markersize=5
        )
        for m in modes
    ]
    fig.legend(
        handles=handles,
        loc="center",
        bbox_to_anchor=(0.5, y),
        ncol=len(modes),
        frameon=False,
        handlelength=1.4,
        columnspacing=1.1,
    )


def save(fig, index):
    path = OUT / FIGURES[index]
    draft = path.with_suffix(".partial.png")
    fig.savefig(draft, dpi=300, facecolor="white")
    plt.close(fig)
    with Image.open(draft) as image:
        image.load()
        require(
            all(abs(dpi - 300) < 0.1 for dpi in image.info["dpi"]),
            f"Incorrect DPI: {path}",
        )
    draft.replace(path)


def figure1(m):
    fig = plt.figure(figsize=(13.5, 8.4))
    heading(
        fig,
        "Visual factorial and encoder interactions",
        "7A  ·  50 demonstrations per policy  ·  Native success on novel starts",
    )
    layout = fig.add_gridspec(
        2,
        5,
        left=0.07,
        right=0.97,
        top=0.808,
        bottom=0.158,
        hspace=0.52,
        wspace=0.15,
        height_ratios=(1.4, 1),
    )
    fig.text(
        0.07, 0.85, "A   Success by skill and visual cell", weight="bold", fontsize=12
    )
    for i, skill in enumerate(("reach", "lift", "push", "open", "macro")):
        ax = fig.add_subplot(layout[0, i])
        group = m["7A"]["groups"][skill]
        for mode in MODES:
            if mode in ("state", "blind"):
                stat = group["pooled"][mode]["success"]
                ax.axhline(
                    stat["estimate"] * 100,
                    color=COLORS[mode],
                    lw=1.15,
                    ls=":" if mode == "blind" else "--",
                )
                ax.axhspan(
                    *(v * 100 for v in stat["ci95"]),
                    color=COLORS[mode],
                    alpha=0.085,
                    lw=0,
                )
                continue
            indexed = [
                (j, group["cells"][cell][mode]["success"])
                for j, cell in enumerate(CELLS)
                if mode in group["cells"][cell]
            ]
            dots(
                ax,
                np.array([x for x, _ in indexed]) + (MODES.index(mode) - 3) * 0.115,
                [stat for _, stat in indexed],
                mode,
            )
        ax.set_title(skill.title(), fontsize=11, weight="bold")
        ax.set(
            xlim=(-0.5, 7.5),
            ylim=(-3, 105),
            xticks=range(8),
            xticklabels=list("12345678"),
        )
        ax.axvline(3.5, color="#c0c8cf", linewidth=0.8)
        if not i:
            ax.set_ylabel("Success (%)")
        else:
            ax.tick_params(labelleft=False)
        rule(ax)
    ax = fig.add_subplot(layout[1, :])
    bounds = ax.get_position()
    ax.set_position([0.128, bounds.y0, bounds.x1 - 0.128, bounds.height])
    ax.set_title(
        "B   Signed difference in visual-factor effects",
        loc="left",
        pad=14,
        weight="bold",
        fontsize=12,
    )
    group = m["7A"]["groups"]["macro"]
    for i, (contrast, line_color, marker, label) in enumerate(
        (
            (BV3, COLORS["babyview"], "o", "BabyView DINOv3 − Web DINOv3"),
            (BV2, COLORS["web-dinov2"], "^", "BabyView DINOv3 − Web DINOv2"),
            (W3R, COLORS["web-dinov3"], "D", "Web DINOv3 − Random DINOv3"),
        )
    ):
        stats = [
            group["pairwise_success"][BV2]["interactions"][factor]
            if contrast == BV2
            else group["task9_paired"]["interactions"][factor]["marginal"]["success"][
                "contrasts"
            ][contrast]
            for factor in FACTORS
        ]
        points, error = yerr(stats)
        ax.errorbar(
            points,
            np.arange(3) - (i - 1) * 0.19,
            xerr=error,
            fmt=marker,
            color=line_color,
            label=label,
            capsize=3,
            lw=1.4,
        )
        if i == 0:
            ax.annotate(
                interval_text(stats[0], signed=True) + " pp",
                (stats[0]["ci95"][1] * 100, 0.19),
                xytext=(8, 0),
                textcoords="offset points",
                color=line_color,
                va="center",
                fontweight="bold",
            )
    ax.axvline(0, color="#516172", linewidth=1)
    ax.set(
        ylim=(-0.5, 2.55),
        yticks=range(3),
        yticklabels=[
            "Camera\nhead − fixed",
            "Finish\nfamiliar − neutral",
            "Room\nplayroom − plain",
        ],
        xlabel="Between-encoder difference in effect (pp)",
        xlim=(-18, 19),
    )
    ax.invert_yaxis()
    ax.legend(loc="center right", frameon=False, fontsize=10)
    rule(ax, "x")
    legend(fig, y=0.068)
    fig.text(
        0.5,
        0.024,
        "Cells 1–4 head and 5–8 fixed. Within each camera, plain neutral, plain familiar, "
        "playroom neutral, playroom familiar. RGB covers cells 4 and 8. Bands show control CIs.",
        ha="center",
        fontsize=10,
        color="#425469",
    )
    save(fig, 0)


def figure2(m):
    fig, axes = plt.subplots(1, 3, figsize=(13.2, 5.5), sharey=True)
    fig.subplots_adjust(left=0.073, right=0.98, top=0.75, bottom=0.225, wspace=0.11)
    heading(
        fig,
        "Sample efficiency across five demonstration budgets",
        "8A  ·  Success by demonstrations per scenario  ·  Shaded 95% confidence intervals",
    )
    for ax, group, title in zip(axes, GROUPS, GROUP_LABELS, strict=True):
        values = m["8A"]["groups"][group]["modes"]
        for mode in MODES:
            stats = [values[mode]["budgets"][str(b)]["success"] for b in BUDGETS]
            ax.plot(
                BUDGETS,
                [s["estimate"] * 100 for s in stats],
                color=COLORS[mode],
                marker=MARKERS[mode],
                ms=4,
                lw=1.6,
            )
            low, high = np.array([s["ci95"] for s in stats]).T * 100
            ax.fill_between(BUDGETS, low, high, color=COLORS[mode], alpha=0.105, lw=0)
        ax.set_xscale("log")
        ax.set(
            xticks=BUDGETS, xticklabels=BUDGETS, ylim=(0, 101), xlabel="Demonstrations"
        )
        ax.minorticks_off()
        ax.set_title(title, fontsize=11, weight="bold")
        rule(ax)
    axes[0].set_ylabel("Success (%)")
    stat = m["8A"]["groups"]["overall"]["task9_paired"]["budgets"]["10"]["success"][
        "contrasts"
    ][BV3]
    axes[0].annotate(
        "BabyView lead at 10 demos\n" + interval_text(stat, signed=True) + " pp",
        xy=(
            10,
            m["8A"]["groups"]["overall"]["modes"]["babyview"]["budgets"]["10"][
                "success"
            ]["estimate"]
            * 100,
        ),
        xytext=(8, 44),
        fontsize=10,
        arrowprops={"arrowstyle": "-", "color": COLORS["babyview"]},
        bbox={"facecolor": "white", "edgecolor": "#d7e3ee", "pad": 4},
        color=COLORS["babyview"],
    )
    legend(fig, y=0.085)
    save(fig, 1)


def figure3(m):
    fig, axes = plt.subplots(1, 3, figsize=(13.2, 5.7), sharey=True)
    fig.subplots_adjust(left=0.073, right=0.98, top=0.75, bottom=0.25, wspace=0.12)
    heading(
        fig,
        "Category and layout transfer favor different encoders",
        "8B  ·  50 demonstrations per scenario  ·  Matched starts within each split",
    )
    for ax, group, title in zip(axes, GROUPS, GROUP_LABELS, strict=True):
        values = m["8B"]["groups"][group]["modes"]
        for j, mode in enumerate(MODES):
            dots(
                ax,
                np.arange(4) + (j - 3) * 0.108,
                [values[mode][split]["success"] for split in SPLITS],
                mode,
            )
        ax.set(
            xticks=range(4),
            xticklabels=(
                "Novel\nstart",
                "Held-out\ninstance",
                "Held-out\ncategory",
                "Held-out\nlayout",
            ),
            xlim=(-0.51, 3.51),
            ylim=(0, 98),
        )
        ax.set_title(title, weight="bold", fontsize=11)
        rule(ax)
    axes[0].set_ylabel("Success (%)")
    target = m["8B"]["groups"]["overall"]["task9_paired"]
    category = target["category_test"]["success"]["contrasts"][BV3]
    layout = target["layout_test"]["success"]["contrasts"][BV3]
    fig.text(
        0.5,
        0.146,
        f"BabyView − Web DINOv3 (pp)   ·   Category {interval_text(category, signed=True)}"
        f"   ·   Layout {interval_text(layout, signed=True)}",
        ha="center",
        color="#30485C",
        fontsize=11,
    )
    legend(fig, y=0.059)
    save(fig, 2)


def figure4(m):
    fig, axes = plt.subplots(
        1, 2, figsize=(12.8, 5.9), gridspec_kw={"width_ratios": [1.13, 1]}
    )
    fig.subplots_adjust(left=0.07, right=0.97, top=0.736, bottom=0.235, wspace=0.27)
    heading(
        fig,
        "Cue grounding from offline localization to control",
        "8C and 8D  ·  Playroom / familiar / head  ·  Reach and lift",
    )
    modes = ("babyview", "web-dinov3", "web-dinov2", "random", "rgb")
    localization = m["8C"]["groups"]["full_reference"]["localization"]
    ax = axes[0]
    conditions = [
        (cue, metric) for metric in ("top1", "top3") for cue in ("studio", "in_scene")
    ]
    for j, mode in enumerate(modes):
        dots(
            ax,
            np.arange(4) + (j - 2) * 0.14,
            [
                localization["overall"][cue][metric]["modes"][mode]
                for cue, metric in conditions
            ],
            mode,
        )
    ax.set(
        xticks=range(4),
        xticklabels=(
            "Studio\nTop-1",
            "In-scene\nTop-1",
            "Studio\nTop-3",
            "In-scene\nTop-3",
        ),
        xlim=(-0.5, 3.55),
        ylim=(0, 107),
        ylabel="Correct patch rank (%)",
    )
    ax.set_title("A   Offline localization", loc="left", fontsize=12, weight="bold")
    ax.axvline(1.5, color="#b7bfc8", lw=0.8)
    for i, (cue, metric) in enumerate(conditions):
        stat = localization["overall"][cue][metric]["modes"]["babyview"]
        point = stat["estimate"] * 100
        ax.annotate(
            f"{point:.1f}",
            (i - 0.28, point),
            xytext=(-3, 13),
            textcoords="offset points",
            fontsize=10,
            ha="center",
            weight="bold",
            color=COLORS["babyview"],
        )
    rule(ax)
    web_top3 = localization["overall"]["in_scene"]["top3"]["modes"]["web-dinov3"]
    ax.annotate(
        percent(web_top3),
        (2.86, web_top3["estimate"] * 100),
        xytext=(8, 5),
        textcoords="offset points",
        fontsize=10,
        weight="bold",
        color=COLORS["web-dinov3"],
    )
    ax = axes[1]
    split_values = m["8D"]["groups"]["overall"]["splits"]
    conditions = [
        (split, cue)
        for split in ("novel_start", "swap_cue")
        for cue in ("studio", "in_scene")
    ]
    for j, (contrast, mode) in enumerate(((BV3, "web-dinov3"), (BV2, "web-dinov2"))):
        stats = [
            split_values[split]["conditions"][cue]["success"]["contrasts"][BV3]
            if contrast == BV3
            else split_values[split]["task8"]["success"]["babyview_minus_web-dinov2"][
                cue
            ]
            for split, cue in conditions
        ]
        dots(
            ax,
            np.arange(4) + (j - 0.5) * 0.22,
            stats,
            mode,
            label=f"BabyView − {LABELS[mode]}",
        )
    ax.set(
        xticks=range(4),
        xticklabels=(
            "Studio\nNovel",
            "In-scene\nNovel",
            "Studio\nCue swap",
            "In-scene\nCue swap",
        ),
        xlim=(-0.5, 3.5),
        ylim=(-29, 12),
        ylabel="Paired success gap (pp)",
    )
    ax.set_title("B   Closed-loop success gaps", loc="left", fontsize=12, weight="bold")
    ax.axhline(0, color="#516172", lw=1)
    ax.axvline(1.5, color="#b7bfc8", lw=0.8)
    ax.legend(loc="lower left", frameon=False, fontsize=10)
    rule(ax)
    legend(fig, modes, y=0.117)
    fig.text(
        0.5,
        0.038,
        f"Offline localization uses {localization['episodes']} paired queries from the full 800-demo corpus. "
        "All error bars show 95% intervals.",
        ha="center",
        fontsize=10,
        color="#425469",
    )
    save(fig, 3)


def figure5(m):
    fig, ax = plt.subplots(figsize=(11.7, 6.7))
    fig.subplots_adjust(left=0.225, right=0.95, top=0.795, bottom=0.105)
    heading(
        fig,
        "The BabyView–Web DINOv3 gap across visual cells",
        "7A  ·  Signed difference in native success  ·  50 demonstrations per scenario",
    )
    groups = m["7A"]["groups"]
    matrix = np.array(
        [
            [
                groups[sc]["task9_paired"]["cells"][cell]["success"]["contrasts"][BV3][
                    "estimate"
                ]
                * 100
                for sc in SCENARIOS
            ]
            for cell in CELLS
        ]
    )
    maximum = float(np.ceil(np.max(np.abs(matrix)) / 5) * 5)
    palette = matplotlib.colors.LinearSegmentedColormap.from_list(
        "encoder_gap", [COLORS["web-dinov3"], "#fbfaf6", COLORS["babyview"]]
    )
    plot = ax.imshow(
        matrix, cmap=palette, norm=TwoSlopeNorm(0, -maximum, maximum), aspect="auto"
    )
    for i, j in np.ndindex(matrix.shape):
        value = matrix[i, j]
        label = f"{value:+.2f}".replace("-", "−") if abs(value) >= 0.005 else "0.00"
        ax.text(
            j,
            i,
            label,
            ha="center",
            va="center",
            color="white" if abs(value) > maximum * 0.66 else "#17283a",
            fontsize=10.5,
            weight="bold" if abs(value) >= 10 else "normal",
        )
    ax.set_yticks(range(8), [cell.replace("/", " / ").title() for cell in CELLS])
    ax.set_xticks(range(8), [sc.split("/")[1].title() for sc in SCENARIOS])
    ax.xaxis.tick_top()
    ax.tick_params(axis="both", length=0, pad=8)
    ax.text(1.5, -1.25, "Floor", weight="bold", ha="center")
    ax.text(5.5, -1.25, "Highchair", weight="bold", ha="center")
    ax.axvline(3.5, color="white", linewidth=3)
    ax.axhline(3.5, color="white", linewidth=3)
    for spine in ax.spines.values():
        spine.set_visible(False)
    colorbar = fig.colorbar(plot, ax=ax, pad=0.025, fraction=0.041)
    colorbar.set_label("BabyView − Web DINOv3 (pp)")
    colorbar.outline.set_visible(False)
    save(fig, 4)


def figures(value):
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.labelsize": 11,
            "axes.edgecolor": "#8493a0",
            "axes.labelcolor": "#213347",
            "text.color": "#213347",
            "xtick.color": "#213347",
            "ytick.color": "#213347",
            "figure.facecolor": "white",
            "axes.facecolor": "white",
        }
    )
    for plot in (figure1, figure2, figure3, figure4, figure5):
        plot(value)


def table(headers, rows):
    rows = (headers, ["---"] * len(headers), *rows)
    return "\n".join("| " + " | ".join(map(str, row)) + " |" for row in rows)


def source_link(name, label):
    return f"[{label}]({relative(RESULTS / SOURCES[name])})"


def comparison_stats(m):
    factorial = m["7A"]["groups"]["macro"]["task9_paired"]
    efficiency = m["8A"]["groups"]["overall"]["task9_paired"]
    transfer = m["8B"]["groups"]["overall"]["task9_paired"]
    return {
        "camera": factorial["interactions"]["Camera"]["marginal"]["success"][
            "contrasts"
        ][BV3],
        "pooled": factorial["pooled"]["success"]["contrasts"][BV3],
        "ten": efficiency["budgets"]["10"]["success"]["contrasts"][BV3],
        "auc": efficiency["normalized_log_budget_auc"]["contrasts"][BV3],
        "hundred": efficiency["budgets"]["100"]["success"]["contrasts"][BV3],
        "category": transfer["category_test"]["success"]["contrasts"][BV3],
        "layout": transfer["layout_test"]["success"]["contrasts"][BV3],
    }


def executive(m, data):
    stats = comparison_stats(m)
    n = m["rollout_accounting"]
    localization = m["8C"]["groups"]["full_reference"]["localization"]
    splits = m["8D"]["groups"]["overall"]["splits"]
    novel = splits["novel_start"]
    rows = []
    for mode in MODES:
        loc = localization["overall"]["in_scene"]["top3"]["modes"].get(mode)
        studio = novel["conditions"]["studio"]["success"]["modes"].get(mode)
        if studio is None:
            studio = novel["additional_studio_reference"][mode]["success"]
        crop = novel["conditions"]["in_scene"]["success"]["modes"].get(mode)
        rows.append(
            [
                LABELS[mode],
                interval_text(
                    m["7A"]["groups"]["macro"]["pooled"][mode]["success"], decimals=1
                ),
                interval_text(
                    m["8A"]["groups"]["overall"]["modes"][mode]["log_budget_auc"],
                    decimals=1,
                ),
                interval_text(
                    m["8B"]["groups"]["overall"]["modes"][mode]["category_test"][
                        "success"
                    ],
                    decimals=1,
                ),
                interval_text(loc, decimals=1) if loc else "—",
                f"{percent(studio)} → {percent(crop) if crop else '—'}",
            ]
        )
    headline = table(
        (
            "Mode",
            "7A pooled",
            "8A log AUC",
            "8B category",
            "8C crop top-3",
            "8D studio → crop",
        ),
        rows,
    )
    return f"""# ChildPlay Stationary Core v2a

**Final benchmark report**  
December 2026 · Della

## 1. Executive summary

BabyView DINOv3’s relative performance depended on the camera, demonstration budget, and transfer split. Its head-versus-fixed interaction with Web DINOv3 was **{interval_text(stats["camera"], signed=True)} pp**, and its lead at 10 demos was **{interval_text(stats["ten"], signed=True)} pp**. BabyView led on held-out categories by **{interval_text(stats["category"], signed=True)} pp**. The layout split favored Web DINOv3, and Web DINOv3 led over the full factorial when averaged across cells.

{headline}

Table entries are percentages. Brackets show 95% confidence intervals. The 7A pooled rates reflect each mode’s measured cells. The 8D column uses novel-start reach and lift, with the studio-only references identified in Section 6. A dash marks an unavailable result.

**{n["headline_reporting_count"]:,} verified rollout entries** in the headline accounting combine {n["7A_six_modes"]:,} Task 7 entries, {n["8A_six_modes_including_reuse"]:,} Task 8 efficiency entries, {n["8B_six_modes_heldout_splits"]:,} Task 8 held-out entries and {n["web_dinov3_all_new_closed_loop"]:,} Task 9 entries. This sum counts {n["8A_reference_reused_from_7A"]:,} reused 50-demo evaluations in both 7A and 8A. Task 8 additionally verified {n["8D_six_mode_study_additional_in_scene"]:,} in-scene rollouts. Experiment 8C uses offline demonstration frames. [Exact estimates, intervals and source hashes](unified_metrics.json)
"""


def qualification(data):
    reset = data["reset"]
    regression = reset["stationary_core_v2a"]["totals"]
    old, new = regression["cache_on"], regression["cache_off"]
    after = data["visual"]["assignment_4"]
    prior = after["before"]
    visibility = after["visibility"]
    freeze = data["freeze"]
    qualification = freeze["qualification"]["split_totals"]
    control = freeze["negative_controls"]
    demos = data["demos"]
    preflight = data["cuefix"]["sanity_gates"]
    initial = data["sanity"]["sanity_gates"]
    before_visual = data["visual_before"]
    spoon_layers = [
        next(
            p
            for p in source["stationary"]["pairs"]
            if p["scenario"] == "highchair/lift" and p["asset"] == "spoon_2"
        )
        for source in (before_visual, data["visual"])
    ]

    def contrast(entry, cell):
        start = entry["matched_room_finish"]["contrasts"][cell]["start"]
        return " / ".join(
            f"{start[view]['abs_luma_delta']['median']:.1f}"
            for view in ("head", "fixed")
        )

    prior_leg, after_leg = (value["floor_leg_intrusion"] for value in (prior, after))
    nstarts = prior["visibility"]["starts"]
    rows = [
        (
            "Expert successes",
            f"{old['expert_successes']}/{old['attempts']}",
            f"{new['expert_successes']}/{new['attempts']}",
        ),
        (
            "Exact immediate action replays",
            f"{old['replay_passes']}/{old['attempts']}",
            f"{new['replay_passes']}/{new['attempts']}",
        ),
        (
            "Median replay duration",
            f"{old['median_replay_seconds'] * 1000:.1f} ms",
            f"{new['median_replay_seconds'] * 1000:.1f} ms",
        ),
        (
            "Starts below 48 target pixels in either view",
            f"{prior['visibility']['start']['either_view']['starts_fail']}/{nstarts}",
            f"{nstarts - visibility['starts_at_least_48_px_both']}/{nstarts}",
        ),
        (
            "Observed contacts with zero target pixels in either view",
            f"{prior['visibility']['contact']['either_view']['starts_fail']}/{visibility['observed_contacts']}",
            f"{visibility['zero_pixel_contacts']}/{visibility['observed_contacts']}",
        ),
        (
            "Spoon lift luma gap, familiar (head / fixed)",
            *(contrast(p, "playroom/familiar") for p in spoon_layers),
        ),
        (
            "Spoon lift luma gap, neutral (head / fixed)",
            *(contrast(p, "plain/neutral") for p in spoon_layers),
        ),
        (
            "Severe familiar spoon lift flags, head",
            *(
                f"{p['contrast']['playroom/familiar']['start']['head']['count_severe']}/{len(p['starts'])}"
                for p in spoon_layers
            ),
        ),
        (
            "Floor leg area in lower head view, start / contact",
            *(
                " / ".join(
                    f"{p[event]['bottom_half_leg_percent']['median']:.2f}%"
                    for event in ("start", "contact")
                )
                for p in (prior_leg, after_leg)
            ),
        ),
        (
            "Maximum goal-edge overlap from the leg at reset",
            *(
                f"{p['start']['leg_goal_edge_overlap_px']['max']:.0f} px"
                for p in (prior_leg, after_leg)
            ),
        ),
    ]
    exact = sum(
        value["exact_matches"] for value in data["determinism"]["totals"].values()
    )
    floor_push = reset["floor_push"]
    table_text = table(("Audit metric", "Before", "After"), rows)
    qual = table(
        ("Split", "Qualified pairs", "Expert starts", "Exact replay checks"),
        [
            (
                name.replace("_", " ").title(),
                f"{record['qualified']}/{record['checked']}",
                f"{record['starts']:,}",
                f"{record['replay_passes']}/{record['replay_attempts']}",
            )
            for name, record in qualification.items()
        ],
    )
    n_pairs = sum(value["checked"] for value in qualification.values())
    n_pass = sum(value["qualified"] for value in qualification.values())
    return f"""## 2. Simulator, visual audit and qualification

**Tasks 1–2 · Reset and renderer parity.** The reset audit disabled stale Chaos overlap-leaf caching and enabled deterministic solver ordering in the project config. The first RGB capture now receives a same-tick warm-up. Floor/push matched {len(floor_push["pairwise_comparisons"])} history pairs and {len(floor_push["against_archive"])} comparisons to the archive. All {reset["backend_parity"]["mirrored_episode_count"]} mirrored Vulkan episodes matched NullRHI physics, and fresh versus persistent policy-bleed tests had zero native deltas. {source_link("reset", "Reset audit")}

**Tasks 3–4 · Visual audit and remediation.** Wider and repositioned fixed cameras, a darker matte tray and the revised floor-leg pose addressed workspace cropping, weak contrast and goal occlusion. On the fixed release, {exact}/{exact} NullRHI checks matched exactly. Proximity success ended 60 trajectories before physical contact. The median luma comparison uses matched starts in playroom/familiar and plain/neutral. {source_link("visual", "Paired render audit")} · {source_link("determinism", "Post-fix determinism")}

{table_text}

**Tasks 5–6 · Frozen Core and preflight.** Floor and highchair each support reach, lift, push and open. The qualification gate required at least {freeze["qualification"]["minimum_successes"]}/100 expert successes and {freeze["qualification"]["required_replay_passes"]} exact action replays per pair. {n_pass}/{n_pairs} passed. Negative controls gave {control["false_positives"]}/{control["attempts"]} false positives overall and {control["stationary_core_v2a"]["false_positives"]}/{control["stationary_core_v2a"]["attempts"]} in the eight core scenarios. The frozen dataset has {demos["expected_episodes"]} successful expert episodes with 100 per scenario, and every visual cell reuses the same actions and ticks. {source_link("freeze", "Freeze manifest")} · {source_link("demos", "Demonstration manifest")}

{qual}

The cue-fix sanity run left State at {initial["state"]["macro_success_rate"]:.1%} macro success against a {preflight["state"]["macro_threshold"]:.0%} fallback macro threshold, and Blind at {preflight["blind"]["macro_success_rate"]:.1%}. The native cue-grounding preflight remained below its release gate. The completed experiments quantify these residual cue deficits. {source_link("cuefix", "Sanity and cue-swap gates")}
"""


def experiments(m):
    t = comparison_stats(m)
    f = m["7A"]["groups"]["macro"]["task9_paired"]
    e = m["8A"]["groups"]
    transfer = m["8B"]["groups"]["overall"]
    auc = e["overall"]["task9_paired"]["normalized_log_budget_auc"]["modes"]
    efficiency = e["overall"]["modes"]
    rgb = efficiency["rgb"]["budgets"]
    lift = e["highchair/lift"]["modes"]["babyview"]["budgets"]
    loc = m["8C"]["groups"]["full_reference"]["localization"]
    bv = "babyview"
    web3 = "web-dinov3"
    d = m["8D"]["groups"]["overall"]["splits"]

    def loc_stat(cue, rank, mode=bv):
        return loc["overall"][cue][rank]["modes"][mode]

    def gaps(source, contrast, is_web):
        if is_web:
            return [
                source["conditions"][cue]["success"]["contrasts"][contrast]
                for cue in ("studio", "in_scene", "in_scene_minus_studio")
            ]
        return [
            source["task8"]["success"]["babyview_minus_web-dinov2"][cue]
            for cue in ("studio", "in_scene", "in_scene_minus_studio")
        ]

    gap_table = table(
        (
            "Split",
            "BabyView relative to",
            "Studio gap (pp)",
            "Crop gap (pp)",
            "Gap change (pp)",
        ),
        [
            (
                split.replace("_", " ").title(),
                LABELS[mode],
                *(
                    interval_text(stat, signed=True)
                    for stat in gaps(d[split], contrast, contrast == BV3)
                ),
            )
            for split in ("novel_start", "swap_cue")
            for mode, contrast in (("web-dinov3", BV3), ("web-dinov2", BV2))
        ],
    )
    win_layout = dict(
        estimate=-t["layout"]["estimate"],
        ci95=[-x for x in reversed(t["layout"]["ci95"])],
    )
    small = e["overall"]["task9_paired"]["budgets"]["10"]["success"]["modes"]
    category = transfer["modes"]

    def diff(key):
        return interval_text(t[key], signed=True)

    return f"""## 3. Experiment 7A · Visual factorial

Each visual policy trained and ran in its assigned room, finish and camera. Paired conditions share physics and the evaluation start list. The four encoder modes cover all eight visual cells. Raw RGB covers the two playroom/familiar cameras. State and Blind contribute camera-independent reference estimates. Three policy seeds and 50 starts per scenario define the per-cell evaluation.

The BabyView minus Web DINOv3 gap averaged **{diff("pooled")} pp**. The head-minus-fixed cost was {f["interactions"]["Camera"]["marginal"]["success"]["modes"][bv]["estimate"] * 100:+.2f} pp for BabyView and {f["interactions"]["Camera"]["marginal"]["success"]["modes"][web3]["estimate"] * 100:+.2f} pp for Web DINOv3. Their difference in those effects was **{diff("camera")} pp**. BabyView’s relative disadvantage shrank under the head camera, while both encoders had higher absolute success with fixed cameras. The heatmap shows that the camera trend varies across skills and postures. [Figure 1](./fig1_factorial_and_interactions.png) · [Figure 5](./fig5_cell_skill_heatmap.png) · {source_link("factorial", "Task 7 analysis")} · {source_link("web", "Task 9 paired analysis")}

## 4. Experiment 8A · Sample efficiency

The 5, 10, 25, 50 and 100-demo budgets are nested prefixes of the same asset-balanced sequence. The 50-demo reference reuses 7A. At 10 demos BabyView achieved {percent(small[bv])} against {percent(small[web3])} for Web DINOv3, a paired lead of **{diff("ten")} pp**. At 100 demos the direction reversed with a BabyView-minus-Web gap of {diff("hundred")} pp. BabyView highchair/lift rose from {percent(lift["5"]["success"])} to {percent(lift["100"]["success"])}.

Normalized log-budget AUC was **{percent(auc[bv])} versus {percent(auc[web3])}** for BabyView and Web DINOv3. Its paired interval, {diff("auc")} pp, includes zero. Raw RGB rose to {percent(rgb["50"]["success"])} at 50 demos and reached {percent(rgb["100"]["success"])} at 100. The flattening is descriptive. [Figure 2](./fig2_sample_efficiency_curves.png) · {source_link("efficiency", "Sample-efficiency analysis")}

## 5. Experiment 8B · Held-out transfer

At 50 demos, novel starts vary the start while retaining the familiar training asset distribution. The instance split holds out variants, the category split holds out categories, and the layout split holds out layouts. The six-mode study and the Web DINOv3 extension use matched eligible starts. All rates macro-average the eight scenarios.

BabyView reached {percent(category[bv]["category_test"]["success"])} on held-out categories, compared with {percent(category[web3]["category_test"]["success"])} for Web DINOv3. Its advantage was **{diff("category")} pp**. On held-out layouts Web DINOv3 led by **{interval_text(win_layout, signed=True)} pp**. The reversal across splits describes how the released checkpoints generalize under these benchmark conditions. The individual split intervals address pairwise differences, and the report uses “double dissociation” descriptively. [Figure 3](./fig3_heldout_transfer.png) · {source_link("transfer", "Held-out analysis")}

## 6. Experiments 8C and 8D · Cue grounding

**Offline localization.** The reference probe caches all 800 demonstrations. The frame-zero localization assay uses {loc["episodes"]} usable paired reach/lift queries with a different same-asset episode as the crop exemplar. BabyView improved from **{percent(loc_stat("studio", "top1"))} to {percent(loc_stat("in_scene", "top1"))}** on top-1 and from **{percent(loc_stat("studio", "top3"))} to {percent(loc_stat("in_scene", "top3"))}** on top-3. Web DINOv3 reached **{percent(loc_stat("in_scene", "top3", web3))}** on crop top-3. The paired BabyView advantage on that probe was {interval_text(loc["overall"]["in_scene"]["top3"]["contrasts"][BV3], signed=True)} pp. The representation probes also report grouped out-of-fold ridge results for target position, hand-to-target distance and task progress. {source_link("probes", "Representation probes")} · {source_link("web_probes", "Matched offline encoder probes")}

**Closed-loop intervention.** The experiment replaced the isolated studio image with a crop drawn from a training scene and refit the action head under each cue regime. Starts, demonstrations, action protocol and frozen encoder remained matched. The cue-swap split reverses target and foil roles in the simulator and scorer. The selected demo shows a matched timeout-to-success recovery. The table reports paired aggregate success gaps across all reach/lift scenarios. Positive gap change favors BabyView.

{gap_table}

Task 8 and Task 9 pairwise intervals use their recorded bootstrap designs. The crop-minus-studio changes in these between-encoder gaps all have intervals that include zero. The experiment isolates the effect of the cue regime, including retraining the head, on the benchmark. Random contributes both studio controls. State, RGB and Blind contribute the matched novel-start reference in the headline table. Only BabyView, Web DINOv3 and Web DINOv2 have trained in-scene policies here. [Figure 4](./fig4_cue_grounding_mechanism.png) · {source_link("ablation", "Cue intervention analysis")}
"""


def video_guide(manifest):
    rows = []
    for index, video in enumerate(manifest["videos"], start=1):
        caption = []
        for clip in video["clips"]:
            info = (
                f"{clip['scenario']} · `{clip['split']}` · start {clip['start_seed']}"
            )
            if clip["source"] == "live_closed_loop":
                values = " / ".join(
                    f"{p['status']} ({p['live_outcome']['decisions']})"
                    for p in clip["panels"]
                )
                info += f" · policy {clip['policy_seed']} · {values}"
            elif index == 2:
                info += " · four paired captures"
            else:
                info = f"{clip['scenario']} ({clip['start_seed']})"
            caption.append(info)
        details = "<br>".join(caption) if index != 1 else " · ".join(caption)
        rows.append(
            (
                f"[{index}. {video['title']}](../demo_videos_v2a/{video['file']})",
                f"{video['duration_seconds']:.2f} s",
                details,
            )
        )
    n_panels = sum(
        len(clip.get("panels", [])) for v in manifest["videos"] for clip in v["clips"]
    )
    grid = table(("Clip", "Runtime", "Scenario, start and outcome"), rows)
    return f"""## 7. Demo video suite

The suite uses 1080p H.264 at 15 frames per second with a one-second outcome hold. Videos 1 and 2 come from frozen expert captures and display the verified terminal outcome over the last saved, preterminal view. Video 2 shows the same physics tick across all four room/finish files and both cameras.

{grid}

Live statuses appear in video panel order, with terminal decision counts in parentheses. Videos 3–5 reproduce the exact recorded outcomes and initial frame hashes for all {n_panels} panels. Video 3 shows slower success at 25 demos on both selected starts. Video 4 selects two examples favorable to BabyView. Video 5 compares the paired policy heads with their original training cue conditions. These selections illustrate the effects reported on aggregate in Sections 3–6. [Video manifest with checkpoints and SHA-256](../demo_videos_v2a/video_manifest.json) · [Contact sheet](../demo_videos_v2a/demo_videos_preview.png)
"""


def scope(data):
    review = data["review"]
    cams = data["freeze"]["cameras"]
    p = cams["fixed"]
    return f"""## 8. Limitations and scope

- **Checkpoint comparison.** BabyView and Web DINOv3 share the ViT-B/16 architecture, action-head design, and benchmark protocol. Pretraining scale, data curation and objective can still differ. This benchmark cannot isolate a causal effect of childhood experience. Web DINOv3 uses the released LVD-1689M checkpoint trained on 1.69 billion web images.
- **Camera treatment.** The stationary fixed cameras use {p["floor"]["horizontal_fov_deg"]}° on the floor and {p["highchair"]["horizontal_fov_deg"]}° at the highchair. The head camera uses {cams["head"]["horizontal_fov_deg"]}°. The camera manipulation changes viewpoint, framing and FOV together. Floor head orientation also moves with arm-command-driven lean.
- **Qualification and controls.** Held-out tests generalize within the expert-qualified asset and layout populations. The observations, object geometries and controllers belong to the eight stationary tasks. Table, place, crawl and walk are deferred.
- **Behavioral validation.** Human two-reviewer BabyView coding is pending at {review["floor"]["double_coded"]}/{review["floor"]["sampled"]} floor and {review["highchair"]["double_coded"]}/{review["highchair"]["sampled"]} highchair examples. {source_link("review", "Human review status")}
- **Statistical scope.** The quoted intervals are nominal 95% bootstrap intervals. They quantify variability under the recorded resampling design, and simultaneous coverage across all cells or all comparisons is unspecified. Cue localization and closed-loop score use different endpoints and sampled populations.
"""


def collect_ids(value):
    found = set()
    if isinstance(value, dict):
        for key, item in value.items():
            if key in ("job_id", "array_job_id", "slurm_job_id") and isinstance(
                item, (int, str)
            ):
                found.add(str(item))
            else:
                found.update(collect_ids(item))
    elif isinstance(value, list):
        for item in value:
            found.update(collect_ids(item))
    return found


def render_accounting(manifest):
    job_id = manifest["live_execution"]["slurm"]["job_id"]
    columns = ("JobID", "State", "QOS", "Elapsed", "NodeList", "ExitCode", "Timelimit")
    try:
        result = subprocess.check_output(
            ["sacct", "-j", job_id, "-X", "-P", "-n", "-o", ",".join(columns)],
            text=True,
        )
        row = next(
            line.split("|")
            for line in result.splitlines()
            if line.startswith(job_id + "|")
        )
    except (OSError, subprocess.CalledProcessError, StopIteration):
        return {"JobID": job_id}
    return dict(zip(columns, row, strict=True))


def ledger_rows(data, accounting):
    def ids(value):
        return ", ".join(sorted(collect_ids(value), key=int))

    yield (
        "Reset audit",
        ids(data["reset"]["della"]),
        "[Reset jobs](../reset_audit_v2/della_jobs.log)",
    )
    for stage, source in (
        ("Initial visual audit", "visual_before"),
        ("Post-fix visual audit", "visual"),
    ):
        yield (
            stage,
            ids(data[source]["provenance"]),
            source_link(source, "Visual capture receipts"),
        )
    yield (
        "Post-fix determinism",
        ids(data["determinism"]["metadata"]),
        source_link("determinism", "Audit receipt"),
    )
    freeze = data["freeze"]
    checks = set(freeze["qualification"]["slurm_worker_job_ids"]) | collect_ids(freeze)
    yield (
        "Freeze qualification and controls",
        ", ".join(sorted(checks, key=int)),
        source_link("freeze", "Freeze manifest"),
    )
    yield (
        "Task 6 preflight and demo collection",
        ids(data["sanity"]["slurm_provenance"]),
        source_link("sanity", "Task 6 receipts"),
    )
    yield (
        "Task 6d cue-fix rerun",
        ids(data["cuefix"]["slurm_provenance"]),
        source_link("cuefix", "Task 6d receipts"),
    )
    task7_jobs = data["jobs7"]
    for stage in (
        "cache_attempts",
        "fit_attempts",
        "rollouts_attempts",
        "render_device_loss_attempts",
        "videos_attempts",
        "analysis_attempts",
    ):
        yield (
            f"Task 7 {stage.replace('_', ' ')}",
            ", ".join(task7_jobs[stage]),
            source_link("jobs7", "Submission ledger"),
        )
    jobs = data["jobs8"]
    attempts = [
        (stage, value)
        for attempt in jobs["attempts"]
        for stage, value in attempt.items()
    ]
    stage_ids = [
        f"{stage} {value}" for stage, value in attempts if str(value).isdigit()
    ]
    stage_ids += [
        f"{stage} {jobs[stage]}"
        for stage in ("gate", "probes")
        if str(jobs[stage]).isdigit()
    ]
    yield (
        "Task 8 gates and probes",
        ", ".join(dict.fromkeys(stage_ids)),
        source_link("jobs8", "Submission ledger"),
    )
    for wave in jobs["production"]:
        yield (
            f"Task 8 wave {wave['generation']}",
            ", ".join(f"{key} {value}" for key, value in wave["jobs"].items()),
            source_link("jobs8", "Submission ledger"),
        )
    for wave in data["jobs9"]["waves"]:
        yield (
            f"Task 9 wave {wave['generation']}",
            ", ".join(f"{key} {value}" for key, value in wave["jobs"].items()),
            source_link("jobs9", "Submission ledger"),
        )
    render = accounting["JobID"]
    yield (
        "Task 10 H200 render",
        render,
        f"[Batch output](../demo_videos_v2a/slurm-{render}.log)",
    )


def reproducibility(data, manifest):
    audit = data["freeze"]["encoders"]
    modes = audit["modes"]
    job = render_accounting(manifest)
    accounting = ""
    if "State" in job:
        accounting = (
            f"Slurm recorded `{job['State']}` with exit code `{job['ExitCode']}`, "
            f"elapsed `{job['Elapsed']}` and effective QoS `{job['QOS']}`."
        )
    model_table = table(
        ("Mode", "Repository and revision", "Weights"),
        [
            (
                LABELS[mode],
                f"`{modes[mode]['repo']}`<br>`{modes[mode]['requested_revision_sha1']}`",
                modes[mode]["weights"].replace("_", " "),
            )
            for mode in ("babyview", "web-dinov3", "web-dinov2", "random")
        ],
    )
    frozen = data["freeze"]["sha256"]
    for name, sha in frozen.items():
        require(checksum(PROJECT / name) == sha, f"Frozen file digest mismatch: {name}")
    demo_path = RESULTS / SOURCES["demos"]
    demo_sha = checksum(demo_path)
    require(
        demo_sha == data["factorial"]["integrity"]["demos"]["manifest_sha256"],
        "Changed frozen demonstration manifest",
    )
    hashes = table(
        ("Frozen artifact", "SHA-256"),
        [
            *[
                (f"[`{name}`]({relative(PROJECT / name)})", f"`{sha}`")
                for name, sha in sorted(frozen.items())
            ],
            (source_link("demos", "Frozen 800-demo manifest"), f"`{demo_sha}`"),
            (
                source_link("freeze", "Core freeze manifest"),
                f"`{checksum(RESULTS / SOURCES['freeze'])}`",
            ),
            (
                source_link("parity", "ailab Vulkan parity receipt"),
                f"`{checksum(RESULTS / SOURCES['parity'])}`",
            ),
        ],
    )
    jobs = table(("Stage", "Slurm job IDs", "Source"), list(ledger_rows(data, job)))
    policy = data["web"]["protocol"]
    head = policy["action_head"]
    requested = manifest["live_execution"]
    cost = data["cost"]["sum_of_three_documented_estimates_usd"]
    v2_cost = data["freeze"]["lambda_spend_usd"]
    return f"""## 9. Reproducibility and compute ledger

The experiments used {policy["updates"]:,} policy updates, chunk length {head["chunk_size"]}, {head["exec_steps"]} executed actions per inference, history {head["history"]}, {head["body_encoding"]} body encoding and {head["action_support"]}-bounded actions. Policy seeds were {", ".join(map(str, policy["seeds"]))}. Bootstrap designs in the frozen sources are preserved. Task 7 crosses policy seeds and resets with shared cell pairing. Task 8 resamples starts within scenario after averaging policy seeds. Task 9 crosses policy seed and scenario-stratified reset resamples. Web DINOv3 cue-group intervals and RGB localization intervals reuse Task 9’s procedure on the verified rollout rows and per-episode probe scores. [Methods and exact metrics](unified_metrics.json)

{model_table}

Web DINOv3’s pinned snapshot was offline-unavailable during the initial freeze and verified in Task 9. State, Raw RGB and Blind use no Hugging Face weights. Random uses the pinned BabyView architecture and seed 191. Audit versions were Python {audit["python_version"]}, PyTorch {audit["torch_version"]} and Transformers {audit["transformers_version"]}. {source_link("freeze", "Encoder audit record")} · {source_link("web", "Task 9 checkpoint verification")}

**Compute and cost.** The new live videos used one ailab H200 with CUDA encoder inference and offscreen Vulkan, adapter {requested["adapter"]}, `{requested["render_flags"]}`, on `{requested["host"]}`. The script requested `gpu-short` and a 45-minute limit. {accounting} Task 10 used $0.00 in Lambda compute. The prior v1 cumulative estimate was **${cost:.2f}**, plus **${v2_cost:.2f}** for v2, for **${cost + v2_cost:.2f} of the $100 ceiling**. The v1 ledger records estimates through confirmed shutdown and has no invoice verification. {source_link("cost", "Lambda cost ledger")}

**Build commands.** Start at the repository root. Use the following environment and Python entry points. Install `imageio` and `imageio-ffmpeg` for the videos, and `WeasyPrint` for the PDF, into a writable dependency directory on Della. The batch script mounts the project and Unreal Engine read-only and permits writes to the new demo output directory. [Render script](../../benchmark_v2/make_demo_videos_v2a.py) · [Batch script](../../benchmark_v2/make_demo_videos_v2a.sbatch) · [Report script](../../benchmark_v2/make_final_report_v2a.py)

```bash
unset HF_TOKEN HUGGING_FACE_HUB_TOKEN
export HF_HOME=/scratch/gpfs/BRENDEN/changho/hf_home
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export HF_HUB_DISABLE_IMPLICIT_TOKEN=1
python=/home/cs1095/.conda/envs/dinov3/bin/python
export TASK10_VIDEO_DEPS=/scratch/gpfs/BRENDEN/changho/.task10-python
export PYTHONPATH="$TASK10_VIDEO_DEPS:/scratch/gpfs/BRENDEN/changho/.task10-pdf"
"$python" -B -m pilot.unreal.benchmark_v2.make_demo_videos_v2a frozen
sbatch --qos=gpu-short --output="$PWD/pilot/unreal/results/demo_videos_v2a/slurm-%j.log" \
    pilot/unreal/benchmark_v2/make_demo_videos_v2a.sbatch
# After the render completes
"$python" -B -m pilot.unreal.benchmark_v2.make_final_report_v2a
```

## Appendix A. Della submissions

Historical launch receipts carry the individual array task IDs, hardware and execution details. The table gives the parent submissions and recorded worker IDs.

{jobs}

## Appendix B. Frozen SHA-256 inventory

{hashes}
"""


FIGURE_CAPTIONS = (
    "Visual factorial and paired interaction estimates",
    "Sample-efficiency curves and 95% confidence bands",
    "Matched held-out transfer by split",
    "Cue-grounding probes and closed-loop intervention",
    "Signed cell-by-scenario success differences",
)

CSS = """
@page {
  size: A4;
  margin: 14mm 15mm 15mm;
  @bottom-left { content: "ChildPlay Stationary Core v2a"; font-size: 9pt; color: #465969; }
  @bottom-right { content: counter(page); font-size: 9pt; color: #465969; }
}
@page figure {
  size: A4 landscape;
  margin: 12mm 12mm 13mm;
}
body { font: 10.4pt / 1.35 "DejaVu Sans", sans-serif; color: #152333; }
h1 { font-size: 28pt; letter-spacing: -.7pt; line-height: 1.1; margin: 0 0 9mm; }
h2 { font-size: 17pt; line-height: 1.18; margin: 0 0 4mm; break-after: avoid; }
p { margin: 0 0 3.2mm; orphans: 3; widows: 3; }
section + section h2 { margin-top: 5mm; }
a { color: #135C83; text-decoration: none; }
table { border-collapse: collapse; width: 100%; margin: 2.7mm 0 4.3mm; font-size: 8.6pt; }
thead { background: #e9f0f5; color: #142c40; }
th, td { padding: 1.35mm 1.35mm; text-align: left; vertical-align: top; border-bottom: .3pt solid #CAD6DF; }
tr { break-inside: avoid; }
table + p { margin-top: 3mm; }
code { font: 8.1pt "DejaVu Sans Mono", monospace; overflow-wrap: anywhere; }
pre { white-space: pre-wrap; padding: 3mm; background: #f0f4f7; break-inside: avoid; }
li { margin-bottom: 1.5mm; break-inside: avoid; }
.cover { padding-top: 8mm; }
.cover td:nth-child(n+2) { white-space: nowrap; }
.division { break-before: page; }
.suite { font-size: 10pt; }
.suite p { margin-bottom: 2.5mm; }
.suite table { margin: 2mm 0 2.8mm; }
.suite ul { margin-top: 2mm; padding-left: 6mm; }
.ledger th:nth-child(2) { width: 64%; }
.hashes th:last-child { width: 64%; }
.hashes td:nth-child(2) code { white-space: nowrap; font-size: 7.8pt; }
.plate { page: figure; break-before: page; margin: 0; text-align: center; }
.plate h2 { text-align: left; font-size: 13pt; margin: 0 0 3mm; }
.plate img { display: block; margin: 0 auto; max-width: 100%; max-height: 163mm; object-fit: contain; }
"""


def write_report(m, data, manifest):
    from markdown import markdown
    from weasyprint import HTML

    results, separator, cue = experiments(m).partition("## 6.")
    reproduction, appendix_a, ledger = reproducibility(data, manifest).partition(
        "## Appendix A."
    )
    ledger, appendix_b, hashes = ledger.partition("## Appendix B.")
    require(all((separator, appendix_a, appendix_b)), "Report sections are incomplete")
    sections = [
        ("cover", executive(m, data)),
        ("division", qualification(data)),
        ("division", results),
        ("division", separator + cue),
        ("division suite", video_guide(manifest) + "\n" + scope(data)),
        ("division", reproduction),
        ("division ledger", appendix_a + ledger),
        ("division hashes", appendix_b + hashes),
    ]
    sections.extend(
        ("plate", f"## Figure {i}. {caption}\n\n![{caption}]({path})\n")
        for i, (caption, path) in enumerate(
            zip(FIGURE_CAPTIONS, FIGURES, strict=True), start=1
        )
    )
    report = "\n".join(section.strip() + "\n" for _, section in sections)
    for target in re.findall(r"\]\(([^)]+)\)", report):
        require((OUT / target).is_file(), f"Broken report link: {target}")
    local = OUT / "benchmark_report.md"
    local.write_text(report)
    content = "".join(
        f'<section class="{style}">'
        + markdown(section, extensions=["tables", "fenced_code"])
        + "</section>"
        for style, section in sections
    )
    html = '<!doctype html><html lang="en"><meta charset="utf-8"><title>ChildPlay Stationary Core v2a</title>'
    html += f"<style>{CSS}</style>{content}</html>"
    temp = OUT / "benchmark_report.partial.pdf"
    HTML(string=html, base_url=OUT.as_uri() + "/").write_pdf(temp)
    temp.replace(OUT / "benchmark_report.pdf")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--report-only",
        action="store_true",
        help="Reuse the generated metrics and figures",
    )
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = read(VIDEOS / "video_manifest.json")
    require(
        len(manifest["videos"]) == 5
        and all(
            checksum(VIDEOS / v["file"]) == v["sha256"] for v in manifest["videos"]
        ),
        "Incomplete or changed demo video suite",
    )
    data = {key: read(RESULTS / path) for key, path in SOURCES.items()}
    if args.report_only:
        value = read(OUT / "unified_metrics.json")
        require(
            all(
                checksum(OUT / source["path"]) == source["sha256"]
                for source in value["sources"].values()
            ),
            "Frozen inputs differ from previously generated metrics",
        )
    else:
        value = metrics(data)
        json_write(OUT / "unified_metrics.json", value)
        figures(value)
    write_report(value, data, manifest)


if __name__ == "__main__":
    main()
