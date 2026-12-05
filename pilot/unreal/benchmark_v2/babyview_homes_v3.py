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
    """Lay calm, natural, BabyView-authentic home surfaces (no dizzying tiny checkerboards)."""
    material, _, _ = STYLES[program["palette_style"]]
    _, x, y, z, width, depth, thickness, *_ = support
    x0, x1 = x - width / 2, x + width / 2
    y0, y1 = y - depth / 2, y + depth / 2
    top = z + thickness / 2
    parts = []

    def inlay(left, right, low, high, rgb, *, mat=None, detail=False):
        left, right = max(x0, left), min(x1, right)
        low, high = max(y0, low), min(y1, high)
        if right <= left or high <= low:
            return
        height = 0.042 if detail else 0.025
        parts.append(
            [
                mat or material,
                round((left + right) / 2, 4),
                round((low + high) / 2, 4),
                round(top + height - 0.03, 4),
                round(right - left, 4),
                round(high - low, 4),
                0.06,
                *rgb,
                0,
                0,
                0,
                0,
            ]
        )

    is_floor = width > 100
    if not is_floor:
        # Clean, calm tabletop / highchair tray / reading tray / shelf surface so toys & hands pop cleanly.
        if material == "cabinet_wood":
            # Wide natural oak wood planks along X (11 cm wide, subtle warm variation)
            tones = ((0.44, 0.27, 0.14), (0.40, 0.24, 0.12), (0.47, 0.29, 0.15))
            plank = 11.0
            n = max(1, int(round((y1 - y0) / plank)))
            step = (y1 - y0) / n
            for j in range(n):
                inlay(x0 + 0.4, x1 - 0.4, y0 + j * step + 0.08, y0 + (j + 1) * step - 0.08, tones[j % len(tones)])
        elif material == "tile":
            # Clean matte off-white/cream kitchen tray or dinette tabletop with subtle soft rim
            inlay(x0 + 0.6, x1 - 0.6, y0 + 0.6, y1 - 0.6, (0.68, 0.65, 0.59), mat="linen")
        else:
            # Soft warm oatmeal/birch matte tabletop/tray
            inlay(x0 + 0.6, x1 - 0.6, y0 + 0.6, y1 - 0.6, (0.52, 0.45, 0.36), mat="wood")
        return parts

    # Calm, BabyView-authentic floor surfaces (soft play rug, large 36cm foam tiles, or wide oak planks)
    if material == "foam_mat":
        # Large calm 36 cm interlocking nursery foam mat squares (soft oatmeal & muted sage)
        tile = 36.0
        tones = ((0.62, 0.59, 0.52), (0.44, 0.50, 0.45))
        for i, a in enumerate(range(-36, 108, int(tile))):
            for j, b in enumerate(range(-72, 72, int(tile))):
                inlay(a + 0.25, a + tile - 0.25, b + 0.25, b + tile - 0.25, tones[(i + j) % 2])
    elif material == "cabinet_wood":
        # Wide 16 cm natural oak hardwood floorboards
        tones = ((0.46, 0.28, 0.14), (0.41, 0.25, 0.12), (0.50, 0.31, 0.16))
        plank = 16.0
        for j, b in enumerate(range(-80, 80, int(plank))):
            inlay(-40, 110, b + 0.15, b + plank - 0.15, tones[j % len(tones)])
    else:
        # Warm living room: clean woven oatmeal/cream play rug with one subtle border frame
        inlay(-24, 96, -64, 64, (0.56, 0.51, 0.43), mat="carpet")
        border = (0.36, 0.31, 0.26)
        inlay(-24, -20, -64, 64, border, mat="carpet", detail=True)
        inlay(92, 96, -64, 64, border, mat="carpet", detail=True)
        inlay(-24, 96, -64, -60, border, mat="carpet", detail=True)
        inlay(-24, 96, 60, 64, border, mat="carpet", detail=True)
    return parts
