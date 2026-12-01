"""Build the public results PDF and a synchronized camera preview from verified artifacts."""

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextToPath
from matplotlib.lines import Line2D
import numpy as np
from PIL import Image, ImageDraw, ImageFont

INK = "#162c35"
MUTED = "#48606a"
BLUE = "#286799"
TEAL = "#087f77"
GOLD = "#9c6227"
NAMES = {
    "babyview": "BabyView DINOv3",
    "web-dinov2": "Web DINOv2",
    "random": "Frozen random",
}
COLORS = {"babyview": TEAL, "web-dinov2": BLUE, "random": GOLD}
MODES = list(NAMES)


def read(path):
    return json.loads(path.read_text())


def preview(root):
    d = root / "rgb_checks/push_toy_21000_0"
    a = read(d / "trajectory.json")
    end = a["final"]["step"]
    base = Image.new("RGB", (812, 756), "#faf9f6")
    draw = ImageDraw.Draw(base)
    bold = ImageFont.truetype("DejaVuSans-Bold.ttf", 24)
    norm = ImageFont.truetype("DejaVuSans.ttf", 17)
    draw.text((12, 8), "Push a printed block into the blue square", font=bold, fill=INK)
    draw.text(
        (12, 46),
        "Unreal 5.8.3  /  state-informed expert  /  start 21000  /  same-tick cameras",
        font=norm,
        fill=MUTED,
    )
    for col, view, label in (
        (0, "head", "Seated head camera"),
        (1, "fixed", "Fixed external camera"),
    ):
        x = 12 + col * 404
        draw.text((x, 84), label, font=norm, fill=INK)
        for row, step in ((0, 0), (1, end)):
            y = 112 + row * 325
            with Image.open(d / f"{step:02}_{view}.png") as im:
                base.paste(im, (x, y))
            draw.text(
                (x, y + 294),
                "Start" if row == 0 else f"Released and settled  /  decision {end}",
                font=norm,
                fill=MUTED,
            )
    base.save(root / "benchmark_preview.jpg", quality=94)
    scan_sheet = Image.new("RGB", (732, 325), "#faf9f6")
    draw = ImageDraw.Draw(scan_sheet)
    for col, (asset, name) in enumerate(
        (
            ("baby_car", "Baby car"),
            ("bunny_racer", "Bunny racer"),
            ("crayon_box", "Crayon box"),
        )
    ):
        x = 112 + col * 205
        draw.text((x, 8), name, font=norm, fill=INK)
        for row, finish in enumerate(("photo", "neutral")):
            path = (
                root
                / "scan_preview"
                / asset
                / f"reach_{finish}_21000_0"
                / "00_head.png"
            )
            with Image.open(path) as img:
                tile = img.crop((171, 165, 275, 239)).resize(
                    (196, 139), Image.Resampling.BILINEAR
                )
            scan_sheet.paste(tile, (x, 38 + row * 142))
    draw.text((7, 97), "Photo", font=norm, fill=MUTED)
    draw.text((7, 239), "Neutral", font=norm, fill=MUTED)
    scan_sheet.save(root / "scan_preview.jpg", quality=95)


def figure(title, sub, page):
    fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")
    fig.text(
        0.075,
        0.958,
        "CHILD VIEW TO ACTION",
        color=TEAL,
        fontsize=10,
        weight="bold",
        va="top",
    )
    max_width = fig.get_figwidth() * 72 * 0.85
    title_size = 24
    measure = TextToPath()
    while (
        measure.get_text_width_height_descent(
            title, FontProperties(size=title_size, weight="bold"), False
        )[0]
        > max_width
    ):
        title_size -= 0.5
    fig.text(
        0.075, 0.915, title, color=INK, fontsize=title_size, weight="bold", va="top"
    )
    fig.text(0.076, 0.870, sub, color=MUTED, fontsize=10, va="top")
    fig.add_artist(
        Line2D(
            [0.075, 0.925],
            [0.844, 0.844],
            transform=fig.transFigure,
            color="#c6d7d5",
            lw=0.8,
        )
    )
    fig.text(
        0.075,
        0.032,
        "Seated play  /  Unreal Engine 5.8.3  /  pilot v1",
        color=MUTED,
        fontsize=8,
    )
    fig.text(0.925, 0.032, str(page), color=MUTED, ha="right", fontsize=8)
    return fig


def label(fig, y, text):
    fig.text(0.075, y, text, fontsize=13, weight="bold", color=INK, va="top")


def body(fig, y, text, size=9.8):
    measure = TextToPath()
    font = FontProperties(size=size)
    max_width = fig.get_figwidth() * 72 * 0.85
    words = text.split()
    lines = []
    line = ""
    for word in words:
        candidate = (line + " " + word).strip()
        if (
            line
            and measure.get_text_width_height_descent(candidate, font, False)[0]
            > max_width
        ):
            lines.append(line)
            line = word
        else:
            line = candidate
    lines.append(line)
    fig.text(
        0.075,
        y,
        "\n".join(lines),
        fontsize=size,
        va="top",
        linespacing=1.43,
        color=INK,
    )


def table(fig, bounds, head, data, widths=None, size=9):
    ax = fig.add_axes(bounds)
    ax.axis("off")
    t = ax.table(
        cellText=data,
        colLabels=head,
        colWidths=widths,
        cellLoc="left",
        colLoc="left",
        bbox=[0, 0, 1, 1],
    )
    t.auto_set_font_size(False)
    t.set_fontsize(size)
    for (r, c), cell in t.get_celld().items():
        cell.set_linewidth(0.45)
        cell.set_edgecolor("#d4dedf")
        cell.PAD = 0.075
        if r == 0:
            cell.set_facecolor("#dfece9")
            cell.set_text_props(weight="bold", color=INK)
        else:
            cell.set_facecolor("#ffffff" if r % 2 else "#f4f7f7")
            cell.set_text_props(color=INK)
    return t


def put_image(fig, bounds, path):
    ax = fig.add_axes(bounds)
    ax.axis("off")
    with Image.open(path) as img:
        ax.imshow(np.asarray(img))
    return ax


def save(pdf, fig):
    pdf.savefig(fig)
    plt.close(fig)


def fmt(r):
    a, b = r["ci95"]
    return f"{r['estimate']:+.1f}  [{a:+.1f}, {b:+.1f}]"


def build(root):
    summary = read(root / "summary.json")
    audit = read(root / "audit.json")
    sim = read(root / "simulated_view.json")["head"]
    ref = read(root / "babyview_view_reference.json")["reserved"]
    rate = {(r["mode"], r["task"], r["budget"]): r for r in summary["rates"]}
    gap = {
        (r["comparator"], r["task"], str(r["budget"]), r["contrast"]): r
        for r in summary["paired_contrasts"]
    }
    controls = {(r["mode"], r["task"], r["budget"]): r for r in summary["controls"]}
    cell = {
        (r["mode"], r["task"], r["budget"], r["view"], r["finish"]): r
        for r in summary["cells"]
    }
    destination = root / "benchmark_report.pdf"
    temp = destination.with_suffix(".tmp.pdf")
    with PdfPages(
        temp,
        metadata={
            "Title": "Child view to action | Seated-play benchmark",
            "Author": "Child action benchmark project",
        },
    ) as pdf:
        f = figure(
            "Can frozen vision guide a seated hand?",
            "Two live manipulation tasks, four visual conditions and 100 paired held-out starts.",
            1,
        )
        label(f, 0.816, "Held-out task success")
        handles = []
        for j, task in enumerate(("reach", "push")):
            ax = f.add_axes([0.12 + j * 0.455, 0.525, 0.34, 0.235])
            for mode in MODES:
                points = [rate[mode, task, b]["estimate"] for b in (10, 50)]
                for b, x in ((10, 0), (50, 1)):
                    individual = rate[mode, task, b]["per_seed"]
                    ax.scatter(
                        [x] * 3,
                        individual,
                        s=12,
                        color=COLORS[mode],
                        alpha=0.40,
                        zorder=2,
                    )
                h = ax.plot(
                    [0, 1],
                    points,
                    color=COLORS[mode],
                    marker="o",
                    lw=2.4,
                    label=NAMES[mode],
                )[0]
                if not j:
                    handles.append(h)
            ax.set(
                xlim=(-0.14, 1.14),
                ylim=(-2, 102),
                xticks=[0, 1],
                xticklabels=["10 demos", "50 demos"],
                yticks=[0, 25, 50, 75, 100],
                title=task.capitalize(),
            )
            ax.tick_params(labelsize=8)
            ax.grid(axis="y", lw=0.5, alpha=0.35)
            ax.spines[["top", "right"]].set_visible(False)
            if not j:
                ax.set_ylabel("Success (%)", fontsize=9)
        f.legend(
            handles=handles,
            loc="center",
            bbox_to_anchor=(0.5, 0.48),
            frameon=False,
            ncol=3,
            fontsize=8,
        )
        label(f, 0.441, "Task-balanced success (%)")
        table(
            f,
            [0.075, 0.282, 0.85, 0.125],
            ["Frozen encoder", "10 demos", "50 demos"],
            [
                [
                    NAMES[m],
                    f"{rate[m, 'balanced', 10]['estimate']:.1f}",
                    f"{rate[m, 'balanced', 50]['estimate']:.1f}",
                ]
                for m in MODES
            ],
            widths=[0.55, 0.225, 0.225],
        )
        body(
            f,
            0.249,
            "Markers average both cameras and finishes. Small points show training-seed means. All 144 visual policies acted from the same 100 starts, yielding 14,400 scored rollouts.",
        )
        body(
            f,
            0.134,
            "The random encoder uses the BabyView architecture. Web DINOv2 changes both architecture and pretraining. The planned web DINOv3 comparison requires access to Meta’s gated weights.",
        )
        webgap = gap["web-dinov2", "balanced", "50", "overall_gap"]
        low, high = webgap["ci95"]
        randgap = gap["random", "balanced", "50", "overall_gap"]["estimate"]
        body(
            f,
            0.183,
            f"At 50 demonstrations, BabyView leads web DINOv2 by {webgap['estimate']:.1f} points (paired 95% interval {low:+.1f} to {high:+.1f}) and frozen random features by {randgap:.1f} points.",
        )
        for x, name, url in (
            (
                0.075,
                "BabyView model card",
                "https://huggingface.co/mcxfrank/babyview-dino-vitb16",
            ),
            (
                0.34,
                "Web DINOv2 model card",
                "https://huggingface.co/facebook/dinov2-base",
            ),
            (
                0.64,
                "Web DINOv3 access",
                "https://huggingface.co/facebook/dinov3-vitb16-pretrain-lvd1689m",
            ),
        ):
            f.text(x, 0.061, name, color=TEAL, fontsize=8, url=url)
        save(pdf, f)

        f = figure(
            "What the policy sees and does",
            "The two cameras record a single simulated body and object at the same physics tick.",
            2,
        )
        put_image(f, [0.075, 0.36, 0.85, 0.462], root / "benchmark_preview.jpg")
        label(f, 0.333, "A policy decision advances the world")
        body(
            f,
            0.301,
            "The policy sees one 384 × 288 RGB image and nine hand measurements covering index position, commanded position and velocity. It commands a 3D displacement of up to 1.8 cm. Chaos runs three 30 Hz ticks per decision with physics substeps up to 1/120 s. An episode lasts at most 36 decisions. Object pose, goal coordinates, depth and contact logs are available to the evaluator.",
        )
        label(f, 0.196, "What counts as success")
        body(
            f,
            0.164,
            "Reach requires a right-index impulse against the target. Push requires at least 1 cm of net movement toward the visible goal on index-contact ticks. All fingers must release and the entire rotated collision shape must fit inside the square, with low linear and angular velocity for five consecutive physics ticks. The scorer records the qualifying tick even when it falls between observations.",
        )
        save(pdf, f)

        f = figure(
            "All four visual conditions",
            "Held-out success percentages, averaged across three training seeds. Each entry covers 300 rollouts.",
            3,
        )
        headers = ["Task / demos", "Camera / surface", "BabyView", "Web v2", "Random"]
        payload = []
        for task in ("reach", "push"):
            for budget in (10, 50):
                for i, (view, finish) in enumerate(
                    (
                        ("head", "plain"),
                        ("head", "toy"),
                        ("fixed", "plain"),
                        ("fixed", "toy"),
                    )
                ):
                    payload.append(
                        [
                            f"{task.capitalize()} / {budget}" if i == 0 else "",
                            f"{view} / {finish}",
                        ]
                        + [
                            f"{cell[m, task, budget, view, finish]['percent']:.1f}"
                            for m in MODES
                        ]
                    )
        table(
            f,
            [0.075, 0.212, 0.85, 0.602],
            headers,
            payload,
            [0.23, 0.29, 0.17, 0.16, 0.15],
            8.5,
        )
        body(
            f,
            0.180,
            "The printed and plain blocks use the same mesh, collider, mass and starting state. Location, target color and starting hand position vary by seed. Demonstrations replay exactly across surface conditions. Each camera gets its own policy. Policy trajectories may diverge once their actions differ.",
        )
        body(
            f,
            0.089,
            "The fixed camera sees a smaller target and a smaller goal marker. A viewpoint effect can include differences in visibility and scale.",
        )
        save(pdf, f)

        f = figure(
            "Paired representation differences",
            "BabyView minus each reference, in percentage points. Brackets give paired bootstrap intervals.",
            4,
        )
        for idx, m in enumerate(("web-dinov2", "random")):
            top = 0.808 - idx * 0.306
            label(f, top, NAMES["babyview"] + " minus " + NAMES[m])
            data = []
            for task in ("reach", "push"):
                for b in (10, 50):
                    data.append(
                        [f"{task} / {b}"]
                        + [
                            fmt(gap[m, task, str(b), name])
                            for name in (
                                "overall_gap",
                                "head_minus_fixed_gap",
                                "toy_minus_plain_gap",
                            )
                        ]
                    )
            table(
                f,
                [0.075, top - 0.222, 0.85, 0.181],
                ["Task / demos", "Overall", "Head − fixed gap", "Toy − plain gap"],
                data,
                [0.19, 0.27, 0.27, 0.27],
                7.8,
            )
        body(
            f,
            0.202,
            "Overall averages views and finishes. The head-minus-fixed column measures how much the encoder gap changes with viewpoint, averaging over surface. The toy-minus-plain column averages over viewpoint. Paired percentile intervals resample training seeds and shared reset IDs together across all conditions (5,000 draws). Three training seeds limit precision.",
        )

        def reach10(mode, view):
            return np.mean(
                [
                    cell[mode, "reach", 10, view, surface]["percent"]
                    for surface in ("plain", "toy")
                ]
            )

        body(
            f,
            0.116,
            f"At 10 demonstrations, BabyView reached less often than web DINOv2 from the head camera ({reach10('babyview', 'head'):.1f}% versus {reach10('web-dinov2', 'head'):.1f}%) and more often from the fixed camera ({reach10('babyview', 'fixed'):.1f}% versus {reach10('web-dinov2', 'fixed'):.1f}%). At 50 demonstrations the paired reach interaction was close to zero.",
        )
        save(pdf, f)

        f = figure(
            "Contact, camera and learning checks",
            "The cube qualifies for reach and push. Each physics check uses explicitly seeded starts.",
            5,
        )
        label(f, 0.815, "Independent success checks")
        table(
            f,
            [0.075, 0.60, 0.85, 0.175],
            ["Controller / intervention", "Reach", "Push"],
            [
                ["State-informed expert, each surface", "100 / 100", "100 / 100"],
                ["Elevated miss", "0 / 100", "0 / 100"],
                ["Push away from the goal", "—", "0 / 100"],
                [
                    "Learned state, 50 demos",
                    ", ".join(
                        f"{x:.0f}" for x in controls["state", "reach", 50]["per_seed"]
                    ),
                    ", ".join(
                        f"{x:.0f}" for x in controls["state", "push", 50]["per_seed"]
                    ),
                ],
                [
                    "8 × 8 RGB and hand state, 50 demos",
                    ", ".join(
                        f"{x:.0f}" for x in controls["rgb", "reach", 50]["per_seed"]
                    ),
                    ", ".join(
                        f"{x:.0f}" for x in controls["rgb", "push", 50]["per_seed"]
                    ),
                ],
                [
                    "Hand state only, 50 demos",
                    ", ".join(
                        f"{x:.0f}" for x in controls["blind", "reach", 50]["per_seed"]
                    ),
                    ", ".join(
                        f"{x:.0f}" for x in controls["blind", "push", 50]["per_seed"]
                    ),
                ],
            ],
            [0.51, 0.245, 0.245],
        )
        body(
            f,
            0.57,
            "Learned controls show successes per 100 starts for each seed. Coarse RGB uses the plain block and head camera. The core expert’s largest measured penetration into the support was below 0.02 mm. Every accepted demonstration was replayed. Across the 108 paired trajectories, the action, proprioception and object/goal arrays matched exactly across surfaces.",
        )
        label(f, 0.463, "How well the head camera matches seated play")
        mets = (
            ("median_luma", "Median luminance"),
            ("contrast_p90_p10", "90th–10th percentile contrast"),
            ("hand_detected", "Detected hand fraction"),
            ("largest_hand_box_area", "Detected hand image-area fraction"),
            ("hand_vertical_center", "Detected hand vertical center"),
        )
        table(
            f,
            [0.075, 0.266, 0.85, 0.155],
            ["Measurement", "Reserved BabyView", "Simulated head"],
            [
                [
                    n,
                    f"{ref['metrics'][k]['mean']:.3f}",
                    f"{sim['metrics'][k]['mean']:.3f}",
                ]
                for k, n in mets
            ],
            [0.49, 0.27, 0.24],
        )
        body(
            f,
            0.235,
            "BabyView averages weight each child equally (117 frames, 16 reserved children). Simulator averages weight each trajectory equally (112 sampled frames, 24 rendered trajectories). Hand size and location are conditional on a detection. Automatic labels and hand detections can miss hands. The head camera shows hands more consistently and has lower contrast.",
        )
        body(
            f,
            0.115,
            "Across 340 matched audit frames, the target covered a median of 179 visible input pixels in the head view and 123 in the fixed view. The goal medians were 76 and 31 on 246 push frames. A private blinded framing, hand-scale, occlusion and lighting review still needs human ratings.",
        )
        save(pdf, f)

        f = figure(
            "Does the policy react and transfer?",
            "Secondary probes use the 50-demo BabyView head-camera policy trained on the plain cube.",
            6,
        )
        label(f, 0.814, "Unexpected lateral target shift")
        data = []
        for side, name in ((0, "Unshifted"), (-1, "5 cm left"), (1, "5 cm right")):
            data.append(
                [name]
                + [
                    f"{summary['shift'][str(side) + '|' + o]['percentage']:.1f}%"
                    for o in ("live", "initial")
                ]
            )
        table(
            f,
            [0.075, 0.667, 0.85, 0.105],
            ["Move after decision two", "Live image", "Initial image held"],
            data,
            [0.5, 0.25, 0.25],
        )
        body(
            f,
            0.635,
            "Both policies continue to receive current hand state. Each comparison uses the same 50 held-out starts and three training seeds. The expert recovered on 100 of 100 development starts in each direction. The imposed jump clears prior contact history.",
        )
        label(f, 0.523, "Previously unseen rigid meshes")
        names = [
            ("baby_car", "Baby car"),
            ("bunny_racer", "Bunny racer"),
            ("crayon_box", "Crayon box"),
        ]
        data = []
        for asset, display in names:
            line = [display]
            for task in ("reach", "push"):
                oracle = audit["scan_expert"][asset][task + "_photo"]["successes"]
                x = summary["geometry_transfer"].get("babyview|" + task + "|" + asset)
                line += [
                    f"{oracle} / 100",
                    f"{x['percentage']:.1f}%" if x else "Below gate",
                ]
            data.append(line)
        table(
            f,
            [0.075, 0.340, 0.85, 0.14],
            [
                "Held-out object",
                "Expert reach",
                "Policy reach",
                "Expert push",
                "Policy push",
            ],
            data,
            [0.245, 0.19, 0.19, 0.19, 0.185],
            8.3,
        )
        body(
            f,
            0.310,
            "Photo meshes share the action API and use their own convex collision decomposition. The 95/100 expert gate applies separately to each skill and mesh. Learned values use 100 unseen starts × three seeds per qualified mesh and task. Two wheeled toys and a crayon box give object-specific evidence. A wider inventory is needed to estimate category-level transfer.",
        )
        body(
            f,
            0.192,
            "One room, one seated body and one target per episode constrain the interpretation. The next comparison should prioritize the matched web DINOv3 checkpoint, blinded camera ratings, then held-out rooms, distractors and more independent object families.",
        )
        matched = sum(k["outcome_agreement"] for k in summary["hardware_sensitivity"])
        largest = max(
            abs(k["original_successes"] - k["replicate_successes"])
            for k in summary["hardware_sensitivity"]
        )
        body(
            f,
            0.084,
            f"Across six 100-start replays on RTX PRO 6000 and full A100, {matched}/600 outcomes agreed. The largest absolute change in success rate was {largest} percentage points.",
        )
        save(pdf, f)

        f = figure(
            "Transfer across objects and encoders",
            "Photo-textured meshes were excluded from the demonstrations for all three encoders.",
            7,
        )
        data = []
        for t, a, display in (
            ("reach", "baby_car", "Baby car"),
            ("reach", "bunny_racer", "Bunny racer"),
            ("reach", "crayon_box", "Crayon box"),
            ("push", "baby_car", "Baby car"),
        ):
            data.append(
                [t.capitalize(), display]
                + [
                    f"{summary['geometry_transfer'][m + '|' + t + '|' + a]['percentage']:.1f}%"
                    for m in MODES
                ]
            )
        table(
            f,
            [0.075, 0.633, 0.85, 0.17],
            ["Task", "Held-out mesh", "BabyView", "Web v2", "Random"],
            data,
            [0.15, 0.28, 0.20, 0.19, 0.18],
            9,
        )
        body(
            f,
            0.598,
            "Each value averages the three 50-demo policies on the same 100 starts. All policies trained on a plain cube from the head camera. A move to a photo-textured mesh changes both appearance and contact geometry. The individual meshes are the unit of generalization.",
        )
        label(f, 0.483, "Did the index make contact on unsuccessful pushes?")
        fail = []
        for m in MODES:
            subset = [
                x
                for x in summary["cells"]
                if x["task"] == "push" and x["budget"] == 50 and x["mode"] == m
            ]
            a = sum(r["failures_without_index_contact"] for r in subset)
            b = sum(r["failures_with_index_contact"] for r in subset)
            fail.append([NAMES[m], str(a), str(b), str(a + b)])
        table(
            f,
            [0.075, 0.30, 0.85, 0.135],
            [
                "50 demos, core cube",
                "No index contact",
                "Index contact",
                "All failures",
            ],
            fail,
            [0.34, 0.23, 0.21, 0.22],
            8.7,
        )
        body(
            f,
            0.263,
            "Each encoder made 1,200 attempts. Index contact can move the prop while leaving it outside the goal or still touching the hand.",
        )
        put_image(f, [0.075, 0.065, 0.85, 0.165], root / "scan_preview.jpg")
        f.text(
            0.075,
            0.05,
            "Identical head-camera crops of native renders at start 21000. Both surfaces use the same collision hulls.",
            color=MUTED,
            fontsize=8,
        )
        save(pdf, f)
    temp.replace(destination)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("results", type=Path)
    p.add_argument("--preview-only", action="store_true")
    a = p.parse_args()
    preview(a.results)
    if not a.preview_only:
        build(a.results)


if __name__ == "__main__":
    main()
