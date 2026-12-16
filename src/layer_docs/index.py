"""Render the generated tables in each module's experiment index."""

from __future__ import annotations

import re
from datetime import UTC, datetime
from operator import attrgetter
from typing import TYPE_CHECKING
from urllib.parse import quote

from . import GRAPH_FILENAME
from .cards import FINISHED_STATUSES, experiment_root

if TYPE_CHECKING:
    from .cards import Card


START_MARKER = "<!-- experiment-index:start -->"
END_MARKER = "<!-- experiment-index:end -->"
# The first heading starts with a lone Cyrillic letter that ruff reads as a Latin "B"
# (RUF001), so it is spelled by codepoint name instead of being suppressed.
SECTIONS = (
    ("## \N{CYRILLIC CAPITAL LETTER VE} работе", ("running",)),
    ("## Идеи", ("idea",)),
    ("## Завершённые", FINISHED_STATUSES),
)


def _cell(value: str) -> str:
    # Keep existing Markdown escapes intact, including those inside code spans.
    return re.sub(r"(?<!\\)((?:\\\\)*)\|", r"\1\\|", " ".join(value.splitlines()))


def _table(cards: list[Card], *, show_conclusion: bool) -> str:
    headers = ["Карточка", "Гипотеза"]
    if show_conclusion:
        headers.append("Итог")
    rows = [headers]
    for card in cards:
        label = _cell(card.slug).replace("[", r"\[").replace("]", r"\]")
        target = card.path.relative_to(experiment_root(card.path))
        row = [f"[{label}]({quote(target.as_posix())})", _cell(card.hypothesis)]
        if show_conclusion:
            row.append(_cell(card.conclusion))
        rows.append(row)

    widths = [max(map(len, column)) for column in zip(*rows, strict=True)]
    rows.insert(1, ["-" * width for width in widths])
    return "\n".join(
        "| " + " | ".join(cell.ljust(w) for cell, w in zip(row, widths, strict=True)) + " |" for row in rows
    )


def _table_range(lines: list[str]) -> tuple[int, int]:
    """Locate consecutive legacy tables without consuming surrounding prose."""
    titles = [title for title, _ in SECTIONS]
    positions = [pos for pos, line in enumerate(lines) if line.rstrip() in titles]
    if [lines[pos].rstrip() for pos in positions] != titles:
        message = "Cannot locate the three legacy experiment table headings in order"
        raise ValueError(message)

    for index, start in enumerate(positions):
        cursor = start + 1
        while cursor < len(lines) and not lines[cursor].strip():
            cursor += 1
        table_start = cursor
        while cursor < len(lines) and lines[cursor].startswith("|"):
            cursor += 1
        if cursor <= table_start + 1 or not re.fullmatch(r"\|(?:\s*:?-+:?\s*\|)+", lines[table_start + 1].rstrip()):
            message = f"Missing legacy table after {titles[index]!r}"
            raise ValueError(message)
        if index + 1 < len(positions) and any(line.strip() for line in lines[cursor : positions[index + 1]]):
            message = "Cannot replace legacy tables with intervening text"
            raise ValueError(message)
    return positions[0], cursor


def _replacement_range(lines: list[str]) -> tuple[int, int]:
    markers = [
        (pos, line.rstrip("\r\n"))
        for pos, line in enumerate(lines)
        if line.rstrip("\r\n") in {START_MARKER, END_MARKER}
    ]
    if not markers:
        return _table_range(lines) if lines else (0, 0)
    if [marker for _, marker in markers] != [START_MARKER, END_MARKER]:
        message = "Expected exactly one ordered pair of experiment-index markers"
        raise ValueError(message)
    return markers[0][0], markers[1][0] + 1


def render_index(original: str, cards: list[Card], *, module: str) -> str:
    """Regenerate the status tables and preserve the surrounding Markdown.

    Args:
        original: Current module index, or an empty string for a new index.
        cards: Experiment cards belonging to the module.
        module: Label for a newly created index, if known.

    Returns:
        The complete Markdown index with the graph link and regenerated tables.

    Raises:
        ValueError: The existing generated region cannot be identified safely.
    """
    lines = original.splitlines(keepends=True)
    start, stop = _replacement_range(lines)
    ordered = sorted(cards, key=attrgetter("slug"), reverse=True)
    sections = []
    for title, statuses in SECTIONS:
        rows = [card for card in ordered if card.status in statuses]
        sections.append(f"{title}\n\n" + _table(rows, show_conclusion=statuses == FINISHED_STATUSES))
    graph_link = f"[Граф серий]({GRAPH_FILENAME})"
    block = START_MARKER + "\n" + "\n\n".join([graph_link, *sections, END_MARKER]) + "\n"
    newline = "\r\n" if "\r\n" in original else "\n"
    lines[start:stop] = [block.replace("\n", newline)]
    if not original:
        created = datetime.now(UTC).date().isoformat()
        heading = f"Эксперименты: {module}" if module else "Эксперименты"
        lines.insert(0, f'---\ntype: index\ncreated: "{created}"\n---\n\n# {heading}\n\n')
    return "".join(lines)
