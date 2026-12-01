"""Build the ChildPlay v2b report and copy the offline site's figures.

From the repository root, run this module with Pillow and ReportLab installed.
Use --render-pages DIRECTORY with PyMuPDF installed to export and audit page PNGs.
"""

import argparse
from functools import partial
from html import escape
from io import BytesIO
from pathlib import Path
from shutil import copyfile

from PIL import Image as PillowImage
from reportlab import rl_config
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[3]
RESULTS = ROOT / "pilot/unreal/results"
RELEASE = RESULTS / "childplay_v2b_release"
ASSETS = ROOT / "docs/assets"
PDF = RELEASE / "childplay_v2b_technical_report.pdf"
FIGURES = {
    "childplay_v2b_hero": "childplay_v2b_release",
    "stationary_28_overview": "core_v2b_stationary_28",
    "new_skills_keymoments": "v2b_new_skills",
    "bimanual_keymoments": "v2b_bimanual",
    "locomotion_keymoments": "v2b_locomotion",
    "multistep_keymoments": "v2b_multistep",
    "babyview_homes_pro_showcase": "babyview_homes_pro_v2b",
    "pbr_materials_before_after": "v2b_photoreal_assets",
    "babyview_realism_diagnostics": "v2b_realism_audit",
    "read_qa_showcase": "v2b_read_qa",
    "hybrid_buffers_showcase": "v2b_hybrid_buffers",
    "multimodal_goal_and_dr_showcase": "v2b_multimodal_api",
    "studio_v2b_screenshot": "v2b_eval_kit",
}
WIDTH = 516
INK = colors.HexColor("#142941")
TEAL = colors.HexColor("#096958")
MUTED = colors.HexColor("#40586a")
PALE = colors.HexColor("#edf4f2")
RULE = colors.HexColor("#d4e3e1")

STYLES = {
    "title": ParagraphStyle(
        "title",
        fontName="Helvetica-Bold",
        fontSize=31,
        leading=33,
        textColor=INK,
        spaceAfter=9,
    ),
    "body": ParagraphStyle(
        "body",
        fontName="Helvetica",
        fontSize=10,
        leading=13.4,
        textColor=INK,
        spaceAfter=8,
    ),
    "label": ParagraphStyle(
        "label",
        fontName="Helvetica-Bold",
        fontSize=9,
        leading=11,
        textColor=TEAL,
        spaceAfter=8,
    ),
    "section": ParagraphStyle(
        "section",
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=15,
        textColor=INK,
        spaceBefore=5,
        spaceAfter=5,
    ),
    "caption": ParagraphStyle(
        "caption", fontName="Helvetica", fontSize=8.3, leading=10.7, textColor=MUTED
    ),
    "cell": ParagraphStyle(
        "cell", fontName="Helvetica", fontSize=8.7, leading=11.2, textColor=INK
    ),
    "head": ParagraphStyle(
        "head",
        fontName="Helvetica-Bold",
        fontSize=8.7,
        leading=11.2,
        textColor=colors.white,
    ),
    "code": ParagraphStyle(
        "code",
        fontName="Courier",
        fontSize=7.2,
        leading=9.2,
        textColor=INK,
        spaceAfter=6,
    ),
}


def paragraph(text, style="body"):
    return Paragraph(text, STYLES[style])


section = partial(paragraph, style="section")
caption = partial(paragraph, style="caption")


def table(widths, header, *rows):
    cells = [
        [paragraph(escape(str(cell)), "head" if index == 0 else "cell") for cell in row]
        for index, row in enumerate((header, *rows))
    ]
    result = Table(cells, colWidths=widths, hAlign="LEFT")
    result.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), INK),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [PALE, colors.white]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                ("LINEBELOW", (0, -1), (-1, -1), 0.5, RULE),
            ]
        )
    )
    return result


def figure(name, label, width, height):
    path = ASSETS / f"{name}.png"
    with PillowImage.open(path) as source:
        scale = min(width / source.width, height / source.height)
        display_width, display_height = source.width * scale, source.height * scale
        raster = source.convert("RGB")
        raster.thumbnail(
            (round(display_width * 270 / 72), round(display_height * 270 / 72)),
            PillowImage.Resampling.LANCZOS,
        )
        buffer = BytesIO()
        raster.save(buffer, format="PNG")
    graphic = Image(buffer, display_width, display_height)
    graphic.hAlign = "LEFT"
    return [graphic, Spacer(1, 4), caption(label)]


def figures(*columns):
    """Lay out captioned image columns with a consistent gutter."""
    result = Table(
        [[content for _, content in columns]],
        colWidths=[width for width, _ in columns],
        hAlign="LEFT",
    )
    result.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    return result


def report_pages():
    yield [
        paragraph("BENCHMARK TECHNICAL SPECIFICATION  /  DECEMBER 2026", "label"),
        paragraph("ChildPlay v2b", "title"),
        paragraph(
            "Child-height simulation for physical play, visual reasoning, and geometry."
        ),
        *figure(
            "childplay_v2b_hero",
            "Synthetic benchmark views from nine ChildPlay v2b scenarios.",
            WIDTH,
            228,
        ),
        section("Executive summary"),
        paragraph(
            "ChildPlay links what an agent sees at child height with what it can do. "
            "The v2b release expands the frozen stationary benchmark to 48 scenarios, "
            "adds crawling, walking, bimanual manipulation and continuous tasks, and "
            "standardizes evaluation across Write, Read, Homes and Hybrid. "
            "Qualification uses scripted experts, replay and negative controls."
        ),
        section("Release comparison"),
        table(
            [106, 171, 239],
            ["Capability", "core-v2a-paper1 · bdb0997", "childplay-v2b"],
            [
                "Scenario inventory",
                "8 scenarios · 4 skills · 2 settings",
                "48 scenarios · 13 skill/sequence labels · 9 settings/routes",
            ],
            [
                "Physical control",
                "Stationary reach, lift, push and open",
                "Expanded stationary, locomotion, bimanual and two-stage play",
            ],
            [
                "Visual conditions",
                "Plain/playroom, neutral/familiar, Head/Fixed",
                "35 PBR homes, 5 light presets, 3 clutter levels, Head/Fixed",
            ],
            [
                "Goals and reasoning",
                "Studio RGB goal cue",
                "Reference and studio cues, text, visual randomization, 1,600 QA rows",
            ],
            [
                "Geometry and review",
                "RGB and native audit telemetry",
                "Aligned depth, instances, normals, scene graphs and Studio v2b",
            ],
        ),
    ]
    yield [
        paragraph("WRITE  /  SCENARIO INVENTORY", "label"),
        paragraph("Expanded scenario and skill taxonomy", "title"),
        paragraph(
            "48 scenarios span 13 skill and sequence labels across nine situations "
            "and routes. The stationary settings are floor, highchair, table, shelf, "
            "book nook, patio and stroller. Crawl and walk extend the inventory."
        ),
        table(
            [121, 48, 347],
            ["Group", "Cases", "Skills and sequences"],
            ["Classic stationary", "28", "Reach, lift, push, place, open"],
            ["New single-hand", "6", "Stack, insert, pull drawer"],
            ["Locomotion", "4", "Crawl or walk, followed by reach or lift"],
            ["Bimanual", "4", "Bimanual lift, hold and open"],
            ["Continuous", "6", "Lift then push, push then lift, lift then reach"],
        ),
        figures(
            (
                196,
                figure(
                    "stationary_28_overview", "Classic stationary inventory.", 188, 349
                ),
            ),
            (
                320,
                [
                    *figure(
                        "new_skills_keymoments",
                        "Stack, insert and pull drawer.",
                        312,
                        145,
                    ),
                    Spacer(1, 9),
                    *figure(
                        "bimanual_keymoments",
                        "Two hands lift or stabilize and open.",
                        312,
                        189,
                    ),
                ],
            ),
        ),
        paragraph(
            "Track-level expert qualification recorded 11,188/11,200 classic stationary "
            "successes, 600/600 new single-hand successes and 400/400 bimanual successes. "
            "Classic stationary coverage includes the eight frozen Paper 1 scenarios."
        ),
    ]
    yield [
        paragraph("WRITE  /  APPROACH AND CONTINUITY", "label"),
        paragraph("Locomotion and long-horizon play", "title"),
        paragraph(
            "Crawl and walk begin 34–46 cm behind the workspace. The expert steers "
            "toward the target and aligns to manipulate it. Continuous tasks use one reset "
            "and up to 200 decisions at 10 Hz, with order and state preservation checks."
        ),
        figures(
            (
                258,
                figure(
                    "locomotion_keymoments",
                    "Locomotion before and after the camera update.",
                    250,
                    156,
                ),
            ),
            (
                258,
                figure(
                    "multistep_keymoments",
                    "Continuous episodes at four milestones.",
                    250,
                    156,
                ),
            ),
        ),
        section("Track qualification"),
        table(
            [148, 118, 110, 140],
            ["Track", "Expert success", "Action replay", "False positives"],
            ["Locomotion · NullRHI", "1,600/1,600", "80/80 trajectory", "0/280"],
            ["Continuous · NullRHI", "600/600 full", "30/30 exact", "0/90 full"],
            ["Locomotion · Vulkan", "80/80", "—", "—"],
            ["Continuous · Vulkan", "3/3 full", "3/3 exact parity", "—"],
        ),
        paragraph(
            "Locomotion passed 100/100 per scenario per split and 320/320 frozen "
            "regression starts. Of 80 replays, 78 had identical raw audit records. "
            "Each of six continuous scenarios passed 100/100 for each stage and the "
            "full sequence, with 5/5 replays. Idle, stage-1-only and "
            "wrong-order controls each scored 0/30 full successes."
        ),
        section("Locomotion visibility at reset"),
        table(
            [112, 110, 92, 110, 92],
            ["Scenario", "Head median", "Head min.", "Fixed median", "Fixed min."],
            ["Crawl / reach", "15 → 509", "169", "7 → 181", "88"],
            ["Crawl / lift", "16 → 509", "169", "7 → 181", "88"],
            ["Walk / reach", "12 → 369", "126", "7.5 → 156", "66"],
            ["Walk / lift", "12 → 369", "126", "7.5 → 156", "66"],
        ),
        Spacer(1, 6),
        caption(
            "Visible target pixels at 224 × 168 across 20 matched starts per scenario. "
            "Medians show before → after. Minima are after. All starts cleared 48 pixels in "
            "both views. Across 2,788 observations per view, Head had zero target losses "
            "and Fixed had three during one crawl/lift raised hold."
        ),
    ]
    yield [
        paragraph("HOMES  /  ENVIRONMENT DESIGN", "label"),
        paragraph("BabyView-grounded synthetic homes", "title"),
        paragraph(
            "Homes Pro crosses five architectural styles with seven stationary settings "
            "for 35 PBR homes. Aggregate visual priors guide synthetic appearance. "
            "The benchmark crosses the homes with five lighting presets and three clutter "
            "densities for 525 design cases."
        ),
        figures(
            (
                248,
                figure(
                    "babyview_homes_pro_showcase",
                    "Homes Pro across seven settings.",
                    240,
                    421,
                ),
            ),
            (
                268,
                [
                    *figure(
                        "pbr_materials_before_after",
                        "Material appearance before and after PBR.",
                        260,
                        178,
                    ),
                    section("Six physical materials"),
                    paragraph(
                        "Tile, carpet, foam mat, plaster, cabinet wood and grass."
                    ),
                    section("Five lighting presets"),
                    paragraph(
                        "Morning window, midday bright, warm lamp evening, "
                        "overcast diffused and golden afternoon."
                    ),
                    section("Twelve additional toys"),
                    paragraph("Four sippy cups, four trains and four plush toys."),
                ],
            ),
        ),
        section("Default capture audit"),
        paragraph(
            "35/35 successful replays matched all 840 recorded native states. All homes "
            "met the released full-projection visibility and reset contrast criteria. The "
            "minimum absolute luma gap was 48.42 on the 8-bit scale. The original "
            "48-pixel gate passed 30/35. Five shelf Fixed views showed all 39 projected "
            "pixels. Coverage of the 525 cases requires engine evaluation."
        ),
    ]
    yield [
        paragraph("HOMES  /  DISTRIBUTIONAL DIAGNOSTICS", "label"),
        paragraph("What the realism audit measures", "title"),
        paragraph(
            "Frozen encoders and photometric statistics compare 800 pooled reference "
            "frames with 100 matched simulator resets per generation across five shared "
            "situations. Lower distance indicates a closer distribution for that metric."
        ),
        *figure(
            "babyview_realism_diagnostics",
            "Panels A–D summarize embedding, photometric, "
            "spatial-frequency and situation-level gaps using aggregate reference data.",
            WIDTH,
            355,
        ),
        section("Embedding and lightness"),
        paragraph(
            "BabyView-encoder FDD fell from 1.15202 (Core) and 1.15102 (legacy) to "
            "1.07069 (Pro), down 7.1% and 7.0%. The paired legacy-to-Pro 95% interval "
            "was [−0.08475, −0.05229]. Web-encoder FDD rose from 1.39569 (Core) to "
            "1.41988 (Pro). L* EMD fell from 19.67156 to 10.69093 to 10.39140."
        ),
        section("Spatial frequency and Panel D"),
        paragraph(
            "Pro high-frequency fraction (0.05642) approached the reference (0.05398), "
            "while mean FFT slope steepened to −2.73133 versus −2.55782 in the reference. "
            "Mean Canny density remained 0.02876 versus 0.07260. Panel D shows dynamic "
            "range as the largest Pro gap in six of seven situations (2.49 reference "
            "IQRs on floor). Spectrum slope leads in book nook. Pro FDD is lowest for highchair "
            "(1.22224) and highest for patio (1.39193)."
        ),
        caption(
            "Maximum clutter left 79/100 matched shared-situation Head views pixel-identical "
            "and raised BabyView FDD to 1.07867. Pooled, unlabeled reset views mix appearance "
            "and scene composition and provide limited evidence about dynamic realism."
        ),
    ]
    yield [
        paragraph("VIDEOCOS  /  READ, WRITE AND HYBRID", "label"),
        paragraph("From visual evidence to action", "title"),
        paragraph(
            "VideoCoS connects reasoning about RGB episodes, executing goal-conditioned "
            "tasks and inspecting synchronized geometry. These interfaces share synthetic "
            "evidence and support distinct evaluation protocols."
        ),
        figures(
            (
                273,
                [
                    *figure(
                        "read_qa_showcase",
                        "Read questions from synthetic episodes.",
                        265,
                        225,
                    ),
                    Spacer(1, 8),
                    *figure(
                        "multimodal_goal_and_dr_showcase",
                        "Write cues and appearance randomization.",
                        265,
                        150,
                    ),
                ],
            ),
            (
                243,
                figure(
                    "hybrid_buffers_showcase",
                    "Aligned Hybrid buffers across cameras.",
                    235,
                    382,
                ),
            ),
        ),
        table(
            [74, 442],
            ["Interface", "Inputs, outputs and scope"],
            [
                "Read",
                "400 dev and 1,200 test rows cover relative position, proximity, push "
                "direction and articulated or lifted outcomes. Q5 groups eight matched views. "
                "Report agreement together with correctness.",
            ],
            [
                "Write",
                "Studio or reference RGB cue, instruction and paraphrases, plus "
                "contrast-guarded randomization. Uncovered reference combinations use "
                "a studio fallback with provenance. Gymnasium and RLDS metadata are provided.",
            ],
            [
                "Hybrid",
                "RGB-aligned depth, canonical instance segmentation, camera normals "
                "and 3D scene graph. The scored sample spans 12 ticks and two calibrated views "
                "and uses some reconstructed geometry proxies.",
            ],
        ),
        Spacer(1, 7),
        caption(
            "The exposure audit found that one published v2a budget-50 selection included 78 of "
            "135 Read test source episodes. Verify source-episode and gold-label exposure "
            "before making held-out claims."
        ),
    ]
    yield [
        paragraph("RELEASE  /  EVALUATION AND REPRODUCTION", "label"),
        paragraph("Studio, scoring and release pins", "title"),
        figures(
            (
                217,
                figure(
                    "studio_v2b_screenshot",
                    "ChildPlay Studio v2b replay explorer.",
                    209,
                    225,
                ),
            ),
            (
                299,
                [
                    section("2,273 standardized cases"),
                    paragraph(
                        "144 Write, 1,600 Read, 525 Homes and four Hybrid cases. "
                        "Studio provides archived synthetic media and live resets "
                        "with a provisioned Unreal runtime."
                    ),
                    table(
                        [63, 53, 65, 55, 55],
                        ["Agent", "Write", "Read test", "Homes", "Hybrid"],
                        ["Oracle", "100.00", "100.00", "100.00", "100.00"],
                        ["Random", "31.25", "45.33", "0.19", "71.75"],
                    ),
                    Spacer(1, 5),
                    caption(
                        "offline-reference-v1, percent. These CPU diagnostics use released "
                        "references. Engine policy scores require engine trials."
                    ),
                ],
            ),
        ),
        section("Privacy guarantee"),
        paragraph(
            "The release contains synthetic imagery, synthetic home programs and "
            "aggregate BabyView statistics. The release checker recorded 0 restricted "
            "BabyView matches."
        ),
        section("Reproduce the frozen releases in separate worktrees"),
        Preformatted(
            "git worktree add --detach ../childplay-paper1 refs/tags/core-v2a-paper1\n"
            '(cd ../childplay-paper1 && test "$(git rev-parse HEAD)" = \\\n'
            "  bdb0997f7172ed9c650603da9ba1a71b475261db && \\\n"
            "  git ls-files pilot/unreal/results/core_v2a_report pilot/unreal/results/core_v2a_freeze)\n"
            "\n"
            "git worktree add --detach ../childplay-v2b refs/tags/childplay-v2b\n"
            '(cd ../childplay-v2b && test "$(git rev-parse HEAD)" = \\\n'
            "  a0dba932025be537be439eee41d3e97c1e6c7b3e)\n"
            "\n"
            "git worktree add --detach ../childplay-v2b-eval a6dbfa8d14feae415e47638b10df38590fbb9dc9\n"
            "(cd ../childplay-v2b-eval && python -m pilot.unreal.benchmark_v2.eval_harness cases)",
            STYLES["code"],
        ),
        paragraph(
            "Paper 1’s archived PDF is <font name='Courier'>"
            "pilot/unreal/results/core_v2a_report/benchmark_report.pdf</font>. "
            "Use the frozen <font name='Courier'>pilot/unreal/benchmark_v2/README.md</font> "
            "with its runtime and assets. The v2b evaluator and Studio are pinned "
            "separately at <font name='Courier'>a6dbfa8</font>. See "
            "<font name='Courier'>pilot/unreal/results/v2b_eval_kit/README.md</font>."
        ),
    ]


def page_frame(canvas, document):
    canvas.setStrokeColor(RULE)
    canvas.line(48, 747, 564, 747)
    canvas.line(48, 45, 564, 45)
    canvas.setFont("Helvetica-Bold", 8.5)
    canvas.setFillColor(TEAL)
    canvas.drawString(48, 759, "CHILDPLAY  /  TECHNICAL REPORT")
    canvas.setFillColor(MUTED)
    canvas.drawRightString(564, 759, "RELEASE V2B")
    canvas.setFont("Helvetica", 8.5)
    canvas.drawString(48, 29, "ChildPlay benchmark")
    canvas.drawRightString(564, 29, f"{document.page} / 7")


def build():
    ASSETS.mkdir(parents=True, exist_ok=True)
    for name, directory in FIGURES.items():
        filename = f"{name}.png"
        copyfile(RESULTS / directory / filename, ASSETS / filename)
    rl_config.useA85 = False  # Use standard binary PDF streams.
    document = SimpleDocTemplate(
        str(PDF),
        pagesize=(612, 792),
        leftMargin=42,
        rightMargin=42,
        topMargin=53,
        bottomMargin=54,
        title="ChildPlay v2b Benchmark Technical Specification",
        author="ChildPlay project",
        invariant=True,
    )
    story = []
    for page in report_pages():
        if story:
            story.append(PageBreak())
        story.extend(page)
    document.build(story, onFirstPage=page_frame, onLaterPages=page_frame)


def render_pages(destination):
    import pymupdf

    destination.mkdir(parents=True, exist_ok=True)
    with pymupdf.open(PDF) as document:
        if len(document) != 7:
            raise ValueError(f"Expected 7 pages, rendered {len(document)}")
        for page in document:
            page.get_pixmap(dpi=160).save(destination / f"page-{page.number + 1}.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--render-pages", type=Path)
    args = parser.parse_args()
    build()
    if args.render_pages:
        render_pages(args.render_pages)


if __name__ == "__main__":
    main()
