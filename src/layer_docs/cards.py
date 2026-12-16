"""Read experiment notes and validate their frontmatter without losing independent diagnostics."""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

import yaml
from pydantic import BaseModel

FRONTMATTER = re.compile(r"\A---[ \t]*\n(.*?)^---[ \t]*(?:\n|\Z)", re.MULTILINE | re.DOTALL)
HEADING = re.compile(r"^#[ \t]+(\S[^\n]*)", re.MULTILINE)
DATE_PREFIX = re.compile(r"^(\d{4}-\d{2}-\d{2})-.+")
WIKILINK = re.compile(r"\[\[([^\[\]|#/]+)\]\]")
EVALUATED_STATUSES = ("positive", "negative", "inconclusive")
FINISHED_STATUSES = (*EVALUATED_STATUSES, "dropped")
STATUSES = ("idea", "running", *FINISHED_STATUSES)
ROOT_EXPERIMENTS = Path("docs/experiments")


def experiment_root(path: Path) -> Path:
    """Return the shared artifact directory for a repository-relative card path."""
    if path.is_relative_to(ROOT_EXPERIMENTS):
        return ROOT_EXPERIMENTS
    return Path(path.parts[0]) / ROOT_EXPERIMENTS


class Card(BaseModel):
    """Fields used by the graph and index renderers, including the repository-relative source path."""

    path: Path
    module: str
    heading: str
    status: str
    hypothesis: str
    conclusion: str
    parents: list[str]
    baseline: str

    @property
    def slug(self) -> str:
        """Return the repository-wide identifier used in wikilinks."""
        return self.path.stem


class FrontmatterLoader(yaml.SafeLoader):
    """Keep the original ISO date spelling for field-level validation."""

    @classmethod
    def read(cls, source: str) -> object:
        """Parse one YAML document and release the parser state."""
        loader = cls(source)
        try:
            return loader.get_single_data()
        finally:
            loader.dispose()


FrontmatterLoader.add_constructor("tag:yaml.org,2002:timestamp", yaml.SafeLoader.construct_scalar)


def scalar(meta: dict[str, object], field: str) -> str:
    """Return a trimmed string or an empty value for absent or invalid text."""
    value = meta.get(field)
    return value.strip() if isinstance(value, str) else ""


def check_dates(meta: dict[str, object], path: Path) -> list[str]:
    """Check both calendar dates and the immutable date prefix in the filename."""
    issues = []
    for field in ("created", "updated"):
        value = meta.get(field)
        try:
            parsed = date.fromisoformat(value) if isinstance(value, str) else None
        except ValueError:
            parsed = None
        if parsed is None or parsed.isoformat() != value:
            issues.append(f"{field} must be a date in YYYY-MM-DD format")
    prefix = DATE_PREFIX.match(path.stem)
    if not prefix or prefix[1] != scalar(meta, "created"):
        issues.append("filename date must match created")
    return issues


def check_metadata(meta: dict[str, object], path: Path) -> list[str]:
    """Collect all schema violations, including requirements conditional on status."""
    issues = check_dates(meta, path)
    if scalar(meta, "type") != "experiment":
        issues.append("type must be experiment")
    if not scalar(meta, "module"):
        issues.append("module must be a nonempty project or module name")
    elif experiment_root(path) != ROOT_EXPERIMENTS and meta["module"] != path.parts[0]:
        issues.append(f"module {meta.get('module')!r} must match its directory ({path.parts[0]})")
    owners = meta.get("owners")
    if not isinstance(owners, list) or not owners or not all(isinstance(item, str) and item.strip() for item in owners):
        issues.append("owners must be a nonempty list of logins")
    status = scalar(meta, "status")
    if status not in STATUSES:
        issues.append(f"status must be one of {', '.join(STATUSES)}")
    if not scalar(meta, "hypothesis"):
        issues.append("hypothesis must be nonempty text")
    if status in FINISHED_STATUSES and not scalar(meta, "conclusion"):
        issues.append(f"conclusion must be nonempty text for {status}")
    # A proposal can be dropped before work begins.
    started = status == "running" or status in EVALUATED_STATUSES
    if started and not scalar(meta, "linear"):
        issues.append(f"linear must be a ticket ID for {status}")
    baseline = scalar(meta, "baseline")
    needs_baseline = started or meta.get("baseline") is not None
    has_brackets = "[" in baseline or "]" in baseline
    if needs_baseline and (not baseline or (has_brackets and not WIKILINK.fullmatch(baseline))):
        issues.append("baseline must be a config name or a [[slug]] wikilink")
    return issues


def parent_slugs(value: object, issues: list[str]) -> list[str]:
    """Normalize parent wikilinks and report malformed entries in the same list."""
    if value is None:
        return []
    if not isinstance(value, list):
        issues.append("parents must be a list of [[slug]] wikilinks")
        return []
    parents: list[str] = []
    for item in value:
        match = WIKILINK.fullmatch(item) if isinstance(item, str) else None
        if not match:
            issues.append(f"invalid parents entry {item!r}, expected [[slug]]")
        elif match[1] in parents:
            issues.append(f"duplicate parent {match[1]}")
        else:
            parents.append(match[1])
    return parents


def parse_card(path: Path, source: str) -> tuple[Card | None, list[str]]:
    """Read the leading YAML mapping and the note's H1 independently of its body."""
    front = FRONTMATTER.match(source)
    if not front:
        return None, ["expected a YAML frontmatter block between --- lines"]
    try:
        meta = FrontmatterLoader.read(front[1])
    except (ValueError, yaml.YAMLError) as exc:
        return None, [f"invalid YAML frontmatter: {exc}"]
    if not isinstance(meta, dict):
        return None, ["frontmatter must be a mapping"]
    issues = check_metadata(meta, path)
    heading = HEADING.search(source, front.end())
    if not heading:
        issues.append("missing H1 heading")
    card = Card(
        path=path,
        module=scalar(meta, "module"),
        heading=heading[1].strip() if heading else "",
        status=scalar(meta, "status"),
        hypothesis=scalar(meta, "hypothesis"),
        conclusion=scalar(meta, "conclusion"),
        baseline=scalar(meta, "baseline"),
        parents=parent_slugs(meta.get("parents"), issues),
    )
    return card, issues


def experiment_directories(root: Path) -> list[Path]:
    """Return each existing root or module experiment directory exactly once."""
    candidates = [root / ROOT_EXPERIMENTS, *sorted(root.glob("*/docs/experiments"))]
    return [path for path in candidates if path.is_dir()]


def load_cards(root: Path = Path()) -> tuple[list[Card], list[str]]:
    """Discover all dated module cards and collect path-qualified diagnostics."""
    cards: list[Card] = []
    issues: list[str] = []
    seen: dict[str, Path] = {}
    paths = (path for directory in experiment_directories(root) for path in directory.rglob("*.md"))
    for path in sorted(paths):
        # A card is named after its creation date; index.md and any other note is not one.
        if not DATE_PREFIX.match(path.stem):
            continue
        relative = path.relative_to(root)
        if path.stem in seen:
            issues.append(f"{relative}: duplicate slug {path.stem}, also used by {seen[path.stem]}")
        seen[path.stem] = relative
        try:
            card, errors = parse_card(relative, path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError) as exc:
            issues.append(f"{relative}: {exc}")
            continue
        issues.extend(f"{relative}: {error}" for error in errors)
        if card is not None:
            cards.append(card)
    project_names = {card.module for card in cards if experiment_root(card.path) == ROOT_EXPERIMENTS and card.module}
    if len(project_names) > 1:
        issues.append(f"{ROOT_EXPERIMENTS}: use one module name for the project, found {sorted(project_names)}")
    return cards, issues
