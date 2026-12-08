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


def test_duplicate_frontmatter_keys_are_rejected():
    import pytest
    from cartable_cli.errors import CartableError

    dup_top = "---\nid: \"0001\"\nstatus: draft\nstatus: done\n---\n"
    with pytest.raises(CartableError, match="duplicate frontmatter key 'status'"):
        Document.parse(dup_top)

    dup_nested = (
        "---\n"
        "id: \"0001\"\n"
        "status: draft\n"
        "permissions:\n"
        "  merge: false\n"
        "  merge: \"deadbeef\"\n"
        "---\n"
    )
    with pytest.raises(CartableError, match="duplicate frontmatter key 'permissions.merge'"):
        Document.parse(dup_nested)


def test_empty_unquoted_scalars_are_editable_while_maps_stay_maps():
    text = (
        "---\n"
        "id: \"0001\"\n"
        "status: draft\n"
        "owner:   # who drives it\n"
        "roles:\n"
        "  worker: \"\"\n"
        "permissions:\n"
        "  implement: false\n"
        "memory:\n"
        "---\n"
        "\n## Outcome\n\nOk.\n"
    )
    doc = Document.parse(text)
    assert doc.scalar("owner") is not None
    assert not doc.scalar("owner").is_map
    assert doc.value("owner") == ""
    assert doc.scalar("memory") is not None
    assert not doc.scalar("memory").is_map
    assert doc.scalar("permissions").is_map
    assert doc.scalar("roles").is_map

    doc.set_scalar("owner", "alice")
    doc.set_scalar("memory", "not needed: test")
    rewritten = doc.text()
    assert "owner: alice   # who drives it" in rewritten
    assert 'memory: "not needed: test"' in rewritten


def test_quoted_and_spaced_yaml_keys_fail_closed_while_list_items_pass():
    import pytest
    from cartable_cli.errors import CartableError

    for bad_line in (
        '  "deploy": true',
        "  'deploy': true",
        "  deploy : true",
        "  {deploy: true}",
    ):
        text = (
            "---\n"
            'id: "0001"\n'
            "status: draft\n"
            "permissions:\n"
            "  deploy: false\n"
            f"{bad_line}\n"
            "---\n"
        )
        with pytest.raises(CartableError, match="unsupported frontmatter syntax"):
            Document.parse(text)

    with_list = (
        "---\n"
        'id: "0001"\n'
        "status: draft\n"
        "links:\n"
        "  - https://example.com/pr/1\n"
        "permissions:\n"
        "  deploy: false\n"
        "---\n"
    )
    doc = Document.parse(with_list)
    assert doc.value("id") == "0001"
    assert doc.value("deploy", "permissions") is False
