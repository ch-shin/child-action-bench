"""Blender preview for Kitchen Snack Table."""

PIECES = [
    ('Benchmark support', 'Support 1', ['wood', 0, 0, -39.18, 550, 550, 4, 0.36, 0.43, 0.19, 1, 0, 0, 0]),
    ('Benchmark support', 'Support 2', ['cube', 37.25, 0, -1.2, 41.5, 68, 2.4, 0.68, 0.48, 0.26, 1, 0, 0, 0]),
    ('Benchmark support', 'Support 3', ['cylinder', 16, -30, -19.7, 3.6, 3.6, 34.6, 0.68, 0.48, 0.26, 0, 0, 0, 0]),
    ('Benchmark support', 'Support 4', ['cylinder', 16, 30, -19.7, 3.6, 3.6, 34.6, 0.68, 0.48, 0.26, 0, 0, 0, 0]),
    ('Benchmark support', 'Support 5', ['cylinder', 55, -30, -19.7, 3.6, 3.6, 34.6, 0.68, 0.48, 0.26, 0, 0, 0, 0]),
    ('Benchmark support', 'Support 6', ['cylinder', 55, 30, -19.7, 3.6, 3.6, 34.6, 0.68, 0.48, 0.26, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor underlay', ['cube', 0, 0, -37.135, 357, 310, 0.07, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -105, -87, -37.079, 29.6, 28.5, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -105, -58, -37.079, 29.6, 28.5, 0.04, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -105, -29, -37.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -105, 0, -37.079, 29.6, 28.5, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -105, 29, -37.079, 29.6, 28.5, 0.04, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -105, 58, -37.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -105, 87, -37.079, 29.6, 28.5, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -75, -87, -37.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -75, -58, -37.079, 29.6, 28.5, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -75, -29, -37.079, 29.6, 28.5, 0.04, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -75, 0, -37.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -75, 29, -37.079, 29.6, 28.5, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -75, 58, -37.079, 29.6, 28.5, 0.04, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -75, 87, -37.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -45, -87, -37.079, 29.6, 28.5, 0.04, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -45, -58, -37.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -45, -29, -37.079, 29.6, 28.5, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -45, 0, -37.079, 29.6, 28.5, 0.04, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -45, 29, -37.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -45, 58, -37.079, 29.6, 28.5, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -45, 87, -37.079, 29.6, 28.5, 0.04, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -15, -87, -37.079, 29.6, 28.5, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -15, -58, -37.079, 29.6, 28.5, 0.04, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -15, -29, -37.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -15, 0, -37.079, 29.6, 28.5, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -15, 29, -37.079, 29.6, 28.5, 0.04, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -15, 58, -37.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -15, 87, -37.079, 29.6, 28.5, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 15, -87, -37.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 15, -58, -37.079, 29.6, 28.5, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 15, -29, -37.079, 29.6, 28.5, 0.04, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 15, 0, -37.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 15, 29, -37.079, 29.6, 28.5, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 15, 58, -37.079, 29.6, 28.5, 0.04, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 15, 87, -37.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 45, -87, -37.079, 29.6, 28.5, 0.04, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 45, -58, -37.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 45, -29, -37.079, 29.6, 28.5, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 45, 0, -37.079, 29.6, 28.5, 0.04, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 45, 29, -37.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 45, 58, -37.079, 29.6, 28.5, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 45, 87, -37.079, 29.6, 28.5, 0.04, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 75, -87, -37.079, 29.6, 28.5, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 75, -58, -37.079, 29.6, 28.5, 0.04, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 75, -29, -37.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 75, 0, -37.079, 29.6, 28.5, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 75, 29, -37.079, 29.6, 28.5, 0.04, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 75, 58, -37.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 75, 87, -37.079, 29.6, 28.5, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 105, -87, -37.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 105, -58, -37.079, 29.6, 28.5, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 105, -29, -37.079, 29.6, 28.5, 0.04, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 105, 0, -37.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 105, 29, -37.079, 29.6, 28.5, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 105, 58, -37.079, 29.6, 28.5, 0.04, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 105, 87, -37.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 135, -87, -37.079, 29.6, 28.5, 0.04, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 135, -58, -37.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 135, -29, -37.079, 29.6, 28.5, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 135, 0, -37.079, 29.6, 28.5, 0.04, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 135, 29, -37.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 135, 58, -37.079, 29.6, 28.5, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 135, 87, -37.079, 29.6, 28.5, 0.04, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Walls and trim', 'Rear wall', ['cube', 157, 0, 59, 3, 310, 192, 0.254, 0.254, 0.238, 0, 0, 0, 0]),
    ('Walls and trim', 'Left wall', ['cube', 7, -115, 59, 301, 3, 192, 0.254, 0.254, 0.238, 0, 0, 0, 0]),
    ('Walls and trim', 'Rear baseboard', ['cube', 154, 0, -33, 2, 280, 8, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Walls and trim', 'Left baseboard', ['cube', 3, -112, -33, 297, 2, 8, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Walls and trim', 'Panel molding', ['cube', 154, 0, -7, 2, 299, 2, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Walls and trim', 'Panel molding', ['cube', 154, 0, 10, 2, 299, 2, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, -95, -13, 2, 1.1, 44, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, -76, -13, 2, 1.1, 44, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, -57, -13, 2, 1.1, 44, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, -38, -13, 2, 1.1, 44, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, -19, -13, 2, 1.1, 44, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 0, -13, 2, 1.1, 44, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 19, -13, 2, 1.1, 44, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 38, -13, 2, 1.1, 44, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 57, -13, 2, 1.1, 44, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 76, -13, 2, 1.1, 44, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 95, -13, 2, 1.1, 44, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Daylight glazing', ['cube', 151, 24, 37, 1.5, 78, 55, 0.147, 0.309, 0.578, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Sky reflection', ['cube', 150, 24, 53, 0.5, 74, 19, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Garden view', ['cube', 150, 24, 19, 0.5, 74, 13, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Window casing', ['cube', 149, -15.0, 37, 4, 4, 60, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Window casing', ['cube', 149, 63.0, 37, 4, 4, 60, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Window rail', ['cube', 148.5, 24, 9, 5, 83, 3, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Window rail', ['cube', 148.5, 24, 65, 5, 83, 3, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Window rail', ['cube', 148.5, 24, 37, 5, 83, 3, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Mullion', ['cube', 148, 24, 37, 3, 2, 54, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Mullion', ['cube', 148, 4.5, 37, 3, 2, 54, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Mullion', ['cube', 148, 43.5, 37, 3, 2, 54, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Sill', ['cube', 147, 24, 8, 10, 90, 2, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain pole', ['cube', 144, 24, 69, 2, 93, 2, 0.418, 0.309, 0.202, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain fold', ['cube', 145, -15.0, 38, 3, 2.5, 58, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain fold', ['cube', 144, -17.0, 38, 3, 2.5, 58, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain fold', ['cube', 145, -19.0, 38, 3, 2.5, 58, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain fold', ['cube', 144, -21.0, 38, 3, 2.5, 58, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain fold', ['cube', 145, 63.0, 38, 3, 2.5, 58, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain fold', ['cube', 144, 65.0, 38, 3, 2.5, 58, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain fold', ['cube', 145, 67.0, 38, 3, 2.5, 58, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain fold', ['cube', 144, 69.0, 38, 3, 2.5, 58, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Lower cabinet carcass', ['cube', 125, -17, -14, 32, 143, 46, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Countertop', ['cube', 124, -17, 11, 39, 146, 4, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Cabinet door', ['cube', 108, -79, -17, 2, 16.5, 34, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer front', ['cube', 108, -79, 3, 2, 16.5, 6, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer pull', ['cube', 106, -79, 3, 3, 7, 1.3, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Door pull', ['cube', 106, -74, -6, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -79, 16, 2, 16.7, 5.7, 0.254, 0.254, 0.238, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -79, 22, 2, 16.7, 5.7, 0.254, 0.254, 0.238, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -79, 28, 2, 16.7, 5.7, 0.254, 0.254, 0.238, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper cabinet', ['cube', 140, -79, 60, 22, 16.5, 39, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper door', ['cube', 128, -79, 61, 2, 16.1, 36, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper pull', ['cube', 126, -74, 50, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Cabinet door', ['cube', 108, -62, -17, 2, 16.5, 34, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer front', ['cube', 108, -62, 3, 2, 16.5, 6, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer pull', ['cube', 106, -62, 3, 3, 7, 1.3, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Door pull', ['cube', 106, -57, -6, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -62, 16, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -62, 22, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -62, 28, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper cabinet', ['cube', 140, -62, 60, 22, 16.5, 39, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper door', ['cube', 128, -62, 61, 2, 16.1, 36, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper pull', ['cube', 126, -57, 50, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Cabinet door', ['cube', 108, -45, -17, 2, 16.5, 34, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer front', ['cube', 108, -45, 3, 2, 16.5, 6, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer pull', ['cube', 106, -45, 3, 3, 7, 1.3, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Door pull', ['cube', 106, -40, -6, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -45, 16, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -45, 22, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -45, 28, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper cabinet', ['cube', 140, -45, 60, 22, 16.5, 39, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper door', ['cube', 128, -45, 61, 2, 16.1, 36, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper pull', ['cube', 126, -40, 50, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Cabinet door', ['cube', 108, -28, -17, 2, 16.5, 34, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer front', ['cube', 108, -28, 3, 2, 16.5, 6, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer pull', ['cube', 106, -28, 3, 3, 7, 1.3, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Door pull', ['cube', 106, -23, -6, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -28, 16, 2, 16.7, 5.7, 0.254, 0.254, 0.238, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -28, 22, 2, 16.7, 5.7, 0.254, 0.254, 0.238, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -28, 28, 2, 16.7, 5.7, 0.254, 0.254, 0.238, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper cabinet', ['cube', 140, -28, 60, 22, 16.5, 39, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper door', ['cube', 128, -28, 61, 2, 16.1, 36, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper pull', ['cube', 126, -23, 50, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Cabinet door', ['cube', 108, -11, -17, 2, 16.5, 34, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer front', ['cube', 108, -11, 3, 2, 16.5, 6, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer pull', ['cube', 106, -11, 3, 3, 7, 1.3, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Door pull', ['cube', 106, -6, -6, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -11, 16, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -11, 22, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -11, 28, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper cabinet', ['cube', 140, -11, 60, 22, 16.5, 39, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper door', ['cube', 128, -11, 61, 2, 16.1, 36, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper pull', ['cube', 126, -6, 50, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Cabinet door', ['cube', 108, 6, -17, 2, 16.5, 34, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer front', ['cube', 108, 6, 3, 2, 16.5, 6, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer pull', ['cube', 106, 6, 3, 3, 7, 1.3, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Door pull', ['cube', 106, 11, -6, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, 6, 16, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, 6, 22, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, 6, 28, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Cabinet door', ['cube', 108, 23, -17, 2, 16.5, 34, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer front', ['cube', 108, 23, 3, 2, 16.5, 6, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer pull', ['cube', 106, 23, 3, 3, 7, 1.3, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Door pull', ['cube', 106, 28, -6, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, 23, 16, 2, 16.7, 5.7, 0.254, 0.254, 0.238, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, 23, 22, 2, 16.7, 5.7, 0.254, 0.254, 0.238, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, 23, 28, 2, 16.7, 5.7, 0.254, 0.254, 0.238, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Cabinet door', ['cube', 108, 40, -17, 2, 16.5, 34, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer front', ['cube', 108, 40, 3, 2, 16.5, 6, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer pull', ['cube', 106, 40, 3, 3, 7, 1.3, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Door pull', ['cube', 106, 45, -6, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, 40, 16, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, 40, 22, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, 40, 28, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'bowl 0', ['bowl_0', 118, -67, 13, 1.45, 1.45, 1.45, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'cup 1', ['cup_1', 125, -48, 13, 1.45, 1.45, 1.45, 0.258, 0.178, 0.12, 0, 27, 0, 0]),
    ('Shelving and cabinets', 'plate 1', ['plate_1', 118, -29, 13, 1.45, 1.45, 1.45, 0.258, 0.178, 0.12, 0, 54, 0, 0]),
    ('Shelving and cabinets', 'cup 3', ['cup_3', 125, -10, 13, 1.45, 1.45, 1.45, 0.258, 0.178, 0.12, 0, 81, 0, 0]),
    ('Shelving and cabinets', 'bowl 2', ['bowl_2', 118, 9, 13, 1.45, 1.45, 1.45, 0.258, 0.178, 0.12, 0, 108, 0, 0]),
    ('Shelving and cabinets', 'snackbox 1', ['snackbox_1', 125, 28, 13, 1.45, 1.45, 1.45, 0.258, 0.178, 0.12, 0, 135, 0, 0]),
    ('Seating and household furniture', 'Furniture tabletop', ['cube', 93, -73, -2, 42, 42, 3, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 76.0, -90.0, -19.5, 3.5, 3.5, 35, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 76.0, -56.0, -19.5, 3.5, 3.5, 35, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 110.0, -90.0, -19.5, 3.5, 3.5, 35, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 110.0, -56.0, -19.5, 3.5, 3.5, 35, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture tabletop', ['cube', 100, -109, -18, 24, 22, 3, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 92.0, -116.0, -27.5, 3.5, 3.5, 19, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 92.0, -102.0, -27.5, 3.5, 3.5, 19, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 108.0, -116.0, -27.5, 3.5, 3.5, 19, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 108.0, -102.0, -27.5, 3.5, 3.5, 19, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Chair back', ['cube', 111, -109, -7, 3, 22, 22, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture tabletop', ['cube', 126, -72, -16, 24, 22, 3, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 118.0, -79.0, -26.5, 3.5, 3.5, 21, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 118.0, -65.0, -26.5, 3.5, 3.5, 21, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 134.0, -79.0, -26.5, 3.5, 3.5, 21, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 134.0, -65.0, -26.5, 3.5, 3.5, 21, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Chair back', ['cube', 137, -72, -5, 3, 22, 22, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture tabletop', ['cube', -72, -56, -22, 24, 22, 3, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', -80.0, -63.0, -29.5, 3.5, 3.5, 15, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', -80.0, -49.0, -29.5, 3.5, 3.5, 15, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', -64.0, -63.0, -29.5, 3.5, 3.5, 15, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', -64.0, -49.0, -29.5, 3.5, 3.5, 15, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Chair back', ['cube', -61, -56, -11, 3, 22, 22, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Seating and household furniture', 'cup 1', ['cup_1', 88, -79, 0, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'plate 2', ['plate_2', 101, -79, 0, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 21, 0, 0]),
    ('Seating and household furniture', 'book 0', ['book_0', 88, -64, 0, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 42, 0, 0]),
    ('Seating and household furniture', 'block 1', ['block_1', 101, -64, 0, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 63, 0, 0]),
    ('Toy perimeter and household clutter', 'basket 1', ['basket_1', -72, -75, -37, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 74, 0, 0]),
    ('Toy perimeter and household clutter', 'vehicle 0', ['vehicle_0', -75, -60, -36.88, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, -39, 0, 0]),
    ('Toy perimeter and household clutter', 'ring 2', ['ring_2', -74, 61, -36.88, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, -34, 0, 0]),
    ('Toy perimeter and household clutter', 'block 1', ['block_1', -75, 77, -37, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 27, 0, 0]),
    ('Toy perimeter and household clutter', 'cup 2', ['cup_2', -54, -75, -37, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, 78, 0, 0]),
    ('Toy perimeter and household clutter', 'animal 1', ['animal_1', -58, -60, -36.88, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 92, 0, 0]),
    ('Toy perimeter and household clutter', 'book 0', ['book_0', -56, 61, -36.88, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, -7, 0, 0]),
    ('Toy perimeter and household clutter', 'rattle 3', ['rattle_3', -56, 77, -37, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, -37, 0, 0]),
    ('Toy perimeter and household clutter', 'bin 2', ['bin_2', 83, -75, -37, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 55, 0, 0]),
    ('Toy perimeter and household clutter', 'book 2', ['book_2', 84, -60, -36.88, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, -18, 0, 0]),
    ('Toy perimeter and household clutter', 'vehicle 3', ['vehicle_3', 82, 61, -36.88, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, -40, 0, 0]),
    ('Toy perimeter and household clutter', 'ring 0', ['ring_0', 80, 77, -37, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 68, 0, 0]),
    ('Toy perimeter and household clutter', 'animal 2', ['animal_2', 100, -75, -37, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 76, 0, 0]),
    ('Toy perimeter and household clutter', 'block 3', ['block_3', 103, -60, -36.88, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, 7, 0, 0]),
    ('Toy perimeter and household clutter', 'case 0', ['case_0', 99, 61, -36.88, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 1, 0, 0]),
    ('Toy perimeter and household clutter', 'plate 1', ['plate_1', 102, 77, -37, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, -26, 0, 0]),
    ('Reverse view architecture', 'Reverse wall', ['cube', -67, 10, 30, 3, 235, 134, 0.254, 0.254, 0.238, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Oak skirting', ['cube', -65, 10, -32, 3, 235, 10, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Panel rail', ['cube', -65, 10, -10, 2, 235, 3, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, -80, -22, 2, 15, 20, 0.235, 0.06, 0.03, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, -62, -22, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, -44, -22, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, -26, -22, 2, 15, 20, 0.235, 0.06, 0.03, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, -8, -22, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, 10, -22, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, 28, -22, 2, 15, 20, 0.235, 0.06, 0.03, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, 46, -22, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, 64, -22, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, 82, -22, 2, 15, 20, 0.235, 0.06, 0.03, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, 100, -22, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Picture frame', ['cube', -65, -25, 11, 2, 26, 26, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Art print', ['cube', -63, -25, 11, 1, 21, 20, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Picture frame', ['cube', -65, 8, 11, 2, 26, 26, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Art print', ['cube', -63, 8, 11, 1, 21, 20, 0.235, 0.06, 0.03, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Picture frame', ['cube', -65, 40, 11, 2, 26, 26, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Art print', ['cube', -63, 40, 11, 1, 21, 20, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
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
