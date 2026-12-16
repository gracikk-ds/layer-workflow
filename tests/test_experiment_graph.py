"""Tests for card validation and the generated experiment artifacts."""

from __future__ import annotations

import json
import os
from io import StringIO
from itertools import combinations, pairwise, product
from math import hypot
from typing import TYPE_CHECKING

import pytest
import yaml
from click.testing import CliRunner
from loguru import logger

from layer_docs.__main__ import cli
from layer_docs.cards import load_cards
from layer_docs.routing import choose_sides

if TYPE_CHECKING:
    from pathlib import Path

PARENT = "2026-01-03-parent"
CHILD = "2026-01-05-child"
START = "<!-- experiment-index:start -->"
END = "<!-- experiment-index:end -->"
GRAPH_LINK = "[Граф серий](graph.canvas)"
ACTIVE = "\N{CYRILLIC CAPITAL LETTER VE} работе"
IDEAS = "Идеи"
COMPLETED = "Завершённые"
INTRO = "# Experiments\n\nManually maintained introduction.\n\n"
ARCHIVE = "\n\n## Архив\n\n[Keep this link](../archive.md)\n"
LEGACY_TABLES = "\n\n".join(
    f"## {title}\n\n| Card | Summary |\n| ---- | ------- |" for title in (ACTIVE, IDEAS, COMPLETED)
)
BRANCH_PARENTS = {
    "root-a": (),
    "root-b": (),
    "z-from-a": ("root-a",),
    "middle": ("root-a", "root-b"),
    "a-from-b": ("root-b",),
    "merge": ("z-from-a", "middle", "a-from-b"),
}
ROUTE_SIDES = {
    ("right", "left"),
    ("bottom", "top"),
    ("top", "bottom"),
    ("right", "top"),
    ("right", "bottom"),
    ("bottom", "left"),
    ("top", "left"),
}


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Make an isolated repository the CLI working directory."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / "docs").mkdir()
    return tmp_path


def write_card(repo: Path, slug: str, folder: str = "encoder", *, group: str = "", **fields: object) -> Path:
    """Write an experiment and seed its module with a pre-marker index."""
    directory = repo / folder / "docs" / "experiments"
    directory.mkdir(parents=True, exist_ok=True)
    index = directory / "index.md"
    if not index.exists():
        index.write_text(INTRO + LEGACY_TABLES + ARCHIVE, encoding="utf-8")
    metadata = {
        "type": "experiment",
        "module": folder,
        "created": slug[:10],
        "updated": slug[:10],
        "owners": ["researcher"],
        "status": "idea",
        "hypothesis": f"Hypothesis: {slug}",
        **fields,
    }
    frontmatter = yaml.safe_dump({key: value for key, value in metadata.items() if value is not None})
    card = directory / group / f"{slug}.md"
    card.parent.mkdir(parents=True, exist_ok=True)
    card.write_text(f"---\n{frontmatter}---\n\n# Title of {slug}\n", encoding="utf-8")
    return card


def build() -> None:
    """Generate the artifacts, surfacing unexpected CLI failures in pytest."""
    result = CliRunner().invoke(cli, ["build"], catch_exceptions=False)
    assert result.exit_code == 0, result.output


def check_errors() -> str:
    """Run the read-only CLI and collect all logged validation errors."""
    with StringIO() as logs:
        sink = logger.add(logs, format="{message}")
        try:
            result = CliRunner().invoke(cli, ["check"], catch_exceptions=False)
        finally:
            logger.remove(sink)
        assert result.exit_code != 0
        return logs.getvalue()


def test_read_frontmatter(repo: Path) -> None:
    """Quoted YAML values and wikilinks reach the normalized card model."""
    write_card(repo, PARENT)
    write_card(repo, CHILD, parents=[f"[[{PARENT}]]"], hypothesis="Control: first | second")
    cards, errors = load_cards(repo)
    assert not errors
    child = next(card for card in cards if card.slug == CHILD)
    assert child.parents == [PARENT]
    assert child.hypothesis == "Control: first | second"


def test_invalid_yaml_does_not_hide_other_card_errors(repo: Path) -> None:
    """Unreadable frontmatter and invalid fields on a second card are both diagnosed."""
    parent = write_card(repo, PARENT)
    parent.write_bytes(b"---\nhypothesis: bad\x00value\n---\n# Parent\n")
    write_card(repo, CHILD, status="running", linear="TEAM-12", baseline=None)
    errors = check_errors()
    assert PARENT in errors
    assert "YAML" in errors
    assert CHILD in errors
    assert "baseline" in errors


def test_cycle(repo: Path) -> None:
    """Parent links forming a directed cycle fail the check."""
    write_card(repo, PARENT, parents=[f"[[{CHILD}]]"])
    write_card(repo, CHILD, parents=[f"[[{PARENT}]]"])
    assert "cycle" in check_errors().lower()


@pytest.mark.parametrize("group", ["", "streaming"])
def test_reports_both_unknown_links(repo: Path, group: str) -> None:
    """An unresolved parent and a missing wikilink baseline are both reported."""
    write_card(
        repo, CHILD, group=group, parents=["[[2026-01-02-unknown-parent]]"], baseline="[[2026-01-04-unknown-baseline]]"
    )
    errors = check_errors()
    assert "2026-01-02-unknown-parent" in errors
    assert "2026-01-04-unknown-baseline" in errors


@pytest.mark.parametrize(("folder", "group"), [("decoder", ""), ("encoder", "streaming")])
def test_duplicate_slug(repo: Path, folder: str, group: str) -> None:
    """Slugs used for links must be unique across the entire repository."""
    write_card(repo, PARENT, folder="encoder")
    write_card(repo, PARENT, folder=folder, group=group)
    errors = check_errors()
    assert "duplicate slug" in errors.lower()
    assert PARENT in errors


def series_fields(status: str) -> dict[str, str]:
    """Provide the minimum status-specific fields, including a pre-start cancellation."""
    fields = {"status": status}
    if status not in {"idea", "dropped"}:
        fields.update(linear="TEAM-12", baseline="control")
    if status not in {"idea", "running"}:
        fields["conclusion"] = "Recorded decision."
    return fields


@pytest.mark.parametrize(
    ("status", "missing"),
    [
        ("idea", "hypothesis"),
        ("running", "linear"),
        ("running", "baseline"),
        *product(("positive", "negative", "inconclusive"), ("linear", "baseline", "conclusion")),
        ("dropped", "conclusion"),
    ],
)
def test_required_fields(repo: Path, status: str, missing: str) -> None:
    """Check enforces unconditional and status-specific frontmatter requirements."""
    write_card(repo, CHILD, **{**series_fields(status), missing: None})
    assert missing in check_errors()


def test_unknown_status(repo: Path) -> None:
    """Unrecognized statuses cannot silently disappear from the generated index."""
    write_card(repo, CHILD, status="unknown")
    assert "status" in check_errors()


def test_module_mismatch(repo: Path) -> None:
    """The diagnostic identifies a module declared outside its own folder."""
    write_card(repo, CHILD, folder="encoder", module="wrong-module")
    errors = check_errors()
    assert "module" in errors.lower()
    assert "wrong-module" in errors


@pytest.mark.parametrize(("field", "date"), [("created", "2026-01-01"), ("updated", "2026-02-30")])
def test_invalid_dates(repo: Path, field: str, date: str) -> None:
    """Calendar dates must exist and creation dates must agree with the filename."""
    write_card(repo, CHILD, **{field: date})
    assert field in check_errors()


def test_deterministic_module_canvas(repo: Path) -> None:
    """Rebuilding reproduces the module graph with a navigable cross-module edge."""
    parent = write_card(repo, PARENT, status="positive", linear="TEAM-12", baseline="control", conclusion="Keep it.")
    child = write_card(repo, CHILD, folder="decoder", parents=[f"[[{PARENT}]]"])
    canvas = child.with_name("graph.canvas")
    build()
    first = canvas.read_bytes()
    canvas.unlink()
    build()
    assert canvas.read_bytes() == first
    graph = json.loads(first)
    previews = {node["id"]: node["text"] for node in graph["nodes"] if node["type"] == "text"}
    assert previews == {
        PARENT: (
            f"### [Title of {PARENT}](../../../encoder/docs/experiments/{parent.name})\n\n"
            f"**Гипотеза** — Hypothesis: {PARENT}\n\n**Итог** — Keep it."
        ),
        CHILD: f"### [Title of {CHILD}]({child.name})\n\n**Гипотеза** — Hypothesis: {CHILD}",
    }
    (edge,) = graph["edges"]
    assert (edge["fromNode"], edge["toNode"]) == (PARENT, CHILD)
    assert (edge["fromSide"], edge["toSide"]) in ROUTE_SIDES


def test_graph_membership_is_scoped_to_each_module(repo: Path) -> None:
    """Local cards include isolates, while external cards occur only as direct parents."""
    ancestor = write_card(repo, "2026-01-01-ancestor")
    external = write_card(repo, PARENT, parents=[f"[[{ancestor.stem}]]"])
    second = write_card(repo, "2026-01-04-second", parents=[f"[[{external.stem}]]"])
    unrelated = write_card(repo, "2026-01-10-unrelated")
    child = write_card(repo, CHILD, folder="decoder", parents=[f"[[{external.stem}]]", f"[[{second.stem}]]"])
    isolated = write_card(repo, "2026-01-06-isolated", folder="decoder")
    descendant = write_card(repo, "2026-01-07-descendant", folder="decoder", parents=[f"[[{child.stem}]]"])
    build()
    encoder_canvas, decoder_canvas = external.with_name("graph.canvas"), child.with_name("graph.canvas")
    assert set(repo.rglob("*.canvas")) == {encoder_canvas, decoder_canvas}
    for path, cards, edges, modules in (
        (
            encoder_canvas,
            [ancestor, external, second, unrelated],
            [(ancestor, external), (external, second)],
            {"encoder"},
        ),
        (
            decoder_canvas,
            [external, second, child, isolated, descendant],
            [(external, child), (second, child), (child, descendant)],
            {"encoder", "decoder"},
        ),
    ):
        graph = json.loads(path.read_bytes())
        assert sorted(node["id"] for node in graph["nodes"] if node["type"] == "text") == sorted(
            card.stem for card in cards
        )
        assert sorted((edge["fromNode"], edge["toNode"]) for edge in graph["edges"]) == sorted(
            (parent.stem, target.stem) for parent, target in edges
        )
        assert {node["label"] for node in graph["nodes"] if node["id"].startswith("group-")} == modules
        content = path.with_name("index.md").read_text(encoding="utf-8")
        generated = content.split(START)[1].split(END)[0]
        assert generated.strip().splitlines()[0] == GRAPH_LINK


@pytest.fixture
def branched_canvas(repo: Path) -> Path:
    """Build two external roots with branching and merging descendants in the focal module."""
    for name, parents in BRANCH_PARENTS.items():
        write_card(
            repo,
            f"2026-01-01-{name}",
            folder="decoder" if name.startswith("root-") else "encoder",
            parents=[f"[[2026-01-01-{parent}]]" for parent in parents],
            status="dropped" if name == "a-from-b" else "idea",
            conclusion="Superseded." if name == "a-from-b" else None,
        )
    build()
    return repo / "encoder/docs/experiments/graph.canvas"


def test_all_parents_flow_left_to_right(branched_canvas: Path) -> None:
    """Every parent connects to a later column using valid adaptive attachments."""
    graph = json.loads(branched_canvas.read_bytes())
    nodes = {node["id"]: node for node in graph["nodes"] if node["type"] == "text"}
    expected = sorted(
        (f"2026-01-01-{parent}", f"2026-01-01-{child}")
        for child, parents in BRANCH_PARENTS.items()
        for parent in parents
    )
    assert sorted((edge["fromNode"], edge["toNode"]) for edge in graph["edges"]) == expected
    positions = {slug: (node["x"], node["y"]) for slug, node in nodes.items()}
    for edge in graph["edges"]:
        parent, child = nodes[edge["fromNode"]], nodes[edge["toNode"]]
        sides = edge["fromSide"], edge["toSide"]
        assert sides in ROUTE_SIDES
        assert sides == choose_sides(parent["id"], child["id"], positions)
        assert parent["x"] + parent["width"] < child["x"]


def test_card_dimensions_and_spacing(branched_canvas: Path) -> None:
    """Depths use a fixed horizontal pitch, and adjacent slots leave a readable vertical gap."""
    graph = json.loads(branched_canvas.read_bytes())
    nodes = [node for node in graph["nodes"] if node["type"] == "text"]
    assert {(node["width"], node["height"]) for node in nodes} == {(520, 368)}
    depths = sorted({node["x"] for node in nodes})
    assert len(depths) == 3
    assert all(right - left == 680 for left, right in pairwise(depths))
    for depth in depths:
        rows = sorted(node["y"] for node in nodes if node["x"] == depth)
        assert all(bottom - top - 368 == 128 for top, bottom in pairwise(rows))


def sample_route(source_side: str, target_side: str, target_x: int) -> list[tuple[float, float]]:
    """Evaluate the cubic between equal-height cards independently at dense intervals."""
    anchors = {"right": (520, 184), "left": (0, 184), "top": (260, 0), "bottom": (260, 368)}
    normals = {"right": (1, 0), "left": (-1, 0), "top": (0, -1), "bottom": (0, 1)}
    x0, y0 = anchors[source_side]
    x3, y3 = anchors[target_side]
    x3 += target_x
    arm = max(48, 0.4 * hypot(x3 - x0, y3 - y0))
    x1, y1 = x0 + arm * normals[source_side][0], y0 + arm * normals[source_side][1]
    x2, y2 = x3 + arm * normals[target_side][0], y3 + arm * normals[target_side][1]
    points = []
    for step in range(1001):
        t = step / 1000
        u = 1 - t
        points.append(
            (
                u**3 * x0 + 3 * u**2 * t * x1 + 3 * u * t**2 * x2 + t**3 * x3,
                u**3 * y0 + 3 * u**2 * t * y1 + 3 * u * t**2 * y2 + t**3 * y3,
            )
        )
    return points


@pytest.mark.parametrize("obstacle_top", [160, -160], ids=["clear-above", "clear-below"])
def test_adaptive_route_clears_obstacle(obstacle_top: int) -> None:
    """A blocked straight link switches to a cubic that stays outside the obstacle."""
    positions = {"parent": (0, 0), "child": (2040, 0)}
    direct = choose_sides("parent", "child", positions)
    assert direct == ("right", "left")
    positions["obstacle"] = (1020, obstacle_top)
    sides = choose_sides("parent", "child", positions)
    assert sides in ROUTE_SIDES
    assert sides == choose_sides("parent", "child", dict(reversed(positions.items())))

    def heights_at_obstacle(ports: tuple[str, str]) -> list[float]:
        return [y for x, y in sample_route(*ports, target_x=2040) if 1020 <= x <= 1540]

    direct_heights = heights_at_obstacle(direct)
    assert any(obstacle_top < y < obstacle_top + 368 for y in direct_heights)
    heights = heights_at_obstacle(sides)
    assert heights
    assert max(heights) < obstacle_top or min(heights) > obstacle_top + 368


def test_shorter_route_wins_when_all_sides_are_clear() -> None:
    """A steep downward edge can take a shorter path between the horizontal borders."""
    positions = {"parent": (0, 0), "child": (680, 1488)}
    assert choose_sides("parent", "child", positions) == ("bottom", "top")


def test_barycentric_order_in_a_column(branched_canvas: Path) -> None:
    """A two-parent child sits between the children of the two individual parents."""
    graph = json.loads(branched_canvas.read_bytes())
    nodes = {node["id"].removeprefix("2026-01-01-"): node for node in graph["nodes"] if node["type"] == "text"}
    assert len({nodes[name]["x"] for name in ("z-from-a", "middle", "a-from-b")}) == 1
    root_order = sorted(("root-a", "root-b"), key=lambda name: nodes[name]["y"])
    child_order = sorted(("z-from-a", "middle", "a-from-b"), key=lambda name: nodes[name]["y"])
    if root_order[0] == "root-a":
        assert child_order == ["z-from-a", "middle", "a-from-b"]
    else:
        assert child_order == ["a-from-b", "middle", "z-from-a"]


def test_cards_groups_and_legend_do_not_collide(branched_canvas: Path, repo: Path) -> None:
    """Module groups enclose disjoint cards and a separate legend explains their colors."""
    graph = json.loads(branched_canvas.read_bytes())
    cards = [node for node in graph["nodes"] if node["type"] == "text"]
    all_groups = [node for node in graph["nodes"] if node["type"] == "group"]
    groups = {node["label"]: node for node in all_groups if not node["id"].startswith("legend-")}
    legend = [node for node in all_groups if node["id"].startswith("legend-")]
    assert set(groups) == {"encoder", "decoder"}
    for module, group in groups.items():
        slugs = {card.stem for card in (repo / module / "docs/experiments").glob("2026-*.md")}
        members = [node for node in cards if node["id"] in slugs]
        for axis, size in (("x", "width"), ("y", "height")):
            assert group[axis] == min(node[axis] for node in members) - 40
            assert group[axis] + group[size] == max(node[axis] + node[size] for node in members) + 40
    for first, second in [*combinations(cards, 2), *combinations(all_groups, 2), *product(legend, cards)]:
        assert (
            first["x"] + first["width"] < second["x"]
            or second["x"] + second["width"] < first["x"]
            or first["y"] + first["height"] < second["y"]
            or second["y"] + second["height"] < first["y"]
        )
    assert {node["color"] for node in legend} == {node["color"] for node in cards}
    assert {(node["width"], node["height"]) for node in legend} == {(520, 160)}
    assert {node["y"] + node["height"] for node in legend} == {min(group["y"] for group in groups.values()) - 160}
    legend_in_order = sorted(legend, key=lambda node: node["x"])
    assert all(right["x"] - left["x"] == 560 for left, right in pairwise(legend_in_order))


@pytest.mark.parametrize(
    ("status", "section", "color"),
    [
        ("idea", IDEAS, "#7048e8"),
        ("running", ACTIVE, "#1971c2"),
        ("positive", COMPLETED, "#2f9e44"),
        ("negative", COMPLETED, "#e03131"),
        ("inconclusive", COMPLETED, "#868e96"),
        ("dropped", COMPLETED, "#ced4da"),
    ],
)
def test_status_rendering(repo: Path, status: str, section: str, color: str) -> None:
    """Each status selects one index section, node color and matching legend label."""
    fields = series_fields(status)
    card = write_card(repo, CHILD, **fields)
    build()
    index = card.with_name("index.md").read_text(encoding="utf-8")
    (table,) = (block for block in index.split("## ") if CHILD in block)
    assert table.startswith(f"{section}\n")
    assert f"Hypothesis: {CHILD}" in table
    if section == COMPLETED:
        assert fields["conclusion"] in table
    graph = json.loads(card.with_name("graph.canvas").read_bytes())
    nodes = {node["id"]: node for node in graph["nodes"]}
    assert nodes[CHILD]["color"] == color
    assert nodes[f"legend-{status}"]["color"] == color
    assert nodes[f"legend-{status}"]["label"] == status


def test_legend_uses_one_labeled_group_per_class(repo: Path) -> None:
    """Repeated statuses share one colored group with a plain label."""
    for slug in (PARENT, CHILD):
        write_card(repo, slug, status="inconclusive", linear="TEAM-12", baseline="control", conclusion="Retry.")
    idea = write_card(repo, "2026-01-06-idea")
    build()
    graph = json.loads(idea.with_name("graph.canvas").read_bytes())
    legend = sorted((node for node in graph["nodes"] if node["id"].startswith("legend-")), key=lambda node: node["x"])
    assert [(node["id"], node["type"], node["label"], node["color"]) for node in legend] == [
        ("legend-inconclusive", "group", "inconclusive", "#868e96"),
        ("legend-idea", "group", "idea", "#7048e8"),
    ]


@pytest.fixture
def linked_canvas(repo: Path) -> Path:
    """Build a graph with two edges so reversing each collection changes its order."""
    write_card(repo, PARENT)
    write_card(repo, CHILD, parents=[f"[[{PARENT}]]"])
    sibling = write_card(repo, "2026-01-06-sibling", parents=[f"[[{PARENT}]]"])
    build()
    return sibling.with_name("graph.canvas")


def test_new_canvas_writes_one_compact_record_per_line(linked_canvas: Path) -> None:
    """Each record occupies one compact, tab-indented line in the generated Canvas."""
    content = linked_canvas.read_text(encoding="utf-8")
    graph = json.loads(content)
    lines = ["{", '\t"nodes":[']
    for collection in ("nodes", "edges"):
        records = [json.dumps(record, ensure_ascii=False, separators=(",", ":")) for record in graph[collection]]
        lines.extend(("\t\t" + line) for line in ",\n".join(records).splitlines())
        if collection == "nodes":
            lines.extend(["\t],", '\t"edges":['])
    lines.extend(["\t]", "}"])
    assert content == "\n".join(lines)


@pytest.mark.parametrize("indent", [None, 4], ids=["compact", "pretty"])
def test_equivalent_canvas_is_preserved(linked_canvas: Path, indent: int | None) -> None:
    """Whitespace, key order and node/edge order survive both checking and building."""
    graph = json.loads(linked_canvas.read_bytes())
    reordered = {collection: list(reversed(graph[collection])) for collection in ("edges", "nodes")}
    serialized = json.dumps(reordered, indent=indent, sort_keys=True, separators=(",", ":"))
    formatted = (serialized if indent is None else serialized + "\n").encode("utf-8")
    linked_canvas.write_bytes(formatted)
    # A timestamp in the past distinguishes a rewrite even on low-resolution filesystems.
    os.utime(linked_canvas, (1_600_000_000, 1_600_000_000))
    original_mtime = linked_canvas.stat().st_mtime_ns
    result = CliRunner().invoke(cli, ["check"], catch_exceptions=False)
    assert result.exit_code == 0, result.output
    build()
    assert linked_canvas.read_bytes() == formatted
    assert linked_canvas.stat().st_mtime_ns == original_mtime


@pytest.mark.parametrize("change", ["node_position", "node_preview", "edge_target"])
def test_edited_canvas_is_stale(linked_canvas: Path, repo: Path, change: str) -> None:
    """Editing a node or edge stales only its module graph and leaves the other graph intact."""
    other_canvas = write_card(repo, "2026-01-08-unrelated", folder="decoder").with_name("graph.canvas")
    build()
    other_graph = json.loads(other_canvas.read_bytes())
    other_graph["nodes"].reverse()
    other_bytes = json.dumps(other_graph, indent=4).encode("utf-8")
    other_canvas.write_bytes(other_bytes)
    original = linked_canvas.read_bytes()
    graph = json.loads(original)
    node = next(node for node in graph["nodes"] if node["type"] == "text")
    if change == "node_position":
        node["x"] += 1
    elif change == "node_preview":
        node["text"] += "Stale preview"
    else:
        first, second = graph["edges"]
        first["toNode"] = second["toNode"]
    edited = json.dumps(graph).encode("utf-8")
    linked_canvas.write_bytes(edited)
    errors = check_errors()
    assert linked_canvas.relative_to(repo).as_posix() in errors
    assert other_canvas.relative_to(repo).as_posix() not in errors
    assert linked_canvas.read_bytes() == edited
    build()
    assert linked_canvas.read_bytes() == original
    assert other_canvas.read_bytes() == other_bytes


def test_index_migration_and_rebuild(repo: Path) -> None:
    """Index migration and later regeneration preserve surrounding handwritten content."""
    parent = write_card(repo, PARENT, status="positive", linear="TEAM-12", baseline="control", conclusion="Adopt it.")
    write_card(repo, CHILD, status="dropped", conclusion="Superseded.")
    index = parent.with_name("index.md")
    build()
    first = index.read_text(encoding="utf-8")
    assert first.startswith(INTRO + START)
    assert first.endswith(END + ARCHIVE)
    generated = first.split(START)[1].split(END)[0]
    assert generated.strip().splitlines()[0] == GRAPH_LINK
    completed = generated.split(f"## {COMPLETED}")[1]
    assert completed.index(CHILD) < completed.index(PARENT)
    assert "Adopt it." in completed

    custom_intro = "# Edited by hand\n\n"
    manual = first.replace(INTRO, custom_intro) + "\n"
    changed = manual.replace("Adopt it.", "Outdated.").replace(GRAPH_LINK, "")
    index.write_text(changed, encoding="utf-8")
    build()
    assert index.read_text(encoding="utf-8") == manual


def test_check_fresh_and_stale_artifacts(repo: Path) -> None:
    """Check accepts a fresh build and lists every stale artifact without writing."""
    index = write_card(repo, CHILD).with_name("index.md")
    canvas = index.with_name("graph.canvas")
    other_canvas = write_card(repo, PARENT, folder="decoder").with_name("graph.canvas")
    build()
    result = CliRunner().invoke(cli, ["check"], catch_exceptions=False)
    assert result.exit_code == 0, result.output

    outdated_index = index.read_text(encoding="utf-8").replace("Hypothesis:", "Outdated:")
    index.write_text(outdated_index, encoding="utf-8")
    canvas.write_text("{}\n", encoding="utf-8")
    errors = check_errors()
    assert canvas.relative_to(repo).as_posix() in errors
    assert index.relative_to(repo).as_posix() in errors
    assert other_canvas.relative_to(repo).as_posix() not in errors
    assert canvas.read_text(encoding="utf-8") == "{}\n"
    assert index.read_text(encoding="utf-8") == outdated_index


@pytest.mark.parametrize("folder", ["encoder", ""])
def test_removing_last_card_clears_index_and_graph(repo: Path, folder: str) -> None:
    """An indexed module retains an empty graph after its last experiment is removed."""
    card = write_card(repo, CHILD, folder=folder, module=folder or "sample-project")
    index = card.with_name("index.md")
    canvas = card.with_name("graph.canvas")
    build()
    card.unlink()
    errors = check_errors()
    assert index.name in errors
    assert canvas.name in errors
    build()
    content = index.read_text(encoding="utf-8")
    assert CHILD not in content
    assert content.startswith(INTRO)
    assert content.endswith(ARCHIVE)
    assert content.split(START)[1].split(END)[0].strip().splitlines()[0] == GRAPH_LINK
    assert json.loads(canvas.read_bytes()) == {"nodes": [], "edges": []}


def test_siblings_follow_creation_dates(repo: Path) -> None:
    """Sibling cards in a shared column follow chronological order for all slugs."""
    write_card(repo, PARENT)
    later = "2026-07-28-another-trial"
    earlier = "2026-06-05-sibling"
    for slug in (later, earlier):
        write_card(repo, slug, parents=[f"[[{PARENT}]]"])
    build()
    graph = json.loads((repo / "encoder/docs/experiments/graph.canvas").read_bytes())
    nodes = {node["id"]: node for node in graph["nodes"] if node["type"] == "text"}
    assert nodes[earlier]["x"] == nodes[later]["x"]
    assert nodes[earlier]["y"] < nodes[later]["y"]


def test_root_and_module_collections_can_share_parents(repo: Path) -> None:
    """Each index stays local, and each Canvas's external parent link resolves."""
    root_card = write_card(repo, PARENT, folder="", module="sample-project")
    child = write_card(repo, CHILD, parents=[f"[[{PARENT}]]"])
    followup = write_card(repo, "2026-01-08-followup", folder="", module="sample-project", parents=[f"[[{CHILD}]]"])
    root_index = root_card.with_name("index.md")
    root_index.unlink()
    build()
    assert "# Эксперименты: sample-project" in root_index.read_text()
    assert f"]({CHILD}.md)" not in root_index.read_text()
    assert "sample-project" != repo.name
    for card, parent in ((child, root_card), (followup, child)):
        graph = json.loads(card.with_name("graph.canvas").read_bytes())
        assert {node["label"] for node in graph["nodes"] if node["id"].startswith("group-")} == {
            "encoder",
            "sample-project",
        }
        preview = next(node for node in graph["nodes"] if node["id"] == parent.stem)
        relative_link = preview["text"].splitlines()[0].split("](")[1].removesuffix(")")
        assert (card.parent / relative_link).resolve() == parent
        assert (parent.stem, card.stem) in {(edge["fromNode"], edge["toNode"]) for edge in graph["edges"]}
    assert CliRunner().invoke(cli, ["check"], catch_exceptions=False).exit_code == 0


@pytest.mark.parametrize("folder", ["", "encoder"])
def test_grouped_cards_share_index_and_canvas(repo: Path, folder: str) -> None:
    """Moving a series changes its links but preserves the collection and its edges."""
    module = folder or "sample-project"
    parent = write_card(repo, PARENT, folder, module=module)
    link = f"[[{PARENT}]]"
    child = write_card(repo, CHILD, folder, module=module, parents=[link], baseline=link)
    index = parent.with_name("index.md")
    canvas = parent.with_name("graph.canvas")
    build()
    original = index.read_bytes(), canvas.read_bytes()

    group = parent.parent / "streaming" / "long clips"
    group.mkdir(parents=True)
    nested = child.rename(group / child.name)
    assert "stale artifact" in check_errors()
    build()
    assert set(repo.rglob("index.md")) == {index}
    assert set(repo.rglob("*.canvas")) == {canvas}
    target = f"](streaming/long%20clips/{child.name})"
    assert target in index.read_text()
    graph = json.loads(canvas.read_bytes())
    previews = {node["id"]: node["text"] for node in graph["nodes"] if node["type"] == "text"}
    assert f"]({parent.name})" in previews[PARENT]
    assert target in previews[CHILD]
    assert [(edge["fromNode"], edge["toNode"]) for edge in graph["edges"]] == [(PARENT, CHILD)]
    assert CliRunner().invoke(cli, ["check"], catch_exceptions=False).exit_code == 0

    nested.rename(child)
    build()
    assert (index.read_bytes(), canvas.read_bytes()) == original


def test_links_between_sibling_groups(repo: Path) -> None:
    """A card can use a sibling group's series as both parent and baseline."""
    parent = write_card(repo, PARENT, group="offline")
    link = f"[[{PARENT}]]"
    write_card(repo, CHILD, group="streaming", parents=[link], baseline=link)
    build()
    index = parent.parents[1] / "index.md"
    assert f"](offline/{PARENT}.md)" in index.read_text()
    assert f"](streaming/{CHILD}.md)" in index.read_text()
    assert CliRunner().invoke(cli, ["check"], catch_exceptions=False).exit_code == 0


def test_disagreeing_root_module_names(repo: Path) -> None:
    """The root collection has one stable project name across checkout directories."""
    write_card(repo, PARENT, folder="", module="project-a")
    write_card(repo, CHILD, folder="", group="streaming", module="project-b")
    assert "use one module name for the project" in check_errors()
