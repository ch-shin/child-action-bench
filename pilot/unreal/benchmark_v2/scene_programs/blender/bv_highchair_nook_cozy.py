"""Blender preview for Cozy Breakfast Nook."""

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
    ('Floor finish and rug border', 'Floor underlay', ['cube', 0, 0, -44.135, 357, 310, 0.07, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -112, -44.079, 336, 11.7, 0.04, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -100, -44.079, 336, 11.7, 0.04, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -88, -44.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -76, -44.079, 336, 11.7, 0.04, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -64, -44.079, 336, 11.7, 0.04, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -52, -44.079, 336, 11.7, 0.04, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -40, -44.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -28, -44.079, 336, 11.7, 0.04, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -16, -44.079, 336, 11.7, 0.04, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -4, -44.079, 336, 11.7, 0.04, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 8, -44.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 20, -44.079, 336, 11.7, 0.04, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 32, -44.079, 336, 11.7, 0.04, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 44, -44.079, 336, 11.7, 0.04, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 56, -44.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 68, -44.079, 336, 11.7, 0.04, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 80, -44.079, 336, 11.7, 0.04, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 92, -44.079, 336, 11.7, 0.04, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 104, -44.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Rug field', ['cube', 13, 0, -44.061, 155, 86, 0.05, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Woven seam', ['cube', 17, -43, -44.071, 152, 2, 0.035, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Woven seam', ['cube', 17, 43, -44.071, 152, 2, 0.035, 0.007, 0.006, 0.006, 0, 0, 0, 0]),
    ('Walls and trim', 'Rear wall', ['cube', 157, 0, 52, 3, 310, 192, 0.418, 0.309, 0.202, 0, 0, 0, 0]),
    ('Walls and trim', 'Left wall', ['cube', 7, -115, 52, 301, 3, 192, 0.418, 0.309, 0.202, 0, 0, 0, 0]),
    ('Walls and trim', 'Rear baseboard', ['cube', 154, 0, -40, 2, 280, 8, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Walls and trim', 'Left baseboard', ['cube', 3, -112, -40, 297, 2, 8, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Walls and trim', 'Panel molding', ['cube', 154, 0, -14, 2, 299, 2, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Walls and trim', 'Panel molding', ['cube', 154, 0, 3, 2, 299, 2, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, -95, -20, 2, 1.1, 44, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, -76, -20, 2, 1.1, 44, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, -57, -20, 2, 1.1, 44, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, -38, -20, 2, 1.1, 44, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, -19, -20, 2, 1.1, 44, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 0, -20, 2, 1.1, 44, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 19, -20, 2, 1.1, 44, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 38, -20, 2, 1.1, 44, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 57, -20, 2, 1.1, 44, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 76, -20, 2, 1.1, 44, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Walls and trim', 'Wainscot stile', ['cube', 153, 95, -20, 2, 1.1, 44, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Daylight glazing', ['cube', 151, 24, 30, 1.5, 78, 55, 0.147, 0.309, 0.578, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Sky reflection', ['cube', 150, 24, 46, 0.5, 74, 19, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Garden view', ['cube', 150, 24, 12, 0.5, 74, 13, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Window casing', ['cube', 149, -15.0, 30, 4, 4, 60, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Window casing', ['cube', 149, 63.0, 30, 4, 4, 60, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Window rail', ['cube', 148.5, 24, 2, 5, 83, 3, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Window rail', ['cube', 148.5, 24, 58, 5, 83, 3, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Window rail', ['cube', 148.5, 24, 30, 5, 83, 3, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Mullion', ['cube', 148, 24, 30, 3, 2, 54, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Mullion', ['cube', 148, 4.5, 30, 3, 2, 54, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Mullion', ['cube', 148, 43.5, 30, 3, 2, 54, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Sill', ['cube', 147, 24, 1, 10, 90, 2, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain pole', ['cube', 144, 24, 62, 2, 93, 2, 0.048, 0.032, 0.019, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain fold', ['cube', 145, -15.0, 31, 3, 2.5, 58, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain fold', ['cube', 144, -17.0, 31, 3, 2.5, 58, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain fold', ['cube', 145, -19.0, 31, 3, 2.5, 58, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain fold', ['cube', 144, -21.0, 31, 3, 2.5, 58, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain fold', ['cube', 145, 63.0, 31, 3, 2.5, 58, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain fold', ['cube', 144, 65.0, 31, 3, 2.5, 58, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain fold', ['cube', 145, 67.0, 31, 3, 2.5, 58, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Curtain fold', ['cube', 144, 69.0, 31, 3, 2.5, 58, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Cabinet back', ['cube', 145, -22, -27.0, 2, 82, 34, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Shelf board', ['cube', 133, -22, -41, 25, 82, 2, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Shelf board', ['cube', 133, -22, -26, 25, 82, 2, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Shelf board', ['cube', 133, -22, -10, 25, 82, 2, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Shelf upright', ['cube', 133, -62, -27.0, 25, 2, 34, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Shelf upright', ['cube', 133, 18, -27.0, 25, 2, 34, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Book spine', ['cube', 126, -56, -34, 7, 2.2, 12, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Book spine', ['cube', 126, -48, -34, 7, 2.2, 12, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'block 2', ['block_2', 130, -40, -40, 1.15, 1.15, 1.15, 0.258, 0.178, 0.12, 0, 24, 0, 0]),
    ('Shelving and cabinets', 'book 3', ['book_3', 130, -32, -40, 1.15, 1.15, 1.15, 0.258, 0.178, 0.12, 0, 36, 0, 0]),
    ('Shelving and cabinets', 'Book spine', ['cube', 126, -24, -34, 7, 2.2, 12, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Book spine', ['cube', 126, -16, -34, 7, 2.2, 12, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'block 2', ['block_2', 130, -8, -40, 1.15, 1.15, 1.15, 0.258, 0.178, 0.12, 0, 72, 0, 0]),
    ('Shelving and cabinets', 'book 3', ['book_3', 130, 0, -40, 1.15, 1.15, 1.15, 0.258, 0.178, 0.12, 0, 84, 0, 0]),
    ('Shelving and cabinets', 'Book spine', ['cube', 126, 8, -34, 7, 2.2, 12, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Book spine', ['cube', 126, -56, -19, 7, 2.2, 12, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Book spine', ['cube', 126, -48, -19, 7, 2.2, 12, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'block 2', ['block_2', 130, -40, -25, 1.15, 1.15, 1.15, 0.258, 0.178, 0.12, 0, 24, 0, 0]),
    ('Shelving and cabinets', 'book 3', ['book_3', 130, -32, -25, 1.15, 1.15, 1.15, 0.258, 0.178, 0.12, 0, 36, 0, 0]),
    ('Shelving and cabinets', 'Book spine', ['cube', 126, -24, -19, 7, 2.2, 12, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'Book spine', ['cube', 126, -16, -19, 7, 2.2, 12, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'block 2', ['block_2', 130, -8, -25, 1.15, 1.15, 1.15, 0.258, 0.178, 0.12, 0, 72, 0, 0]),
    ('Shelving and cabinets', 'book 3', ['book_3', 130, 0, -25, 1.15, 1.15, 1.15, 0.258, 0.178, 0.12, 0, 84, 0, 0]),
    ('Shelving and cabinets', 'Book spine', ['cube', 126, 8, -19, 7, 2.2, 12, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'book 0', ['book_0', 130, -47, -8.8, 1.3, 1.3, 1.3, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Shelving and cabinets', 'bowl 2', ['bowl_2', 130, -30, -8.8, 1.3, 1.3, 1.3, 0.258, 0.178, 0.12, 0, 17, 0, 0]),
    ('Shelving and cabinets', 'animal 3', ['animal_3', 130, -13, -8.8, 1.3, 1.3, 1.3, 0.258, 0.178, 0.12, 0, 34, 0, 0]),
    ('Shelving and cabinets', 'cup 2', ['cup_2', 130, 4, -8.8, 1.3, 1.3, 1.3, 0.258, 0.178, 0.12, 0, 51, 0, 0]),
    ('Seating and household furniture', 'Furniture tabletop', ['cube', 107, 77, -23, 42, 51, 3, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 90.0, 55.5, -33.5, 3.5, 3.5, 21, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 90.0, 98.5, -33.5, 3.5, 3.5, 21, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 124.0, 55.5, -33.5, 3.5, 3.5, 21, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 124.0, 98.5, -33.5, 3.5, 3.5, 21, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Bench back', ['cube', 129, 77, -12, 4, 51, 26, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Bench cushion', ['sphere', 104, 64, -19, 29, 21, 6, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Bench cushion', ['sphere', 104, 88, -19, 29, 21, 6, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Planter', ['cylinder', 132, 55, -40.64, 9.799999999999999, 9.799999999999999, 6.72, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Foliage', ['sphere', 131.98138994657862, 53.82391983762616, -34.34, 8.96, 8.4, 11.76, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Foliage', ['sphere', 133.55443229706603, 54.55245864488, -33.08, 8.96, 8.4, 11.76, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Foliage', ['sphere', 131.6735175611741, 51.017775700896735, -31.82, 8.96, 8.4, 11.76, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Foliage', ['sphere', 130.84430625634167, 54.79456980389965, -34.34, 8.96, 8.4, 11.76, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Foliage', ['sphere', 131.65926495580436, 51.53827385851265, -33.08, 8.96, 8.4, 11.76, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Toy perimeter and household clutter', 'basket 1', ['basket_1', -73, -75, -44, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 41, 0, 0]),
    ('Toy perimeter and household clutter', 'vehicle 0', ['vehicle_0', -71, -60, -43.88, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, 84, 0, 0]),
    ('Toy perimeter and household clutter', 'ring 2', ['ring_2', -75, 61, -43.88, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 13, 0, 0]),
    ('Toy perimeter and household clutter', 'block 1', ['block_1', -71, 77, -44, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 94, 0, 0]),
    ('Toy perimeter and household clutter', 'cup 2', ['cup_2', -58, -75, -44, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, 36, 0, 0]),
    ('Toy perimeter and household clutter', 'animal 1', ['animal_1', -57, -60, -43.88, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, -45, 0, 0]),
    ('Toy perimeter and household clutter', 'book 0', ['book_0', -57, 61, -43.88, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 55, 0, 0]),
    ('Toy perimeter and household clutter', 'rattle 3', ['rattle_3', -56, 77, -44, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, -37, 0, 0]),
    ('Toy perimeter and household clutter', 'bin 2', ['bin_2', 84, -75, -44, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 16, 0, 0]),
    ('Toy perimeter and household clutter', 'book 2', ['book_2', 83, -60, -43.88, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, -30, 0, 0]),
    ('Toy perimeter and household clutter', 'vehicle 3', ['vehicle_3', 82, 61, -43.88, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, 58, 0, 0]),
    ('Toy perimeter and household clutter', 'ring 0', ['ring_0', 81, 77, -44, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 20, 0, 0]),
    ('Toy perimeter and household clutter', 'animal 2', ['animal_2', 102, -75, -44, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 64, 0, 0]),
    ('Toy perimeter and household clutter', 'block 3', ['block_3', 100, -60, -43.88, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, 5, 0, 0]),
    ('Toy perimeter and household clutter', 'case 0', ['case_0', 101, 61, -43.88, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 71, 0, 0]),
    ('Toy perimeter and household clutter', 'plate 1', ['plate_1', 100, 77, -44, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, -11, 0, 0]),
    ('Reverse view architecture', 'Reverse wall', ['cube', -67, 10, 23, 3, 235, 134, 0.418, 0.309, 0.202, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Oak skirting', ['cube', -65, 10, -39, 3, 235, 10, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Panel rail', ['cube', -65, 10, -17, 2, 235, 3, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, -80, -29, 2, 15, 20, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, -62, -29, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, -44, -29, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, -26, -29, 2, 15, 20, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, -8, -29, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, 10, -29, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, 28, -29, 2, 15, 20, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, 46, -29, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, 64, -29, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, 82, -29, 2, 15, 20, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Wall panel', ['cube', -65, 100, -29, 2, 15, 20, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Picture frame', ['cube', -65, -25, 4, 2, 26, 26, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Art print', ['cube', -63, -25, 4, 1, 21, 20, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Picture frame', ['cube', -65, 8, 4, 2, 26, 26, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Art print', ['cube', -63, 8, 4, 1, 21, 20, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Picture frame', ['cube', -65, 40, 4, 2, 26, 26, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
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
