"""Blender preview for Open-plan Living Room."""

PIECES = [
    ('Benchmark support', 'Support 1', ['wood', 0, 0, -46.18, 550, 550, 4, 0.36, 0.43, 0.19, 1, 0, 0, 0]),
    ('Benchmark support', 'Support 2', ['cube', 1, 0, -9.4, 26, 27, 3, 0.8, 0.75, 0.62, 0, 0, 0, 0]),
    ('Benchmark support', 'Support 3', ['cube', -11, 0, 2.5, 3, 28, 26, 0.8, 0.75, 0.62, 0, 0, 0, 0]),
    ('Benchmark support', 'Support 4', ['cube', 30, 0, -1, 27, 45, 2, 0.105, 0.075, 0.065, 1, 0, 0, 0]),
    ('Benchmark support', 'Support 5', ['cube', 14.5, -16.75, -1, 4, 11.5, 2, 0.105, 0.075, 0.065, 1, 0, 0, 0]),
    ('Benchmark support', 'Support 6', ['cube', 14.5, 16.75, -1, 4, 11.5, 2, 0.105, 0.075, 0.065, 1, 0, 0, 0]),
    ('Benchmark support', 'Support 7', ['cube', 28, -20.5, 0.8, 30, 1.1, 1.7, 0.8, 0.75, 0.62, 0, 0, 0, 0]),
    ('Benchmark support', 'Support 8', ['cube', 28, 20.5, 0.8, 30, 1.1, 1.7, 0.8, 0.75, 0.62, 0, 0, 0, 0]),
    ('Benchmark support', 'Support 9', ['cylinder', 12, -11, -23.0, 4, 4, 42, 0.68, 0.48, 0.26, 0, 0, 0, 0]),
    ('Benchmark support', 'Support 10', ['cylinder', -10, -11, -26.5, 4, 4, 35, 0.68, 0.48, 0.26, 0, 0, 0, 0]),
    ('Benchmark support', 'Support 11', ['cylinder', 12, 11, -23.0, 4, 4, 42, 0.68, 0.48, 0.26, 0, 0, 0, 0]),
    ('Benchmark support', 'Support 12', ['cylinder', -10, 11, -26.5, 4, 4, 35, 0.68, 0.48, 0.26, 0, 0, 0, 0]),
    ('Benchmark support', 'Support 13', ['cube', 18, 0, -30.93, 15, 26, 1.5, 0.68, 0.48, 0.26, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor underlay', ['cube', 0, 0, -44.135, 357, 310, 0.07, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -112, -44.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -100, -44.079, 336, 11.7, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -88, -44.079, 336, 11.7, 0.04, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -76, -44.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -64, -44.079, 336, 11.7, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -52, -44.079, 336, 11.7, 0.04, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -40, -44.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -28, -44.079, 336, 11.7, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -16, -44.079, 336, 11.7, 0.04, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -4, -44.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 8, -44.079, 336, 11.7, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 20, -44.079, 336, 11.7, 0.04, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 32, -44.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 44, -44.079, 336, 11.7, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 56, -44.079, 336, 11.7, 0.04, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 68, -44.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 80, -44.079, 336, 11.7, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 92, -44.079, 336, 11.7, 0.04, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 104, -44.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Rug field', ['linen', 13, 0, -44.061, 155, 86, 0.05, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Woven seam', ['cube', 17, -43, -44.071, 152, 2, 0.035, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Woven seam', ['cube', 17, 43, -44.071, 152, 2, 0.035, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Walls and trim', 'Rear wall', ['cube', 157, 0, 52, 3, 310, 192, 0.254, 0.254, 0.238, 0, 0, 0, 0]),
    ('Walls and trim', 'Left wall', ['cube', 7, -115, 52, 301, 3, 192, 0.254, 0.254, 0.238, 0, 0, 0, 0]),
    ('Walls and trim', 'Rear baseboard', ['cube', 154, 0, -40, 2, 280, 8, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Walls and trim', 'Left baseboard', ['cube', 3, -112, -40, 297, 2, 8, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Walls and trim', 'Panel molding', ['cube', 154, 0, -14, 2, 299, 2, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Walls and trim', 'Panel molding', ['cube', 154, 0, 3, 2, 299, 2, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, -95, -20, 2, 1.1, 44, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, -76, -20, 2, 1.1, 44, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, -57, -20, 2, 1.1, 44, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, -38, -20, 2, 1.1, 44, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, -19, -20, 2, 1.1, 44, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 0, -20, 2, 1.1, 44, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 19, -20, 2, 1.1, 44, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 38, -20, 2, 1.1, 44, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 57, -20, 2, 1.1, 44, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 76, -20, 2, 1.1, 44, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 95, -20, 2, 1.1, 44, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Display frame', ['cube', 151, -30, 18, 2, 25, 31, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Paper mat', ['cube', 149, -30, 18, 1, 22, 28, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Print motif', ['sphere', 148, -30, 18, 1, 13, 15, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Display frame', ['cube', 151, 5, 28, 2, 25, 31, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Paper mat', ['cube', 149, 5, 28, 1, 22, 28, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Print motif', ['sphere', 148, 5, 28, 1, 13, 15, 0.235, 0.06, 0.03, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Display frame', ['cube', 151, 40, 18, 2, 25, 31, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Paper mat', ['cube', 149, 40, 18, 1, 22, 28, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Print motif', ['sphere', 148, 40, 18, 1, 13, 15, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Lower cabinet carcass', ['cube', 125, -17, -21, 32, 143, 46, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Countertop', ['cube', 124, -17, 4, 39, 146, 4, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Cabinet door', ['cube', 108, -79, -24, 2, 16.5, 34, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer front', ['cube', 108, -79, -4, 2, 16.5, 6, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer pull', ['cube', 106, -79, -4, 3, 7, 1.3, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Door pull', ['cube', 106, -74, -13, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -79, 9, 2, 16.7, 5.7, 0.254, 0.254, 0.238, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -79, 15, 2, 16.7, 5.7, 0.254, 0.254, 0.238, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -79, 21, 2, 16.7, 5.7, 0.254, 0.254, 0.238, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper cabinet', ['cube', 140, -79, 53, 22, 16.5, 39, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper door', ['cube', 128, -79, 54, 2, 16.1, 36, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper pull', ['cube', 126, -74, 43, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Cabinet door', ['cube', 108, -62, -24, 2, 16.5, 34, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer front', ['cube', 108, -62, -4, 2, 16.5, 6, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer pull', ['cube', 106, -62, -4, 3, 7, 1.3, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Door pull', ['cube', 106, -57, -13, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -62, 9, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -62, 15, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -62, 21, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper cabinet', ['cube', 140, -62, 53, 22, 16.5, 39, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper door', ['cube', 128, -62, 54, 2, 16.1, 36, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper pull', ['cube', 126, -57, 43, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Cabinet door', ['cube', 108, -45, -24, 2, 16.5, 34, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer front', ['cube', 108, -45, -4, 2, 16.5, 6, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer pull', ['cube', 106, -45, -4, 3, 7, 1.3, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Door pull', ['cube', 106, -40, -13, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -45, 9, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -45, 15, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -45, 21, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper cabinet', ['cube', 140, -45, 53, 22, 16.5, 39, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper door', ['cube', 128, -45, 54, 2, 16.1, 36, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper pull', ['cube', 126, -40, 43, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Cabinet door', ['cube', 108, -28, -24, 2, 16.5, 34, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer front', ['cube', 108, -28, -4, 2, 16.5, 6, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer pull', ['cube', 106, -28, -4, 3, 7, 1.3, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Door pull', ['cube', 106, -23, -13, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -28, 9, 2, 16.7, 5.7, 0.254, 0.254, 0.238, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -28, 15, 2, 16.7, 5.7, 0.254, 0.254, 0.238, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -28, 21, 2, 16.7, 5.7, 0.254, 0.254, 0.238, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper cabinet', ['cube', 140, -28, 53, 22, 16.5, 39, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper door', ['cube', 128, -28, 54, 2, 16.1, 36, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper pull', ['cube', 126, -23, 43, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Cabinet door', ['cube', 108, -11, -24, 2, 16.5, 34, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer front', ['cube', 108, -11, -4, 2, 16.5, 6, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer pull', ['cube', 106, -11, -4, 3, 7, 1.3, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Door pull', ['cube', 106, -6, -13, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -11, 9, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -11, 15, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, -11, 21, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper cabinet', ['cube', 140, -11, 53, 22, 16.5, 39, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper door', ['cube', 128, -11, 54, 2, 16.1, 36, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Upper pull', ['cube', 126, -6, 43, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Cabinet door', ['cube', 108, 6, -24, 2, 16.5, 34, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer front', ['cube', 108, 6, -4, 2, 16.5, 6, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer pull', ['cube', 106, 6, -4, 3, 7, 1.3, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Door pull', ['cube', 106, 11, -13, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, 6, 9, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, 6, 15, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, 6, 21, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Cabinet door', ['cube', 108, 23, -24, 2, 16.5, 34, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer front', ['cube', 108, 23, -4, 2, 16.5, 6, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer pull', ['cube', 106, 23, -4, 3, 7, 1.3, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Door pull', ['cube', 106, 28, -13, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, 23, 9, 2, 16.7, 5.7, 0.254, 0.254, 0.238, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, 23, 15, 2, 16.7, 5.7, 0.254, 0.254, 0.238, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, 23, 21, 2, 16.7, 5.7, 0.254, 0.254, 0.238, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Cabinet door', ['cube', 108, 40, -24, 2, 16.5, 34, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer front', ['cube', 108, 40, -4, 2, 16.5, 6, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Drawer pull', ['cube', 106, 40, -4, 3, 7, 1.3, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Door pull', ['cube', 106, 45, -13, 3, 1.2, 5, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, 40, 9, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, 40, 15, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Backsplash tile', ['cube', 151, 40, 21, 2, 16.7, 5.7, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'bowl 0', ['bowl_0', 118, -67, 6, 1.45, 1.45, 1.45, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'cup 1', ['cup_1', 125, -48, 6, 1.45, 1.45, 1.45, 0.258, 0.178, 0.12, 0, 27, 0, 0]),
    ('Shelving and cabinets', 'plate 1', ['plate_1', 118, -29, 6, 1.45, 1.45, 1.45, 0.258, 0.178, 0.12, 0, 54, 0, 0]),
    ('Shelving and cabinets', 'cup 3', ['cup_3', 125, -10, 6, 1.45, 1.45, 1.45, 0.258, 0.178, 0.12, 0, 81, 0, 0]),
    ('Shelving and cabinets', 'bowl 2', ['bowl_2', 118, 9, 6, 1.45, 1.45, 1.45, 0.258, 0.178, 0.12, 0, 108, 0, 0]),
    ('Shelving and cabinets', 'snackbox 1', ['snackbox_1', 125, 28, 6, 1.45, 1.45, 1.45, 0.258, 0.178, 0.12, 0, 135, 0, 0]),
    ('Seating and household furniture', 'Upholstered sofa', ['sofa', 126, 68, -44, 75, 1, 1, 0.022, 0.048, 0.114, 0, 90, 0, 0]),
    ('Seating and household furniture', 'Reading chair', ['chair', -78, 58, -44, 42, 1, 1, 0.258, 0.178, 0.12, 0, -40, 0, 0]),
    ('Seating and household furniture', 'Lamp base', ['cylinder', 88, 59, -43, 13, 13, 2, 0.418, 0.309, 0.202, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Lamp stand', ['cylinder', 88, 59, -20, 1.6, 1.6, 48, 0.418, 0.309, 0.202, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Lamp shade', ['cylinder', 88, 61, 5, 15, 15, 15, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture tabletop', ['cube', 102, -75, -1, 40, 43, 3, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 86.0, -92.5, -22.5, 3.5, 3.5, 43, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 86.0, -57.5, -22.5, 3.5, 3.5, 43, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 118.0, -92.5, -22.5, 3.5, 3.5, 43, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 118.0, -57.5, -22.5, 3.5, 3.5, 43, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Toy perimeter and household clutter', 'basket 1', ['basket_1', -71, -75, -44, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 62, 0, 0]),
    ('Toy perimeter and household clutter', 'vehicle 0', ['vehicle_0', -74, -60, -43.88, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, -9, 0, 0]),
    ('Toy perimeter and household clutter', 'ring 2', ['ring_2', -74, 61, -43.88, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 26, 0, 0]),
    ('Toy perimeter and household clutter', 'block 1', ['block_1', -72, 77, -44, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, -13, 0, 0]),
    ('Toy perimeter and household clutter', 'cup 2', ['cup_2', -54, -75, -44, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, -22, 0, 0]),
    ('Toy perimeter and household clutter', 'animal 1', ['animal_1', -55, -60, -43.88, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 85, 0, 0]),
    ('Toy perimeter and household clutter', 'book 0', ['book_0', -58, 61, -43.88, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 16, 0, 0]),
    ('Toy perimeter and household clutter', 'rattle 3', ['rattle_3', -57, 77, -44, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, -35, 0, 0]),
    ('Toy perimeter and household clutter', 'bin 2', ['bin_2', 83, -75, -44, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, -38, 0, 0]),
    ('Toy perimeter and household clutter', 'book 2', ['book_2', 84, -60, -43.88, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, -12, 0, 0]),
    ('Toy perimeter and household clutter', 'vehicle 3', ['vehicle_3', 84, 61, -43.88, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, -4, 0, 0]),
    ('Toy perimeter and household clutter', 'ring 0', ['ring_0', 82, 77, -44, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 74, 0, 0]),
    ('Toy perimeter and household clutter', 'animal 2', ['animal_2', 101, -75, -44, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, -25, 0, 0]),
    ('Toy perimeter and household clutter', 'block 3', ['block_3', 103, -60, -43.88, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, 67, 0, 0]),
    ('Toy perimeter and household clutter', 'case 0', ['case_0', 103, 61, -43.88, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 29, 0, 0]),
    ('Toy perimeter and household clutter', 'plate 1', ['plate_1', 99, 77, -44, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, -20, 0, 0]),
    ('Reverse view architecture', 'Reverse wall', ['cube', -67, 10, 23, 3, 235, 134, 0.254, 0.254, 0.238, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Oak skirting', ['cube', -65, 10, -39, 3, 235, 10, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Panel rail', ['cube', -65, 10, -17, 2, 235, 3, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, -80, -29, 2, 15, 20, 0.235, 0.06, 0.03, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, -62, -29, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, -44, -29, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, -26, -29, 2, 15, 20, 0.235, 0.06, 0.03, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, -8, -29, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, 10, -29, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, 28, -29, 2, 15, 20, 0.235, 0.06, 0.03, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, 46, -29, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, 64, -29, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, 82, -29, 2, 15, 20, 0.235, 0.06, 0.03, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, 100, -29, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Picture frame', ['cube', -65, -25, 4, 2, 26, 26, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Art print', ['cube', -63, -25, 4, 1, 21, 20, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Picture frame', ['cube', -65, 8, 4, 2, 26, 26, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Art print', ['cube', -63, 8, 4, 1, 21, 20, 0.235, 0.06, 0.03, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Picture frame', ['cube', -65, 40, 4, 2, 26, 26, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Art print', ['cube', -63, 40, 4, 1, 21, 20, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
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
