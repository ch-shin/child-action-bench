"""Blender preview for Covered Porch."""

PIECES = [
    ('Benchmark support', 'Support 1', ['wood', 0, 0, -2.18, 550, 550, 4, 0.36, 0.43, 0.19, 1, 0, 0, 0]),
    ('Benchmark support', 'Support 2', ['cube', 32, 0, -0.45, 150, 133, 0.9, 0.045, 0.016, 0.01, 1, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor underlay', ['wood', 0, 0, -0.135, 357, 310, 0.07, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -112, -0.079, 336, 11.7, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -100, -0.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -88, -0.079, 336, 11.7, 0.04, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -76, -0.079, 336, 11.7, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -64, -0.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -52, -0.079, 336, 11.7, 0.04, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -40, -0.079, 336, 11.7, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -28, -0.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -16, -0.079, 336, 11.7, 0.04, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, -4, -0.079, 336, 11.7, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 8, -0.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 20, -0.079, 336, 11.7, 0.04, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 32, -0.079, 336, 11.7, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 44, -0.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 56, -0.079, 336, 11.7, 0.04, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 68, -0.079, 336, 11.7, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 80, -0.079, 336, 11.7, 0.04, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 92, -0.079, 336, 11.7, 0.04, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Floor finish and rug border', 'Floor strip', ['cube', 0, 104, -0.079, 336, 11.7, 0.04, 0.546, 0.366, 0.223, 0, 0, 0, 0]),
    ('Walls and trim', 'Rear wall', ['cube', 157, 0, 96, 3, 310, 192, 0.254, 0.254, 0.238, 0, 0, 0, 0]),
    ('Walls and trim', 'Left wall', ['cube', 7, -115, 96, 301, 3, 192, 0.254, 0.254, 0.238, 0, 0, 0, 0]),
    ('Walls and trim', 'Rear baseboard', ['cube', 154, 0, 4, 2, 280, 8, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Walls and trim', 'Left baseboard', ['cube', 3, -112, 4, 297, 2, 8, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Walls and trim', 'Siding seam', ['cube', 154, 0, 13, 2, 299, 2, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Siding seam', ['cube', 154, 0, 28, 2, 299, 2, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Siding seam', ['cube', 154, 0, 43, 2, 299, 2, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Siding seam', ['cube', 154, 0, 58, 2, 299, 2, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Siding seam', ['cube', 154, 0, 73, 2, 299, 2, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Siding seam', ['cube', 154, 0, 88, 2, 299, 2, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Walls and trim', 'Siding seam', ['cube', 154, 0, 103, 2, 299, 2, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Daylight glazing', ['cube', 151, 42, 74, 1.5, 78, 55, 0.147, 0.309, 0.578, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Sky reflection', ['cube', 150, 42, 90, 0.5, 74, 19, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Garden view', ['cube', 150, 42, 56, 0.5, 74, 13, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Window casing', ['cube', 149, 3.0, 74, 4, 4, 60, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Window casing', ['cube', 149, 81.0, 74, 4, 4, 60, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Window rail', ['cube', 148.5, 42, 46, 5, 83, 3, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Window rail', ['cube', 148.5, 42, 102, 5, 83, 3, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Window rail', ['cube', 148.5, 42, 74, 5, 83, 3, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Mullion', ['cube', 148, 42, 74, 3, 2, 54, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Mullion', ['cube', 148, 22.5, 74, 3, 2, 54, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Mullion', ['cube', 148, 61.5, 74, 3, 2, 54, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Sill', ['cube', 147, 42, 45, 10, 90, 2, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Door casing', ['cube', 150, -61, 55, 4, 46, 110, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Door inset', ['cube', 147, -61, 54, 2, 40, 104, 0.235, 0.06, 0.03, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Door latch', ['cube', 144, -48, 48, 3, 5, 3, 0.402, 0.371, 0.061, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Porch column', ['cube', 83, -104, 65, 7, 7, 130, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Porch rail', ['cube', 30, -104, 33, 108, 4, 4, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Porch column', ['cube', 83, 104, 65, 7, 7, 130, 0.823, 0.847, 0.823, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Porch rail', ['cube', 30, 104, 33, 108, 4, 4, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Window, display and garden details', 'Soffit', ['cube', 91, 0, 133, 154, 232, 5, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture tabletop', ['cube', 107, 77, 21, 42, 51, 3, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 90.0, 55.5, 10.5, 3.5, 3.5, 21, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 90.0, 98.5, 10.5, 3.5, 3.5, 21, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 124.0, 55.5, 10.5, 3.5, 3.5, 21, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Furniture leg', ['cube', 124.0, 98.5, 10.5, 3.5, 3.5, 21, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Bench back', ['cube', 129, 77, 32, 4, 51, 26, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Bench cushion', ['sphere', 104, 64, 25, 29, 21, 6, 0.235, 0.06, 0.03, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Bench cushion', ['sphere', 104, 88, 25, 29, 21, 6, 0.235, 0.06, 0.03, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Planter', ['cylinder', 132, 55, 3.36, 9.799999999999999, 9.799999999999999, 6.72, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Foliage', ['sphere', 129.87503182290757, 56.121196921692665, 9.66, 8.96, 8.4, 11.76, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Foliage', ['sphere', 131.28989357519552, 51.32335387691555, 10.92, 8.96, 8.4, 11.76, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Foliage', ['sphere', 131.20215430974463, 55.676071222244175, 12.18, 8.96, 8.4, 11.76, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Foliage', ['sphere', 133.5403452019884, 57.20909439046385, 9.66, 8.96, 8.4, 11.76, 0.082, 0.122, 0.033, 0, 0, 0, 0]),
    ('Seating and household furniture', 'Foliage', ['sphere', 129.632945830198, 50.89073878371292, 10.92, 8.96, 8.4, 11.76, 0.045, 0.122, 0.042, 0, 0, 0, 0]),
    ('Toy perimeter and household clutter', 'basket 1', ['basket_1', -73, -75, 0, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 65, 0, 0]),
    ('Toy perimeter and household clutter', 'vehicle 0', ['vehicle_0', -75, -60, 0.12, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, 92, 0, 0]),
    ('Toy perimeter and household clutter', 'ring 2', ['ring_2', -72, 61, 0.12, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 67, 0, 0]),
    ('Toy perimeter and household clutter', 'block 1', ['block_1', -71, 77, 0, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 4, 0, 0]),
    ('Toy perimeter and household clutter', 'cup 2', ['cup_2', -58, -75, 0, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, -18, 0, 0]),
    ('Toy perimeter and household clutter', 'animal 1', ['animal_1', -55, -60, 0.12, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 67, 0, 0]),
    ('Toy perimeter and household clutter', 'book 0', ['book_0', -55, 61, 0.12, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 50, 0, 0]),
    ('Toy perimeter and household clutter', 'rattle 3', ['rattle_3', -56, 77, 0, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, 87, 0, 0]),
    ('Toy perimeter and household clutter', 'bin 2', ['bin_2', 80, -72, 0, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, -28, 0, 0]),
    ('Toy perimeter and household clutter', 'book 2', ['book_2', 82, -72, 0, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, 13, 0, 0]),
    ('Toy perimeter and household clutter', 'vehicle 3', ['vehicle_3', 83, 78, 0, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, 16, 0, 0]),
    ('Toy perimeter and household clutter', 'ring 0', ['ring_0', 80, 73, 0, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, 66, 0, 0]),
    ('Toy perimeter and household clutter', 'animal 2', ['animal_2', 99, -72, 0, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, -25, 0, 0]),
    ('Toy perimeter and household clutter', 'block 3', ['block_3', 99, -72, 0, 1.37, 1.37, 1.37, 0.258, 0.178, 0.12, 0, -30, 0, 0]),
    ('Toy perimeter and household clutter', 'case 0', ['case_0', 103, 78, 0, 1.49, 1.49, 1.49, 0.258, 0.178, 0.12, 0, -3, 0, 0]),
    ('Toy perimeter and household clutter', 'plate 1', ['plate_1', 99, 73, 0, 1.25, 1.25, 1.25, 0.258, 0.178, 0.12, 0, -31, 0, 0]),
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
    ('Far edge of the play area', 'Far textile band', ['cube', 96, 0, 0.1, 15, 116, 0.17, 0.13, 0.065, 0.036, 0, 0, 0, 0]),
    ('Far edge of the play area', 'Woven far edge', ['cube', 94, -47, 0.19, 9, 15.5, 0.035, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
    ('Far edge of the play area', 'Woven far edge', ['cube', 94, -31, 0.19, 9, 15.5, 0.035, 0.337, 0.072, 0.041, 0, 0, 0, 0]),
    ('Far edge of the play area', 'Woven far edge', ['cube', 94, -15, 0.19, 9, 15.5, 0.035, 0.258, 0.178, 0.12, 0, 0, 0, 0]),
    ('Far edge of the play area', 'Woven far edge', ['cube', 94, 1, 0.19, 9, 15.5, 0.035, 0.235, 0.06, 0.03, 0, 0, 0, 0]),
    ('Far edge of the play area', 'Woven far edge', ['cube', 94, 17, 0.19, 9, 15.5, 0.035, 0.022, 0.048, 0.114, 0, 0, 0, 0]),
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
