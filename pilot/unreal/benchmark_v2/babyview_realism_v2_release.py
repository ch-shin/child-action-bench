"""Generate the simulator-only gallery and aggregate HD audit artifacts."""

import json

import numpy as np
from PIL import Image, ImageDraw

from .babyview_realism_audit import SITUATIONS, privacy
from .babyview_realism_v2 import GENERATIONS, OUT
from .verify_babyview_envs import INK, PAPER, font

VIEWS = ("head", "fixed")


def gallery(runtime, destination):
    names = (GENERATIONS[0], GENERATIONS[2], GENERATIONS[3])
    width, height = 264, 198
    image = Image.new("RGB", (6 * width + 56, 7 * (height + 26) + 64), PAPER)
    draw = ImageDraw.Draw(image)
    for group, name in enumerate(names):
        draw.text((24 + group * 2 * width, 8), name, font=font(25, True), fill=INK)
        for index, view in enumerate(VIEWS):
            draw.text(
                (24 + (group * 2 + index) * width, 39), view, font=font(16), fill=INK
            )
    for row, situation in enumerate(SITUATIONS):
        y = 64 + row * (height + 26)
        draw.text(
            (24, y), situation.replace("_", " ").title(), font=font(17, True), fill=INK
        )
        for group, number in enumerate((0, 2, 3)):
            for index, view in enumerate(VIEWS):
                with Image.open(runtime / f"{number}_{situation}_{view}.png") as frame:
                    image.paste(
                        frame.resize((width - 6, height - 4), Image.Resampling.LANCZOS),
                        (24 + (group * 2 + index) * width, y + 24),
                    )
    image.save(destination)


def statistic(summary, metric):
    return summary["frame_statistics"][metric]["mean"]


def plot(result, destination):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 2, figsize=(12, 8), layout="constrained")
    fdd, color, appearance, fft = axes.flat
    x = np.arange(len(GENERATIONS))
    labels = ("Core v2a", "BabyView\nEnvs", "Homes Pro", "Homes Pro HD")
    reference = result["real_reference"]["aggregate"]
    sim = result["aggregate_sim"]
    emd = result["photometric_emd"]
    for offset, (name, encoder) in zip(
        (-0.08, 0.08), result["encoders"].items(), strict=True
    ):
        rows = [encoder["generations"][generation] for generation in GENERATIONS]
        bounds = np.array([row["fdd_ci"] for row in rows])
        label = "BabyView DINOv3" if name == "babyview" else "Web DINOv3"
        (line,) = fdd.plot(x + offset, [row["fdd"] for row in rows], "o-", label=label)
        fdd.vlines(x + offset, *bounds.T, color=line.get_color())
    fdd.set(title="A  Frozen encoder distance", ylabel="FDD · 95% bootstrap intervals")
    fdd.legend(frameon=False)
    for offset, metric, label in ((-0.18, "L*", "L*"), (0.18, "chroma", "Chroma")):
        color.bar(x + offset, [emd[g][metric] for g in GENERATIONS], 0.34, label=label)
    color.set(
        title="B  Color distribution distance", ylabel="Wasserstein EMD (Lab units)"
    )
    color.legend(frameon=False)
    edge = appearance.twinx()
    for axis, metric, multiplier, shade, label in (
        (appearance, "dynamic_range", 1, "#ad602c", "Dynamic range"),
        (edge, "canny_density", 100, "#267773", "Canny edge pixels (%)"),
    ):
        real = reference["frame_statistics"][metric]
        _, low, _, high, _ = real["quantiles_05_25_50_75_95"]
        axis.axhspan(low * multiplier, high * multiplier, color=shade, alpha=0.10)
        axis.axhline(real["mean"] * multiplier, color=shade, ls=":", lw=1.3)
        axis.plot(
            x,
            [statistic(sim[g], metric) * multiplier for g in GENERATIONS],
            "o-",
            color=shade,
        )
        axis.set_ylabel(label, color=shade)
    appearance.set_title("C  Range and edges · dotted real means, shaded real IQRs")
    freq = result["radial_frequency_cycles_per_pixel"]
    fft.plot(
        freq, reference["radial_log_power"], color="black", lw=2, label="Real BabyView"
    )
    for g in GENERATIONS:
        fft.plot(freq, sim[g]["radial_log_power"], label=g)
    fft.set(
        title="D  Radial spatial-frequency power",
        xlabel="Cycles per pixel",
        ylabel="Mean log₁₀ power",
        xscale="log",
    )
    fft.legend(frameon=False)
    for axis in (fdd, color, appearance):
        axis.set_xticks(x, labels)
    fig.savefig(destination, dpi=170)
    plt.close(fig)


def qualification(rows):
    inherited = [
        {"scene": row["scene"], "event": event, "view": view}
        for row in rows
        for event, views in row["target_pixels_by_event"].items()
        for view, pixels in views.items()
        if pixels["plain"][1] == pixels["hd"][1] == 0
    ]
    return {
        "inherited_full_occlusions": inherited,
        "scenes": len(rows),
        "exact_chaos": sum(row["exact"] for row in rows),
        "complete_reset_visibility": sum(
            all(
                view["target_visible_pixels"] == view["target_projected_pixels"] > 0
                for view in row["views"].values()
            )
            for row in rows
        ),
        "visibility_and_contrast": sum(
            all(view["pass"] for view in row["views"].values()) for row in rows
        ),
        "minimum_absolute_delta_luma": min(
            view["absolute_delta_luma"]
            for row in rows
            for view in row["views"].values()
        ),
    }


def report(result):
    reference = result["real_reference"]["aggregate"]
    proof = result["qualification"]
    sample = result["matched_frames_per_generation"]
    capture = result["capture"]
    lines = [
        "# Homes Pro HD realism audit",
        "",
        f"Slurm job {capture['job']} used {capture['gpu']} Vulkan. The pooled comparison "
        f"uses {sample} matched head resets per generation across five shared situations. "
        "Shelf and stroller results use 20 resets per supported generation and the same "
        "pooled real reference. The gallery includes all seven situations.",
        "",
        f"Exact native state replay held for **{proof['exact_chaos']}/{proof['scenes']} scenes**. "
        f"**{proof['visibility_and_contrast']}/{proof['scenes']} scenes** passed complete reset "
        "target projection in both views, no new target or goal occlusion loss at sampled "
        "events, and the reset contrast guard of 30. "
        f"The minimum measured absolute luma delta was {proof['minimum_absolute_delta_luma']:.2f}.",
        "",
    ]
    inherited = proof["inherited_full_occlusions"]
    if inherited:
        lines.extend(
            [
                f"Full occlusion was shared by the plain and HD replays at {len(inherited)} "
                "sampled scene/view events. See the event-level target masks in the JSON.",
                "",
            ]
        )
    lines += [
        "| Generation | BabyView FDD | Web FDD | L* EMD | Chroma EMD | Mean dynamic range | Mean Canny edge pixels | FFT slope |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    metrics = ("dynamic_range", "canny_density", "spectrum_slope")
    for generation in GENERATIONS:
        distances = result["photometric_emd"][generation]
        values = [
            encoder["generations"][generation]["fdd"]
            for encoder in result["encoders"].values()
        ] + [distances["L*"], distances["chroma"]]
        summary = result["aggregate_sim"][generation]
        drange, canny, slope = (statistic(summary, key) for key in metrics)
        formatted = " | ".join(f"{value:.5f}" for value in values)
        lines.append(
            f"| {generation} | {formatted} | {drange:.5f} | {canny:.3%} | {slope:.5f} |"
        )
    drange, canny, slope = (statistic(reference, key) for key in metrics)
    lines.extend(
        [
            f"| Real BabyView | — | — | — | — | {drange:.5f} | {canny:.3%} | {slope:.5f} |",
            "",
            "| Situation | Dynamic-range EMD / real IQR (Pro → HD) | Canny EMD / real IQR (Pro → HD) | Chroma EMD (Pro → HD) |",
            "|---|---:|---:|---:|",
        ]
    )
    scales = result["heatmap_reference_iqr"]
    for situation, rows in result["per_situation"].items():
        before, after = (rows[g]["photometric_emd"] for g in GENERATIONS[2:])
        changes = [
            f"{before[key] / scale:.3f} → {after[key] / scale:.3f}"
            for key, scale in (
                ("dynamic_range", scales["dynamic_range"]),
                ("canny_density", scales["canny_density"]),
                ("chroma", 1),
            )
        ]
        lines.append(f"| {situation.replace('_', ' ')} | {' | '.join(changes)} |")
    lines.append("")
    for key, label in (("babyview", "BabyView DINOv3"), ("web-dinov3", "Web DINOv3")):
        scores = result["encoders"][key]["generations"]
        hd = scores[GENERATIONS[-1]]
        change = hd["fdd"] - scores[GENERATIONS[-2]]["fdd"]
        low, high = hd["change_from_previous_ci"][0]
        lines.append(
            f"- {label} FDD changed {change:+.5f} from Pro to HD "
            f"(paired 95% interval {low:+.5f} to {high:+.5f})."
        )
    lines.extend(
        [
            "",
            "The baselines above were rerendered in the same allocation and paired by reset seed "
            "with HD. Historical figures from the first realism audit used a different build.",
            "",
            "Encoder preprocessing, estimators, reference sampling, and paired bootstrap "
            "match the original audit. The JSON includes both encoder intervals, the full "
            "radial FFT curves, and per-scene replay and visibility results.",
            "",
            "- [Matched head and fixed views](realism_v2_before_after.png)",
            "- [Distributional diagnostics](realism_v2_metrics.png)",
            "- [Machine-readable audit](realism_v2_report.json)",
            "",
        ]
    )
    return "\n".join(lines)


def publish(result, runtime):
    result["qualification"] = qualification(result["capture"]["qualification"])
    stage = runtime / "release"
    stage.mkdir(exist_ok=True)
    (stage / "realism_v2_report.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n"
    )
    (stage / "REALISM_V2_SUMMARY.md").write_text(report(result))
    gallery(runtime, stage / "realism_v2_before_after.png")
    plot(result, stage / "realism_v2_metrics.png")
    privacy(stage.iterdir())
    for path in stage.iterdir():
        path.replace(OUT / path.name)
