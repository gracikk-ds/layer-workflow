"""Choose Canvas edge attachments using the geometry of the file cards."""

from __future__ import annotations

from itertools import pairwise
from math import dist, fsum

Point = tuple[float, float]
Coordinates = dict[str, tuple[int, int]]

NODE_WIDTH, NODE_HEIGHT = 520, 368
NORMALS = {"right": (1, 0), "left": (-1, 0), "top": (0, -1), "bottom": (0, 1)}
# Earlier pairs win when both the intersection count and the path length tie.
SIDE_PAIRS = (
    ("right", "left"),
    ("bottom", "top"),
    ("top", "bottom"),
    ("right", "top"),
    ("right", "bottom"),
    ("bottom", "left"),
    ("top", "left"),
)

# Approximate the rendered Bezier curve for layout calculations. JSON Canvas only stores the attachment sides.
HANDLE_FRACTION = 0.4
MIN_HANDLE = 48
CURVE_SEGMENTS = 64


def _anchor(position: tuple[int, int], side: str) -> Point:
    x, y = position
    nx, ny = NORMALS[side]
    return x + (1 + nx) * NODE_WIDTH / 2, y + (1 + ny) * NODE_HEIGHT / 2


def _control_point(anchor: Point, side: str, reach: float) -> Point:
    nx, ny = NORMALS[side]
    return anchor[0] + nx * reach, anchor[1] + ny * reach


def _sample_curve(source: tuple[int, int], target: tuple[int, int], sides: tuple[str, str]) -> list[Point]:
    start = _anchor(source, sides[0])
    end = _anchor(target, sides[1])
    reach = max(MIN_HANDLE, HANDLE_FRACTION * dist(start, end))
    first = _control_point(start, sides[0], reach)
    second = _control_point(end, sides[1], reach)
    points = []
    for step in range(CURVE_SEGMENTS + 1):
        t = step / CURVE_SEGMENTS
        s = 1 - t
        a, b, c, d = s**3, 3 * s**2 * t, 3 * s * t**2, t**3
        points.append(
            (
                a * start[0] + b * first[0] + c * second[0] + d * end[0],
                a * start[1] + b * first[1] + c * second[1] + d * end[1],
            )
        )
    return points


def _hits_card(start: Point, end: Point, corner: tuple[int, int]) -> bool:
    """Clip the sampled segment against both axes; touching the boundary counts as a hit."""
    enter, leave = 0.0, 1.0
    for a, b, low, size in zip(start, end, corner, (NODE_WIDTH, NODE_HEIGHT), strict=True):
        if a == b:
            if not low <= a <= low + size:
                return False
            continue
        first, last = (low - a) / (b - a), (low + size - a) / (b - a)
        enter = max(enter, min(first, last))
        leave = min(leave, max(first, last))
        if enter > leave:
            return False
    return True


def route_score(parent: str, child: str, positions: Coordinates, sides: tuple[str, str]) -> tuple[int, float]:
    """Count distinct obstructing cards and measure the sampled length in canvas pixels."""
    points = _sample_curve(positions[parent], positions[child], sides)
    segments = list(pairwise(points))
    hits = sum(
        any(_hits_card(a, b, corner) for a, b in segments)
        for slug, corner in positions.items()
        if slug not in (parent, child)
    )
    length = fsum(dist(a, b) for a, b in segments)
    # Symmetric curves can differ by floating-point noise far below a pixel.
    return hits, round(length, 9)


def choose_sides(parent: str, child: str, positions: Coordinates) -> tuple[str, str]:
    """Choose the least obstructed attachment pair, then the shortest path."""
    return min(SIDE_PAIRS, key=lambda sides: route_score(parent, child, positions, sides))
