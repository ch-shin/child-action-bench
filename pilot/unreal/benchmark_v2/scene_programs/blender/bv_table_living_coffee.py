"""Blender preview for Coffee-table Living Room."""

PIECES = [
    ('Benchmark support', 'Support 1', ['wood', 0, 0, -39.18, 550, 550, 4, 0.36, 0.43, 0.19, 1, 0, 0, 0]),
    ('Benchmark support', 'Support 2', ['cube', 37.25, 0, -1.2, 41.5, 68, 2.4, 0.68, 0.48, 0.26, 1, 0, 0, 0]),
    ('Benchmark support', 'Support 3', ['cylinder', 16, -30, -19.7, 3.6, 3.6, 34.6, 0.68, 0.48, 0.26, 0, 0, 0, 0]),
    ('Benchmark support', 'Support 4', ['cylinder', 16, 30, -19.7, 3.6, 3.6, 34.6, 0.68, 0.48, 0.26, 0, 0, 0, 0]),
    ('Benchmark support', 'Support 5', ['cylinder', 55, -30, -19.7, 3.6, 3.6, 34.6, 0.68, 0.48, 0.26, 0, 0, 0, 0]),
    ('Benchmark support', 'Support 6', ['cylinder', 55, 30, -19.7, 3.6, 3.6, 34.6, 0.68, 0.48, 0.26, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor underlay', ['wood', 0, 0, -37.135, 357, 310, 0.07, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -112, -37.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -100, -37.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -88, -37.079, 336, 11.7, 0.04, 0.045, 0.04, 0.034, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -76, -37.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -64, -37.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -52, -37.079, 336, 11.7, 0.04, 0.045, 0.04, 0.034, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -40, -37.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -28, -37.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -16, -37.079, 336, 11.7, 0.04, 0.045, 0.04, 0.034, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -4, -37.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 8, -37.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 20, -37.079, 336, 11.7, 0.04, 0.045, 0.04, 0.034, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 32, -37.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 44, -37.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 56, -37.079, 336, 11.7, 0.04, 0.045, 0.04, 0.034, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 68, -37.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 80, -37.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 92, -37.079, 336, 11.7, 0.04, 0.045, 0.04, 0.034, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 104, -37.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Rear wall', ['cube', 157, 0, 59, 3, 310, 192, 0.254, 0.254, 0.238, 0, 0, 0, 0]),
    ('Walls and trim', 'Left wall', ['cube', 7, -115, 59, 301, 3, 192, 0.254, 0.254, 0.238, 0, 0, 0, 0]),
    ('Walls and trim', 'Rear baseboard', ['cube', 154, 0, -33, 2, 280, 8, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Walls and trim', 'Left baseboard', ['cube', 3, -112, -33, 297, 2, 8, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Walls and trim', 'Panel molding', ['cube', 154, 0, -7, 2, 299, 2, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Walls and trim', 'Panel molding', ['cube', 154, 0, 10, 2, 299, 2, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, -95, -13, 2, 1.1, 44, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, -76, -13, 2, 1.1, 44, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, -57, -13, 2, 1.1, 44, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, -38, -13, 2, 1.1, 44, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, -19, -13, 2, 1.1, 44, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 0, -13, 2, 1.1, 44, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 19, -13, 2, 1.1, 44, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 38, -13, 2, 1.1, 44, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 57, -13, 2, 1.1, 44, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 76, -13, 2, 1.1, 44, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 95, -13, 2, 1.1, 44, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Display frame', ['cube', 151, -30, 25, 2, 25, 31, 0.045, 0.04, 0.034, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Paper mat', ['cube', 149, -30, 25, 1, 22, 28, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Print motif', ['sphere', 148, -30, 25, 1, 13, 15, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Display frame', ['cube', 151, 5, 35, 2, 25, 31, 0.045, 0.04, 0.034, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Paper mat', ['cube', 149, 5, 35, 1, 22, 28, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Print motif', ['sphere', 148, 5, 35, 1, 13, 15, 0.235, 0.06, 0.03, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Display frame', ['cube', 151, 40, 25, 2, 25, 31, 0.045, 0.04, 0.034, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Paper mat', ['cube', 149, 40, 25, 1, 22, 28, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Print motif', ['sphere', 148, 40, 25, 1, 13, 15, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Television bezel', ['cube', 143, 29, 27, 4, 58, 36, 0.009, 0.008, 0.008, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Television screen', ['cube', 140, 29, 27, 1, 54, 32, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Cabinet back', ['cube', 145, -22, -20.0, 2, 82, 34, 0.045, 0.04, 0.034, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Shelf board', ['cube', 133, -22, -34, 25, 82, 2, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Shelf board', ['cube', 133, -22, -19, 25, 82, 2, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Shelf board', ['cube', 133, -22, -3, 25, 82, 2, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Shelf upright', ['cube', 133, -62, -20.0, 25, 2, 34, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Shelf upright', ['cube', 133, 18, -20.0, 25, 2, 34, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Book spine', ['cube', 126, -56, -27, 7, 2.2, 12, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Book spine', ['cube', 126, -48, -27, 7, 2.2, 12, 0.235, 0.06, 0.03, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'block 2', ['block_2', 130, -40, -33, 1.15, 1.15, 1.15, 0.258, 0.178, 0.12, 0, 24, 0, 0]),
    ('Shelving and cabinets', 'book 3', ['book_3', 130, -32, -33, 1.15, 1.15, 1.15, 0.258, 0.178, 0.12, 0, 36, 0, 0]),
    ('Shelving and cabinets', 'Book spine', ['cube', 126, -24, -27, 7, 2.2, 12, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Book spine', ['cube', 126, -16, -27, 7, 2.2, 12, 0.235, 0.06, 0.03, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'block 2', ['block_2', 130, -8, -33, 1.15, 1.15, 1.15, 0.258, 0.178, 0.12, 0, 72, 0, 0]),
    ('Shelving and cabinets', 'book 3', ['book_3', 130, 0, -33, 1.15, 1.15, 1.15, 0.258, 0.178, 0.12, 0, 84, 0, 0]),
    ('Shelving and cabinets', 'Book spine', ['cube', 126, 8, -27, 7, 2.2, 12, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Book spine', ['cube', 126, -56, -12, 7, 2.2, 12, 0.235, 0.06, 0.03, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Book spine', ['cube', 126, -48, -12, 7, 2.2, 12, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'block 2', ['block_2', 130, -40, -18, 1.15, 1.15, 1.15, 0.258, 0.178, 0.12, 0, 24, 0, 0]),
    ('Shelving and cabinets', 'book 3', ['book_3', 130, -32, -18, 1.15, 1.15, 1.15, 0.258, 0.178, 0.12, 0, 36, 0, 0]),
    ('Shelving and cabinets', 'Book spine', ['cube', 126, -24, -12, 7, 2.2, 12, 0.235, 0.06, 0.03, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Book spine', ['cube', 126, -16, -12, 7, 2.2, 12, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'block 2', ['block_2', 130, -8, -18, 1.15, 1.15, 1.15, 0.258, 0.178, 0.12, 0, 72, 0, 0]),
    ('Shelving and cabinets', 'book 3', ['book_3', 130, 0, -18, 1.15, 1.15, 1.15, 0.258, 0.178, 0.12, 0, 84, 0, 0]),
    ('Shelving and cabinets', 'Book spine', ['cube', 126, 8, -12, 7, 2.2, 12, 0.235, 0.06, 0.03, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'book 0', ['book_0', 130, -47, -1.8, 1.3, 1.3, 1.3, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'bowl 2', ['bowl_2', 130, -30, -1.8, 1.3, 1.3, 1.3, 0.258, 0.178, 0.12, 0, 17, 0, 0]),
    ('Shelving and cabinets', 'animal 3', ['animal_3', 130, -13, -1.8, 1.3, 1.3, 1.3, 0.258, 0.178, 0.12, 0, 34, 0, 0]),
    ('Shelving and cabinets', 'cup 2', ['cup_2', 130, 4, -1.8, 1.3, 1.3, 1.3, 0.258, 0.178, 0.12, 0, 51, 0, 0]),
    ('Seating and household furniture', 'Upholstered sofa', ['sofa', 126, 68, -37, 75, 1, 1, 0.082, 0.122, 0.033, 0, 90, 0, 0]),
    ('Seating and household furniture', 'Reading chair', ['chair', -78, 58, -37, 42, 1, 1, 0.258, 0.178, 0.12, 0, -40, 0, 0]),
    ('Seating and household furniture', 'Lamp base', ['cylinder', 88, 59, -36, 13, 13, 2, 0.009, 0.008, 0.008, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Lamp stand', ['cylinder', 88, 59, -13, 1.6, 1.6, 48, 0.009, 0.008, 0.008, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Lamp shade', ['cylinder', 88, 61, 12, 15, 15, 15, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture tabletop', ['cube', 102, -73, -22, 40, 43, 3, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 86.0, -90.5, -29.5, 3.5, 3.5, 15, 0.045, 0.04, 0.034, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 86.0, -55.5, -29.5, 3.5, 3.5, 15, 0.045, 0.04, 0.034, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 118.0, -90.5, -29.5, 3.5, 3.5, 15, 0.045, 0.04, 0.034, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 118.0, -55.5, -29.5, 3.5, 3.5, 15, 0.045, 0.04, 0.034, 0, 0, 0, 0]),
    ('Toy perimeter and household clutter', 'basket 1', ['basket_1', -72, -75, -37, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, -10, 0, 0]),
    ('Toy perimeter and household clutter', 'vehicle 0', ['vehicle_0', -72, -60, -36.88, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, 4, 0, 0]),
    ('Toy perimeter and household clutter', 'ring 2', ['ring_2', -72, 61, -36.88, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 82, 0, 0]),
    ('Toy perimeter and household clutter', 'block 1', ['block_1', -72, 77, -37, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 17, 0, 0]),
    ('Toy perimeter and household clutter', 'cup 2', ['cup_2', -56, -75, -37, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, 84, 0, 0]),
    ('Toy perimeter and household clutter', 'animal 1', ['animal_1', -55, -60, -36.88, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 58, 0, 0]),
    ('Toy perimeter and household clutter', 'book 0', ['book_0', -56, 61, -36.88, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, -11, 0, 0]),
    ('Toy perimeter and household clutter', 'rattle 3', ['rattle_3', -58, 77, -37, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, -15, 0, 0]),
    ('Toy perimeter and household clutter', 'bin 2', ['bin_2', 83, -75, -37, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, -23, 0, 0]),
    ('Toy perimeter and household clutter', 'book 2', ['book_2', 80, -60, -36.88, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 44, 0, 0]),
    ('Toy perimeter and household clutter', 'vehicle 3', ['vehicle_3', 81, 61, -36.88, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, -3, 0, 0]),
    ('Toy perimeter and household clutter', 'ring 0', ['ring_0', 84, 77, -37, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, -37, 0, 0]),
    ('Toy perimeter and household clutter', 'animal 2', ['animal_2', 100, -75, -37, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 34, 0, 0]),
    ('Toy perimeter and household clutter', 'block 3', ['block_3', 99, -60, -36.88, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, 44, 0, 0]),
    ('Toy perimeter and household clutter', 'case 0', ['case_0', 101, 61, -36.88, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, -41, 0, 0]),
    ('Toy perimeter and household clutter', 'plate 1', ['plate_1', 99, 77, -37, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 52, 0, 0]),
    ('Reverse view architecture', 'Reverse wall', ['cube', -67, 10, 30, 3, 235, 134, 0.254, 0.254, 0.238, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Oak skirting', ['cube', -65, 10, -32, 3, 235, 10, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Panel rail', ['cube', -65, 10, -10, 2, 235, 3, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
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
    ('Reverse view architecture', 'Picture frame', ['cube', -65, -25, 11, 2, 26, 26, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Art print', ['cube', -63, -25, 11, 1, 21, 20, 0.045, 0.04, 0.034, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Picture frame', ['cube', -65, 8, 11, 2, 26, 26, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Art print', ['cube', -63, 8, 11, 1, 21, 20, 0.235, 0.06, 0.03, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Picture frame', ['cube', -65, 40, 11, 2, 26, 26, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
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
