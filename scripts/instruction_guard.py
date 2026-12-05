#!/usr/bin/env python3
"""Check who changed the agent instruction files of a shared repository.

Agent instruction files (AGENTS.md, CLAUDE.md, .cursor/, ...) are prompts that
every agent working in the repository will obey. In a repository shared with
collaborators, a change to them is a change to what your agents do. This
script lists every commit that touched them since the last approved state, and
the GitHub account that pushed or merged each one.

Usage, from a clone of the repository to check:

    python3 /path/to/instruction_guard.py OWNER/REPO \
        --approved ~/.config/agents/approved.tsv \
        [--ref BRANCH] [--trusted LOGIN]... [--extra-path PATHSPEC]... \
        [--update | --accept]

The approved file lives outside the repository, one line per repository:
"OWNER/REPO<TAB>COMMIT".

  --update  records the new commit when every change was pushed by a trusted account
  --accept  records the new commit after a human has reviewed the changes listed

Exit codes: 0 nothing to review, or every change trusted; 1 a change needs a
human review; 2 setup problem (no approved state, git or GitHub error).

Requires git and an authenticated GitHub CLI (gh). The git author name of a
commit is set by whoever made it and proves nothing; the account GitHub
recorded for the push or merge is what is checked. When a trusted account
merged commits authored elsewhere, the merge is accepted but the author is
shown, so that a human can tell what was merged.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

INSTRUCTION_PATHSPECS = [
    ":(glob)**/AGENTS.md",
    ":(glob)**/AGENT.md",
    ":(glob)**/CLAUDE.md",
    ":(glob)**/GEMINI.md",
    ":(glob).cursor/**",
    ":(glob).cursorrules",
    ":(glob).claude/**",
    ":(glob).codex/**",
    ":(glob).gemini/**",
    ":(glob).agents/**",
    ":(glob).windsurf/**",
    ":(glob).windsurfrules",
    ":(glob).clinerules",
    ":(glob).clinerules/**",
    ":(glob).mcp.json",
    ":(glob).github/copilot-instructions.md",
    ":(glob).github/instructions/**",
]
NULL_SHA = "0" * 40


class SetupError(Exception):
    pass


def run(*args: str) -> str:
    try:
        return subprocess.run(args, check=True, text=True, capture_output=True).stdout
    except FileNotFoundError as error:
        raise SetupError(f"{args[0]} not found") from error
    except subprocess.CalledProcessError as error:
        raise SetupError(f"{' '.join(args[:3])}…: {error.stderr.strip() or error}") from error


def load_approved(path: Path) -> dict[str, str]:
    approved: dict[str, str] = {}
    if path.exists():
        for line in path.read_text().splitlines():
            if line.strip() and not line.startswith("#"):
                repo, _, commit = line.partition("\t")
                approved[repo.strip()] = commit.strip()
    return approved


def save_approved(path: Path, approved: dict[str, str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(f"{repo}\t{commit}\n" for repo, commit in sorted(approved.items())))


def pushers_by_commit(repo: str, ref: str) -> dict[str, dict[str, set[str]]]:
    """Map each commit on the ref to {activity type: accounts} for the pushes or merges that introduced it."""
    raw = run("gh", "api", "--paginate", "--jq", ".[]", f"repos/{repo}/activity?ref=refs/heads/{ref}&per_page=100")
    result: dict[str, dict[str, set[str]]] = {}
    for line in raw.splitlines():
        if not line.strip():
            continue
        activity = json.loads(line)
        before, after = activity.get("before"), activity.get("after")
        login = ((activity.get("actor") or {}).get("login") or "<unknown>").lower()
        kind = activity.get("activity_type") or "push"
        if not after:
            continue
        span = [after] if not before or before == NULL_SHA else [f"{before}..{after}"]
        try:
            commits = run("git", "rev-list", *span).split()
        except SetupError:
            continue  # rewritten history or missing objects: the commit will show as unknown
        for commit in commits:
            result.setdefault(commit, {}).setdefault(kind, set()).add(login)
    return result


def changed_files(commit: str, pathspecs: list[str]) -> list[str]:
    out = run("git", "show", "-z", "--name-only", "--format=", commit, "--", *pathspecs)
    return [name for name in out.split("\0") if name.strip()]


def check(args: argparse.Namespace) -> int:
    trusted = {login.lower() for login in (args.trusted or [args.repo.split("/")[0]])}
    pathspecs = INSTRUCTION_PATHSPECS + (args.extra_path or [])
    approved = load_approved(args.approved)

    ref = args.ref or run("gh", "api", f"repos/{args.repo}", "--jq", ".default_branch").strip()
    run("git", "fetch", "--quiet", "origin", ref)
    head = run("git", "rev-parse", f"origin/{ref}").strip()

    base = approved.get(args.repo)
    if not base:
        print(f"No approved state for {args.repo}. Review the instruction files at {head[:12]}, then record it:")
        print(f"  printf '{args.repo}\\t{head}\\n' >> {args.approved}")
        return 2
    try:
        run("git", "cat-file", "-e", f"{base}^{{commit}}")
    except SetupError:
        print(f"Approved commit {base[:12]} is not in this clone: history was rewritten, or the clone is incomplete.", file=sys.stderr)
        print("Review the current instruction files by hand before recording a new approved state.", file=sys.stderr)
        return 2

    changed = run("git", "log", "--format=%H%x09%an%x09%s", f"{base}..{head}", "--", *pathspecs).splitlines()

    def record() -> None:
        approved[args.repo] = head
        save_approved(args.approved, approved)
        print(f"Approved state for {args.repo} is now {head[:12]}.")

    if not changed:
        print(f"{args.repo} ({ref}): no instruction change since {base[:12]}.")
        if (args.update or args.accept) and base != head:
            record()
        return 0

    pushers = pushers_by_commit(args.repo, ref)
    needs_review = False
    for line in changed:
        commit, author, subject = (line.split("\t", 2) + ["", ""])[:3]
        by_kind = pushers.get(commit, {})
        actors = set().union(*by_kind.values()) if by_kind else {"<unknown>"}
        trusted_change = actors <= trusted
        needs_review |= not trusted_change
        how = ", ".join(f"{kind} by {', '.join(sorted(logins))}" for kind, logins in sorted(by_kind.items())) or "pusher unknown"
        print(f"{'ok' if trusted_change else 'REVIEW':6} {commit[:12]}  {how}  (git author: {author})  {subject}")
        for name in changed_files(commit, pathspecs):
            print(f"         {name}")

    if args.accept:
        print("\nAccepted after human review.")
        record()
        return 0
    if needs_review:
        print(f"\nSome changes were pushed by accounts outside {sorted(trusted)}.")
        print(f"Keep following the approved version (git show {base[:12]}:<file>) until a human reviews them,")
        print("then run again with --accept.")
        return 1
    print(f"\nAll changes were pushed or merged by {sorted(trusted)}.")
    if args.update:
        record()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("repo", help="OWNER/REPO on GitHub")
    parser.add_argument("--approved", type=Path, required=True, help="approved-state file, kept outside the repository")
    parser.add_argument("--ref", help="branch to check (default: the repository's default branch)")
    parser.add_argument("--trusted", action="append", metavar="LOGIN", help="account allowed to change instructions; repeatable (default: the repository owner, which must be a user)")
    parser.add_argument("--extra-path", action="append", metavar="PATHSPEC", help="additional git pathspec to watch; repeatable")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--update", action="store_true", help="record the new commit when every change is trusted")
    mode.add_argument("--accept", action="store_true", help="record the new commit after a human reviewed the listed changes")
    args = parser.parse_args()
    try:
        return check(args)
    except SetupError as error:
        print(f"setup: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
