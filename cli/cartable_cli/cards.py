"""Cards on disk: discovery, receipts, and the edits the commands share."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from importlib.resources import files
from pathlib import Path

from cartable_cli.errors import CartableError
from cartable_cli.frontmatter import Document

ROLES = ("planner", "worker", "verifier", "orchestrator", "human")
STATES = (
    "draft",
    "ready",
    "in_progress",
    "review",
    "human_review",
    "blocked",
    "done",
)
GRANTS = ("implement", "push", "merge", "deploy", "publish")
STATE_KEYS = ("implemented", "verified", "published", "deployed")
STATE_VALUES = ("yes", "no", "failed", "unknown", "n/a")

# Section 2 of the contract: who may move a card into each state.
WHO_MAY_SET = {
    "draft": set(ROLES),
    "ready": {"human", "orchestrator"},
    "in_progress": {"orchestrator"},
    "review": {"orchestrator"},
    "human_review": set(ROLES),
    "blocked": set(ROLES),
    "done": {"orchestrator"},
}

SHA_RE = re.compile(r"[0-9a-fA-F]{7,64}\Z")
_MEMORY_RE = re.compile(r"(?s)^(?:written|not needed):\s*\S.*\Z")
_SLUG_RE = re.compile(r"[^a-z0-9]+")
_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
_RECEIPT_HEAD = re.compile(
    r"^###\s+Receipt\s+[—–-]\s+"
    r"(planner|worker|verifier|orchestrator|human)\s+[—–-]\s+"
    r"(\d{4}-\d{2}-\d{2})\s*$"
)
_H2 = re.compile(r"^##\s+")

DECISIONS_MD = (
    "# Decisions\n"
    "\n"
    "Dated decisions that outlive the card that produced them. "
    "Newest first, one entry per decision, each with a link to its card.\n"
)


@dataclass
class Receipt:
    role: str
    date: str
    start: int
    end: int
    state: dict[str, str] = field(default_factory=dict)
    state_line: int | None = None
    state_errors: list[str] = field(default_factory=list)


def today() -> str:
    return date.today().isoformat()


def template_bytes() -> bytes:
    return files("cartable_cli").joinpath("templates/_template.md").read_bytes()


def one_line(value: str | None) -> str:
    """Collapse a free-text field so it cannot open a new receipt or section."""
    if value is None:
        return ""
    text = value.replace("\x00", "")
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\n", " ")
    text = text.replace("<!--", "").replace("-->", "").replace("###", "")
    return re.sub(r"\s+", " ", text).strip()


def slugify(title: str) -> str:
    slug = _SLUG_RE.sub("-", title.strip().lower()).strip("-")
    slug = re.sub(r"-{2,}", "-", slug)
    slug = slug[:60].strip("-")
    if not slug:
        raise CartableError("title must contain at least one letter or digit")
    return slug


def blank_comments(text: str) -> str:
    """Replace HTML comments with spaces, keeping newlines and line numbers."""

    def repl(match: re.Match[str]) -> str:
        return "".join("\n" if char == "\n" else " " for char in match.group(0))

    return _COMMENT_RE.sub(repl, text)


def has_content(body: str, *, structured: bool) -> bool:
    """True when a section has text outside comments and template placeholders."""
    for line in blank_comments(body).splitlines():
        text = line.strip()
        if not text:
            continue
        if structured and (
            text in {"In:", "Out:", "-", "*"}
            or re.fullmatch(r"[-*]\s+\[[ xX]\]", text)
        ):
            continue
        return True
    return False


def memory_ok(value: object) -> bool:
    return isinstance(value, str) and _MEMORY_RE.fullmatch(value) is not None


def is_granted(value: object) -> bool:
    if value is True:
        return True
    return isinstance(value, str) and SHA_RE.fullmatch(value) is not None


def grant_value_ok(value: object) -> bool:
    if isinstance(value, bool):
        return True
    return isinstance(value, str) and SHA_RE.fullmatch(value) is not None


def resolve_layout(explicit: str | None) -> tuple[Path, Path]:
    """Return ``(project_root, cartable_dir)``.

    Without ``--root``, walk upward from the working directory until a
    ``cartable/`` directory is found. ``--root`` is that project root, unless
    the path itself is already a ``cartable/`` directory (it holds ``cards/``).
    """
    if explicit:
        given = Path(explicit).expanduser().resolve()
        if given.exists() and not given.is_dir():
            raise CartableError(f"root is not a directory: {given}")
        return _layout_from(given)
    current = Path.cwd().resolve()
    for candidate in (current, *current.parents):
        nested = candidate / "cartable"
        if nested.is_dir():
            return candidate, nested
    return current, current / "cartable"


def _layout_from(given: Path) -> tuple[Path, Path]:
    nested = given / "cartable"
    # A project root may itself be named "cartable" (a clone of this
    # repository is), so the directory name alone decides nothing.
    if nested.is_dir():
        return given, nested
    if (given / "cards").is_dir():
        return given.parent, given
    return given, nested


def display_path(path: Path) -> str:
    resolved = path.resolve()
    try:
        return resolved.relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return resolved.as_posix()


def read_text(path: Path) -> str:
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise CartableError(f"cannot read {path.name}: {exc}") from exc
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise CartableError(f"{path.name} is not UTF-8") from exc
    return text.replace("\r\n", "\n").replace("\r", "\n")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp")
    temporary.write_bytes(text.encode("utf-8"))
    temporary.replace(path)


def load_document(path: Path) -> Document:
    return Document.parse(read_text(path), path)


def save_document(doc: Document, path: Path) -> None:
    write_text(path, doc.text())


def iter_card_paths(cards: Path) -> list[Path]:
    paths = [
        path
        for path in cards.glob("*.md")
        if not path.name.startswith("_") and path.is_file()
    ]

    def sort_key(path: Path) -> tuple[int, int, str]:
        match = re.match(r"^(\d+)", path.stem)
        if match:
            return (0, int(match.group(1)), path.name)
        return (1, 0, path.name)

    return sorted(paths, key=sort_key)


def next_id(cards: Path) -> str:
    highest = 0
    if cards.is_dir():
        for path in cards.glob("*.md"):
            match = re.match(r"^(\d+)-", path.name)
            if match:
                highest = max(highest, int(match.group(1)))
    return f"{highest + 1:04d}"


def find_card(cartable: Path, card_id: str) -> Path:
    if (
        not card_id
        or card_id.startswith(".")
        or "/" in card_id
        or "\\" in card_id
        or ".." in card_id
    ):
        raise CartableError(f"invalid card id: {card_id}")
    cards = cartable / "cards"
    if not cards.is_dir():
        raise CartableError("no cartable/cards directory; run cartable init")
    matches: list[Path] = []
    broken: list[str] = []
    for path in sorted(cards.glob("*.md")):
        try:
            doc = load_document(path)
        except CartableError as exc:
            broken.append(f"{path.name}: {exc}")
            continue
        front_id = doc.value("id", default="")
        stem = path.stem
        prefix = stem.split("-", 1)[0]
        if card_id in {front_id, stem, prefix, path.name}:
            matches.append(path)
    if not matches:
        detail = f"; {broken[0]}" if broken else ""
        raise CartableError(f"card not found: {card_id}{detail}")
    if len(matches) > 1:
        names = ", ".join(path.name for path in matches)
        raise CartableError(f"ambiguous card id {card_id}: {names}")
    return matches[0]


def filename_title(path: Path) -> str:
    stem = path.stem
    match = re.match(r"^\d+-(.+)$", stem)
    if match:
        return match.group(1)
    return stem


def section_info(doc: Document, name: str) -> tuple[int, str] | None:
    try:
        heading, end = doc.section_bounds(name)
    except CartableError:
        return None
    return heading, "\n".join(doc.lines[heading + 1 : end])


def iter_receipts(text: str) -> list[Receipt]:
    """Receipts outside HTML comments. The template's example is ignored."""
    lines = blank_comments(text).split("\n")
    if text.endswith("\n") and lines:
        lines = lines[:-1]
    headings: list[tuple[int, str, str]] = []
    for index, line in enumerate(lines):
        match = _RECEIPT_HEAD.match(line)
        if match:
            headings.append((index, match.group(1), match.group(2)))
    receipts: list[Receipt] = []
    for position, (start, role, day) in enumerate(headings):
        end = headings[position + 1][0] if position + 1 < len(headings) else len(lines)
        for cursor in range(start + 1, end):
            if _H2.match(lines[cursor]):
                end = cursor
                break
        state, state_line, errors = _parse_state_lines(lines, start + 1, end)
        receipts.append(
            Receipt(
                role=role,
                date=day,
                start=start,
                end=end,
                state=state,
                state_line=state_line,
                state_errors=errors,
            )
        )
    return receipts


def _parse_state_lines(
    lines: list[str], start: int, end: int
) -> tuple[dict[str, str], int | None, list[str]]:
    state: dict[str, str] = {}
    state_line: int | None = None
    errors: list[str] = []
    seen = False
    for index in range(start, end):
        match = re.match(r"^-\s+State:\s*(.*?)\s*$", lines[index])
        if match is None:
            continue
        if seen:
            errors.append("duplicate State line in receipt")
            continue
        seen = True
        state_line = index
        body = match.group(1)
        if not body.strip():
            errors.append("empty receipt State line")
            continue
        for token in body.split():
            if "=" not in token:
                errors.append(f"invalid receipt state token {token!r}")
                continue
            key, value = token.split("=", 1)
            if key not in STATE_KEYS:
                errors.append(
                    f"unknown receipt state key {key!r}; "
                    "expected implemented, verified, published, deployed"
                )
                continue
            if key in state:
                errors.append(f"duplicate receipt state key {key!r}")
                continue
            if value not in STATE_VALUES:
                errors.append(
                    f"invalid receipt state value {value!r}; "
                    "expected yes, no, failed, unknown, or n/a"
                )
                continue
            state[key] = value
    return state, state_line, errors


def verifier_yes_after_last_worker(receipts: list[Receipt]) -> bool:
    """Fail closed: a missing ``verified`` key is not ``yes``.

    The accepting verifier receipt must come after the last worker receipt.
    With no worker receipt, any later verifier receipt with ``verified=yes`` counts.
    """
    last_worker = -1
    for index, receipt in enumerate(receipts):
        if receipt.role == "worker":
            last_worker = index
    for index, receipt in enumerate(receipts):
        if index <= last_worker:
            continue
        if receipt.role == "verifier" and receipt.state.get("verified") == "yes":
            return True
    return False


def parse_state_arg(spec: str | None) -> dict[str, str]:
    """Parse ``--state``. Omitted keys default to ``unknown`` (fail closed)."""
    state = {key: "unknown" for key in STATE_KEYS}
    if spec is None or not spec.strip():
        return state
    seen: set[str] = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "=" not in part:
            raise CartableError(f"invalid state item {part!r}; expected key=value")
        key, value = (piece.strip() for piece in part.split("=", 1))
        if key not in STATE_KEYS:
            raise CartableError(
                f"unknown state key {key!r}; "
                "expected implemented, verified, published, deployed"
            )
        if key in seen:
            raise CartableError(f"duplicate state key {key!r}")
        if value not in STATE_VALUES:
            raise CartableError(
                f"invalid state value {value!r}; "
                "expected yes, no, failed, unknown, or n/a"
            )
        seen.add(key)
        state[key] = value
    return state


def render_state(state: dict[str, str]) -> str:
    return " ".join(f"{key}={state[key]}" for key in STATE_KEYS)


def render_receipt(
    *,
    role: str,
    who: str,
    base: str,
    result: str,
    did: str,
    checks: str,
    state: dict[str, str],
    unknown: str,
    limits: str,
    day: str,
) -> str:
    # Contract section 5. The em dash is the one used in the card template.
    lines = [
        f"### Receipt \u2014 {role} \u2014 {day}",
        f"- Who: {who}",
        f"- Base: {base}   Result: {result}",
        f"- Did: {did}",
        f"- Checks: {checks}",
        f"- State: {render_state(state)}",
        f"- Unknown: {unknown}",
        f"- Limits and follow-ups: {limits}",
    ]
    return "\n".join(lines)


def parse_grant(spec: str) -> tuple[str, object]:
    if "=" not in spec:
        raise CartableError("grant must be <grant>=<value>")
    name, raw = spec.split("=", 1)
    name = name.strip()
    raw = raw.strip()
    if name not in GRANTS:
        raise CartableError(
            f"unknown grant {name!r}; expected implement, push, merge, deploy, publish"
        )
    if raw == "true":
        return name, True
    if raw == "false":
        return name, False
    if SHA_RE.fullmatch(raw):
        return name, raw
    raise CartableError(
        f"invalid grant value {raw!r}; expected true, false, or a commit sha"
    )


def grant_did(name: str, value: object) -> str:
    if isinstance(value, str):
        return f"Grants `{name}` for commit {value}."
    written = "true" if value else "false"
    return f"Grants `{name}` = {written}."
