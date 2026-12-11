"""Lay out experiment cards and their parent links and serialize them as Obsidian Canvas."""

from __future__ import annotations

import json
from collections import defaultdict
from graphlib import TopologicalSorter
from operator import attrgetter
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import quote

from .routing import NODE_HEIGHT, NODE_WIDTH, Coordinates, choose_sides

if TYPE_CHECKING:
    from .cards import Card

CanvasNode = dict[str, int | str]
COLUMN_PITCH = NODE_WIDTH + 160
LANE_PITCH = NODE_HEIGHT + 128
GROUP_PADDING = 40
GROUP_GAP = 160
LEGEND_HEIGHT = 160
LEGEND_PITCH = NODE_WIDTH + GROUP_PADDING

COLORS = {
    "positive": "#2f9e44",
    "negative": "#e03131",
    "inconclusive": "#868e96",
    "running": "#1971c2",
    "idea": "#7048e8",
    "dropped": "#ced4da",
}


def _depths(cards: list[Card]) -> dict[str, int]:
    parents = {card.slug: card.parents for card in cards}
    depths: dict[str, int] = {}
    for slug in TopologicalSorter(parents).static_order():
        depths[slug] = max((depths[parent] + 1 for parent in parents[slug]), default=0)
    return depths


def _module_slots(cards: list[Card], depths: dict[str, int]) -> Coordinates:
    """Center each depth column, initially in creation-date and slug order."""
    columns: dict[int, list[Card]] = defaultdict(list)
    for card in cards:
        columns[depths[card.slug]].append(card)
    positions: Coordinates = {}
    for depth, column in columns.items():
        first_y = -((len(column) - 1) * LANE_PITCH // 2)
        for index, card in enumerate(column):
            positions[card.slug] = (depth * COLUMN_PITCH, first_y + index * LANE_PITCH)
    return positions


def _order_by_parents(cards: list[Card], positions: Coordinates) -> None:
    """Order cards within each column by their parents' mean y coordinate across modules."""
    columns: dict[tuple[int, str], list[Card]] = defaultdict(list)
    for card in cards:
        x, _ = positions[card.slug]
        columns[x, card.module].append(card)

    def parent_y(card: Card) -> float:
        return sum(positions[parent][1] for parent in card.parents) / len(card.parents) if card.parents else 0

    for (x, _), column in sorted(columns.items()):
        slots = sorted(positions[card.slug][1] for card in column)
        for card, y in zip(sorted(column, key=lambda card: (parent_y(card), card.slug)), slots, strict=True):
            positions[card.slug] = (x, y)


def _layout(cards: list[Card]) -> tuple[Coordinates, list[CanvasNode]]:
    depths = _depths(cards)
    modules: dict[str, list[Card]] = defaultdict(list)
    for card in cards:
        modules[card.module].append(card)
    positions: Coordinates = {}
    groups: list[CanvasNode] = []
    next_top = 0
    for module, members in sorted(modules.items()):
        local = _module_slots(members, depths)
        left = min(x for x, _ in local.values()) - GROUP_PADDING
        top = min(y for _, y in local.values()) - GROUP_PADDING
        right = max(x for x, _ in local.values()) + NODE_WIDTH + GROUP_PADDING
        bottom = max(y for _, y in local.values()) + NODE_HEIGHT + GROUP_PADDING
        groups.append(
            {
                "id": f"group-{module}",
                "type": "group",
                "label": module,
                "x": left,
                "y": next_top,
                "width": right - left,
                "height": bottom - top,
            }
        )
        positions.update({slug: (x, next_top + y - top) for slug, (x, y) in local.items()})
        next_top += bottom - top + GROUP_GAP
    _order_by_parents(cards, positions)
    return positions, groups


def _kind(card: Card) -> str:
    return card.outcome if card.status == "done" else card.status


def _preview_node(card: Card, position: tuple[int, int], directory: Path) -> CanvasNode:
    # Both paths are vault-relative. Cards outside this module are reached via the vault root.
    if card.path.is_relative_to(directory):
        target = card.path.relative_to(directory)
    else:
        target = Path(*([".."] * len(directory.parts))) / card.path
    title = card.heading.replace("\\", "\\\\").replace("[", r"\[").replace("]", r"\]")
    paragraphs = [f"### [{title}]({quote(target.as_posix())})", f"**Гипотеза** — {card.summary}"]
    if card.takeaway:
        paragraphs.append(f"**Итог** — {card.takeaway}")
    x, y = position
    return {
        "id": card.slug,
        "type": "text",
        "text": "\n\n".join(paragraphs),
        "x": x,
        "y": y,
        "width": NODE_WIDTH,
        "height": NODE_HEIGHT,
        "color": COLORS[_kind(card)],
    }


def _legend(top: int, kinds: set[str]) -> list[CanvasNode]:
    """Use empty groups so their labels remain visible when the canvas is zoomed out."""
    nodes: list[CanvasNode] = []
    for kind, color in COLORS.items():
        if kind not in kinds:
            continue
        label = f"done · {kind}" if kind in {"positive", "negative", "inconclusive"} else kind
        nodes.append(
            {
                "id": f"legend-{kind}",
                "type": "group",
                "label": label,
                "x": len(nodes) * LEGEND_PITCH,
                "y": top,
                "width": NODE_WIDTH,
                "height": LEGEND_HEIGHT,
                "color": color,
            }
        )
    return nodes


def _edge(parent: str, child: str, positions: Coordinates) -> CanvasNode:
    source_side, target_side = choose_sides(parent, child, positions)
    return {
        "id": f"{parent}->{child}",
        "fromNode": parent,
        "fromSide": source_side,
        "toNode": child,
        "toSide": target_side,
        "toEnd": "arrow",
    }


def build_canvas(cards: list[Card], directory: Path = Path()) -> dict[str, list[CanvasNode]]:
    """Lay out each DAG depth in a column and stack module groups vertically."""
    # Each validated slug begins with its ISO creation date.
    ordered = sorted(cards, key=attrgetter("slug"))
    positions, nodes = _layout(ordered)
    nodes.extend(_preview_node(card, positions[card.slug], directory) for card in ordered)
    if ordered:
        group_top = min(y for _, y in positions.values()) - GROUP_PADDING
        nodes.extend(_legend(group_top - GROUP_GAP - LEGEND_HEIGHT, {_kind(card) for card in ordered}))
    edges = [_edge(parent, card.slug, positions) for card in ordered for parent in card.parents]
    return {"nodes": nodes, "edges": edges}


def format_canvas(graph: dict[str, list[CanvasNode]]) -> str:
    """Serialize a canvas with Obsidian's compact object lines and tab indentation."""
    sections = []
    for name, records in graph.items():
        lines = [json.dumps(record, ensure_ascii=False, separators=(",", ":")) for record in records]
        body = "\n\t\t" + ",\n\t\t".join(lines) + "\n\t" if lines else ""
        sections.append(f'\t"{name}":[{body}]')
    return "{\n" + ",\n".join(sections) + "\n}"


def render_canvas(cards: list[Card], directory: Path = Path()) -> str:
    """Render validated cards as an Obsidian Canvas document."""
    return format_canvas(build_canvas(cards, directory))


def _records_match(items: object, records: list[CanvasNode]) -> bool:
    if not isinstance(items, list) or len(items) != len(records):
        return False
    remaining = {record["id"]: record for record in records}
    for item in items:
        if not isinstance(item, dict):
            return False
        item_id = item.get("id")
        if not isinstance(item_id, str) or remaining.pop(item_id, None) != item:
            return False
        # Python treats true/false as 1/0, but Canvas coordinates are JSON numbers.
        if any(isinstance(value, bool) for value in item.values()):
            return False
    return True


def canvas_matches(source: bytes, expected: dict[str, list[CanvasNode]]) -> bool:
    """Compare every node and edge by ID, preserving field values and multiplicity."""
    try:
        actual = json.loads(source)
    except ValueError:
        return False
    if not isinstance(actual, dict) or actual.keys() != expected.keys():
        return False
    return all(_records_match(actual[name], records) for name, records in expected.items())
