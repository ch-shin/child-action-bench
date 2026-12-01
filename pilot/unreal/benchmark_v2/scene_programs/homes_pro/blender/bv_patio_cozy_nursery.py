"""Blender preview for Cozy Nursery."""

import math
from pathlib import Path
import struct

import bpy
from mathutils import Matrix

PIECES = [
    ('Benchmark support', 'Support 1', ['foam_mat', 0, 0, -2.18, 550, 550, 4, 0.31, 0.26, 0.34, 1, 0, 0, 0]),
    ('Benchmark support', 'Support 2', ['carpet', 32, 0, -0.45, 150, 133, 0.9, 0.013, 0.017, 0.021, 1, 0, 0, 0]),
    ('Room shell', 'Baseboard', ['cabinet_wood', -92, 0, 4.5, 4, 222, 8, 0.38, 0.34, 0.35, 0, 0, 0, 0]),
    ('Room shell', 'Baseboard', ['cabinet_wood', 136, 0, 4.5, 4, 222, 8, 0.38, 0.34, 0.35, 0, 0, 0, 0]),
    ('Room shell', 'Rear plaster', ['plaster', -96, 0, 96, 4, 222, 192, 0.45, 0.48, 0.44, 0, 0, 0, 0]),
    ('Room shell', 'Side plaster', ['plaster', 22, -112, 96, 238, 4, 192, 0.45, 0.48, 0.44, 0, 0, 0, 0]),
    ('Room shell', 'Side baseboard', ['cabinet_wood', 22, -109, 4.5, 237, 2, 8, 0.38, 0.34, 0.35, 0, 0, 0, 0]),
    ('Window', 'Wall around window', ['plaster', 138, -83, 96, 4, 61, 192, 0.45, 0.48, 0.44, 0, 0, 0, 0]),
    ('Window', 'Wall around window', ['plaster', 138, 65, 96, 4, 94, 192, 0.45, 0.48, 0.44, 0, 0, 0, 0]),
    ('Window', 'Wall around window', ['plaster', 138, -17, 27, 4, 72, 54, 0.45, 0.48, 0.44, 0, 0, 0, 0]),
    ('Window', 'Wall around window', ['plaster', 138, -17, 156, 4, 72, 72, 0.45, 0.48, 0.44, 0, 0, 0, 0]),
    ('Window', 'Daylight pane', ['cube', 142, -17, 87, 2, 74, 67, 0.43, 0.62, 0.79, 0, 0, 0, 0]),
    ('Window', 'Garden through pane', ['plaster', 140.9, -17, 62, 0.1, 72, 15, 0.17, 0.28, 0.11, 0, 0, 0, 0]),
    ('Window', 'Jamb or mullion', ['cabinet_wood', 135, -54, 87, 5, 3, 68, 0.38, 0.34, 0.35, 0, 0, 0, 0]),
    ('Window', 'Jamb or mullion', ['cabinet_wood', 135, -17, 87, 5, 3, 68, 0.38, 0.34, 0.35, 0, 0, 0, 0]),
    ('Window', 'Jamb or mullion', ['cabinet_wood', 135, 20, 87, 5, 3, 68, 0.38, 0.34, 0.35, 0, 0, 0, 0]),
    ('Window', 'Sill or transom', ['cabinet_wood', 134, -17, 54, 9, 75, 3, 0.38, 0.34, 0.35, 0, 0, 0, 0]),
    ('Window', 'Sill or transom', ['cabinet_wood', 134, -17, 87, 9, 75, 3, 0.38, 0.34, 0.35, 0, 0, 0, 0]),
    ('Window', 'Sill or transom', ['cabinet_wood', 134, -17, 120, 9, 75, 3, 0.38, 0.34, 0.35, 0, 0, 0, 0]),
    ('Window', 'Curtain pleat', ['linen', 131, -62, 81, 4, 4, 88, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Window', 'Curtain pleat', ['linen', 131, -58, 81, 4, 4, 88, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Window', 'Curtain pleat', ['linen', 131, -54, 81, 4, 4, 88, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Window', 'Curtain pleat', ['linen', 131, 20, 81, 2, 4, 88, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Window', 'Curtain pleat', ['linen', 131, 24, 81, 2, 4, 88, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Window', 'Curtain pleat', ['linen', 131, 28, 81, 2, 4, 88, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Doorway', 'Casing', ['cabinet_wood', 135, 47, 56, 5, 4, 113, 0.38, 0.34, 0.35, 0, 0, 0, 0]),
    ('Doorway', 'Casing', ['cabinet_wood', 135, 94, 56, 5, 4, 113, 0.38, 0.34, 0.35, 0, 0, 0, 0]),
    ('Doorway', 'Lintel', ['cabinet_wood', 135, 70.5, 113, 5, 51, 5, 0.38, 0.34, 0.35, 0, 0, 0, 0]),
    ('Doorway', 'Interior door', ['plaster', 135.5, 70.5, 54, 1.5, 43, 107, 0.25, 0.28, 0.39, 0, 0, 0, 0]),
    ('Doorway', 'Door knob', ['sphere', 133, 54, 50, 4, 4, 4, 0.64, 0.42, 0.095, 0, 0, 0, 0]),
    ('Wall art', 'Oak frame', ['cabinet_wood', -92, -81, 74, 3, 26, 31, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Wall art', 'Paper mount', ['plaster', -90, -81, 74, 1, 23, 28, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Wall art', 'Print', ['plaster', -89, -81, 74, 1, 18, 22, 0.46, 0.24, 0.23, 0, 0, 0, 0]),
    ('Wall art', 'Printed circle', ['sphere', -88, -79, 76, 1, 9, 9, 0.64, 0.42, 0.095, 0, 0, 0, 0]),
    ('Wall art', 'Oak frame', ['cabinet_wood', -92, -48, 74, 3, 26, 31, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Wall art', 'Paper mount', ['plaster', -90, -48, 74, 1, 23, 28, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Wall art', 'Print', ['plaster', -89, -48, 74, 1, 18, 22, 0.46, 0.24, 0.23, 0, 0, 0, 0]),
    ('Wall art', 'Printed circle', ['sphere', -88, -46, 76, 1, 9, 9, 0.64, 0.42, 0.095, 0, 0, 0, 0]),
    ('Houseplants', 'Ceramic pot', ['cylinder', 88, 66, 9, 17, 17, 18, 0.37, 0.12, 0.061, 0, 0, 0, 0]),
    ('Houseplants', 'Planter rim', ['cylinder', 88, 66, 17, 19, 19, 3, 0.37, 0.12, 0.061, 0, 0, 0, 0]),
    ('Houseplants', 'Leaf cluster', ['sphere', 83, 62, 25, 14, 10, 19, 0.048, 0.15, 0.043, 0, 0, 20, 0]),
    ('Houseplants', 'Leaf cluster', ['sphere', 93, 63, 27, 14, 10, 19, 0.17, 0.28, 0.11, 0, 45, 20, 0]),
    ('Houseplants', 'Leaf cluster', ['sphere', 89, 71, 29, 14, 10, 19, 0.048, 0.15, 0.043, 0, 90, 20, 0]),
    ('Houseplants', 'Leaf cluster', ['sphere', 88, 66, 31, 14, 10, 19, 0.17, 0.28, 0.11, 0, 135, 20, 0]),
    ('Houseplants', 'Leaf cluster', ['sphere', 84, 70, 33, 14, 10, 19, 0.048, 0.15, 0.043, 0, 180, 20, 0]),
    ('Houseplants', 'Ceramic pot', ['cylinder', -55, -81, 7.6499999999999995, 14.45, 14.45, 15.299999999999999, 0.37, 0.12, 0.061, 0, 0, 0, 0]),
    ('Houseplants', 'Planter rim', ['cylinder', -55, -81, 14.45, 16.15, 16.15, 2.55, 0.37, 0.12, 0.061, 0, 0, 0, 0]),
    ('Houseplants', 'Leaf cluster', ['sphere', -59.25, -84.4, 21.25, 11.9, 8.5, 16.15, 0.048, 0.15, 0.043, 0, 0, 20, 0]),
    ('Houseplants', 'Leaf cluster', ['sphere', -50.75, -83.55, 22.95, 11.9, 8.5, 16.15, 0.17, 0.28, 0.11, 0, 45, 20, 0]),
    ('Houseplants', 'Leaf cluster', ['sphere', -54.15, -76.75, 24.65, 11.9, 8.5, 16.15, 0.048, 0.15, 0.043, 0, 90, 20, 0]),
    ('Houseplants', 'Leaf cluster', ['sphere', -55.0, -81.0, 26.349999999999998, 11.9, 8.5, 16.15, 0.17, 0.28, 0.11, 0, 135, 20, 0]),
    ('Houseplants', 'Leaf cluster', ['sphere', -58.4, -77.6, 28.05, 11.9, 8.5, 16.15, 0.048, 0.15, 0.043, 0, 180, 20, 0]),
    ('Crib', 'Mattress', ['linen', 109, -25, 16, 45, 84, 8, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Crib', 'Spindle', ['cabinet_wood', 83, -67, 29, 3, 3, 56, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Crib', 'Spindle', ['cabinet_wood', 83, -60, 29, 3, 3, 56, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Crib', 'Spindle', ['cabinet_wood', 83, -53, 29, 3, 3, 56, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Crib', 'Spindle', ['cabinet_wood', 83, -46, 29, 3, 3, 56, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Crib', 'Spindle', ['cabinet_wood', 83, -39, 29, 3, 3, 56, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Crib', 'Spindle', ['cabinet_wood', 83, -32, 29, 3, 3, 56, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Crib', 'Spindle', ['cabinet_wood', 83, -25, 29, 3, 3, 56, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Crib', 'Spindle', ['cabinet_wood', 83, -18, 29, 3, 3, 56, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Crib', 'Spindle', ['cabinet_wood', 83, -11, 29, 3, 3, 56, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Crib', 'Spindle', ['cabinet_wood', 83, -4, 29, 3, 3, 56, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Crib', 'Spindle', ['cabinet_wood', 83, 3, 29, 3, 3, 56, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Crib', 'Spindle', ['cabinet_wood', 83, 10, 29, 3, 3, 56, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Crib', 'Spindle', ['cabinet_wood', 83, 17, 29, 3, 3, 56, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Crib', 'Top rail', ['cabinet_wood', 83, -25, 58, 5, 91, 4, 0.38, 0.34, 0.35, 0, 0, 0, 0]),
    ('Crib', 'Spindle', ['cabinet_wood', 134, -67, 29, 3, 3, 56, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Crib', 'Spindle', ['cabinet_wood', 134, -60, 29, 3, 3, 56, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Crib', 'Spindle', ['cabinet_wood', 134, -53, 29, 3, 3, 56, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Crib', 'Spindle', ['cabinet_wood', 134, -46, 29, 3, 3, 56, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Crib', 'Spindle', ['cabinet_wood', 134, -39, 29, 3, 3, 56, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Crib', 'Spindle', ['cabinet_wood', 134, -32, 29, 3, 3, 56, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Crib', 'Spindle', ['cabinet_wood', 134, -25, 29, 3, 3, 56, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Crib', 'Spindle', ['cabinet_wood', 134, -18, 29, 3, 3, 56, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Crib', 'Spindle', ['cabinet_wood', 134, -11, 29, 3, 3, 56, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Crib', 'Spindle', ['cabinet_wood', 134, -4, 29, 3, 3, 56, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Crib', 'Spindle', ['cabinet_wood', 134, 3, 29, 3, 3, 56, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Crib', 'Spindle', ['cabinet_wood', 134, 10, 29, 3, 3, 56, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Crib', 'Spindle', ['cabinet_wood', 134, 17, 29, 3, 3, 56, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Crib', 'Top rail', ['cabinet_wood', 134, -25, 58, 5, 91, 4, 0.38, 0.34, 0.35, 0, 0, 0, 0]),
    ('Crib', 'End panel', ['cabinet_wood', 109, -69, 28, 55, 4, 48, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Crib', 'End panel', ['cabinet_wood', 109, 19, 28, 55, 4, 48, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Crib', 'Stuffed animal', ['plush_0', 106, -31, 20, 1.6, 1.6, 1.6, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Bookcase', 'End panel', ['cabinet_wood', 118, 36, 36, 24, 2, 72, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Bookcase', 'End panel', ['cabinet_wood', 118, 84, 36, 24, 2, 72, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Bookcase', 'Shelf board', ['cabinet_wood', 118, 60, 4, 24, 50, 2, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Bookcase', 'Book spine', ['cube', 110, 40, 11, 11, 2.7, 12, 0.46, 0.24, 0.23, 0, 0, 0, 0]),
    ('Bookcase', 'Book spine', ['cube', 110, 46, 12, 11, 2.7, 14, 0.64, 0.42, 0.095, 0, 0, 0, 0]),
    ('Bookcase', 'Book spine', ['cube', 110, 52, 11, 11, 2.7, 12, 0.38, 0.34, 0.35, 0, 0, 0, 0]),
    ('Bookcase', 'Book spine', ['cube', 110, 58, 12, 11, 2.7, 14, 0.25, 0.28, 0.39, 0, 0, 0, 13]),
    ('Bookcase', 'Book spine', ['cube', 110, 64, 11, 11, 2.7, 12, 0.46, 0.24, 0.23, 0, 0, 0, 0]),
    ('Bookcase', 'Book spine', ['cube', 110, 70, 12, 11, 2.7, 14, 0.64, 0.42, 0.095, 0, 0, 0, 0]),
    ('Bookcase', 'Shelf board', ['cabinet_wood', 118, 60, 24, 24, 50, 2, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Bookcase', 'Book spine', ['cube', 110, 40, 31, 11, 2.7, 12, 0.46, 0.24, 0.23, 0, 0, 0, 0]),
    ('Bookcase', 'Book spine', ['cube', 110, 46, 32, 11, 2.7, 14, 0.64, 0.42, 0.095, 0, 0, 0, 0]),
    ('Bookcase', 'Book spine', ['cube', 110, 52, 31, 11, 2.7, 12, 0.38, 0.34, 0.35, 0, 0, 0, 0]),
    ('Bookcase', 'Book spine', ['cube', 110, 58, 32, 11, 2.7, 14, 0.25, 0.28, 0.39, 0, 0, 0, 13]),
    ('Bookcase', 'Book spine', ['cube', 110, 64, 31, 11, 2.7, 12, 0.46, 0.24, 0.23, 0, 0, 0, 0]),
    ('Bookcase', 'Book spine', ['cube', 110, 70, 32, 11, 2.7, 14, 0.64, 0.42, 0.095, 0, 0, 0, 0]),
    ('Bookcase', 'Shelf board', ['cabinet_wood', 118, 60, 44, 24, 50, 2, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Bookcase', 'Book spine', ['cube', 110, 40, 51, 11, 2.7, 12, 0.46, 0.24, 0.23, 0, 0, 0, 0]),
    ('Bookcase', 'Book spine', ['cube', 110, 46, 52, 11, 2.7, 14, 0.64, 0.42, 0.095, 0, 0, 0, 0]),
    ('Bookcase', 'Book spine', ['cube', 110, 52, 51, 11, 2.7, 12, 0.38, 0.34, 0.35, 0, 0, 0, 0]),
    ('Bookcase', 'Book spine', ['cube', 110, 58, 52, 11, 2.7, 14, 0.25, 0.28, 0.39, 0, 0, 0, 13]),
    ('Bookcase', 'Book spine', ['cube', 110, 64, 51, 11, 2.7, 12, 0.46, 0.24, 0.23, 0, 0, 0, 0]),
    ('Bookcase', 'Book spine', ['cube', 110, 70, 52, 11, 2.7, 14, 0.64, 0.42, 0.095, 0, 0, 0, 0]),
    ('Bookcase', 'Shelf board', ['cabinet_wood', 118, 60, 66, 24, 50, 2, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Bookcase', 'Book spine', ['cube', 110, 40, 73, 11, 2.7, 12, 0.46, 0.24, 0.23, 0, 0, 0, 0]),
    ('Bookcase', 'Book spine', ['cube', 110, 46, 74, 11, 2.7, 14, 0.64, 0.42, 0.095, 0, 0, 0, 0]),
    ('Bookcase', 'Book spine', ['cube', 110, 52, 73, 11, 2.7, 12, 0.38, 0.34, 0.35, 0, 0, 0, 0]),
    ('Bookcase', 'Book spine', ['cube', 110, 58, 74, 11, 2.7, 14, 0.25, 0.28, 0.39, 0, 0, 0, 13]),
    ('Bookcase', 'Book spine', ['cube', 110, 64, 73, 11, 2.7, 12, 0.46, 0.24, 0.23, 0, 0, 0, 0]),
    ('Bookcase', 'Book spine', ['cube', 110, 70, 74, 11, 2.7, 14, 0.64, 0.42, 0.095, 0, 0, 0, 0]),
    ('Storage', 'Woven basket', ['linen', 86, -66, 8, 21, 24, 16, 0.38, 0.27, 0.18, 0, 0, 0, 0]),
    ('Storage', 'Basket handle', ['cabinet_wood', 86, -75, 17, 12, 3, 5, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Storage', 'Basket handle', ['cabinet_wood', 86, -57, 17, 12, 3, 5, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Woven border', ['carpet', 32, -65, 0.13, 149, 2.7, 0.2, 0.38, 0.34, 0.35, 0, 0, 0, 0]),
    ('Rug', 'Border motif', ['carpet', -35, -57.2, 0.13, 8, 5, 0.2, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Border motif', ['carpet', -22, -57.2, 0.13, 8, 5, 0.2, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Border motif', ['carpet', -9, -57.2, 0.13, 8, 5, 0.2, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Border motif', ['carpet', 4, -57.2, 0.13, 8, 5, 0.2, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Border motif', ['carpet', 17, -57.2, 0.13, 8, 5, 0.2, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Border motif', ['carpet', 30, -57.2, 0.13, 8, 5, 0.2, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Border motif', ['carpet', 43, -57.2, 0.13, 8, 5, 0.2, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Border motif', ['carpet', 56, -57.2, 0.13, 8, 5, 0.2, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Border motif', ['carpet', 69, -57.2, 0.13, 8, 5, 0.2, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Border motif', ['carpet', 82, -57.2, 0.13, 8, 5, 0.2, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Border motif', ['carpet', 95, -57.2, 0.13, 8, 5, 0.2, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Woven border', ['carpet', 32, 65, 0.13, 149, 2.7, 0.2, 0.38, 0.34, 0.35, 0, 0, 0, 0]),
    ('Rug', 'Border motif', ['carpet', -35, 57.2, 0.13, 8, 5, 0.2, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Border motif', ['carpet', -22, 57.2, 0.13, 8, 5, 0.2, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Border motif', ['carpet', -9, 57.2, 0.13, 8, 5, 0.2, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Border motif', ['carpet', 4, 57.2, 0.13, 8, 5, 0.2, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Border motif', ['carpet', 17, 57.2, 0.13, 8, 5, 0.2, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Border motif', ['carpet', 30, 57.2, 0.13, 8, 5, 0.2, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Border motif', ['carpet', 43, 57.2, 0.13, 8, 5, 0.2, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Border motif', ['carpet', 56, 57.2, 0.13, 8, 5, 0.2, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Border motif', ['carpet', 69, 57.2, 0.13, 8, 5, 0.2, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Border motif', ['carpet', 82, 57.2, 0.13, 8, 5, 0.2, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Border motif', ['carpet', 95, 57.2, 0.13, 8, 5, 0.2, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Household objects', 'Everyday toy', ['sippy_0', 77, -77, 0.15, 1.4, 1.4, 1.4, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Household objects', 'Everyday toy', ['train_0', 90, -77, 0.15, 1.4, 1.4, 1.4, 0.58, 0.51, 0.4, 0, 33, 0, 0]),
    ('Household objects', 'Everyday toy', ['plush_0', 103, -77, 0.15, 1.4, 1.4, 1.4, 0.58, 0.51, 0.4, 0, 66, 0, 0]),
]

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
    if name.split()[0] in ("wood", "linen", "tile", "carpet", "foam_mat", "plaster", "cabinet_wood", "grass") and len(nodes) == 2:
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
    if shape in ("cube", "wood", "linen", "tile", "carpet", "foam_mat", "plaster", "cabinet_wood", "grass"):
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
