"""Frontmatter edits keep comments, and the packaged template is exact."""

from __future__ import annotations

from importlib.resources import files
from pathlib import Path

from cartable_cli.cards import template_bytes
from cartable_cli.frontmatter import Document

REPO = Path(__file__).resolve().parents[2]


def test_packaged_template_matches_repository_bytes():
    packaged = files("cartable_cli").joinpath("templates/_template.md").read_bytes()
    repo = (REPO / "cartable" / "cards" / "_template.md").read_bytes()
    assert packaged == repo
    assert template_bytes() == repo


def test_example_card_and_template_round_trip():
    for relative in (
        "cartable/cards/_template.md",
        "cartable/cards/0001-rate-limit-login.md",
    ):
        original = (REPO / relative).read_text(encoding="utf-8")
        assert Document.parse(original).text() == original


def test_example_card_fields():
    text = (REPO / "cartable" / "cards" / "0001-rate-limit-login.md").read_text(encoding="utf-8")
    doc = Document.parse(text)
    assert doc.value("id") == "0001"
    assert doc.value("status") == "done"
    assert doc.value("memory") == "written: ../memory/decisions.md"
    assert doc.value("implement", "permissions") is True
    assert doc.value("merge", "permissions") == "8c41d07"
    assert doc.value("deploy", "permissions") is False
    assert doc.value("links") == []
    assert doc.scalar("permissions").is_map
    assert doc.value("orchestrator", "roles") == "Harness A, model X"


def test_setting_a_grant_preserves_the_inline_comment():
    text = (REPO / "cartable" / "cards" / "_template.md").read_text(encoding="utf-8")
    doc = Document.parse(text)
    doc.set_scalar("merge", "8c41d07", parent="permissions")
    doc.set_scalar("status", "in_progress")
    rewritten = doc.text()
    assert 'merge: "8c41d07"' in rewritten
    assert '# may be bound to a commit: "abc1234"' in rewritten
    assert "# draft | ready | in_progress | review | human_review | blocked | done" in rewritten
    assert rewritten.index("id:") < rewritten.index("status:") < rewritten.index("permissions:")
    assert rewritten.index("implement:") < rewritten.index("merge:") < rewritten.index("publish:")
