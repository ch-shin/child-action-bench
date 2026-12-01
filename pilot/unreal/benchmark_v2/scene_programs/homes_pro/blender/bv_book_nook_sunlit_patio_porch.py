"""Blender preview for Sunlit Patio Porch."""

import math
from pathlib import Path
import struct

import bpy
from mathutils import Matrix

PIECES = [
    ('Benchmark support', 'Support 1', ['grass', 0, 0, -36.18, 550, 550, 4, 0.22, 0.31, 0.12, 1, 0, 0, 0]),
    ('Benchmark support', 'Support 2', ['cube', 1, 0, -9.4, 26, 27, 3, 0.8, 0.75, 0.62, 0, 0, 0, 0]),
    ('Benchmark support', 'Support 3', ['cube', -11, 0, 2.5, 3, 28, 26, 0.8, 0.75, 0.62, 0, 0, 0, 0]),
    ('Benchmark support', 'Support 4', ['cabinet_wood', 30, 0, -1, 27, 45, 2, 0.013, 0.017, 0.021, 1, 0, 0, 0]),
    ('Benchmark support', 'Support 5', ['cabinet_wood', 14.5, -16.75, -1, 4, 11.5, 2, 0.013, 0.017, 0.021, 1, 0, 0, 0]),
    ('Benchmark support', 'Support 6', ['cabinet_wood', 14.5, 16.75, -1, 4, 11.5, 2, 0.013, 0.017, 0.021, 1, 0, 0, 0]),
    ('Benchmark support', 'Support 7', ['cube', 28, -20.5, 0.8, 30, 1.1, 1.7, 0.8, 0.75, 0.62, 0, 0, 0, 0]),
    ('Benchmark support', 'Support 8', ['cube', 28, 20.5, 0.8, 30, 1.1, 1.7, 0.8, 0.75, 0.62, 0, 0, 0, 0]),
    ('Benchmark support', 'Support 9', ['cylinder', 12, -11, -18.0, 4, 4, 32, 0.68, 0.48, 0.26, 0, 0, 0, 0]),
    ('Benchmark support', 'Support 10', ['cylinder', -10, -11, -21.5, 4, 4, 25, 0.68, 0.48, 0.26, 0, 0, 0, 0]),
    ('Benchmark support', 'Support 11', ['cylinder', 12, 11, -18.0, 4, 4, 32, 0.68, 0.48, 0.26, 0, 0, 0, 0]),
    ('Benchmark support', 'Support 12', ['cylinder', -10, 11, -21.5, 4, 4, 25, 0.68, 0.48, 0.26, 0, 0, 0, 0]),
    ('Benchmark support', 'Support 13', ['cube', 18, 0, -30.93, 15, 26, 1.5, 0.68, 0.48, 0.26, 0, 0, 0, 0]),
    ('Porch', 'Deck board', ['cabinet_wood', 103, -102, -33.1, 64, 7.7, 1.5, 0.39, 0.23, 0.13, 0, 0, 0, 0]),
    ('Porch', 'Deck board', ['cabinet_wood', 103, -94, -33.1, 64, 7.7, 1.5, 0.39, 0.23, 0.13, 0, 0, 0, 0]),
    ('Porch', 'Deck board', ['cabinet_wood', 103, -86, -33.1, 64, 7.7, 1.5, 0.39, 0.23, 0.13, 0, 0, 0, 0]),
    ('Porch', 'Deck board', ['cabinet_wood', 103, -78, -33.1, 64, 7.7, 1.5, 0.39, 0.23, 0.13, 0, 0, 0, 0]),
    ('Porch', 'Deck board', ['cabinet_wood', 103, -70, -33.1, 64, 7.7, 1.5, 0.39, 0.23, 0.13, 0, 0, 0, 0]),
    ('Porch', 'Deck board', ['cabinet_wood', 103, -62, -33.1, 64, 7.7, 1.5, 0.39, 0.23, 0.13, 0, 0, 0, 0]),
    ('Porch', 'Deck board', ['cabinet_wood', 103, -54, -33.1, 64, 7.7, 1.5, 0.39, 0.23, 0.13, 0, 0, 0, 0]),
    ('Porch', 'Deck board', ['cabinet_wood', 103, -46, -33.1, 64, 7.7, 1.5, 0.39, 0.23, 0.13, 0, 0, 0, 0]),
    ('Porch', 'Deck board', ['cabinet_wood', 103, -38, -33.1, 64, 7.7, 1.5, 0.39, 0.23, 0.13, 0, 0, 0, 0]),
    ('Porch', 'Deck board', ['cabinet_wood', 103, -30, -33.1, 64, 7.7, 1.5, 0.39, 0.23, 0.13, 0, 0, 0, 0]),
    ('Porch', 'Deck board', ['cabinet_wood', 103, -22, -33.1, 64, 7.7, 1.5, 0.39, 0.23, 0.13, 0, 0, 0, 0]),
    ('Porch', 'Deck board', ['cabinet_wood', 103, -14, -33.1, 64, 7.7, 1.5, 0.39, 0.23, 0.13, 0, 0, 0, 0]),
    ('Porch', 'Deck board', ['cabinet_wood', 103, -6, -33.1, 64, 7.7, 1.5, 0.39, 0.23, 0.13, 0, 0, 0, 0]),
    ('Porch', 'Deck board', ['cabinet_wood', 103, 2, -33.1, 64, 7.7, 1.5, 0.39, 0.23, 0.13, 0, 0, 0, 0]),
    ('Porch', 'Deck board', ['cabinet_wood', 103, 10, -33.1, 64, 7.7, 1.5, 0.39, 0.23, 0.13, 0, 0, 0, 0]),
    ('Porch', 'Deck board', ['cabinet_wood', 103, 18, -33.1, 64, 7.7, 1.5, 0.39, 0.23, 0.13, 0, 0, 0, 0]),
    ('Porch', 'Deck board', ['cabinet_wood', 103, 26, -33.1, 64, 7.7, 1.5, 0.39, 0.23, 0.13, 0, 0, 0, 0]),
    ('Porch', 'Deck board', ['cabinet_wood', 103, 34, -33.1, 64, 7.7, 1.5, 0.39, 0.23, 0.13, 0, 0, 0, 0]),
    ('Porch', 'Deck board', ['cabinet_wood', 103, 42, -33.1, 64, 7.7, 1.5, 0.39, 0.23, 0.13, 0, 0, 0, 0]),
    ('Porch', 'Deck board', ['cabinet_wood', 103, 50, -33.1, 64, 7.7, 1.5, 0.39, 0.23, 0.13, 0, 0, 0, 0]),
    ('Porch', 'Deck board', ['cabinet_wood', 103, 58, -33.1, 64, 7.7, 1.5, 0.39, 0.23, 0.13, 0, 0, 0, 0]),
    ('Porch', 'Deck board', ['cabinet_wood', 103, 66, -33.1, 64, 7.7, 1.5, 0.39, 0.23, 0.13, 0, 0, 0, 0]),
    ('Porch', 'Deck board', ['cabinet_wood', 103, 74, -33.1, 64, 7.7, 1.5, 0.39, 0.23, 0.13, 0, 0, 0, 0]),
    ('Porch', 'Deck board', ['cabinet_wood', 103, 82, -33.1, 64, 7.7, 1.5, 0.39, 0.23, 0.13, 0, 0, 0, 0]),
    ('Porch', 'Deck board', ['cabinet_wood', 103, 90, -33.1, 64, 7.7, 1.5, 0.39, 0.23, 0.13, 0, 0, 0, 0]),
    ('Porch', 'Deck board', ['cabinet_wood', 103, 98, -33.1, 64, 7.7, 1.5, 0.39, 0.23, 0.13, 0, 0, 0, 0]),
    ('Porch', 'Railing baluster', ['cabinet_wood', 132, -93, -8, 4, 4, 51, 0.45, 0.38, 0.27, 0, 0, 0, 0]),
    ('Porch', 'Railing baluster', ['cabinet_wood', 132, -81, -8, 4, 4, 51, 0.45, 0.38, 0.27, 0, 0, 0, 0]),
    ('Porch', 'Railing baluster', ['cabinet_wood', 132, -69, -8, 4, 4, 51, 0.45, 0.38, 0.27, 0, 0, 0, 0]),
    ('Porch', 'Railing baluster', ['cabinet_wood', 132, -57, -8, 4, 4, 51, 0.45, 0.38, 0.27, 0, 0, 0, 0]),
    ('Porch', 'Railing baluster', ['cabinet_wood', 132, -45, -8, 4, 4, 51, 0.45, 0.38, 0.27, 0, 0, 0, 0]),
    ('Porch', 'Railing baluster', ['cabinet_wood', 132, -33, -8, 4, 4, 51, 0.45, 0.38, 0.27, 0, 0, 0, 0]),
    ('Porch', 'Railing baluster', ['cabinet_wood', 132, -21, -8, 4, 4, 51, 0.45, 0.38, 0.27, 0, 0, 0, 0]),
    ('Porch', 'Railing baluster', ['cabinet_wood', 132, -9, -8, 4, 4, 51, 0.45, 0.38, 0.27, 0, 0, 0, 0]),
    ('Porch', 'Railing baluster', ['cabinet_wood', 132, 3, -8, 4, 4, 51, 0.45, 0.38, 0.27, 0, 0, 0, 0]),
    ('Porch', 'Railing baluster', ['cabinet_wood', 132, 15, -8, 4, 4, 51, 0.45, 0.38, 0.27, 0, 0, 0, 0]),
    ('Porch', 'Railing baluster', ['cabinet_wood', 132, 27, -8, 4, 4, 51, 0.45, 0.38, 0.27, 0, 0, 0, 0]),
    ('Porch', 'Railing baluster', ['cabinet_wood', 132, 39, -8, 4, 4, 51, 0.45, 0.38, 0.27, 0, 0, 0, 0]),
    ('Porch', 'Railing baluster', ['cabinet_wood', 132, 51, -8, 4, 4, 51, 0.45, 0.38, 0.27, 0, 0, 0, 0]),
    ('Porch', 'Railing baluster', ['cabinet_wood', 132, 63, -8, 4, 4, 51, 0.45, 0.38, 0.27, 0, 0, 0, 0]),
    ('Porch', 'Railing baluster', ['cabinet_wood', 132, 75, -8, 4, 4, 51, 0.45, 0.38, 0.27, 0, 0, 0, 0]),
    ('Porch', 'Railing baluster', ['cabinet_wood', 132, 87, -8, 4, 4, 51, 0.45, 0.38, 0.27, 0, 0, 0, 0]),
    ('Porch', 'Railing rail', ['cabinet_wood', 132, 0, -22, 7, 205, 5, 0.45, 0.38, 0.27, 0, 0, 0, 0]),
    ('Porch', 'Railing rail', ['cabinet_wood', 132, 0, 17, 7, 205, 5, 0.45, 0.38, 0.27, 0, 0, 0, 0]),
    ('Porch', 'Newel', ['cabinet_wood', 132, -101, -4, 9, 9, 60, 0.39, 0.23, 0.13, 0, 0, 0, 0]),
    ('Porch', 'Newel', ['cabinet_wood', 132, 101, -4, 9, 9, 60, 0.39, 0.23, 0.13, 0, 0, 0, 0]),
    ('Garden path', 'Sidewalk curb', ['plaster', 41, -76, -32, 231, 7, 5, 0.45, 0.38, 0.27, 0, 0, 0, 0]),
    ('Garden path', 'Paver', ['tile', -93, -93, -33.6, 27.6, 27, 0.8, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Garden path', 'Paver', ['tile', -65, -93, -33.6, 27.6, 27, 0.8, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Garden path', 'Paver', ['tile', -37, -93, -33.6, 27.6, 27, 0.8, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Garden path', 'Paver', ['tile', -9, -93, -33.6, 27.6, 27, 0.8, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Garden path', 'Paver', ['tile', 19, -93, -33.6, 27.6, 27, 0.8, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Garden path', 'Paver', ['tile', 47, -93, -33.6, 27.6, 27, 0.8, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Garden path', 'Paver', ['tile', 75, -93, -33.6, 27.6, 27, 0.8, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Garden path', 'Paver', ['tile', 103, -93, -33.6, 27.6, 27, 0.8, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Garden path', 'Paver', ['tile', 131, -93, -33.6, 27.6, 27, 0.8, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Garden path', 'Paver', ['tile', 159, -93, -33.6, 27.6, 27, 0.8, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Houseplants', 'Ceramic pot', ['cylinder', 95, -56, -21.85, 22.950000000000003, 22.950000000000003, 24.3, 0.37, 0.12, 0.061, 0, 0, 0, 0]),
    ('Houseplants', 'Planter rim', ['cylinder', 95, -56, -11.049999999999997, 25.650000000000002, 25.650000000000002, 4.050000000000001, 0.37, 0.12, 0.061, 0, 0, 0, 0]),
    ('Houseplants', 'Leaf cluster', ['sphere', 88.25, -61.4, -0.25, 18.900000000000002, 13.5, 25.650000000000002, 0.048, 0.15, 0.043, 0, 0, 20, 0]),
    ('Houseplants', 'Leaf cluster', ['sphere', 101.75, -60.05, 2.450000000000003, 18.900000000000002, 13.5, 25.650000000000002, 0.17, 0.28, 0.11, 0, 45, 20, 0]),
    ('Houseplants', 'Leaf cluster', ['sphere', 96.35, -49.25, 5.150000000000006, 18.900000000000002, 13.5, 25.650000000000002, 0.048, 0.15, 0.043, 0, 90, 20, 0]),
    ('Houseplants', 'Leaf cluster', ['sphere', 95.0, -56.0, 7.850000000000001, 18.900000000000002, 13.5, 25.650000000000002, 0.17, 0.28, 0.11, 0, 135, 20, 0]),
    ('Houseplants', 'Leaf cluster', ['sphere', 89.6, -50.6, 10.550000000000004, 18.900000000000002, 13.5, 25.650000000000002, 0.048, 0.15, 0.043, 0, 180, 20, 0]),
    ('Houseplants', 'Ceramic pot', ['cylinder', 107, 67, -19.6, 27.200000000000003, 27.200000000000003, 28.8, 0.37, 0.12, 0.061, 0, 0, 0, 0]),
    ('Houseplants', 'Planter rim', ['cylinder', 107, 67, -6.799999999999997, 30.400000000000002, 30.400000000000002, 4.800000000000001, 0.37, 0.12, 0.061, 0, 0, 0, 0]),
    ('Houseplants', 'Leaf cluster', ['sphere', 99.0, 60.6, 6.0, 22.400000000000002, 16.0, 30.400000000000002, 0.048, 0.15, 0.043, 0, 0, 20, 0]),
    ('Houseplants', 'Leaf cluster', ['sphere', 115.0, 62.2, 9.200000000000003, 22.400000000000002, 16.0, 30.400000000000002, 0.17, 0.28, 0.11, 0, 45, 20, 0]),
    ('Houseplants', 'Leaf cluster', ['sphere', 108.6, 75.0, 12.400000000000006, 22.400000000000002, 16.0, 30.400000000000002, 0.048, 0.15, 0.043, 0, 90, 20, 0]),
    ('Houseplants', 'Leaf cluster', ['sphere', 107.0, 67.0, 15.600000000000001, 22.400000000000002, 16.0, 30.400000000000002, 0.17, 0.28, 0.11, 0, 135, 20, 0]),
    ('Houseplants', 'Leaf cluster', ['sphere', 100.6, 73.4, 18.800000000000004, 22.400000000000002, 16.0, 30.400000000000002, 0.048, 0.15, 0.043, 0, 180, 20, 0]),
    ('Houseplants', 'Ceramic pot', ['cylinder', -62, 76, -23.200000000000003, 20.4, 20.4, 21.599999999999998, 0.37, 0.12, 0.061, 0, 0, 0, 0]),
    ('Houseplants', 'Planter rim', ['cylinder', -62, 76, -13.600000000000001, 22.8, 22.8, 3.5999999999999996, 0.37, 0.12, 0.061, 0, 0, 0, 0]),
    ('Houseplants', 'Leaf cluster', ['sphere', -68.0, 71.2, -4.0, 16.8, 12.0, 22.8, 0.048, 0.15, 0.043, 0, 0, 20, 0]),
    ('Houseplants', 'Leaf cluster', ['sphere', -56.0, 72.4, -1.6000000000000014, 16.8, 12.0, 22.8, 0.17, 0.28, 0.11, 0, 45, 20, 0]),
    ('Houseplants', 'Leaf cluster', ['sphere', -60.8, 82.0, 0.7999999999999972, 16.8, 12.0, 22.8, 0.048, 0.15, 0.043, 0, 90, 20, 0]),
    ('Houseplants', 'Leaf cluster', ['sphere', -62.0, 76.0, 3.1999999999999957, 16.8, 12.0, 22.8, 0.17, 0.28, 0.11, 0, 135, 20, 0]),
    ('Houseplants', 'Leaf cluster', ['sphere', -66.8, 80.8, 5.600000000000001, 16.8, 12.0, 22.8, 0.048, 0.15, 0.043, 0, 180, 20, 0]),
    ('Rug', 'Flatwoven field', ['carpet', 0, 0, -33.92, 112, 94, 0.15, 0.19, 0.23, 0.19, 0, 0, 0, 0]),
    ('Rug', 'End border', ['carpet', -51, 0, -33.82, 2.5, 89, 0.04, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'End border', ['carpet', -44, 0, -33.82, 2.5, 89, 0.04, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'End border', ['carpet', 42, 0, -33.82, 2.5, 89, 0.04, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'End border', ['carpet', 49, 0, -33.82, 2.5, 89, 0.04, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Side binding', ['carpet', 0, -43, -33.82, 108, 2.5, 0.04, 0.45, 0.38, 0.27, 0, 0, 0, 0]),
    ('Rug', 'Side binding', ['carpet', 0, 43, -33.82, 108, 2.5, 0.04, 0.45, 0.38, 0.27, 0, 0, 0, 0]),
    ('Rug', 'Woven motif', ['carpet', -28, -36, -33.82, 6, 6, 0.04, 0.45, 0.38, 0.27, 0, 0, 0, 0]),
    ('Rug', 'Woven motif', ['carpet', -28, 36, -33.82, 6, 6, 0.04, 0.45, 0.38, 0.27, 0, 0, 0, 0]),
    ('Rug', 'Woven motif', ['carpet', -14, -36, -33.82, 6, 6, 0.04, 0.45, 0.38, 0.27, 0, 0, 0, 0]),
    ('Rug', 'Woven motif', ['carpet', -14, 36, -33.82, 6, 6, 0.04, 0.45, 0.38, 0.27, 0, 0, 0, 0]),
    ('Rug', 'Woven motif', ['carpet', 0, -36, -33.82, 6, 6, 0.04, 0.45, 0.38, 0.27, 0, 0, 0, 0]),
    ('Rug', 'Woven motif', ['carpet', 0, 36, -33.82, 6, 6, 0.04, 0.45, 0.38, 0.27, 0, 0, 0, 0]),
    ('Rug', 'Woven motif', ['carpet', 14, -36, -33.82, 6, 6, 0.04, 0.45, 0.38, 0.27, 0, 0, 0, 0]),
    ('Rug', 'Woven motif', ['carpet', 14, 36, -33.82, 6, 6, 0.04, 0.45, 0.38, 0.27, 0, 0, 0, 0]),
    ('Rug', 'Woven motif', ['carpet', 28, -36, -33.82, 6, 6, 0.04, 0.45, 0.38, 0.27, 0, 0, 0, 0]),
    ('Rug', 'Woven motif', ['carpet', 28, 36, -33.82, 6, 6, 0.04, 0.45, 0.38, 0.27, 0, 0, 0, 0]),
    ('Rug', 'Runner', ['carpet', 28, -63, -33.88, 181, 24, 0.21, 0.19, 0.23, 0.19, 0, 0, 0, 0]),
    ('Rug', 'Woven stripe', ['carpet', -52, -63, -33.73, 2, 22, 0.09, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Woven stripe', ['carpet', -32, -63, -33.73, 2, 22, 0.09, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Woven stripe', ['carpet', -12, -63, -33.73, 2, 22, 0.09, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Woven stripe', ['carpet', 8, -63, -33.73, 2, 22, 0.09, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Woven stripe', ['carpet', 28, -63, -33.73, 2, 22, 0.09, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Woven stripe', ['carpet', 48, -63, -33.73, 2, 22, 0.09, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Woven stripe', ['carpet', 68, -63, -33.73, 2, 22, 0.09, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Woven stripe', ['carpet', 88, -63, -33.73, 2, 22, 0.09, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Woven stripe', ['carpet', 108, -63, -33.73, 2, 22, 0.09, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Runner', ['carpet', 28, 63, -33.88, 181, 24, 0.21, 0.19, 0.23, 0.19, 0, 0, 0, 0]),
    ('Rug', 'Woven stripe', ['carpet', -52, 63, -33.73, 2, 22, 0.09, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Woven stripe', ['carpet', -32, 63, -33.73, 2, 22, 0.09, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Woven stripe', ['carpet', -12, 63, -33.73, 2, 22, 0.09, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Woven stripe', ['carpet', 8, 63, -33.73, 2, 22, 0.09, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Woven stripe', ['carpet', 28, 63, -33.73, 2, 22, 0.09, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Woven stripe', ['carpet', 48, 63, -33.73, 2, 22, 0.09, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Woven stripe', ['carpet', 68, 63, -33.73, 2, 22, 0.09, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Woven stripe', ['carpet', 88, 63, -33.73, 2, 22, 0.09, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Rug', 'Woven stripe', ['carpet', 108, 63, -33.73, 2, 22, 0.09, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Reading corner', 'Stacked storybook', ['book_0', 78, 60, -32.0, 1.6, 1.6, 1.6, 0.42, 0.15, 0.06, 0, 0, 0, 0]),
    ('Reading corner', 'Stacked storybook', ['book_0', 78, 60, -30.65, 1.6, 1.6, 1.6, 0.42, 0.15, 0.06, 0, 19, 0, 0]),
    ('Reading corner', 'Stacked storybook', ['book_0', 78, 60, -29.3, 1.6, 1.6, 1.6, 0.42, 0.15, 0.06, 0, 38, 0, 0]),
    ('Household objects', 'Everyday toy', ['sippy_0', 77, -77, -33.85, 1.4, 1.4, 1.4, 0.58, 0.51, 0.4, 0, 0, 0, 0]),
    ('Household objects', 'Everyday toy', ['train_0', 90, -77, -33.85, 1.4, 1.4, 1.4, 0.58, 0.51, 0.4, 0, 33, 0, 0]),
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
