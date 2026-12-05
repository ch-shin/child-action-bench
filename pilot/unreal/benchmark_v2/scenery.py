"""Centimetre-scale furniture, support surfaces and visual-only surroundings."""


def furnish(spec, *, photoreal=False, contrast=True):
    s = spec["situation"]
    layout = spec["layout"]
    dressed = spec["room"] != "plain"
    patio = s == "patio" and spec["room"] == "everyday"
    floor = HOME_FLOOR_HEIGHT[s]
    parts = []
    wood = (0.42, 0.23, 0.095)
    birch = (0.68, 0.48, 0.26)
    cream = (0.80, 0.75, 0.62)
    teal = (0.085, 0.32, 0.32)
    ink = (0.07, 0.09, 0.11)
    slate = (0.035, 0.047, 0.055)

    def part(shape, xyz, size, color, collide=False, yaw=0, pitch=0, roll=0):
        parts.append([shape, *xyz, *size, *color, int(collide), yaw, pitch, roll])

    def box(x, y, z, dx, dy, dz, col=wood, hit=False):
        part("cube", (x, y, z), (dx, dy, dz), col, hit)

    def leg(x, y, top, bottom, r=2):
        part(
            "cylinder", (x, y, (top + bottom) / 2), (r * 2, r * 2, top - bottom), birch
        )

    flooring = "cube" if patio else "wood"
    if photoreal:
        flooring = "grass" if patio else "tile" if s == "highchair" else flooring
    part(
        flooring,
        (0, 0, floor - 2.18),
        (550, 550, 4),
        cream if flooring == "tile" else (0.36, 0.43, 0.19),
        True,
    )
    if not patio:
        wall = "plaster" if photoreal else "cube"
        part(wall, (160, 0, floor + 94), (3, 390, 190), cream)
        part(wall, (-165, 42.5, floor + 94), (3, 310, 190), cream)
        part(wall, (0, -110, floor + 94), (330, 3, 190), (0.50, 0.62, 0.62))
        part(wall, (-2.5, 195, floor + 94), (330, 3, 190), (0.50, 0.62, 0.62))
        box(159, 0, floor + 4, 2, 390, 8, birch)
        box(-163.5, 42.5, floor + 4, 2, 310, 8, birch)
        box(0, -108, floor + 4, 330, 2, 8, birch)
        box(-2.5, 193.5, floor + 4, 330, 2, 8, birch)
    if s in ("floor", "patio"):
        contrast_mat = contrast and (s == "patio" or spec.get("skill") == "place")
        mat = "linen" if dressed and not contrast_mat else "cube"
        if photoreal:
            mat = (
                "tile"
                if patio
                else "foam_mat"
                if spec["room"] == "playroom"
                else "carpet"
            )
        part(
            mat,
            (32, 0, -0.45),
            (150, 133, 0.90),
            slate if contrast_mat else (0.68, 0.62, 0.52),
            True,
        )
    elif s in ("table", "shelf"):
        support = slate if contrast and not spec.get("route") else birch
        part(
            "cabinet_wood" if photoreal else "cube",
            (37.25, 0, -1.2),
            (41.5, 68, 2.4),
            support,
            True,
        )
        for x in [16, 55]:
            for y in [-30, 30]:
                leg(x, y, -2.4, floor, 1.8)
        if s == "shelf":
            for y in [-32, 32]:
                box(47, y, 11, 18, 2, 25, wood)
            box(47, 0, 23.5, 18, 66, 2, birch)
    else:
        back = teal if s == "stroller" else cream
        box(1, 0, -9.4, 26, 27, 3, back)
        box(-11, 0, 2.5, 3, 28, 26, back)
        tray = {
            "book_nook": slate if contrast else birch,
            "highchair": (0.105, 0.075, 0.065),
        }.get(s, cream)
        if contrast and s == "highchair" and spec.get("skill") == "place":
            tray = slate
        box(30, 0, -1, 27, 45, 2, tray, True)
        for side in (-1, 1):
            box(14.5, side * 16.75, -1, 4, 11.5, 2, tray, True)
        for y in [-20.5, 20.5]:
            box(28, y, 0.8, 30, 1.1, 1.7, back)
        for y in [-11, 11]:
            leg(12, y, -2, floor)
            leg(-10, y, -9, floor)
        box(18, 0, -30.93, 15, 26, 1.5, birch)
        if s == "book_nook":
            part("sofa", (-25, -9, floor), (100, 1, 1), cream, yaw=90)
        if s == "stroller":
            for x in [-12, 18]:
                for y in [-16, 16]:
                    part("cylinder", (x, y, floor + 5), (10, 10, 2), ink, roll=90)
            for y in [-13, 13]:
                box(-13, y, 11, 3, 2, 39, teal)
            box(-10, 0, 31, 15, 30, 2, teal)
    if dressed:
        z = floor
        if patio:
            for y in range(-120, 122, 12):
                box(110, y, z + 23, 3, 9, 46, birch)
            for h in (11, 34):
                box(112, 0, z + h, 3, 255, 3, wood)
            for x, y in [(96, 61), (85, -68), (125, -8)]:
                leg(x, y, z + 43, z, 4)
                part("sphere", (x, y, z + 68), (53, 49, 70), (0.13, 0.30, 0.075))
        else:
            part("sofa", (100, -50 + layout * 8, z), (112, 1, 1), cream, yaw=90)
            part("chair", (105, 57 - layout * 7, z), (47, 1, 1), cream, yaw=-70)
            # Wall shelves and picture frames bring furnished context into an oblique view.
            for h in (24, 49):
                box(145, -48, z + h, 22, 82, 2.2, birch)
            for i in range(7):
                box(
                    142,
                    -77 + i * 8,
                    z + 32,
                    10,
                    4.4,
                    14 + i % 3 * 2,
                    [teal, wood, cream][i % 3],
                )
            for i in range(2):
                box(156, 8 + i * 37, z + 78, 2, 28, 33, wood)
                box(154.8, 8 + i * 37, z + 78, 1, 24, 29, [teal, birch][i])
        # Props outside the contact workspace remain purely visual in matched replays.
        for key, x, y, scale in [
            ("book_0", 41, -22, 1.35),
            ("ring_0", 43, -14, 1.15),
            ("block_1", 40, 22, 1.1),
        ]:
            if s in ("stroller", "highchair", "book_nook"):
                x, y, scale = 35, y * 0.80, 0.8
            part(
                key,
                (x + (layout % 2) * 2, y, 0.04),
                (scale, scale, scale),
                cream,
                yaw=layout * 17,
            )
    return parts


HOME_FLOOR_HEIGHT = {
    "floor": 0,
    "patio": 0,
    "highchair": -44,
    "table": -37,
    "shelf": -37,
    "book_nook": -34,
    "stroller": -42,
}
CLUTTER = {"tidy": 0, "lived_in": 1, "cluttered": 2}
HOME_SURFACES = {
    "warm_living_room": ("carpet", "carpet"),
    "bright_kitchen_dinette": ("tile", "tile"),
    "wood_play_nook": ("wood", "foam_mat"),
    "sunlit_patio_porch": ("grass", "tile"),
    "cozy_nursery": ("foam_mat", "carpet"),
}


def home_groups(program, density):
    """Expand domestic details into named visual-only scene pieces in centimetres."""
    level = CLUTTER[density]
    style = program["palette_style"]
    situation = program["situation"]
    z = HOME_FLOOR_HEIGHT[situation]
    outdoor = style == "sunlit_patio_porch"
    groups = {}

    def piece(group, name, shape, at, size, color, angles=(0, 0, 0)):
        x, y, height = at
        parts = groups.setdefault(group, [])
        parts.append([name, shape, (x, y, z + height), size, color, angles])

    def panel(group, name, at, size, color, shape="cabinet_wood"):
        piece(group, name, shape, at, size, color)

    def plant(x, y, scale=1):
        group = "Houseplants"
        panel(
            group,
            "Ceramic pot",
            (x, y, 9 * scale),
            (17 * scale, 17 * scale, 18 * scale),
            "earth",
            "cylinder",
        )
        panel(
            group,
            "Planter rim",
            (x, y, 17 * scale),
            (19 * scale, 19 * scale, 3 * scale),
            "earth",
            "cylinder",
        )
        for index, (dx, dy) in enumerate(((-5, -4), (5, -3), (1, 5), (0, 0), (-4, 4))):
            piece(
                group,
                "Leaf cluster",
                "sphere",
                (x + dx * scale, y + dy * scale, (25 + 2 * index) * scale),
                (14 * scale, 10 * scale, 19 * scale),
                ("leaf", "lichen")[index % 2],
                (index * 45, 20, 0),
            )

    if outdoor:
        for y in range(-102, 103, 8):
            panel("Porch", "Deck board", (103, y, 0.9), (64, 7.7, 1.5), "wood")
        for y in range(-93, 94, 12):
            panel("Porch", "Railing baluster", (132, y, 26), (4, 4, 51), "trim")
        for height in (12, 51):
            panel("Porch", "Railing rail", (132, 0, height), (7, 205, 5), "trim")
        for y in (-101, 101):
            panel("Porch", "Newel", (132, y, 30), (9, 9, 60), "wood")
        panel(
            "Garden path", "Sidewalk curb", (41, -76, 2), (231, 7, 5), "trim", "plaster"
        )
        for x in range(-93, 181, 28):
            panel("Garden path", "Paver", (x, -93, 0.4), (27.6, 27, 0.8), "oat", "tile")
        plant(95, -56, 1.35)
        plant(107, 67, 1.6)
        if level:
            plant(-62, 76, 1.2)
    else:
        for x in (-92, 136):
            panel("Room shell", "Baseboard", (x, 0, 4.5), (4, 222, 8), "trim")
        panel(
            "Room shell", "Rear plaster", (-96, 0, 96), (4, 222, 192), "wall", "plaster"
        )
        panel(
            "Room shell",
            "Side plaster",
            (22, -112, 96),
            (238, 4, 192),
            "wall",
            "plaster",
        )
        panel("Room shell", "Side baseboard", (22, -109, 4.5), (237, 2, 8), "trim")
        for y, width, height, depth in (
            (-83, 61, 96, 192),
            (65, 94, 96, 192),
            (-17, 72, 27, 54),
            (-17, 72, 156, 72),
        ):
            panel(
                "Window",
                "Wall around window",
                (138, y, height),
                (4, width, depth),
                "wall",
                "plaster",
            )
        panel("Window", "Daylight pane", (142, -17, 87), (2, 74, 67), "glass", "cube")
        panel(
            "Window",
            "Garden through pane",
            (140.9, -17, 62),
            (0.1, 72, 15),
            "lichen",
            "plaster",
        )
        for y in (-54, -17, 20):
            panel("Window", "Jamb or mullion", (135, y, 87), (5, 3, 68), "trim")
        for h in (54, 87, 120):
            panel("Window", "Sill or transom", (134, -17, h), (9, 75, 3), "trim")
        for y in (-62, -58, -54, 20, 24, 28):
            panel(
                "Window",
                "Curtain pleat",
                (131, y, 81),
                (2 + abs(y) % 4, 4, 88),
                "oat",
                "linen",
            )
        for y in (47, 94):
            panel("Doorway", "Casing", (135, y, 56), (5, 4, 113), "trim")
        panel("Doorway", "Lintel", (135, 70.5, 113), (5, 51, 5), "trim")
        panel(
            "Doorway",
            "Interior door",
            (135.5, 70.5, 54),
            (1.5, 43, 107),
            "secondary",
            "plaster",
        )
        panel("Doorway", "Door knob", (133, 54, 50), (4, 4, 4), "gold", "sphere")
        for y in (-81, -48):
            panel("Wall art", "Oak frame", (-92, y, 74), (3, 26, 31), "wood")
            panel(
                "Wall art", "Paper mount", (-90, y, 74), (1, 23, 28), "oat", "plaster"
            )
            panel("Wall art", "Print", (-89, y, 74), (1, 18, 22), "accent", "plaster")
            panel(
                "Wall art",
                "Printed circle",
                (-88, y + 2, 76),
                (1, 9, 9),
                "gold",
                "sphere",
            )
        plant(88, 66)
        if level:
            plant(-55, -81, 0.85)

        if style == "bright_kitchen_dinette":
            for y in range(-76, 34, 23):
                panel("Kitchen", "Cabinet carcass", (113, y, 21), (34, 23, 42), "wood")
                panel(
                    "Kitchen", "Shaker cabinet front", (95, y, 23), (2, 21, 35), "trim"
                )
                panel("Kitchen", "Inset panel", (93.8, y, 23), (0.4, 16, 28), "wood")
                panel("Kitchen", "Drawer pull", (92, y, 34), (2, 9, 1.5), "ink")
            panel(
                "Kitchen", "Stone worktop", (112, -30, 43), (40, 119, 3), "oat", "tile"
            )
            panel(
                "Kitchen", "Backsplash", (132, -30, 51), (2, 119, 14), "glass", "tile"
            )
            for i in range(1 + level * 2):
                y = -72 + i * 13
                panel(
                    "Kitchen",
                    "Mug or bowl",
                    (107, y, 47),
                    (8, 8, 5),
                    ("accent", "trim")[i % 2],
                    "cylinder",
                )
                panel(
                    "Kitchen",
                    "Mug handle",
                    (107, y + 4, 47),
                    (2, 4, 3),
                    "accent",
                    "sphere",
                )
            panel(
                "Kitchen", "Toaster", (111, 12, 49), (14, 19, 10), "secondary", "tile"
            )
            panel("Dining chair", "Seat", (-62, 8, 22), (24, 24, 3), "wood")
            for x in (-72, -52):
                for y in (-2, 18):
                    panel("Dining chair", "Leg", (x, y, 11), (3, 3, 22), "wood")
            for y in (-2, 18):
                panel("Dining chair", "Back upright", (-72, y, 35), (3, 3, 28), "wood")
            panel("Dining chair", "Back splat", (-72, 8, 44), (3, 21, 10), "trim")
        elif style == "cozy_nursery":
            panel("Crib", "Mattress", (109, -25, 16), (45, 84, 8), "oat", "linen")
            for x in (83, 134):
                for y in range(-67, 20, 7):
                    panel("Crib", "Spindle", (x, y, 29), (3, 3, 56), "wood")
                panel("Crib", "Top rail", (x, -25, 58), (5, 91, 4), "trim")
            for y in (-69, 19):
                panel("Crib", "End panel", (109, y, 28), (55, 4, 48), "wood")
            piece(
                "Crib",
                "Stuffed animal",
                "plush_0",
                (106, -31, 20),
                (1.6, 1.6, 1.6),
                "oat",
            )
        else:
            panel("Seating", "Sofa", (113, -24, 0), (60, 1, 1), "oat", "sofa")
            panel("Seating", "Armchair", (-68, 68, 0), (31, 1, 1), "trim", "chair")
            for i in range(1 + level):
                piece(
                    "Seating",
                    "Throw pillow",
                    "linen",
                    (112, -40 + i * 13, 31),
                    (8, 12, 13),
                    ("accent", "secondary", "trim")[i],
                    (0, 10, (i - 1) * 15),
                )

        for y in (36, 84):
            panel("Bookcase", "End panel", (118, y, 36), (24, 2, 72), "wood")
        for h in (4, 24, 44, 66):
            panel("Bookcase", "Shelf board", (118, 60, h), (24, 50, 2), "wood")
            for index in range(2 + level * 2):
                piece(
                    "Bookcase",
                    "Book spine",
                    "cube",
                    (110, 40 + 6 * index, h + 7 + index % 2),
                    (11, 2.7, 12 + index % 2 * 2),
                    ("accent", "gold", "trim", "secondary")[index % 4],
                    (0, 0, 13 if index % 4 == 3 else 0),
                )
        panel("Storage", "Woven basket", (86, -66, 8), (21, 24, 16), "wood", "linen")
        for y in (-75, -57):
            panel(
                "Storage",
                "Basket handle",
                (86, y, 17),
                (12, 3, 5),
                "oat",
                "cabinet_wood",
            )

    if situation in {"floor", "patio"}:
        for y in (-65, 65):
            panel(
                "Rug", "Woven border", (32, y, 0.13), (149, 2.7, 0.2), "trim", "carpet"
            )
            for i in range(11):
                panel(
                    "Rug",
                    "Border motif",
                    (-35 + i * 13, y * 0.88, 0.13),
                    (8, 5, 0.2),
                    "oat",
                    "carpet",
                )
    else:
        if style != "bright_kitchen_dinette":
            panel(
                "Rug",
                "Flatwoven field",
                (0, 0, 0.08),
                (112, 94, 0.15),
                "secondary",
                "carpet",
            )
            for x in (-51, -44, 42, 49):
                panel(
                    "Rug", "End border", (x, 0, 0.18), (2.5, 89, 0.04), "oat", "carpet"
                )
            for y in (-43, 43):
                panel(
                    "Rug",
                    "Side binding",
                    (0, y, 0.18),
                    (108, 2.5, 0.04),
                    "trim",
                    "carpet",
                )
            for x in (-28, -14, 0, 14, 28):
                for y in (-36, 36):
                    panel(
                        "Rug",
                        "Woven motif",
                        (x, y, 0.18),
                        (6, 6, 0.04),
                        "trim",
                        "carpet",
                    )
        for y in (-63, 63):
            panel(
                "Rug", "Runner", (28, y, 0.12), (181, 24, 0.21), "secondary", "carpet"
            )
            for i in range(9):
                panel(
                    "Rug",
                    "Woven stripe",
                    (-52 + i * 20, y, 0.27),
                    (2, 22, 0.09),
                    "oat",
                    "carpet",
                )

    if situation in {"book_nook", "shelf"}:
        for i in range(2 + level):
            piece(
                "Reading corner",
                "Stacked storybook",
                "book_0",
                (78, 60, 2 + i * 1.35),
                (1.6, 1.6, 1.6),
                "accent",
                (i * 19, 0, 0),
            )
    if situation == "stroller":
        for y in (-19, 19):
            panel("Stroller", "Rear canopy support", (-54, y, 69), (3, 3, 138), "ink")
            piece(
                "Stroller",
                "Canopy stay",
                "cylinder",
                (-12, y, 140),
                (2, 2, 17),
                "ink",
                (0, 0, -25 if y < 0 else 25),
            )
        panel(
            "Stroller", "Lined canopy", (-27, 0, 136), (56, 44, 4), "secondary", "linen"
        )
        panel("Stroller", "Canopy lip", (4, 0, 134), (5, 45, 4), "trim", "linen")
    for index, asset in enumerate(("sippy_0", "train_0", "plush_0")[: level + 1]):
        piece(
            "Household objects",
            "Everyday toy",
            asset,
            (77 + index * 13, -77, 0.15),
            (1.4, 1.4, 1.4),
            "oat",
            (index * 33, 0, 0),
        )
    return groups


def drawer_frame(spec):
    """Build a cubby with a front opening, around the drawer's X-axis track."""
    x, y, _ = spec["start"]
    wood = (0.50, 0.29, 0.13)
    return [
        ["cube", x + dx, y + dy, z, *size, *wood, 1, 0, 0, 0]
        for dx, dy, z, size in (
            (0.9, 0, 0.17, (10.7, 10.6, 0.34)),
            (0.9, 0, 5.5, (10.7, 10.6, 0.7)),
            (0.9, -4.9, 2.8, (10.7, 0.8, 5.6)),
            (0.9, 4.9, 2.8, (10.7, 0.8, 5.6)),
            (5.95, 0, 2.8, (0.6, 9.0, 5.6)),
        )
    ]
