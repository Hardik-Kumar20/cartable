"""Cryptographic verification of human permission grants and human receipts.

Plain Markdown files in a repository protect against ambiguity and accidental
scope creep, not against an agent with write access to the working tree. This
module closes that gap at level 0 by checking that every commit (and working
tree change) that introduces or alters a granted permission or a human receipt
is cryptographically signed by a trusted key (SSH ``allowed_signers`` or GPG).
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

from cartable_cli.cards import (
    GRANTS,
    is_granted,
    iter_card_paths,
    iter_receipts,
    matching_cards,
    resolve_layout,
)
from cartable_cli.errors import CartableError
from cartable_cli.frontmatter import Document


@dataclass(frozen=True)
class CardGrantState:
    """Observable permission grants and human receipts in one card snapshot."""

    grants: dict[str, object]
    human_receipts: tuple[str, ...]


@dataclass(frozen=True)
class GrantViolation:
    path: str
    commit: str  # commit SHA, or "WORKTREE"
    reason: str

    def format(self) -> str:
        return f"{self.path} ({self.commit}): {self.reason}"


@dataclass(frozen=True)
class VerifiedGrantEvent:
    path: str
    commit: str
    signer: str
    changes: tuple[str, ...]


@dataclass(frozen=True)
class VerifyReport:
    verified: list[VerifiedGrantEvent]
    violations: list[GrantViolation]

    @property
    def ok(self) -> bool:
        return len(self.violations) == 0


def _git(repo_root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(
        ["git", "-C", str(repo_root), *args],
        text=True,
        capture_output=True,
    )
    if check and proc.returncode != 0:
        msg = (proc.stderr or proc.stdout).strip()
        raise CartableError(f"git {' '.join(args)} failed: {msg}")
    return proc


def _git_root(project: Path) -> Path:
    proc = _git(project, "rev-parse", "--show-toplevel", check=False)
    if proc.returncode != 0:
        raise CartableError(f"not a git repository: {project}")
    return Path(proc.stdout.strip()).resolve()


def extract_grant_state(text: str | None) -> CardGrantState:
    """Parse granted permissions and exact human receipt blocks from card text."""
    if not text:
        return CardGrantState(grants={}, human_receipts=())
    normalised = text.replace("\r\n", "\n").replace("\r", "\n")
    try:
        doc = Document.parse(normalised)
    except CartableError:
        return CardGrantState(grants={}, human_receipts=())

    grants: dict[str, object] = {}
    for name in GRANTS:
        value = doc.value(name, "permissions", default=False)
        if is_granted(value):
            grants[name] = value

    human_blocks: list[str] = []
    for receipt in iter_receipts(normalised):
        if receipt.role != "human":
            continue
        lines = doc.lines[receipt.start : receipt.end]
        while lines and lines[-1] == "":
            lines = lines[:-1]
        human_blocks.append("\n".join(lines))

    return CardGrantState(grants=grants, human_receipts=tuple(human_blocks))


def _introduced_changes(
    current: CardGrantState,
    parents: list[CardGrantState],
) -> list[str]:
    """Return descriptions of any grant or human receipt not already in a parent."""
    changes: list[str] = []
    parent_list = parents if parents else [CardGrantState(grants={}, human_receipts=())]

    for name, value in sorted(current.grants.items()):
        if not any(p.grants.get(name) == value for p in parent_list):
            changes.append(f"grant {name}={value}")

    # Count multiset of human receipts so appending a duplicate still counts.
    for block in set(current.human_receipts):
        cur_count = current.human_receipts.count(block)
        max_parent = max(p.human_receipts.count(block) for p in parent_list)
        if cur_count > max_parent:
            first_line = block.splitlines()[0] if block else "### Receipt — human"
            changes.append(f"human receipt ({first_line})")

    return changes


def _read_blob(repo_root: Path, rev: str, rel_posix: str) -> str | None:
    proc = _git(repo_root, "show", f"{rev}:{rel_posix}", check=False)
    if proc.returncode != 0:
        return None
    return proc.stdout


def _verify_commit_signature(
    repo_root: Path,
    commit: str,
    allowed_signers: Path | None,
) -> tuple[bool, str, str]:
    """Return ``(ok, signer_identity, detail)`` using ``git verify-commit``."""
    cfg_args: list[str] = []
    if allowed_signers is not None:
        cfg_args = ["-c", f"gpg.ssh.allowedSignersFile={allowed_signers}"]

    verify = _git(repo_root, *cfg_args, "verify-commit", commit, check=False)
    meta = _git(
        repo_root,
        *cfg_args,
        "log",
        "-1",
        "--format=%G?%x09%GS",
        commit,
        check=False,
    )
    code = ""
    signer = ""
    if meta.returncode == 0 and meta.stdout:
        parts = meta.stdout.rstrip("\r\n").split("\t", 1)
        code = parts[0].strip()
        signer = parts[1].strip() if len(parts) > 1 else ""

    if verify.returncode == 0 and code == "G":
        return True, signer or "verified", ""

    detail = (verify.stderr or verify.stdout).strip().splitlines()
    summary = detail[0] if detail else f"signature status={code or 'unknown'}"
    if code == "N":
        return False, "", "commit is unsigned"
    if code == "U":
        return False, signer, f"signature valid for {signer or 'key'} but not trusted ({summary})"
    return False, signer, f"signature rejected (status={code or 'none'}): {summary}"


def verify_grants(
    *,
    root: str | None = None,
    card_id: str | None = None,
    base: str | None = None,
    allowed_signers: str | None = None,
    allow_in_repo_signers: bool = False,
) -> VerifyReport:
    """Verify cryptographic signatures on all commits introducing grants or human receipts."""
    project, cartable = resolve_layout(root)
    repo_root = _git_root(project)
    cards_dir = cartable / "cards"
    if not cards_dir.is_dir():
        raise CartableError("no cartable/cards directory; run cartable init")

    signers_path: Path | None = None
    if allowed_signers is not None:
        signers_path = Path(allowed_signers).expanduser().resolve()
        if not signers_path.is_file():
            raise CartableError(f"allowed-signers file not found: {signers_path}")
        if not allow_in_repo_signers:
            try:
                signers_path.relative_to(repo_root)
            except ValueError:
                pass
            else:
                raise CartableError(
                    "refusing --allowed-signers inside the repository "
                    "(an agent with write access could add its own key); "
                    "keep the file outside the repo or pass --allow-in-repo-signers"
                )

    paths = matching_cards(cartable, card_id) if card_id else iter_card_paths(cards_dir)

    has_head = _git(repo_root, "rev-parse", "--verify", "HEAD", check=False).returncode == 0
    rev_range = f"{base}..HEAD" if base else "HEAD"
    if base:
        check_base = _git(repo_root, "rev-parse", "--verify", base, check=False)
        if check_base.returncode != 0:
            raise CartableError(f"unknown base ref: {base}")

    verified: list[VerifiedGrantEvent] = []
    violations: list[GrantViolation] = []

    for path in paths:
        try:
            rel_posix = path.resolve().relative_to(repo_root).as_posix()
        except ValueError as exc:
            raise CartableError(f"card is outside git repository: {path}") from exc

        # 1. Check git history commits touching this card.
        if has_head:
            log = _git(
                repo_root,
                "rev-list",
                "--reverse",
                rev_range,
                "--",
                rel_posix,
                check=False,
            )
            commits = [line.strip() for line in log.stdout.splitlines() if line.strip()]
            for commit in commits:
                cur_state = extract_grant_state(_read_blob(repo_root, commit, rel_posix))
                parents_raw = _git(
                    repo_root, "rev-list", "--parents", "-n", "1", commit
                ).stdout.strip().split()
                parent_shas = parents_raw[1:]
                parent_states = [
                    extract_grant_state(_read_blob(repo_root, p, rel_posix))
                    for p in parent_shas
                ]
                changes = _introduced_changes(cur_state, parent_states)
                if not changes:
                    continue
                ok, signer, reason = _verify_commit_signature(
                    repo_root, commit, signers_path
                )
                if ok:
                    verified.append(
                        VerifiedGrantEvent(
                            path=rel_posix,
                            commit=commit[:12],
                            signer=signer,
                            changes=tuple(changes),
                        )
                    )
                else:
                    violations.append(
                        GrantViolation(
                            path=rel_posix,
                            commit=commit[:12],
                            reason=f"{', '.join(changes)} — {reason}",
                        )
                    )

        # 2. Fail closed on uncommitted grant or human receipt edits in the working tree.
        disk_text = path.read_text(encoding="utf-8")
        disk_state = extract_grant_state(disk_text)
        head_state = (
            extract_grant_state(_read_blob(repo_root, "HEAD", rel_posix))
            if has_head
            else CardGrantState(grants={}, human_receipts=())
        )
        dirty_changes = _introduced_changes(disk_state, [head_state])
        if dirty_changes:
            violations.append(
                GrantViolation(
                    path=rel_posix,
                    commit="WORKTREE",
                    reason=(
                        f"{', '.join(dirty_changes)} — uncommitted change in working tree "
                        "(must be in a signed commit)"
                    ),
                )
            )

    return VerifyReport(verified=verified, violations=violations)
