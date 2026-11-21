"""Basic shapes drawn with stroke.py.

Every shape takes (x, y, size): (x, y) is the centre in canvas pixels, and the
shape fits inside a size x size box around it. Each shape is one continuous
stroke; closed shapes end where they start. Uses the active tool/colour/size.

  line      horizontal, size long
  square    size x size
  circle    diameter size
  triangle  equilateral, pointing up, base size wide, centred in the box

Import: from shapes import line, square, circle, triangle, SHAPES
"""

import math

from stroke import stroke


def line_points(x, y, size):
    h = size / 2
    return [(x - h, y), (x + h, y)]


def square_points(x, y, size):
    h = size / 2
    return [
        (x - h, y - h),
        (x + h, y - h),
        (x + h, y + h),
        (x - h, y + h),
        (x - h, y - h),
    ]


def circle_points(x, y, size):
    r = size / 2
    n = max(24, round(math.pi * size / 4))  # a vertex every ~4 px of circumference
    # Start and end at the same point; one extra segment overlaps the seam.
    return [
        (x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n))
        for i in range(n + 2)
    ]


def triangle_points(x, y, size):
    h = size * math.sqrt(3) / 2  # height of an equilateral triangle
    top, bottom = y - h / 2, y + h / 2
    apex, right, left = (x, top), (x + size / 2, bottom), (x - size / 2, bottom)
    return [apex, right, left, apex]


def line(x, y, size, info=None):
    return stroke(line_points(x, y, size), info)


def square(x, y, size, info=None):
    return stroke(square_points(x, y, size), info)


def circle(x, y, size, info=None):
    return stroke(circle_points(x, y, size), info)


def triangle(x, y, size, info=None):
    return stroke(triangle_points(x, y, size), info)


SHAPES = {"line": line, "square": square, "circle": circle, "triangle": triangle}
