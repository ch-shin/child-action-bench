"""Centimetre-scale furniture, support surfaces and visual-only surroundings."""


def furnish(spec, *, photoreal=False):
    s = spec["situation"]
    layout = spec["layout"]
    dressed = spec["room"] != "plain"
    patio = s == "patio" and spec["room"] == "everyday"
    floor = {
        "floor": 0,
        "highchair": -44,
        "table": -37,
        "shelf": -37,
        "book_nook": -34,
        "patio": 0,
        "stroller": -42,
    }[s]
    parts = []
    wood = (0.42, 0.23, 0.095)
    birch = (0.68, 0.48, 0.26)
    cream = (0.80, 0.75, 0.62)
    teal = (0.085, 0.32, 0.32)
    ink = (0.07, 0.09, 0.11)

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
        part(wall, (0, -110, floor + 94), (330, 3, 190), (0.50, 0.62, 0.62))
        box(159, 0, floor + 4, 2, 390, 8, birch)
        box(0, -108, floor + 4, 330, 2, 8, birch)
    if s in ("floor", "patio"):
        mat = "linen" if dressed else "cube"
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
            (0.68, 0.62, 0.52),
            True,
        )
    elif s in ("table", "shelf"):
        part(
            "cabinet_wood" if photoreal else "cube",
            (37.25, 0, -1.2),
            (41.5, 68, 2.4),
            birch,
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
        tray = {"book_nook": birch, "highchair": (0.105, 0.075, 0.065)}.get(s, cream)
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
