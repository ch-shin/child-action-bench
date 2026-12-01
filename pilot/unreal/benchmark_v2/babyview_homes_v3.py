"""Homes Pro HD scene programs using the existing native scene protocol."""

from .scenery import HOME_FLOOR_HEIGHT

# Linear RGB, in the color space of the native paint and surface materials.
STYLES = {
    "warm_living_room": ("carpet", (0.18, 0.085, 0.053), "morning_window"),
    "bright_kitchen_dinette": ("tile", (0.11, 0.16, 0.13), "midday_bright"),
    "wood_play_nook": ("cabinet_wood", (0.20, 0.105, 0.043), "morning_window"),
    "sunlit_patio_porch": ("tile", (0.074, 0.086, 0.093), "golden_afternoon"),
    "cozy_nursery": ("foam_mat", (0.12, 0.115, 0.17), "overcast_diffused"),
}
PALETTE = {
    "cream": (0.88, 0.76, 0.57),
    "terracotta": (0.53, 0.19, 0.11),
    "sage": (0.29, 0.43, 0.29),
    "denim": (0.15, 0.29, 0.44),
    "navy": (0.034, 0.055, 0.114),
    "oak": (0.58, 0.35, 0.17),
    "walnut": (0.25, 0.12, 0.062),
    "sunlight": (1.0, 0.93, 0.76),
}


def upgrade(program):
    """Derive one HD program from its matched Homes Pro scene."""
    _, support, light = STYLES[program["palette_style"]]
    if program["situation"] == "patio":
        # The darker vehicle requires more separation from the local runner.
        support = (0.025, 0.019, 0.015)
    return {
        **program,
        "id": program["id"].replace("bv_", "bv_hd_", 1),
        "title": f"{program['title']} HD",
        "palette": {**program["palette"], **PALETTE, "support": support},
        "light_preset": light,
        "groups": {
            **program.get("groups", {}),
            "Head-view domestic details": props(program),
        },
    }


def props(program):
    """Place raised decor beyond the existing task clearance box."""
    floor = HOME_FLOOR_HEIGHT[program["situation"]]
    return [
        ["Picture book cover", "cube", (77, -14, floor + 0.45), (12, 20, 0.8), "denim"],
        [
            "Left illustrated page",
            "cube",
            (77, -18.7, floor + 0.93),
            (11, 9, 0.22),
            "cream",
        ],
        [
            "Right illustrated page",
            "cube",
            (77, -9.3, floor + 0.93),
            (11, 9, 0.22),
            "cream",
        ],
        [
            "Picture on left page",
            "cube",
            (77, -19, floor + 1.07),
            (5, 6, 0.04),
            "terracotta",
        ],
        ["Picture on right page", "cube", (76, -9, floor + 1.07), (7, 5, 0.04), "sage"],
        ["Stacked block base", "cube", (74, 19, floor + 1.6), (5, 5, 3.2), "oak"],
        ["Stacked block top", "cube", (74, 19, floor + 4.6), (3.5, 3.5, 2.8), "denim"],
        ["Sippy cup body", "cylinder", (78, 11, floor + 3), (6, 6, 6), "sage"],
        ["Sippy cup lid", "cylinder", (78, 11, floor + 6.25), (6.4, 6.4, 0.6), "cream"],
        ["Sippy cup spout", "cylinder", (78, 10, floor + 7), (2, 2, 1.2), "denim"],
        ["Folded cloth", "linen", (85, 29, floor + 0.5), (16, 11, 1), "cream"],
        ["Train car", "train_0", (84, -33, floor + 0.05), (0.85, 0.85, 0.85), "oak"],
        ["Plush toy", "plush_0", (85, 40, floor + 0.05), (0.85, 0.85, 0.85), "cream"],
    ]


def task_surface_inlays(program, retained):
    """Dress the collider at task height plus its contiguous tray wings."""
    return [
        piece
        for support in retained
        if support[10] and abs(support[3] + support[6] / 2) < 1e-6
        for piece in surface_pieces(program, support)
    ]


def surface_pieces(program, support):
    """Lay sub-millimetre, non-colliding inlays on the existing support mesh."""
    material, _, _ = STYLES[program["palette_style"]]
    _, x, y, z, width, depth, thickness, *_ = support
    x0, x1 = x - width / 2, x + width / 2
    y0, y1 = y - depth / 2, y + depth / 2
    top = z + thickness / 2
    palette = program["palette"]
    parts = []

    def inlay(left, right, low, high, color, *, detail=False):
        left, right = max(x0, left), min(x1, right)
        low, high = max(y0, low), min(y1, high)
        if right <= left or high <= low:
            return
        height = 0.045 if detail else 0.025
        parts.append(
            [
                material,
                round((left + right) / 2, 4),
                round((low + high) / 2, 4),
                round(top + height - 0.03, 4),
                round(right - left, 4),
                round(high - low, 4),
                0.06,
                *palette[color],
                0,
                0,
                0,
                0,
            ]
        )

    # A muted runner stays beneath the target, foil and contact region. The
    # surrounding panels carry the high-contrast field and painted light bands.
    panels = ((x0, 17, y0, y1), (34, x1, y0, y1), (17, 34, y0, -13), (17, 34, 16, y1))
    colors = {
        "carpet": ("cream", "terracotta", "denim", "oak", "navy"),
        "tile": ("cream", "sage", "terracotta", "cream", "denim"),
        "cabinet_wood": ("oak", "walnut", "cream", "oak", "terracotta"),
        "foam_mat": ("cream", "sage", "terracotta", "denim", "navy"),
    }[material]
    pitch = 5 if material in {"carpet", "cabinet_wood"} else 8
    for area, (left, right, low, high) in enumerate(panels):
        if right <= left or high <= low:
            continue
        for i, a in enumerate(range(int(left), int(right) + 1, pitch)):
            span = 18 if material == "cabinet_wood" else pitch
            for j, b in enumerate(range(int(low), int(high) + 1, span)):
                if width > 100 and (a < -12 or a > 72 or abs(b) > 48):
                    continue
                index = i if material == "carpet" else i + 2 * j
                color = colors[(index + area) % len(colors)]
                if 34 <= a <= 57 and -40 <= b <= -10 and j % 3 != 0:
                    color = "sunlight"
                inlay(
                    max(a, left) + 0.12,
                    min(a + pitch, right) - 0.12,
                    max(b, low) + 0.12,
                    min(b + span, high) - 0.12,
                    color,
                )
                if material in {"carpet", "foam_mat"} and (i + j) % 2 == 0:
                    inlay(
                        max(a, left) + 1,
                        min(a + pitch, right) - 1,
                        max(b, low) + 1,
                        min(b + 2.2, high) - 0.3,
                        "cream" if color == "navy" else "navy",
                        detail=True,
                    )
    return parts
