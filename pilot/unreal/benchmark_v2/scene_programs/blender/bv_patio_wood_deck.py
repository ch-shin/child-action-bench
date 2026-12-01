"""Blender preview for Wood Deck."""

PIECES = [
    ('Benchmark support', 'Support 1', ['wood', 0, 0, -2.18, 550, 550, 4, 0.36, 0.43, 0.19, 1, 0, 0, 0]),
    ('Benchmark support', 'Support 2', ['cube', 32, 0, -0.45, 150, 133, 0.9, 0.13, 0.065, 0.036, 1, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor underlay', ['wood', 0, 0, -0.135, 357, 310, 0.07, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -112, -0.079, 336, 11.7, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -100, -0.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -88, -0.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -76, -0.079, 336, 11.7, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -64, -0.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -52, -0.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -40, -0.079, 336, 11.7, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -28, -0.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -16, -0.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -4, -0.079, 336, 11.7, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 8, -0.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 20, -0.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 32, -0.079, 336, 11.7, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 44, -0.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 56, -0.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 68, -0.079, 336, 11.7, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 80, -0.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 92, -0.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 104, -0.079, 336, 11.7, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Walls and trim', 'Cedar picket', ['cube', 149, -132, 33, 3, 8.6, 66, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Walls and trim', 'Cedar picket', ['cube', 149, -123, 34, 3, 8.6, 66, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Walls and trim', 'Cedar picket', ['cube', 149, -114, 35, 3, 8.6, 66, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Walls and trim', 'Cedar picket', ['cube', 149, -105, 33, 3, 8.6, 66, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Walls and trim', 'Cedar picket', ['cube', 149, -96, 34, 3, 8.6, 66, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Walls and trim', 'Cedar picket', ['cube', 149, -87, 35, 3, 8.6, 66, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Walls and trim', 'Cedar picket', ['cube', 149, -78, 33, 3, 8.6, 66, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Walls and trim', 'Cedar picket', ['cube', 149, -69, 34, 3, 8.6, 66, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Walls and trim', 'Cedar picket', ['cube', 149, -60, 35, 3, 8.6, 66, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Walls and trim', 'Cedar picket', ['cube', 149, -51, 33, 3, 8.6, 66, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Walls and trim', 'Cedar picket', ['cube', 149, -42, 34, 3, 8.6, 66, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Walls and trim', 'Cedar picket', ['cube', 149, -33, 35, 3, 8.6, 66, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Walls and trim', 'Cedar picket', ['cube', 149, -24, 33, 3, 8.6, 66, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Walls and trim', 'Cedar picket', ['cube', 149, -15, 34, 3, 8.6, 66, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Walls and trim', 'Cedar picket', ['cube', 149, -6, 35, 3, 8.6, 66, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Walls and trim', 'Cedar picket', ['cube', 149, 3, 33, 3, 8.6, 66, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Walls and trim', 'Cedar picket', ['cube', 149, 12, 34, 3, 8.6, 66, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Walls and trim', 'Cedar picket', ['cube', 149, 21, 35, 3, 8.6, 66, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Walls and trim', 'Cedar picket', ['cube', 149, 30, 33, 3, 8.6, 66, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Walls and trim', 'Cedar picket', ['cube', 149, 39, 34, 3, 8.6, 66, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Walls and trim', 'Cedar picket', ['cube', 149, 48, 35, 3, 8.6, 66, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Walls and trim', 'Cedar picket', ['cube', 149, 57, 33, 3, 8.6, 66, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Walls and trim', 'Cedar picket', ['cube', 149, 66, 34, 3, 8.6, 66, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Walls and trim', 'Cedar picket', ['cube', 149, 75, 35, 3, 8.6, 66, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Walls and trim', 'Cedar picket', ['cube', 149, 84, 33, 3, 8.6, 66, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Walls and trim', 'Cedar picket', ['cube', 149, 93, 34, 3, 8.6, 66, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Walls and trim', 'Cedar picket', ['cube', 149, 102, 35, 3, 8.6, 66, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Walls and trim', 'Cedar picket', ['cube', 149, 111, 33, 3, 8.6, 66, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Walls and trim', 'Cedar picket', ['cube', 149, 120, 34, 3, 8.6, 66, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Walls and trim', 'Cedar picket', ['cube', 149, 129, 35, 3, 8.6, 66, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Walls and trim', 'Fence rail', ['cube', 146, 0, 15, 4, 282, 5, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Fence rail', ['cube', 146, 0, 48, 4, 282, 5, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Planter', ['cylinder', 111, -63, 6.24, 18.2, 18.2, 12.48, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', 112.8053939986913, -65.92848384008185, 17.94, 16.64, 15.6, 21.84, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', 108.14761202282745, -60.70115100148475, 20.28, 16.64, 15.6, 21.84, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', 106.33028265716075, -60.27214392326584, 22.62, 16.64, 15.6, 21.84, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', 110.2548292945362, -67.3594066018841, 17.94, 16.64, 15.6, 21.84, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', 111.59453009685963, -67.45282343756665, 20.28, 16.64, 15.6, 21.84, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Planter', ['cylinder', 135, 52, 6.24, 18.2, 18.2, 12.48, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', 131.25580719207633, 57.210108224651904, 17.94, 16.64, 15.6, 21.84, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', 138.20437539865583, 49.07992457893638, 20.28, 16.64, 15.6, 21.84, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', 136.56481694670998, 50.82029173801585, 22.62, 16.64, 15.6, 21.84, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', 132.19545260506447, 56.11598075384167, 17.94, 16.64, 15.6, 21.84, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', 135.67084374086156, 59.73141839187168, 20.28, 16.64, 15.6, 21.84, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Planter', ['cylinder', -75, 52, 6.24, 18.2, 18.2, 12.48, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', -78.64130248281444, 59.574861719328275, 17.94, 16.64, 15.6, 21.84, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', -76.59090474939549, 47.7501246987408, 20.28, 16.64, 15.6, 21.84, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', -71.48961872679187, 49.3758595779627, 22.62, 16.64, 15.6, 21.84, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', -70.99786934098947, 59.36784213264889, 17.94, 16.64, 15.6, 21.84, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', -79.75476095603602, 45.375643650104216, 20.28, 16.64, 15.6, 21.84, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Planter', ['cylinder', 138, -104, 6.24, 18.2, 18.2, 12.48, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', 142.5264196190477, -105.1537360636434, 17.94, 16.64, 15.6, 21.84, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', 133.0881744776133, -101.70253304819552, 20.28, 16.64, 15.6, 21.84, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', 143.42818160013292, -110.7286114010437, 22.62, 16.64, 15.6, 21.84, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', 142.4711670354405, -104.24254189384091, 17.94, 16.64, 15.6, 21.84, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', 137.5805814232721, -104.43601033338902, 20.28, 16.64, 15.6, 21.84, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture tabletop', ['cube', 93, -73, 24, 42, 42, 3, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 76.0, -90.0, 12.0, 3.5, 3.5, 24, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 76.0, -56.0, 12.0, 3.5, 3.5, 24, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 110.0, -90.0, 12.0, 3.5, 3.5, 24, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 110.0, -56.0, 12.0, 3.5, 3.5, 24, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture tabletop', ['cube', 100, -109, 19, 24, 22, 3, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 92.0, -116.0, 9.5, 3.5, 3.5, 19, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 92.0, -102.0, 9.5, 3.5, 3.5, 19, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 108.0, -116.0, 9.5, 3.5, 3.5, 19, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 108.0, -102.0, 9.5, 3.5, 3.5, 19, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Chair back', ['cube', 111, -109, 30, 3, 22, 22, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture tabletop', ['cube', 126, -72, 21, 24, 22, 3, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 118.0, -79.0, 10.5, 3.5, 3.5, 21, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 118.0, -65.0, 10.5, 3.5, 3.5, 21, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 134.0, -79.0, 10.5, 3.5, 3.5, 21, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 134.0, -65.0, 10.5, 3.5, 3.5, 21, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Chair back', ['cube', 137, -72, 32, 3, 22, 22, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture tabletop', ['cube', -72, -56, 15, 24, 22, 3, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', -80.0, -63.0, 7.5, 3.5, 3.5, 15, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', -80.0, -49.0, 7.5, 3.5, 3.5, 15, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', -64.0, -63.0, 7.5, 3.5, 3.5, 15, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', -64.0, -49.0, 7.5, 3.5, 3.5, 15, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Chair back', ['cube', -61, -56, 26, 3, 22, 22, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Seating and household furniture', 'cup 1', ['cup_1', 88, -79, 26, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'plate 2', ['plate_2', 101, -79, 26, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 21, 0, 0]),
    ('Seating and household furniture', 'book 0', ['book_0', 88, -64, 26, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 42, 0, 0]),
    ('Seating and household furniture', 'block 1', ['block_1', 101, -64, 26, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 63, 0, 0]),
    ('Toy perimeter and household clutter', 'basket 1', ['basket_1', -74, -75, 0, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 30, 0, 0]),
    ('Toy perimeter and household clutter', 'vehicle 0', ['vehicle_0', -71, -60, 0.12, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, -18, 0, 0]),
    ('Toy perimeter and household clutter', 'ring 2', ['ring_2', -75, 61, 0.12, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 6, 0, 0]),
    ('Toy perimeter and household clutter', 'block 1', ['block_1', -74, 77, 0, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 56, 0, 0]),
    ('Toy perimeter and household clutter', 'cup 2', ['cup_2', -54, -75, 0, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Toy perimeter and household clutter', 'animal 1', ['animal_1', -56, -60, 0.12, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 15, 0, 0]),
    ('Toy perimeter and household clutter', 'book 0', ['book_0', -57, 61, 0.12, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 36, 0, 0]),
    ('Toy perimeter and household clutter', 'rattle 3', ['rattle_3', -57, 77, 0, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, 9, 0, 0]),
    ('Toy perimeter and household clutter', 'bin 2', ['bin_2', 81, -72, 0, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 95, 0, 0]),
    ('Toy perimeter and household clutter', 'book 2', ['book_2', 80, -72, 0, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 62, 0, 0]),
    ('Toy perimeter and household clutter', 'vehicle 3', ['vehicle_3', 80, 78, 0, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, 6, 0, 0]),
    ('Toy perimeter and household clutter', 'ring 0', ['ring_0', 84, 73, 0, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 95, 0, 0]),
    ('Toy perimeter and household clutter', 'animal 2', ['animal_2', 100, -72, 0, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, -12, 0, 0]),
    ('Toy perimeter and household clutter', 'block 3', ['block_3', 101, -72, 0, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, -38, 0, 0]),
    ('Toy perimeter and household clutter', 'case 0', ['case_0', 103, 78, 0, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, -44, 0, 0]),
    ('Toy perimeter and household clutter', 'plate 1', ['plate_1', 100, 73, 0, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 29, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, -95, 22, 3, 9.6, 48, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, -85, 23, 3, 9.6, 48, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, -75, 24, 3, 9.6, 48, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, -65, 22, 3, 9.6, 48, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, -55, 23, 3, 9.6, 48, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, -45, 24, 3, 9.6, 48, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, -35, 22, 3, 9.6, 48, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, -25, 23, 3, 9.6, 48, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, -15, 24, 3, 9.6, 48, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, -5, 22, 3, 9.6, 48, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, 5, 23, 3, 9.6, 48, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, 15, 24, 3, 9.6, 48, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, 25, 22, 3, 9.6, 48, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, 35, 23, 3, 9.6, 48, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, 45, 24, 3, 9.6, 48, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, 55, 22, 3, 9.6, 48, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, 65, 23, 3, 9.6, 48, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, 75, 24, 3, 9.6, 48, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, 85, 22, 3, 9.6, 48, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, 95, 23, 3, 9.6, 48, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, 105, 24, 3, 9.6, 48, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen rail', ['cube', -65, 6, 35, 3, 204, 4, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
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
