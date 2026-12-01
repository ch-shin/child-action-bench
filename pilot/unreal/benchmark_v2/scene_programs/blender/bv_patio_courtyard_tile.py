"""Blender preview for Terracotta Courtyard."""

PIECES = [
    ('Benchmark support', 'Support 1', ['wood', 0, 0, -2.18, 550, 550, 4, 0.36, 0.43, 0.19, 1, 0, 0, 0]),
    ('Benchmark support', 'Support 2', ['cube', 32, 0, -0.45, 150, 133, 0.9, 0.027, 0.04, 0.078, 1, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor underlay', ['cube', 0, 0, -0.135, 357, 310, 0.07, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -105, -87, -0.079, 29.6, 28.5, 0.04, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -105, -58, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -105, -29, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -105, 0, -0.079, 29.6, 28.5, 0.04, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -105, 29, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -105, 58, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -105, 87, -0.079, 29.6, 28.5, 0.04, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -75, -87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -75, -58, -0.079, 29.6, 28.5, 0.04, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -75, -29, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -75, 0, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -75, 29, -0.079, 29.6, 28.5, 0.04, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -75, 58, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -75, 87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -45, -87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -45, -58, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -45, -29, -0.079, 29.6, 28.5, 0.04, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -45, 0, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -45, 29, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -45, 58, -0.079, 29.6, 28.5, 0.04, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -45, 87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -15, -87, -0.079, 29.6, 28.5, 0.04, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', -15, 87, -0.079, 29.6, 28.5, 0.04, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 15, -87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 15, 87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 45, -87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 45, 87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 75, -87, -0.079, 29.6, 28.5, 0.04, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 75, 87, -0.079, 29.6, 28.5, 0.04, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 105, -87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 105, 87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 135, -87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 135, -58, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 135, -29, -0.079, 29.6, 28.5, 0.04, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 135, 0, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 135, 29, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 135, 58, -0.079, 29.6, 28.5, 0.04, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Paver', ['cube', 135, 87, -0.079, 29.6, 28.5, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, -126, 5, 8, 20.6, 9.7, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, -105, 5, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, -84, 5, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, -63, 5, 8, 20.6, 9.7, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, -42, 5, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, -21, 5, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, 0, 5, 8, 20.6, 9.7, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, 21, 5, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, 42, 5, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, 63, 5, 8, 20.6, 9.7, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, 84, 5, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, 105, 5, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, 126, 5, 8, 20.6, 9.7, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, -118, 15, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, -97, 15, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, -76, 15, 8, 20.6, 9.7, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, -55, 15, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, -34, 15, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, -13, 15, 8, 20.6, 9.7, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, 8, 15, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, 29, 15, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, 50, 15, 8, 20.6, 9.7, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, 71, 15, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, 92, 15, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, 113, 15, 8, 20.6, 9.7, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, 134, 15, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, -126, 25, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, -105, 25, 8, 20.6, 9.7, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, -84, 25, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, -63, 25, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, -42, 25, 8, 20.6, 9.7, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, -21, 25, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, 0, 25, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, 21, 25, 8, 20.6, 9.7, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, 42, 25, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, 63, 25, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, 84, 25, 8, 20.6, 9.7, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, 105, 25, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, 126, 25, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, -118, 35, 8, 20.6, 9.7, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, -97, 35, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, -76, 35, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, -55, 35, 8, 20.6, 9.7, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, -34, 35, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, -13, 35, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, 8, 35, 8, 20.6, 9.7, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, 29, 35, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, 50, 35, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, 71, 35, 8, 20.6, 9.7, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, 92, 35, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, 113, 35, 8, 20.6, 9.7, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Terracotta masonry', ['cube', 157, 134, 35, 8, 20.6, 9.7, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Walls and trim', 'Coping', ['cube', 156, 0, 42, 12, 282, 5, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Planter', ['cylinder', 111, -63, 6.24, 18.2, 18.2, 12.48, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', 111.7264352370999, -59.430240313188605, 17.94, 16.64, 15.6, 21.84, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', 113.22036913393326, -61.91626201473008, 20.28, 16.64, 15.6, 21.84, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', 116.07685226782789, -56.65281280388721, 22.62, 16.64, 15.6, 21.84, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', 105.207292978053, -56.25067344349801, 17.94, 16.64, 15.6, 21.84, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', 105.22347678010232, -66.941935596817, 20.28, 16.64, 15.6, 21.84, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Planter', ['cylinder', 135, 52, 6.24, 18.2, 18.2, 12.48, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', 135.4206058365072, 58.37695838713056, 17.94, 16.64, 15.6, 21.84, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', 128.62517453951403, 56.13419559993911, 20.28, 16.64, 15.6, 21.84, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', 137.7154333274041, 45.12767490385532, 22.62, 16.64, 15.6, 21.84, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', 139.94750136167787, 49.782613888118206, 17.94, 16.64, 15.6, 21.84, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', 137.9807723262638, 51.49351986535775, 20.28, 16.64, 15.6, 21.84, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Planter', ['cylinder', -75, 52, 6.24, 18.2, 18.2, 12.48, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', -69.27820191130002, 44.36295857908532, 17.94, 16.64, 15.6, 21.84, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', -71.89234365499507, 57.631618924980096, 20.28, 16.64, 15.6, 21.84, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', -80.91475404370962, 56.75967627566447, 22.62, 16.64, 15.6, 21.84, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', -69.3016569444758, 52.667029901805776, 17.94, 16.64, 15.6, 21.84, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', -72.33262204497989, 46.345679304433254, 20.28, 16.64, 15.6, 21.84, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Planter', ['cylinder', 138, -104, 6.24, 18.2, 18.2, 12.48, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', 134.30372588868374, -102.98450762883084, 17.94, 16.64, 15.6, 21.84, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', 131.82693493439075, -102.09734266989815, 20.28, 16.64, 15.6, 21.84, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', 138.89586189123006, -107.13349108697912, 22.62, 16.64, 15.6, 21.84, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', 138.3451973997798, -109.96328918269643, 17.94, 16.64, 15.6, 21.84, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Foliage', ['sphere', 139.95031516704356, -100.96311220744865, 20.28, 16.64, 15.6, 21.84, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture tabletop', ['cube', 107, 77, 21, 42, 51, 3, 0.347, 0.429, 0.13, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 90.0, 55.5, 10.5, 3.5, 3.5, 21, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 90.0, 98.5, 10.5, 3.5, 3.5, 21, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 124.0, 55.5, 10.5, 3.5, 3.5, 21, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 124.0, 98.5, 10.5, 3.5, 3.5, 21, 0.191, 0.292, 0.485, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Bench back', ['cube', 129, 77, 32, 4, 51, 26, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Bench cushion', ['sphere', 104, 64, 25, 29, 21, 6, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Bench cushion', ['sphere', 104, 88, 25, 29, 21, 6, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Planter', ['cylinder', 132, 55, 3.36, 9.799999999999999, 9.799999999999999, 6.72, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Foliage', ['sphere', 132.92338913746937, 58.03529724171185, 9.66, 8.96, 8.4, 11.76, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Foliage', ['sphere', 131.6519613441239, 51.787253024917796, 10.92, 8.96, 8.4, 11.76, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Foliage', ['sphere', 129.50631350945196, 53.5402185739087, 12.18, 8.96, 8.4, 11.76, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Foliage', ['sphere', 134.64895286596916, 51.01366717008305, 9.66, 8.96, 8.4, 11.76, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Foliage', ['sphere', 133.85136421323188, 50.90094424216711, 10.92, 8.96, 8.4, 11.76, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Toy perimeter and household clutter', 'basket 1', ['basket_1', -71, -75, 0, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 80, 0, 0]),
    ('Toy perimeter and household clutter', 'vehicle 0', ['vehicle_0', -74, -60, 0.12, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, 89, 0, 0]),
    ('Toy perimeter and household clutter', 'ring 2', ['ring_2', -75, 61, 0.12, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 51, 0, 0]),
    ('Toy perimeter and household clutter', 'block 1', ['block_1', -71, 77, 0, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 75, 0, 0]),
    ('Toy perimeter and household clutter', 'cup 2', ['cup_2', -54, -75, 0, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, -29, 0, 0]),
    ('Toy perimeter and household clutter', 'animal 1', ['animal_1', -57, -60, 0.12, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, -37, 0, 0]),
    ('Toy perimeter and household clutter', 'book 0', ['book_0', -54, 61, 0.12, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, -9, 0, 0]),
    ('Toy perimeter and household clutter', 'rattle 3', ['rattle_3', -54, 77, 0, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, 15, 0, 0]),
    ('Toy perimeter and household clutter', 'bin 2', ['bin_2', 82, -72, 0, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 67, 0, 0]),
    ('Toy perimeter and household clutter', 'book 2', ['book_2', 80, -72, 0, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 52, 0, 0]),
    ('Toy perimeter and household clutter', 'vehicle 3', ['vehicle_3', 82, 78, 0, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, -27, 0, 0]),
    ('Toy perimeter and household clutter', 'ring 0', ['ring_0', 84, 73, 0, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 21, 0, 0]),
    ('Toy perimeter and household clutter', 'animal 2', ['animal_2', 103, -72, 0, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 4, 0, 0]),
    ('Toy perimeter and household clutter', 'block 3', ['block_3', 103, -72, 0, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, 35, 0, 0]),
    ('Toy perimeter and household clutter', 'case 0', ['case_0', 100, 78, 0, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 22, 0, 0]),
    ('Toy perimeter and household clutter', 'plate 1', ['plate_1', 100, 73, 0, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, -15, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, -95, 22, 3, 9.6, 48, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, -85, 23, 3, 9.6, 48, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, -75, 24, 3, 9.6, 48, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, -65, 22, 3, 9.6, 48, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, -55, 23, 3, 9.6, 48, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, -45, 24, 3, 9.6, 48, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, -35, 22, 3, 9.6, 48, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, -25, 23, 3, 9.6, 48, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, -15, 24, 3, 9.6, 48, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, -5, 22, 3, 9.6, 48, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, 5, 23, 3, 9.6, 48, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, 15, 24, 3, 9.6, 48, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, 25, 22, 3, 9.6, 48, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, 35, 23, 3, 9.6, 48, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, 45, 24, 3, 9.6, 48, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, 55, 22, 3, 9.6, 48, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, 65, 23, 3, 9.6, 48, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, 75, 24, 3, 9.6, 48, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, 85, 22, 3, 9.6, 48, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, 95, 23, 3, 9.6, 48, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen slat', ['cube', -67, 105, 24, 3, 9.6, 48, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Reverse view architecture', 'Garden screen rail', ['cube', -65, 6, 35, 3, 204, 4, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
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
