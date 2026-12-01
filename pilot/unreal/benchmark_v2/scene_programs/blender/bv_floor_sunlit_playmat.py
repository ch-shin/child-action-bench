"""Blender preview for Sunlit Playmat."""

PIECES = [
    ('Benchmark support', 'Support 1', ['wood', 0, 0, -2.18, 550, 550, 4, 0.36, 0.43, 0.19, 1, 0, 0, 0]),
    ('Benchmark support', 'Support 2', ['cube', 32, 0, -0.45, 150, 133, 0.9, 0.13, 0.065, 0.036, 1, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor underlay', ['cube', 0, 0, -0.135, 357, 310, 0.07, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', -105, -87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', -105, -58, -0.079, 29.6, 28.5, 0.04, 0.147, 0.309, 0.578, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', -105, -29, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', -105, 0, -0.079, 29.6, 28.5, 0.04, 0.147, 0.309, 0.578, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', -105, 29, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', -105, 58, -0.079, 29.6, 28.5, 0.04, 0.147, 0.309, 0.578, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', -105, 87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', -75, -87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', -75, -58, -0.079, 29.6, 28.5, 0.04, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', -75, -29, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', -75, 0, -0.079, 29.6, 28.5, 0.04, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', -75, 29, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', -75, 58, -0.079, 29.6, 28.5, 0.04, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', -75, 87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', -45, -87, -0.079, 29.6, 28.5, 0.04, 0.147, 0.309, 0.578, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', -45, -58, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', -45, -29, -0.079, 29.6, 28.5, 0.04, 0.147, 0.309, 0.578, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', -45, 0, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', -45, 29, -0.079, 29.6, 28.5, 0.04, 0.147, 0.309, 0.578, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', -45, 58, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', -45, 87, -0.079, 29.6, 28.5, 0.04, 0.147, 0.309, 0.578, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', -15, -87, -0.079, 29.6, 28.5, 0.04, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', -15, 87, -0.079, 29.6, 28.5, 0.04, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', 15, -87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', 15, 87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', 45, -87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', 45, 87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', 75, -87, -0.079, 29.6, 28.5, 0.04, 0.147, 0.309, 0.578, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', 75, 87, -0.079, 29.6, 28.5, 0.04, 0.147, 0.309, 0.578, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', 105, -87, -0.079, 29.6, 28.5, 0.04, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', 105, 87, -0.079, 29.6, 28.5, 0.04, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', 135, -87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', 135, -58, -0.079, 29.6, 28.5, 0.04, 0.147, 0.309, 0.578, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', 135, -29, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', 135, 0, -0.079, 29.6, 28.5, 0.04, 0.147, 0.309, 0.578, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', 135, 29, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', 135, 58, -0.079, 29.6, 28.5, 0.04, 0.147, 0.309, 0.578, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Interlocking tile', ['cube', 135, 87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Woven seam', ['cube', 17, -70, -0.071, 152, 2, 0.035, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Woven seam', ['cube', 17, 70, -0.071, 152, 2, 0.035, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Walls and trim', 'Rear wall', ['cube', 157, 0, 96, 3, 310, 192, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Walls and trim', 'Left wall', ['cube', 7, -115, 96, 301, 3, 192, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Walls and trim', 'Rear baseboard', ['cube', 154, 0, 4, 2, 280, 8, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Walls and trim', 'Left baseboard', ['cube', 3, -112, 4, 297, 2, 8, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Walls and trim', 'Panel molding', ['cube', 154, 0, 30, 2, 299, 2, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Walls and trim', 'Panel molding', ['cube', 154, 0, 47, 2, 299, 2, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, -95, 24, 2, 1.1, 44, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, -76, 24, 2, 1.1, 44, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, -57, 24, 2, 1.1, 44, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, -38, 24, 2, 1.1, 44, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, -19, 24, 2, 1.1, 44, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 0, 24, 2, 1.1, 44, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 19, 24, 2, 1.1, 44, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 38, 24, 2, 1.1, 44, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 57, 24, 2, 1.1, 44, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 76, 24, 2, 1.1, 44, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 95, 24, 2, 1.1, 44, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Daylight glazing', ['cube', 151, 24, 74, 1.5, 78, 55, 0.147, 0.309, 0.578, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Sky reflection', ['cube', 150, 24, 90, 0.5, 74, 19, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Garden view', ['cube', 150, 24, 56, 0.5, 74, 13, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Window casing', ['cube', 149, -15.0, 74, 4, 4, 60, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Window casing', ['cube', 149, 63.0, 74, 4, 4, 60, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Window rail', ['cube', 148.5, 24, 46, 5, 83, 3, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Window rail', ['cube', 148.5, 24, 102, 5, 83, 3, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Window rail', ['cube', 148.5, 24, 74, 5, 83, 3, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Mullion', ['cube', 148, 24, 74, 3, 2, 54, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Mullion', ['cube', 148, 4.5, 74, 3, 2, 54, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Mullion', ['cube', 148, 43.5, 74, 3, 2, 54, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Sill', ['cube', 147, 24, 45, 10, 90, 2, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain pole', ['cube', 144, 24, 106, 2, 93, 2, 0.434, 0.462, 0.479, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain fold', ['cube', 145, -15.0, 75, 3, 2.5, 58, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain fold', ['cube', 144, -17.0, 75, 3, 2.5, 58, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain fold', ['cube', 145, -19.0, 75, 3, 2.5, 58, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain fold', ['cube', 144, -21.0, 75, 3, 2.5, 58, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain fold', ['cube', 145, 63.0, 75, 3, 2.5, 58, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain fold', ['cube', 144, 65.0, 75, 3, 2.5, 58, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain fold', ['cube', 145, 67.0, 75, 3, 2.5, 58, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain fold', ['cube', 144, 69.0, 75, 3, 2.5, 58, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Cabinet back', ['cube', 145, -35, 29.0, 2, 82, 58, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Shelf board', ['cube', 133, -35, 3, 25, 82, 2, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Shelf board', ['cube', 133, -35, 21, 25, 82, 2, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Shelf board', ['cube', 133, -35, 39, 25, 82, 2, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Shelf board', ['cube', 133, -35, 58, 25, 82, 2, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Shelf upright', ['cube', 133, -75, 29.0, 25, 2, 58, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Shelf upright', ['cube', 133, 5, 29.0, 25, 2, 58, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Shelf upright', ['cube', 133, -48, 29.0, 25, 2, 58, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Shelf upright', ['cube', 133, -22, 29.0, 25, 2, 58, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Book spine', ['cube', 126, -69, 10, 7, 2.2, 12, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'bin 0', ['bin_0', 128, -61, 4, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Bin label', ['cube', 121, -61, 7, 0.4, 4, 1.8, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'block 2', ['block_2', 130, -53, 4, 1.15, 1.15, 1.15, 0.258, 0.178, 0.12, 0, 24, 0, 0]),
    ('Shelving and cabinets', 'book 3', ['book_3', 130, -45, 4, 1.15, 1.15, 1.15, 0.258, 0.178, 0.12, 0, 36, 0, 0]),
    ('Shelving and cabinets', 'basket 2', ['basket_2', 128, -37, 4, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Bin label', ['cube', 121, -37, 7, 0.4, 4, 1.8, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Book spine', ['cube', 126, -29, 10, 7, 2.2, 12, 0.147, 0.309, 0.578, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'block 2', ['block_2', 130, -21, 4, 1.15, 1.15, 1.15, 0.258, 0.178, 0.12, 0, 72, 0, 0]),
    ('Shelving and cabinets', 'bin 3', ['bin_3', 128, -13, 4, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Bin label', ['cube', 121, -13, 7, 0.4, 4, 1.8, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Book spine', ['cube', 126, -5, 10, 7, 2.2, 12, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Book spine', ['cube', 126, -69, 28, 7, 2.2, 12, 0.147, 0.309, 0.578, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'basket 2', ['basket_2', 128, -61, 22, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Bin label', ['cube', 121, -61, 25, 0.4, 4, 1.8, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'block 2', ['block_2', 130, -53, 22, 1.15, 1.15, 1.15, 0.258, 0.178, 0.12, 0, 24, 0, 0]),
    ('Shelving and cabinets', 'book 3', ['book_3', 130, -45, 22, 1.15, 1.15, 1.15, 0.258, 0.178, 0.12, 0, 36, 0, 0]),
    ('Shelving and cabinets', 'bin 3', ['bin_3', 128, -37, 22, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Bin label', ['cube', 121, -37, 25, 0.4, 4, 1.8, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Book spine', ['cube', 126, -29, 28, 7, 2.2, 12, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'block 2', ['block_2', 130, -21, 22, 1.15, 1.15, 1.15, 0.258, 0.178, 0.12, 0, 72, 0, 0]),
    ('Shelving and cabinets', 'bin 0', ['bin_0', 128, -13, 22, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Bin label', ['cube', 121, -13, 25, 0.4, 4, 1.8, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Book spine', ['cube', 126, -5, 28, 7, 2.2, 12, 0.147, 0.309, 0.578, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Book spine', ['cube', 126, -69, 46, 7, 2.2, 12, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'bin 3', ['bin_3', 128, -61, 40, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Bin label', ['cube', 121, -61, 43, 0.4, 4, 1.8, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'block 2', ['block_2', 130, -53, 40, 1.15, 1.15, 1.15, 0.258, 0.178, 0.12, 0, 24, 0, 0]),
    ('Shelving and cabinets', 'book 3', ['book_3', 130, -45, 40, 1.15, 1.15, 1.15, 0.258, 0.178, 0.12, 0, 36, 0, 0]),
    ('Shelving and cabinets', 'bin 0', ['bin_0', 128, -37, 40, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Bin label', ['cube', 121, -37, 43, 0.4, 4, 1.8, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Book spine', ['cube', 126, -29, 46, 7, 2.2, 12, 0.402, 0.371, 0.061, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'block 2', ['block_2', 130, -21, 40, 1.15, 1.15, 1.15, 0.258, 0.178, 0.12, 0, 72, 0, 0]),
    ('Shelving and cabinets', 'basket 2', ['basket_2', 128, -13, 40, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Bin label', ['cube', 121, -13, 43, 0.4, 4, 1.8, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Book spine', ['cube', 126, -5, 46, 7, 2.2, 12, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'book 0', ['book_0', 130, -60, 59.2, 1.3, 1.3, 1.3, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'bowl 2', ['bowl_2', 130, -43, 59.2, 1.3, 1.3, 1.3, 0.258, 0.178, 0.12, 0, 17, 0, 0]),
    ('Shelving and cabinets', 'animal 3', ['animal_3', 130, -26, 59.2, 1.3, 1.3, 1.3, 0.258, 0.178, 0.12, 0, 34, 0, 0]),
    ('Shelving and cabinets', 'cup 2', ['cup_2', 130, -9, 59.2, 1.3, 1.3, 1.3, 0.258, 0.178, 0.12, 0, 51, 0, 0]),
    ('Seating and household furniture', 'Upholstered sofa', ['sofa', 126, 68, 0, 75, 1, 1, 0.823, 0.847, 0.823, 0, 90, 0, 0]),
    ('Seating and household furniture', 'Reading chair', ['chair', -78, 58, 0, 42, 1, 1, 0.258, 0.178, 0.12, 0, -40, 0, 0]),
    ('Seating and household furniture', 'Lamp base', ['cylinder', 88, 59, 1, 13, 13, 2, 0.434, 0.462, 0.479, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Lamp stand', ['cylinder', 88, 59, 24, 1.6, 1.6, 48, 0.434, 0.462, 0.479, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Lamp shade', ['cylinder', 88, 61, 49, 15, 15, 15, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture tabletop', ['cube', 102, -73, 15, 40, 43, 3, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 86.0, -90.5, 7.5, 3.5, 3.5, 15, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 86.0, -55.5, 7.5, 3.5, 3.5, 15, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 118.0, -90.5, 7.5, 3.5, 3.5, 15, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 118.0, -55.5, 7.5, 3.5, 3.5, 15, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Toy perimeter and household clutter', 'basket 1', ['basket_1', -72, -75, 0, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 62, 0, 0]),
    ('Toy perimeter and household clutter', 'vehicle 0', ['vehicle_0', -75, -60, 0.12, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, 21, 0, 0]),
    ('Toy perimeter and household clutter', 'ring 2', ['ring_2', -71, 61, 0.12, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 79, 0, 0]),
    ('Toy perimeter and household clutter', 'block 1', ['block_1', -72, 77, 0, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 32, 0, 0]),
    ('Toy perimeter and household clutter', 'cup 2', ['cup_2', -55, -75, 0, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, 46, 0, 0]),
    ('Toy perimeter and household clutter', 'animal 1', ['animal_1', -54, -60, 0.12, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 10, 0, 0]),
    ('Toy perimeter and household clutter', 'book 0', ['book_0', -54, 61, 0.12, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, -10, 0, 0]),
    ('Toy perimeter and household clutter', 'rattle 3', ['rattle_3', -56, 77, 0, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, -10, 0, 0]),
    ('Toy perimeter and household clutter', 'bin 2', ['bin_2', 80, -72, 0, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 19, 0, 0]),
    ('Toy perimeter and household clutter', 'book 2', ['book_2', 84, -72, 0, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, -8, 0, 0]),
    ('Toy perimeter and household clutter', 'vehicle 3', ['vehicle_3', 82, 78, 0, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, -20, 0, 0]),
    ('Toy perimeter and household clutter', 'ring 0', ['ring_0', 80, 73, 0, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 39, 0, 0]),
    ('Toy perimeter and household clutter', 'animal 2', ['animal_2', 102, -72, 0, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, -20, 0, 0]),
    ('Toy perimeter and household clutter', 'block 3', ['block_3', 101, -72, 0, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, 66, 0, 0]),
    ('Toy perimeter and household clutter', 'case 0', ['case_0', 101, 78, 0, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 7, 0, 0]),
    ('Toy perimeter and household clutter', 'plate 1', ['plate_1', 103, 73, 0, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 77, 0, 0]),
    ('Reverse view architecture', 'Reverse wall', ['cube', -67, 10, 67, 3, 235, 134, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Oak skirting', ['cube', -65, 10, 5, 3, 235, 10, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Panel rail', ['cube', -65, 10, 27, 2, 235, 3, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, -80, 15, 2, 15, 20, 0.147, 0.309, 0.578, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, -62, 15, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, -44, 15, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, -26, 15, 2, 15, 20, 0.147, 0.309, 0.578, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, -8, 15, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, 10, 15, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, 28, 15, 2, 15, 20, 0.147, 0.309, 0.578, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, 46, 15, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, 64, 15, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, 82, 15, 2, 15, 20, 0.147, 0.309, 0.578, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, 100, 15, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Picture frame', ['cube', -65, -25, 48, 2, 26, 26, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Art print', ['cube', -63, -25, 48, 1, 21, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Picture frame', ['cube', -65, 8, 48, 2, 26, 26, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Art print', ['cube', -63, 8, 48, 1, 21, 20, 0.147, 0.309, 0.578, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Picture frame', ['cube', -65, 40, 48, 2, 26, 26, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Art print', ['cube', -63, 40, 48, 1, 21, 20, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Far edge of the play area', 'Far textile band', ['cube', 96, 0, 0.1, 15, 116, 0.17, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Far edge of the play area', 'Woven far edge', ['cube', 94, -47, 0.19, 9, 15.5, 0.035, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Far edge of the play area', 'Woven far edge', ['cube', 94, -31, 0.19, 9, 15.5, 0.035, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Far edge of the play area', 'Woven far edge', ['cube', 94, -15, 0.19, 9, 15.5, 0.035, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Far edge of the play area', 'Woven far edge', ['cube', 94, 1, 0.19, 9, 15.5, 0.035, 0.147, 0.309, 0.578, 0, 0, 0, 0]),
    ('Far edge of the play area', 'Woven far edge', ['cube', 94, 17, 0.19, 9, 15.5, 0.035, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Far edge of the play area', 'Woven far edge', ['cube', 94, 33, 0.19, 9, 15.5, 0.035, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Far edge of the play area', 'Woven far edge', ['cube', 94, 49, 0.19, 9, 15.5, 0.035, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Far edge of the play area', 'block 0', ['block_0', 92, -28, 0.04, 1.12, 1.12, 1.12, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Far edge of the play area', 'vehicle 1', ['vehicle_1', 85, -14, 0.04, 1.12, 1.12, 1.12, 0.258, 0.178, 0.12, 0, 21, 0, 0]),
    ('Far edge of the play area', 'ring 1', ['ring_1', 92, 0, 0.04, 1.12, 1.12, 1.12, 0.258, 0.178, 0.12, 0, 42, 0, 0]),
    ('Far edge of the play area', 'book 2', ['book_2', 85, 14, 0.04, 1.12, 1.12, 1.12, 0.258, 0.178, 0.12, 0, 63, 0, 0]),
    ('Far edge of the play area', 'rattle 1', ['rattle_1', 92, 28, 0.04, 1.12, 1.12, 1.12, 0.258, 0.178, 0.12, 0, 84, 0, 0]),
]

import math
from pathlib import Path
import struct

import bpy
from mathutils import Matrix

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
assets = next(
    (parent / "Content/PlayV2" for parent in Path(__file__).resolve().parents
     if (parent / "Content/PlayV2/assets.json").is_file()),
    None,
)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"


def material(name, rgb):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    shader = nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*rgb, 1)
    shader.inputs["Roughness"].default_value = 0.82
    if name.startswith(("wood", "linen")) and len(nodes) == 2:
        texture = nodes.new("ShaderNodeTexNoise")
        texture.inputs["Scale"].default_value = 45 if name.startswith("linen") else 7
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.2
        mat.node_tree.links.new(texture.outputs["Fac"], bump.inputs["Height"])
        mat.node_tree.links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return mat


def catalog_mesh(shape):
    if assets is None:
        raise RuntimeError("Run this script inside a checkout containing Content/PlayV2")
    data = (assets / (shape + ".mesh")).read_bytes()
    magic, vertices, indices, _ = struct.unpack_from("<4sIII", data)
    if magic != b"CPV2":
        raise ValueError(shape)
    records = list(struct.iter_unpack("<9f", data[16:16 + vertices * 36]))
    triangles = struct.iter_unpack("<III", data[16 + vertices * 36:16 + vertices * 36 + indices * 4])
    mesh = bpy.data.meshes.new(shape)
    mesh.from_pydata([(r[0] / 100, -r[1] / 100, r[2] / 100) for r in records],
                     [], list(triangles))
    mesh.update()
    colors = mesh.color_attributes.new(name="Catalog", type="FLOAT_COLOR", domain="POINT")
    for color, record in zip(colors.data, records):
        color.color = (*record[6:9], 1)
    mesh.materials.append(material("Catalog colors", (0.5, 0.5, 0.5)))
    mat = mesh.materials[0]
    if len(mat.node_tree.nodes) == 2:
        attribute = mat.node_tree.nodes.new("ShaderNodeVertexColor")
        attribute.layer_name = "Catalog"
        mat.node_tree.links.new(attribute.outputs["Color"], mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"])
    return bpy.data.objects.new(shape, mesh)


def box(location, dimensions):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.scale = dimensions
    return obj


def upholstered(shape, width, mat):
    # The native upholstery meshes are Unreal assets. Rebuild their main forms
    # as editable seats, backs and arms in the Blender preview.
    root = bpy.data.objects.new(shape, None)
    for label, position, size in (
        ("seat", (0, 0, .23), (.94, .53, .21)),
        ("back", (-.36, 0, .48), (.18, .55, .54)),
        ("arm L", (0, -.25, .38), (.73, .09, .32)),
        ("arm R", (0, .25, .38), (.73, .09, .32)),
    ):
        if shape == "chair":
            position = (position[0], position[1] * .8, position[2])
        piece = box(tuple(v * width for v in position), tuple(v * width for v in size))
        piece.name = label
        piece.data.materials.append(mat)
        piece.parent = root
    return root


for group, name, piece in PIECES:
    collection = bpy.data.collections.get(group)
    if collection is None:
        collection = bpy.data.collections.new(group)
        scene.collection.children.link(collection)
    shape, x, y, z, sx, sy, sz, r, g, b, collide, yaw, pitch, roll = piece
    dimensions = (sx / 100, sy / 100, sz / 100)
    mat = material(f"{shape} {r:.3f} {g:.3f} {b:.3f}", (r, g, b))
    if shape in ("cube", "wood", "linen"):
        obj = box((0, 0, 0), dimensions)
    elif shape in ("sofa", "chair"):
        obj = upholstered(shape, sx / 100, mat)
        collection.objects.link(obj)
        for child in obj.children:
            for previous in tuple(child.users_collection):
                previous.objects.unlink(child)
            collection.objects.link(child)
    elif shape in ("sphere", "cylinder"):
        if shape == "sphere":
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5)
        else:
            bpy.ops.mesh.primitive_cylinder_add(radius=0.5, depth=1)
        obj = bpy.context.object
        obj.scale = dimensions
    else:
        obj = catalog_mesh(shape)
        obj.scale = (sx, sy, sz)
        collection.objects.link(obj)
    if collection not in obj.users_collection:
        for previous in tuple(obj.users_collection):
            previous.objects.unlink(obj)
        collection.objects.link(obj)
    if obj.type == "MESH" and not obj.data.materials:
        obj.data.materials.append(mat)
    obj.name = name
    obj.location = (x / 100, -y / 100, z / 100)
    obj.rotation_euler = (
        Matrix.Rotation(math.radians(-yaw), 4, "Z")
        @ Matrix.Rotation(math.radians(-pitch), 4, "Y")
        @ Matrix.Rotation(math.radians(roll), 4, "X")
    ).to_euler()
    obj["unreal_collision"] = bool(collide)
