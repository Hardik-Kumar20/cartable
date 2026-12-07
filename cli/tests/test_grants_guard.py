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
