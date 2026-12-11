"""Check that the two client adapters deliver the same editorial instructions."""

from __future__ import annotations

import tomllib
from pathlib import Path

import yaml


def test_editor_instructions_match() -> None:
    root = Path(__file__).resolve().parents[1]
    codex = tomllib.loads((root / ".codex/agents/scientific_editor.toml").read_text(encoding="utf-8"))
    claude = (root / "agents/scientific-editor.md").read_text(encoding="utf-8")
    _, frontmatter, instructions = claude.split("---\n", maxsplit=2)
    assert yaml.safe_load(frontmatter)["description"] == codex["description"]
    assert instructions.strip() == codex["developer_instructions"].strip()
