"""Blender preview for Kitchen Playmat."""

PIECES = [
    ('Benchmark support', 'Support 1', ['wood', 0, 0, -2.18, 550, 550, 4, 0.36, 0.43, 0.19, 1, 0, 0, 0]),
    ('Benchmark support', 'Support 2', ['cube', 32, 0, -0.45, 150, 133, 0.9, 0.027, 0.04, 0.078, 1, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor underlay', ['cube', 0, 0, -0.135, 357, 310, 0.07, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -105, -87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -105, -58, -0.079, 29.6, 28.5, 0.04, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -105, -29, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -105, 0, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -105, 29, -0.079, 29.6, 28.5, 0.04, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -105, 58, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -105, 87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -75, -87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -75, -58, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -75, -29, -0.079, 29.6, 28.5, 0.04, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -75, 0, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -75, 29, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -75, 58, -0.079, 29.6, 28.5, 0.04, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -75, 87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -45, -87, -0.079, 29.6, 28.5, 0.04, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -45, -58, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -45, -29, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -45, 0, -0.079, 29.6, 28.5, 0.04, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -45, 29, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -45, 58, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -45, 87, -0.079, 29.6, 28.5, 0.04, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -15, -87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -15, 87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 15, -87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 15, 87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 45, -87, -0.079, 29.6, 28.5, 0.04, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 45, 87, -0.079, 29.6, 28.5, 0.04, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 75, -87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 75, 87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 105, -87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 105, 87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 135, -87, -0.079, 29.6, 28.5, 0.04, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 135, -58, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 135, -29, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 135, 0, -0.079, 29.6, 28.5, 0.04, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 135, 29, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 135, 58, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 135, 87, -0.079, 29.6, 28.5, 0.04, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Walls and trim', 'Rear wall', ['cube', 157, 0, 96, 3, 310, 192, 0.418, 0.309, 0.202, 0, 0, 0, 0]),
    ('Walls and trim', 'Left wall', ['cube', 7, -115, 96, 301, 3, 192, 0.418, 0.309, 0.202, 0, 0, 0, 0]),
    ('Walls and trim', 'Rear baseboard', ['cube', 154, 0, 4, 2, 280, 8, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Walls and trim', 'Left baseboard', ['cube', 3, -112, 4, 297, 2, 8, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Walls and trim', 'Panel molding', ['cube', 154, 0, 30, 2, 299, 2, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Walls and trim', 'Panel molding', ['cube', 154, 0, 47, 2, 299, 2, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, -95, 24, 2, 1.1, 44, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, -76, 24, 2, 1.1, 44, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, -57, 24, 2, 1.1, 44, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, -38, 24, 2, 1.1, 44, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, -19, 24, 2, 1.1, 44, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 0, 24, 2, 1.1, 44, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 19, 24, 2, 1.1, 44, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 38, 24, 2, 1.1, 44, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 57, 24, 2, 1.1, 44, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 76, 24, 2, 1.1, 44, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 95, 24, 2, 1.1, 44, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Daylight glazing', ['cube', 151, 24, 74, 1.5, 78, 55, 0.147, 0.309, 0.578, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Sky reflection', ['cube', 150, 24, 90, 0.5, 74, 19, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Garden view', ['cube', 150, 24, 56, 0.5, 74, 13, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Window casing', ['cube', 149, -15.0, 74, 4, 4, 60, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Window casing', ['cube', 149, 63.0, 74, 4, 4, 60, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Window rail', ['cube', 148.5, 24, 46, 5, 83, 3, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Window rail', ['cube', 148.5, 24, 102, 5, 83, 3, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Window rail', ['cube', 148.5, 24, 74, 5, 83, 3, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Mullion', ['cube', 148, 24, 74, 3, 2, 54, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Mullion', ['cube', 148, 4.5, 74, 3, 2, 54, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Mullion', ['cube', 148, 43.5, 74, 3, 2, 54, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Sill', ['cube', 147, 24, 45, 10, 90, 2, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain pole', ['cube', 144, 24, 106, 2, 93, 2, 0.048, 0.032, 0.019, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain fold', ['cube', 145, -15.0, 75, 3, 2.5, 58, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain fold', ['cube', 144, -17.0, 75, 3, 2.5, 58, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain fold', ['cube', 145, -19.0, 75, 3, 2.5, 58, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain fold', ['cube', 144, -21.0, 75, 3, 2.5, 58, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain fold', ['cube', 145, 63.0, 75, 3, 2.5, 58, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain fold', ['cube', 144, 65.0, 75, 3, 2.5, 58, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain fold', ['cube', 145, 67.0, 75, 3, 2.5, 58, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain fold', ['cube', 144, 69.0, 75, 3, 2.5, 58, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Lower cabinet carcass', ['cube', 125, -17, 23, 32, 143, 46, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Countertop', ['cube', 124, -17, 48, 39, 146, 4, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Cabinet door', ['cube', 108, -79, 20, 2, 16.5, 34, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer front', ['cube', 108, -79, 40, 2, 16.5, 6, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer pull', ['cube', 106, -79, 40, 3, 7, 1.3, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Door pull', ['cube', 106, -74, 31, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -79, 53, 2, 16.7, 5.7, 0.418, 0.309, 0.202, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -79, 59, 2, 16.7, 5.7, 0.418, 0.309, 0.202, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -79, 65, 2, 16.7, 5.7, 0.418, 0.309, 0.202, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper cabinet', ['cube', 140, -79, 97, 22, 16.5, 39, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper door', ['cube', 128, -79, 98, 2, 16.1, 36, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper pull', ['cube', 126, -74, 87, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Cabinet door', ['cube', 108, -62, 20, 2, 16.5, 34, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer front', ['cube', 108, -62, 40, 2, 16.5, 6, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer pull', ['cube', 106, -62, 40, 3, 7, 1.3, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Door pull', ['cube', 106, -57, 31, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -62, 53, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -62, 59, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -62, 65, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper cabinet', ['cube', 140, -62, 97, 22, 16.5, 39, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper door', ['cube', 128, -62, 98, 2, 16.1, 36, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper pull', ['cube', 126, -57, 87, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Cabinet door', ['cube', 108, -45, 20, 2, 16.5, 34, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer front', ['cube', 108, -45, 40, 2, 16.5, 6, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer pull', ['cube', 106, -45, 40, 3, 7, 1.3, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Door pull', ['cube', 106, -40, 31, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -45, 53, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -45, 59, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -45, 65, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper cabinet', ['cube', 140, -45, 97, 22, 16.5, 39, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper door', ['cube', 128, -45, 98, 2, 16.1, 36, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper pull', ['cube', 126, -40, 87, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Cabinet door', ['cube', 108, -28, 20, 2, 16.5, 34, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer front', ['cube', 108, -28, 40, 2, 16.5, 6, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer pull', ['cube', 106, -28, 40, 3, 7, 1.3, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Door pull', ['cube', 106, -23, 31, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -28, 53, 2, 16.7, 5.7, 0.418, 0.309, 0.202, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -28, 59, 2, 16.7, 5.7, 0.418, 0.309, 0.202, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -28, 65, 2, 16.7, 5.7, 0.418, 0.309, 0.202, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper cabinet', ['cube', 140, -28, 97, 22, 16.5, 39, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper door', ['cube', 128, -28, 98, 2, 16.1, 36, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper pull', ['cube', 126, -23, 87, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Cabinet door', ['cube', 108, -11, 20, 2, 16.5, 34, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer front', ['cube', 108, -11, 40, 2, 16.5, 6, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer pull', ['cube', 106, -11, 40, 3, 7, 1.3, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Door pull', ['cube', 106, -6, 31, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -11, 53, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -11, 59, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -11, 65, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper cabinet', ['cube', 140, -11, 97, 22, 16.5, 39, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper door', ['cube', 128, -11, 98, 2, 16.1, 36, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper pull', ['cube', 126, -6, 87, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Cabinet door', ['cube', 108, 6, 20, 2, 16.5, 34, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer front', ['cube', 108, 6, 40, 2, 16.5, 6, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer pull', ['cube', 106, 6, 40, 3, 7, 1.3, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Door pull', ['cube', 106, 11, 31, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, 6, 53, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, 6, 59, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, 6, 65, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Cabinet door', ['cube', 108, 23, 20, 2, 16.5, 34, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer front', ['cube', 108, 23, 40, 2, 16.5, 6, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer pull', ['cube', 106, 23, 40, 3, 7, 1.3, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Door pull', ['cube', 106, 28, 31, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, 23, 53, 2, 16.7, 5.7, 0.418, 0.309, 0.202, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, 23, 59, 2, 16.7, 5.7, 0.418, 0.309, 0.202, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, 23, 65, 2, 16.7, 5.7, 0.418, 0.309, 0.202, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Cabinet door', ['cube', 108, 40, 20, 2, 16.5, 34, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer front', ['cube', 108, 40, 40, 2, 16.5, 6, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer pull', ['cube', 106, 40, 40, 3, 7, 1.3, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Door pull', ['cube', 106, 45, 31, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, 40, 53, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, 40, 59, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, 40, 65, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'bowl 0', ['bowl_0', 118, -67, 50, 1.45, 1.45, 1.45, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'cup 1', ['cup_1', 125, -48, 50, 1.45, 1.45, 1.45, 0.258, 0.178, 0.12, 0, 27, 0, 0]),
    ('Shelving and cabinets', 'plate 1', ['plate_1', 118, -29, 50, 1.45, 1.45, 1.45, 0.258, 0.178, 0.12, 0, 54, 0, 0]),
    ('Shelving and cabinets', 'cup 3', ['cup_3', 125, -10, 50, 1.45, 1.45, 1.45, 0.258, 0.178, 0.12, 0, 81, 0, 0]),
    ('Shelving and cabinets', 'bowl 2', ['bowl_2', 118, 9, 50, 1.45, 1.45, 1.45, 0.258, 0.178, 0.12, 0, 108, 0, 0]),
    ('Shelving and cabinets', 'snackbox 1', ['snackbox_1', 125, 28, 50, 1.45, 1.45, 1.45, 0.258, 0.178, 0.12, 0, 135, 0, 0]),
    ('Seating and household furniture', 'Furniture tabletop', ['cube', 93, -73, 35, 42, 42, 3, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 76.0, -90.0, 17.5, 3.5, 3.5, 35, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 76.0, -56.0, 17.5, 3.5, 3.5, 35, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 110.0, -90.0, 17.5, 3.5, 3.5, 35, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 110.0, -56.0, 17.5, 3.5, 3.5, 35, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture tabletop', ['cube', 100, -109, 19, 24, 22, 3, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 92.0, -116.0, 9.5, 3.5, 3.5, 19, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 92.0, -102.0, 9.5, 3.5, 3.5, 19, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 108.0, -116.0, 9.5, 3.5, 3.5, 19, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 108.0, -102.0, 9.5, 3.5, 3.5, 19, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Chair back', ['cube', 111, -109, 30, 3, 22, 22, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture tabletop', ['cube', 126, -72, 21, 24, 22, 3, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 118.0, -79.0, 10.5, 3.5, 3.5, 21, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 118.0, -65.0, 10.5, 3.5, 3.5, 21, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 134.0, -79.0, 10.5, 3.5, 3.5, 21, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 134.0, -65.0, 10.5, 3.5, 3.5, 21, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Chair back', ['cube', 137, -72, 32, 3, 22, 22, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture tabletop', ['cube', -72, -56, 15, 24, 22, 3, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', -80.0, -63.0, 7.5, 3.5, 3.5, 15, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', -80.0, -49.0, 7.5, 3.5, 3.5, 15, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', -64.0, -63.0, 7.5, 3.5, 3.5, 15, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', -64.0, -49.0, 7.5, 3.5, 3.5, 15, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Chair back', ['cube', -61, -56, 26, 3, 22, 22, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Seating and household furniture', 'cup 1', ['cup_1', 88, -79, 37, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'plate 2', ['plate_2', 101, -79, 37, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 21, 0, 0]),
    ('Seating and household furniture', 'book 0', ['book_0', 88, -64, 37, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 42, 0, 0]),
    ('Seating and household furniture', 'block 1', ['block_1', 101, -64, 37, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 63, 0, 0]),
    ('Toy perimeter and household clutter', 'basket 1', ['basket_1', -74, -75, 0, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 94, 0, 0]),
    ('Toy perimeter and household clutter', 'vehicle 0', ['vehicle_0', -74, -60, 0.12, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, 49, 0, 0]),
    ('Toy perimeter and household clutter', 'ring 2', ['ring_2', -71, 61, 0.12, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 76, 0, 0]),
    ('Toy perimeter and household clutter', 'block 1', ['block_1', -71, 77, 0, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, -29, 0, 0]),
    ('Toy perimeter and household clutter', 'cup 2', ['cup_2', -54, -75, 0, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, -42, 0, 0]),
    ('Toy perimeter and household clutter', 'animal 1', ['animal_1', -55, -60, 0.12, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 21, 0, 0]),
    ('Toy perimeter and household clutter', 'book 0', ['book_0', -54, 61, 0.12, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 14, 0, 0]),
    ('Toy perimeter and household clutter', 'rattle 3', ['rattle_3', -57, 77, 0, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, 75, 0, 0]),
    ('Toy perimeter and household clutter', 'bin 2', ['bin_2', 84, -72, 0, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 95, 0, 0]),
    ('Toy perimeter and household clutter', 'book 2', ['book_2', 83, -72, 0, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 56, 0, 0]),
    ('Toy perimeter and household clutter', 'vehicle 3', ['vehicle_3', 81, 78, 0, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, 14, 0, 0]),
    ('Toy perimeter and household clutter', 'ring 0', ['ring_0', 81, 73, 0, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 88, 0, 0]),
    ('Toy perimeter and household clutter', 'animal 2', ['animal_2', 102, -72, 0, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, -42, 0, 0]),
    ('Toy perimeter and household clutter', 'block 3', ['block_3', 99, -72, 0, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, -5, 0, 0]),
    ('Toy perimeter and household clutter', 'case 0', ['case_0', 103, 78, 0, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, -35, 0, 0]),
    ('Toy perimeter and household clutter', 'plate 1', ['plate_1', 101, 73, 0, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, -38, 0, 0]),
    ('Reverse view architecture', 'Reverse wall', ['cube', -67, 10, 67, 3, 235, 134, 0.418, 0.309, 0.202, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Oak skirting', ['cube', -65, 10, 5, 3, 235, 10, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Panel rail', ['cube', -65, 10, 27, 2, 235, 3, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, -80, 15, 2, 15, 20, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, -62, 15, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, -44, 15, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, -26, 15, 2, 15, 20, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, -8, 15, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, 10, 15, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, 28, 15, 2, 15, 20, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, 46, 15, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, 64, 15, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, 82, 15, 2, 15, 20, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, 100, 15, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Picture frame', ['cube', -65, -25, 48, 2, 26, 26, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Art print', ['cube', -63, -25, 48, 1, 21, 20, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Picture frame', ['cube', -65, 8, 48, 2, 26, 26, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Art print', ['cube', -63, 8, 48, 1, 21, 20, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Picture frame', ['cube', -65, 40, 48, 2, 26, 26, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Art print', ['cube', -63, 40, 48, 1, 21, 20, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Far edge of the play area', 'Far textile band', ['cube', 96, 0, 0.1, 15, 116, 0.17, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Far edge of the play area', 'Woven far edge', ['cube', 94, -47, 0.19, 9, 15.5, 0.035, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Far edge of the play area', 'Woven far edge', ['cube', 94, -31, 0.19, 9, 15.5, 0.035, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Far edge of the play area', 'Woven far edge', ['cube', 94, -15, 0.19, 9, 15.5, 0.035, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Far edge of the play area', 'Woven far edge', ['cube', 94, 1, 0.19, 9, 15.5, 0.035, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Far edge of the play area', 'Woven far edge', ['cube', 94, 17, 0.19, 9, 15.5, 0.035, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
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
