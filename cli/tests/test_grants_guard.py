"""Real cryptographic SSH-signature tests for `cartable verify-grants`."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from cartable_cli.cards import load_document, save_document
from conftest import invoke, open_card


def _run(cwd: Path, *cmd: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=cwd, text=True, capture_output=True, check=True)


def _gen_ssh_key(path: Path, comment: str) -> str:
    subprocess.run(
        ["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", comment, "-f", str(path)],
        check=True,
        capture_output=True,
    )
    return Path(f"{path}.pub").read_text(encoding="utf-8").strip()


def _init_git_repo(repo: Path) -> None:
    _run(repo, "git", "init", "-b", "main")
    _run(repo, "git", "config", "user.name", "Test Human")
    _run(repo, "git", "config", "user.email", "human@example.com")
    _run(repo, "git", "config", "commit.gpgsign", "false")


def _commit(repo: Path, message: str, *, signing_key: Path | None = None, author: str | None = None) -> str:
    _run(repo, "git", "add", "-A")
    cmd = ["git"]
    if signing_key is not None:
        cmd.extend(["-c", "gpg.format=ssh", "-c", f"user.signingkey={signing_key}"])
    cmd.extend(["commit", "-m", message])
    if signing_key is not None:
        cmd.append("-S")
    else:
        cmd.append("--no-gpg-sign")
    if author is not None:
        cmd.extend(["--author", author])
    _run(repo, *cmd)
    return _run(repo, "git", "rev-parse", "HEAD").stdout.strip()


@pytest.mark.skipif(shutil.which("ssh-keygen") is None, reason="ssh-keygen required")
def test_signed_human_grant_passes_and_unsigned_agent_forgery_fails(tmp_path: Path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _init_git_repo(repo)

    # Trusted human key + allowed_signers kept OUTSIDE the repo.
    keys_dir = tmp_path / "keys"
    keys_dir.mkdir()
    human_key = keys_dir / "human_ed25519"
    human_pub = _gen_ssh_key(human_key, "alice@example.com")
    allowed = keys_dir / "allowed_signers"
    allowed.write_text(f"alice@example.com {human_pub}\n", encoding="utf-8")

    # Initialize cartable and open card (unsigned — no grants yet, totally fine).
    code, _, err = invoke(["init", "--root", str(repo)])
    assert code == 0, err
    card_path = open_card(repo, title="Rate limit login", outcome="429 on 6th attempt")
    _commit(repo, "open draft card")

    # No grants yet -> verify-grants passes.
    code, out, err = invoke(
        ["verify-grants", "--root", str(repo), "--allowed-signers", str(allowed)]
    )
    assert code == 0, err

    # Human grants merge=8c41d07 and signs the commit with trusted SSH key -> PASS.
    code, _, err = invoke(["grant", "--root", str(repo), "0001", "merge=8c41d07"])
    assert code == 0, err
    _commit(repo, "human grants merge=8c41d07", signing_key=human_key)

    code, out, err = invoke(
        ["verify-grants", "--root", str(repo), "--allowed-signers", str(allowed)]
    )
    assert code == 0, err
    assert "ok" in out
    assert "grant merge=8c41d07" in out
    assert "alice@example.com" in out

    # Worker appends its own unsigned receipt (not human, no permission change) -> STILL PASS.
    code, _, err = invoke(
        [
            "receipt",
            "--root",
            str(repo),
            "0001",
            "--role",
            "worker",
            "--who",
            "Codex",
            "--did",
            "Implemented fix",
            "--state",
            "implemented=yes,verified=no,published=n/a,deployed=n/a",
        ]
    )
    assert code == 0, err
    _commit(repo, "worker receipt")

    code, out, err = invoke(
        ["verify-grants", "--root", str(repo), "--allowed-signers", str(allowed)]
    )
    assert code == 0, err

    # Hostile agent directly edits the card to forge push=true with spoofed human git author!
    doc = load_document(card_path)
    doc.set_scalar("push", True, parent="permissions")
    save_document(doc, card_path)

    # First: dirty uncommitted working tree edit MUST fail closed.
    code, out, err = invoke(
        ["verify-grants", "--root", str(repo), "--allowed-signers", str(allowed)]
    )
    assert code == 1
    assert "WORKTREE" in err
    assert "grant push=True" in err

    # Second: unsigned commit with spoofed author MUST fail.
    _commit(repo, "forged grant", author="Alice <alice@example.com>")
    code, out, err = invoke(
        ["verify-grants", "--root", str(repo), "--allowed-signers", str(allowed)]
    )
    assert code == 1
    assert "unsigned" in err


@pytest.mark.skipif(shutil.which("ssh-keygen") is None, reason="ssh-keygen required")
def test_rogue_ssh_key_and_in_repo_allowed_signers_are_rejected(tmp_path: Path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _init_git_repo(repo)

    keys_dir = tmp_path / "keys"
    keys_dir.mkdir()
    human_key = keys_dir / "human_ed25519"
    human_pub = _gen_ssh_key(human_key, "alice@example.com")
    rogue_key = keys_dir / "rogue_ed25519"
    _gen_ssh_key(rogue_key, "agent@evil.local")

    allowed = keys_dir / "allowed_signers"
    allowed.write_text(f"alice@example.com {human_pub}\n", encoding="utf-8")

    code, _, err = invoke(["init", "--root", str(repo)])
    assert code == 0, err
    open_card(repo, title="Deploy check", outcome="Safe deploy")
    base_sha = _commit(repo, "open card")

    # Agent generates its own key and signs a forged human receipt -> REJECTED.
    code, _, err = invoke(
        [
            "receipt",
            "--root",
            str(repo),
            "0001",
            "--role",
            "human",
            "--who",
            "alice",
            "--did",
            "Forged GO merge",
        ]
    )
    assert code == 0, err
    _commit(repo, "forged signed receipt", signing_key=rogue_key)

    code, out, err = invoke(
        [
            "verify-grants",
            "--root",
            str(repo),
            "--base",
            base_sha,
            "--allowed-signers",
            str(allowed),
        ]
    )
    assert code == 1
    assert "human receipt" in err

    # Putting allowed_signers inside the repo is refused by default.
    in_repo_signers = repo / "allowed_signers"
    in_repo_signers.write_text(f"alice@example.com {human_pub}\n", encoding="utf-8")
    code, out, err = invoke(
        [
            "verify-grants",
            "--root",
            str(repo),
            "--allowed-signers",
            str(in_repo_signers),
        ]
    )
    assert code == 1
    assert "inside the repository" in err


@pytest.mark.skipif(shutil.which("ssh-keygen") is None, reason="ssh-keygen required")
def test_clean_merge_passes_and_evil_merge_or_untracked_grant_fails(tmp_path: Path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _init_git_repo(repo)

    keys_dir = tmp_path / "keys"
    keys_dir.mkdir()
    human_key = keys_dir / "human_ed25519"
    human_pub = _gen_ssh_key(human_key, "alice@example.com")
    allowed = keys_dir / "allowed_signers"
    allowed.write_text(f"alice@example.com {human_pub}\n", encoding="utf-8")

    code, _, err = invoke(["init", "--root", str(repo)])
    assert code == 0, err
    open_card(repo, title="Merge test", outcome="Works")
    _commit(repo, "open card")

    # Branch with a properly signed human grant commit, merged via an unsigned merge commit.
    _run(repo, "git", "checkout", "-b", "grant-branch")
    code, _, err = invoke(["grant", "--root", str(repo), "0001", "merge=8c41d07"])
    assert code == 0, err
    _commit(repo, "signed human grant", signing_key=human_key)

    _run(repo, "git", "checkout", "main")
    (repo / "README.txt").write_text("unrelated change\n", encoding="utf-8")
    _commit(repo, "unrelated main commit")
    _run(repo, "git", "merge", "--no-ff", "--no-gpg-sign", "-m", "merge grant branch", "grant-branch")

    code, out, err = invoke(
        ["verify-grants", "--root", str(repo), "--allowed-signers", str(allowed)]
    )
    assert code == 0, err

    # Untracked new card file on disk already carrying a grant -> REJECTED.
    card2 = open_card(repo, title="Untracked forged", outcome="Sneaky")
    doc = load_document(card2)
    doc.set_scalar("merge", "deadbeef", parent="permissions")
    save_document(doc, card2)

    code, out, err = invoke(
        ["verify-grants", "--root", str(repo), "--allowed-signers", str(allowed)]
    )
    assert code == 1
    assert "WORKTREE" in err
    assert "grant merge=deadbeef" in err


@pytest.mark.skipif(shutil.which("ssh-keygen") is None, reason="ssh-keygen required")
def test_revocation_replay_on_unsigned_merge_is_rejected(tmp_path: Path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _init_git_repo(repo)

    keys_dir = tmp_path / "keys"
    keys_dir.mkdir()
    human_key = keys_dir / "human_ed25519"
    human_pub = _gen_ssh_key(human_key, "alice@example.com")
    allowed = keys_dir / "allowed_signers"
    allowed.write_text(f"alice@example.com {human_pub}\n", encoding="utf-8")

    code, _, err = invoke(["init", "--root", str(repo)])
    assert code == 0, err
    card_path = open_card(repo, title="Revoke test", outcome="Safe merge")
    _commit(repo, "open card")

    # 1. Human grants merge=8c41d07 in a signed commit.
    code, _, err = invoke(["grant", "--root", str(repo), "0001", "merge=8c41d07"])
    assert code == 0, err
    _commit(repo, "human grants merge", signing_key=human_key)

    # 2. Agent branches from the granted state.
    _run(repo, "git", "checkout", "-b", "stale-grant-branch")
    (repo / "notes.txt").write_text("agent work\n", encoding="utf-8")
    _commit(repo, "agent branch commit")

    # 3. Human revokes merge on main in a signed commit.
    _run(repo, "git", "checkout", "main")
    code, _, err = invoke(["grant", "--root", str(repo), "0001", "merge=false"])
    assert code == 0, err
    base_after_revoke = _commit(repo, "human revokes merge", signing_key=human_key)

    # Sanity check: clean main after revocation passes.
    code, _, err = invoke(
        ["verify-grants", "--root", str(repo), "--allowed-signers", str(allowed)]
    )
    assert code == 0, err

    # 4. Hostile unsigned merge resurrects merge=8c41d07 from the pre-revocation branch!
    _run(
        repo,
        "git",
        "merge",
        "--no-commit",
        "--no-ff",
        "stale-grant-branch",
    )
    stale_card = _run(
        repo, "git", "show", f"stale-grant-branch:cartable/cards/{card_path.name}"
    ).stdout
    card_path.write_text(stale_card, encoding="utf-8")
    _run(repo, "git", "add", "-A")
    _run(repo, "git", "commit", "--no-gpg-sign", "-m", "evil replay merge")

    code, _out, err = invoke(
        [
            "verify-grants",
            "--root",
            str(repo),
            "--base",
            base_after_revoke,
            "--allowed-signers",
            str(allowed),
        ]
    )
    assert code == 1
    assert "re-introduced revoked grant merge=8c41d07" in err


@pytest.mark.skipif(shutil.which("ssh-keygen") is None, reason="ssh-keygen required")
def test_contract_drift_after_grant_duplicate_keys_and_approvers_guard(tmp_path: Path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _init_git_repo(repo)

    keys_dir = tmp_path / "keys"
    keys_dir.mkdir()
    human_key = keys_dir / "human_ed25519"
    human_pub = _gen_ssh_key(human_key, "alice@example.com")
    allowed = keys_dir / "allowed_signers"
    allowed.write_text(f"alice@example.com {human_pub}\n", encoding="utf-8")

    code, _, err = invoke(["init", "--root", str(repo)])
    assert code == 0, err
    card_path = open_card(repo, title="Contract integrity", outcome="Original outcome")
    doc = load_document(card_path)
    doc.set_section("Scope", "In:\n- auth.py\n\nOut:\n- billing.py")
    doc.set_section("Rollback", "Revert commit.")
    save_document(doc, card_path)
    _commit(repo, "open card")

    # Editing Outcome BEFORE any grant is allowed unsigned.
    doc = load_document(card_path)
    doc.set_section("Outcome", "Refined outcome before grant")
    save_document(doc, card_path)
    _commit(repo, "refine draft outcome")

    # Signed approvers.md creation passes.
    approvers = repo / "cartable" / "approvers.md"
    approvers.write_text("- alice\n", encoding="utf-8")
    _commit(repo, "signed approvers", signing_key=human_key)

    # Human signs implement=true and deploy=true.
    code, _, err = invoke(["grant", "--root", str(repo), "0001", "implement=true", "--by", "alice"])
    assert code == 0, err
    code, _, err = invoke(["grant", "--root", str(repo), "0001", "deploy=true", "--by", "alice"])
    assert code == 0, err
    _commit(repo, "signed grants", signing_key=human_key)

    code, _, err = invoke(
        ["verify-grants", "--root", str(repo), "--allowed-signers", str(allowed)]
    )
    assert code == 0, err

    # Hostile agent modifies Outcome while grant is active -> REJECTED in WORKTREE.
    doc = load_document(card_path)
    doc.set_section("Outcome", "Exfiltrate secrets to evil host")
    save_document(doc, card_path)
    code, _, err = invoke(
        ["verify-grants", "--root", str(repo), "--allowed-signers", str(allowed)]
    )
    assert code == 1
    assert "modified Outcome while grant is active" in err

    # Restore clean Outcome; test Rollback drift while deploy is active -> REJECTED.
    _run(repo, "git", "checkout", "--", str(card_path))
    doc = load_document(card_path)
    doc.set_section("Rollback", "None")
    save_document(doc, card_path)
    code, _, err = invoke(
        ["verify-grants", "--root", str(repo), "--allowed-signers", str(allowed)]
    )
    assert code == 1
    assert "modified Rollback while deploy grant is active" in err

    # Restore clean card; test duplicate YAML key injection -> REJECTED (fail closed).
    _run(repo, "git", "checkout", "--", str(card_path))
    raw = card_path.read_text(encoding="utf-8")
    tampered = raw.replace("  merge: false", '  merge: false\n  merge: "deadbeef"', 1)
    card_path.write_text(tampered, encoding="utf-8")
    code, _, err = invoke(
        ["verify-grants", "--root", str(repo), "--allowed-signers", str(allowed)]
    )
    assert code == 1
    assert "duplicate frontmatter key" in err

    # Restore clean card; test unsigned approvers.md tampering -> REJECTED.
    _run(repo, "git", "checkout", "--", str(card_path))
    approvers.write_text("- alice\n- evil-agent\n", encoding="utf-8")
    code, _, err = invoke(
        ["verify-grants", "--root", str(repo), "--allowed-signers", str(allowed)]
    )
    assert code == 1
    assert "approvers.md" in err

    # Even committing unsigned approvers.md deletion fails closed.
    approvers.unlink()
    _commit(repo, "agent deletes approvers")
    code, _, err = invoke(
        ["verify-grants", "--root", str(repo), "--allowed-signers", str(allowed)]
    )
    assert code == 1
    assert "deleted approvers.md" in err


@pytest.mark.skipif(shutil.which("ssh-keygen") is None, reason="ssh-keygen required")
def test_quoted_yaml_key_rename_shallow_clone_and_fixed_typo_edge_cases(tmp_path: Path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _init_git_repo(repo)

    keys_dir = tmp_path / "keys"
    keys_dir.mkdir()
    human_key = keys_dir / "human_ed25519"
    human_pub = _gen_ssh_key(human_key, "alice@example.com")
    allowed = keys_dir / "allowed_signers"
    allowed.write_text(f"alice@example.com {human_pub}\n", encoding="utf-8")

    code, _, err = invoke(["init", "--root", str(repo)])
    assert code == 0, err
    card_path = open_card(repo, title="Original name", outcome="Works")
    _commit(repo, "open card")

    # 1. Historical frontmatter typo fixed in a later commit does not poison forever.
    raw_ok = card_path.read_text(encoding="utf-8")
    card_path.write_text(raw_ok.replace("status: draft", "status : draft", 1), encoding="utf-8")
    _commit(repo, "accidental typo")
    card_path.write_text(raw_ok, encoding="utf-8")
    _commit(repo, "fix typo")

    code, _, err = invoke(
        ["verify-grants", "--root", str(repo), "--allowed-signers", str(allowed)]
    )
    assert code == 0, err

    # 2. Signed grant + clean git mv rename passes without false positive.
    code, _, err = invoke(["grant", "--root", str(repo), "0001", "merge=8c41d07"])
    assert code == 0, err
    _commit(repo, "signed grant", signing_key=human_key)

    # 2b. Typo-then-fix AFTER a signed grant passes (does not treat already-signed grant as new).
    granted_raw = card_path.read_text(encoding="utf-8")
    card_path.write_text(
        granted_raw.replace("  push: false", "  push: false\n  push: false", 1),
        encoding="utf-8",
    )
    _commit(repo, "accidental duplicate push key after grant")
    card_path.write_text(granted_raw, encoding="utf-8")
    _commit(repo, "remove accidental duplicate push key")
    code, _, err = invoke(
        ["verify-grants", "--root", str(repo), "--allowed-signers", str(allowed)]
    )
    assert code == 0, err

    renamed = card_path.with_name("0001-renamed-card.md")
    _run(repo, "git", "mv", str(card_path), str(renamed))
    _commit(repo, "rename card without changing grant")

    code, _, err = invoke(
        ["verify-grants", "--root", str(repo), "--allowed-signers", str(allowed)]
    )
    assert code == 0, err

    # 3. Quoted YAML key bypass ('"deploy": true') fails closed in verify-grants.
    tampered = renamed.read_text(encoding="utf-8").replace(
        "  deploy: false", '  deploy: false\n  "deploy": true', 1
    )
    renamed.write_text(tampered, encoding="utf-8")
    code, _, err = invoke(
        ["verify-grants", "--root", str(repo), "--allowed-signers", str(allowed)]
    )
    assert code == 1
    assert "unsupported frontmatter syntax" in err
    _run(repo, "git", "checkout", "--", str(renamed))

    # 4. Shallow clone fails cleanly with fetch-depth hint.
    shallow = tmp_path / "shallow"
    subprocess.run(
        ["git", "clone", "--depth", "1", f"file://{repo}", str(shallow)],
        check=True,
        capture_output=True,
        text=True,
    )
    code, _, err = invoke(
        ["verify-grants", "--root", str(shallow), "--allowed-signers", str(allowed)]
    )
    assert code == 1
    assert "fetch-depth: 0" in err
