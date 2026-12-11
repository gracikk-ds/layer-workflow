"""Build or verify the experiment artifacts from the root of the documentation vault."""

from __future__ import annotations

from collections import defaultdict
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from typing import TYPE_CHECKING

import click
from loguru import logger

from . import GRAPH_FILENAME
from .canvas import build_canvas, canvas_matches, format_canvas
from .cards import OUTCOMES, ROOT_EXPERIMENTS, STATUSES, WIKILINK, experiment_directories, load_cards
from .index import render_index

if TYPE_CHECKING:
    from .cards import Card


def parent_errors(cards: list[Card]) -> list[str]:
    """Report dangling parents and cycles, including cycles in disconnected components."""
    graph: dict[str, set[str]] = defaultdict(set)
    slugs = {card.slug for card in cards}
    issues = []
    for card in cards:
        graph[card.slug].update(card.parents)
        issues.extend(f"{card.path}: unknown parent {parent}" for parent in card.parents if parent not in slugs)
    while True:
        try:
            TopologicalSorter(graph).prepare()
        except CycleError as exc:
            cycle = exc.args[1]  # graphlib gives a closed path ordered from parent to child.
            issues.append(f"parent cycle: {' -> '.join(cycle)}")
            graph[cycle[1]].remove(cycle[0])
        else:
            return issues


def read_artifact(path: Path) -> str:
    """Read the exact UTF-8 bytes so that index text keeps its original line endings."""
    try:
        return path.read_bytes().decode("utf-8")
    except FileNotFoundError:
        return ""


def canvas_update(path: Path, members: list[Card], by_slug: dict[str, Card | None], root: Path) -> str | None:
    """Compare the local cards and their direct parents with the module's saved graph."""
    local = {card.slug for card in members}
    parents = {parent for card in members for parent in card.parents}
    visible = []
    for slug in sorted(local | parents):
        card = by_slug.get(slug)
        if card is None or card.status not in STATUSES or (card.status == "done" and card.outcome not in OUTCOMES):
            return None  # The vault-wide validation reports missing, ambiguous or invalid cards.
        # An external parent is a root in this view. Its own module retains its full parent list.
        visible.append(card if slug in local else card.model_copy(update={"parents": []}))
    try:
        expected = build_canvas(visible, path.parent.relative_to(root))
    except CycleError:
        return None  # parent_errors reports the cycle, including cycles that span modules.
    if path.is_file() and canvas_matches(path.read_bytes(), expected):
        return None
    return format_canvas(expected)


def pending_updates(root: Path) -> tuple[dict[Path, str], list[str]]:
    """Compute changed artifacts and collect independent problems before any write."""
    cards, issues = load_cards(root)
    issues.extend(parent_errors(cards))
    updates: dict[Path, str] = {}
    by_slug: dict[str, Card | None] = {}
    indexes: dict[Path, list[Card]] = {directory / "index.md": [] for directory in experiment_directories(root)}
    for card in cards:
        by_slug[card.slug] = None if card.slug in by_slug else card
        indexes.setdefault(root / card.path.with_name("index.md"), []).append(card)
    for card in cards:
        target = WIKILINK.fullmatch(card.baseline)
        if target and target[1] not in by_slug:
            issues.append(f"{card.path}: unknown baseline {target[1]}")
    for index, members in indexes.items():
        canvas = index.with_name(GRAPH_FILENAME)
        try:
            replacement = canvas_update(canvas, members, by_slug, root)
            if replacement is not None:
                updates[canvas] = replacement
        except OSError as exc:
            issues.append(f"{canvas}: {exc}")
        try:
            current = read_artifact(index)
            directory = index.parent.relative_to(root)
            default_module = "" if directory == ROOT_EXPERIMENTS else directory.parts[0]
            expected = render_index(current, members, module=members[0].module if members else default_module)
            if current != expected:
                updates[index] = expected
        except (OSError, ValueError) as exc:
            issues.append(f"{index}: {exc}")
    return updates, issues


def fail_on_issues(issues: list[str]) -> None:
    """Emit every diagnostic before returning a failing process status."""
    if issues:
        for issue in issues:
            logger.error(issue)
        raise click.exceptions.Exit(1)


@click.group()
def cli() -> None:
    """Maintain module experiment graphs and indexes from the vault root."""


@cli.command()
def build() -> None:
    """Regenerate each module's canvas and index tables from experiment cards."""
    updates, issues = pending_updates(Path.cwd())
    fail_on_issues(issues)
    for path, content in updates.items():
        try:
            path.write_bytes(content.encode("utf-8"))
        except OSError as exc:
            raise click.ClickException(str(exc)) from exc
        logger.info(f"Updated {path.relative_to(Path.cwd())}")


@cli.command()
def check() -> None:
    """Validate all experiment cards, links and generated artifacts without writing."""
    updates, issues = pending_updates(Path.cwd())
    issues.extend(f"{path}: stale artifact, run 'layer-docs build'" for path in updates)
    fail_on_issues(issues)
    logger.info("Experiment graphs and indexes are up to date")


if __name__ == "__main__":
    cli()
