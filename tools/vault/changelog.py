from __future__ import annotations

import difflib
import re
import subprocess
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Protocol

import frontmatter

from vault.discover import is_excluded, load_rules

CHANGELOG_REL = "changelog/CHANGELOG.md"
_ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_CHANGELOG_HEADING = re.compile(r"^## Changelog\s*$", re.M)
_H2 = re.compile(r"^## (.+?)\s*$", re.M)
_ID_PREFIX = re.compile(r"^[a-z][a-z0-9-]*/\S+$")
_TRAILING_SHA = re.compile(r" `[0-9a-f]{7,}`$")
_BULLET_LINE = re.compile(r"^- (\d{4}-\d{2}-\d{2}) — (.+)$")
_TRACKED_FIELDS = (
    "subject",
    "use",
    "enforcement",
    "sides",
    "authority",
    "status",
    "title",
    "from",
    "to",
    "edge-type",
    "instrument",
    "provisions",
    "related",
    "sources",
)
_FIELD_LABELS = {"edge-type": "edge type"}


class GitError(Exception):
    """A git command failed while reading or stamping changelog lines."""


class Summarizer(Protocol):
    """Turns a diff into changelog sentences.

    A later model can implement this and replace ``HeuristicSummarizer``.
    The hook, the bullet format, and stamp stay the same.
    """

    def note_change(self, change: NoteChange) -> str | None:
        """One note bullet, or None when the note itself should not gain a line."""

    def vault_batch(self, changes: list[NoteChange]) -> str:
        """One vault-table sentence for the whole staged batch."""


@dataclass(frozen=True)
class NoteChange:
    path: str
    status: str  # A, M, D, R
    old_text: str
    new_text: str
    renamed_from: str | None = None


@dataclass
class HookResult:
    changed: bool
    messages: list[str]
    paths: list[str]


@dataclass(frozen=True)
class FileEdit:
    relative: str
    before: str
    after: str


@dataclass
class StampResult:
    edits: list[FileEdit]
    head: str | None


def _git(root: Path, *args: str) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        ["git", "-c", "core.quotepath=false", *args],
        cwd=root,
        capture_output=True,
    )


def _git_text(root: Path, *args: str) -> str:
    result = _git(root, *args)
    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise GitError(detail or f"git {' '.join(args)} failed")
    return result.stdout.decode("utf-8", errors="replace")


def _git_ok(root: Path, *args: str) -> bool:
    return _git(root, *args).returncode == 0


def _show(root: Path, spec: str) -> str:
    """Blob text for a git object spec, or an empty string when it is absent."""
    result = _git(root, "show", spec)
    if result.returncode != 0:
        return ""
    try:
        return result.stdout.decode("utf-8")
    except UnicodeDecodeError:
        return ""


def _has_head(root: Path) -> bool:
    return _git_ok(root, "rev-parse", "--verify", "HEAD")


def _split_note(text: str) -> tuple[dict, str]:
    if not text or not text.lstrip().startswith("---"):
        return {}, text or ""
    try:
        post = frontmatter.loads(text)
    except Exception:
        return {}, text
    meta = dict(post.metadata) if post.metadata else {}
    return meta, post.content or ""


def _strip_changelog(body: str) -> str:
    match = _CHANGELOG_HEADING.search(body)
    if not match:
        return body.rstrip()
    rest = body[match.end() :]
    nxt = re.search(r"^## ", rest, re.M)
    if nxt:
        kept = body[: match.start()] + rest[nxt.start() :]
    else:
        kept = body[: match.start()]
    return kept.rstrip()


def _freeze(value: object) -> object:
    if isinstance(value, dict):
        return tuple(sorted((str(key), _freeze(item)) for key, item in value.items()))
    if isinstance(value, (list, tuple)):
        return tuple(_freeze(item) for item in value)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return value


def _meaningful(text: str) -> object:
    meta, body = _split_note(text)
    meta.pop("last-updated", None)
    return (_freeze(meta), _strip_changelog(body))


def _label(key: str) -> str:
    return _FIELD_LABELS.get(key, key)


def _join_and(items: list[str]) -> str:
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f"{items[0]} and {items[1]}"
    return ", ".join(items[:-1]) + f", and {items[-1]}"


def _as_list(value: object) -> list[object]:
    if value is None or value == "":
        return []
    if isinstance(value, list):
        return [item for item in value if item not in (None, "")]
    return [value]


def _strip_id(value: object) -> str:
    text = str(value).strip()
    if _ID_PREFIX.fullmatch(text):
        return text.split("/", 1)[1]
    return text


def _display(value: object) -> str:
    items = [_strip_id(item) for item in _as_list(value)]
    if len(items) > 4:
        hidden = len(items) - 3
        items = items[:3] + [f"{hidden} more"]
    return _join_and(items)


def _field_sentence(old_text: str, new_text: str) -> str:
    old_meta, _ = _split_note(old_text)
    new_meta, _ = _split_note(new_text)
    old_meta.pop("last-updated", None)
    new_meta.pop("last-updated", None)
    extra_keys = (set(old_meta) | set(new_meta)) - set(_TRACKED_FIELDS)
    keys = list(_TRACKED_FIELDS) + sorted(extra_keys)
    sets: list[str] = []
    others: list[str] = []
    untracked: list[str] = []
    seen: set[str] = set()
    for key in keys:
        if key in seen:
            continue
        seen.add(key)
        if _freeze(old_meta.get(key)) == _freeze(new_meta.get(key)):
            continue
        if key not in _TRACKED_FIELDS:
            untracked.append(key)
            continue
        old_shown = _display(old_meta.get(key))
        new_shown = _display(new_meta.get(key))
        if not old_shown and not new_shown:
            continue
        label = _label(key)
        if not old_shown and new_shown:
            sets.append(f"{label} to {new_shown}")
        elif old_shown and not new_shown:
            others.append(f"Cleared {label}.")
        else:
            others.append(f"Changed {label} from {old_shown} to {new_shown}.")
    parts: list[str] = []
    if sets:
        parts.append("Set " + _join_and(sets) + ".")
    parts.extend(others)
    if untracked:
        parts.append("Updated " + _join_and(untracked) + ".")
    return " ".join(parts)


def _sections(body: str) -> list[tuple[str, str]]:
    matches = list(_H2.finditer(body))
    if not matches:
        return [("", body.strip())]
    sections: list[tuple[str, str]] = []
    if matches[0].start() > 0:
        sections.append(("", body[: matches[0].start()].strip()))
    for index, match in enumerate(matches):
        heading = match.group(1).strip()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
        if heading == "Changelog":
            continue
        sections.append((heading, body[match.end() : end].strip()))
    return sections


def _body_sentence(old_text: str, new_text: str) -> str:
    _, old_body = _split_note(old_text)
    _, new_body = _split_note(new_text)
    old_sections = _sections(_strip_changelog(old_body))
    new_sections = _sections(_strip_changelog(new_body))
    old_named = {name: text for name, text in old_sections if name}
    changed: list[str] = []
    seen: set[str] = set()
    for name, text in new_sections:
        if not name or name in seen:
            continue
        if name not in old_named or old_named[name] != text:
            changed.append(name)
            seen.add(name)
    for name, _text in old_sections:
        if name and name not in seen and name not in {item[0] for item in new_sections}:
            changed.append(name)
            seen.add(name)
    if changed:
        return "Updated " + _join_and(changed) + "."
    old_preamble = next((text for name, text in old_sections if not name), "")
    new_preamble = next((text for name, text in new_sections if not name), "")
    if old_preamble != new_preamble:
        return "Updated the body."
    return ""


def _note_name(change: NoteChange) -> str:
    source = change.old_text if change.status == "D" else change.new_text or change.old_text
    meta, _ = _split_note(source)
    title = meta.get("title")
    if title is not None and str(title).strip():
        return " ".join(str(title).strip().lower().split())
    return Path(change.path).stem.replace("-", " ").lower()


def _join_notes(names: list[str]) -> str:
    if len(names) == 1:
        return f"the {names[0]} note"
    if len(names) == 2:
        return f"the {names[0]} and {names[1]} notes"
    return f"the {names[0]} note and {len(names) - 1} other notes"


class HeuristicSummarizer:
    """Factual sentences from frontmatter fields, headings, and path changes."""

    def note_change(self, change: NoteChange) -> str | None:
        if change.status == "D":
            return None
        if change.status == "A":
            return "Created the note."
        parts: list[str] = []
        same = _meaningful(change.old_text) == _meaningful(change.new_text)
        if change.renamed_from:
            parts.append(f"Moved from {change.renamed_from}.")
        if not same:
            field_sentence = _field_sentence(change.old_text, change.new_text)
            body_sentence = _body_sentence(change.old_text, change.new_text)
            if field_sentence:
                parts.append(field_sentence)
            if body_sentence:
                parts.append(body_sentence)
        if not parts:
            return None
        return " ".join(parts).replace("|", "/")

    def vault_batch(self, changes: list[NoteChange]) -> str:
        added: list[str] = []
        moved: list[str] = []
        updated: list[str] = []
        removed: list[str] = []
        for change in changes:
            name = _note_name(change)
            if change.status == "A":
                added.append(name)
                continue
            if change.status == "D":
                removed.append(name)
                continue
            move = (
                f"Moved from {change.renamed_from}."
                if change.renamed_from
                else None
            )
            if move is not None and self.note_change(change) == move:
                moved.append(name)
            else:
                updated.append(name)
        sentences: list[str] = []
        if added:
            sentences.append(f"Added {_join_notes(added)}.")
        if moved:
            sentences.append(f"Moved {_join_notes(moved)}.")
        if updated:
            sentences.append(f"Updated {_join_notes(updated)}.")
        if removed:
            sentences.append(f"Removed {_join_notes(removed)}.")
        return " ".join(sentences).replace("|", "/")


def parse_bullet(line: str) -> tuple[str, str] | None:
    match = _BULLET_LINE.fullmatch(line.strip())
    if not match:
        return None
    sentence = _TRAILING_SHA.sub("", match.group(2)).rstrip()
    return match.group(1), sentence


def count_bullets(text: str, day: str, sentence: str) -> int:
    found = 0
    for line in text.splitlines():
        parsed = parse_bullet(line)
        if parsed == (day, sentence):
            found += 1
    return found


def insert_note_bullet(text: str, day: str, sentence: str) -> str:
    """Insert one newest-first bullet, creating ``## Changelog`` when needed."""
    sentence = sentence.replace("|", "/")
    bullet = f"- {day} — {sentence}"
    match = _CHANGELOG_HEADING.search(text)
    if match is None:
        block = f"## Changelog\n\n{bullet}\n"
        if not text:
            return block
        if text.endswith("\n\n"):
            return text + block
        if text.endswith("\n"):
            return text + "\n" + block
        return text + "\n\n" + block
    rest = text[match.end() :]
    if rest.startswith("\n"):
        rest = rest[1:]
    rest = rest.lstrip("\n")
    tail = rest if not rest or rest.startswith("- ") else "\n" + rest
    prefix = text[: match.start()]
    updated = f"{prefix}## Changelog\n\n{bullet}\n{tail}"
    if not updated.endswith("\n"):
        updated += "\n"
    return updated


def parse_summary_row(line: str) -> tuple[str, str] | None:
    stripped = line.strip()
    if not stripped.startswith("|"):
        return None
    cells = [cell.strip() for cell in stripped.strip("|").split("|")]
    if len(cells) < 2 or not _ISO_DATE.fullmatch(cells[0]):
        return None
    if cells[0].lower() == "date":
        return None
    summary = _TRAILING_SHA.sub("", cells[1]).rstrip()
    return cells[0], summary


def count_rows(text: str, day: str, summary: str) -> int:
    found = 0
    for line in text.splitlines():
        parsed = parse_summary_row(line)
        if parsed == (day, summary):
            found += 1
    return found


def _has_date_table(text: str) -> bool:
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [cell.strip().lower() for cell in stripped.strip("|").split("|")]
        if cells and cells[0] == "date" and len(cells) > 1 and cells[1] == "summary":
            return True
    return False


def append_vault_row(text: str, day: str, summary: str) -> str:
    """Append one table row, adding the Date / Summary header when missing."""
    summary = summary.replace("|", "/")
    row = f"| {day} | {summary} |"
    if not text.strip():
        return (
            "# Changelog (knowledge base)\n\n"
            "| Date | Summary |\n"
            "|------|---------|\n"
            f"{row}\n"
        )
    if not _has_date_table(text):
        if not text.endswith("\n"):
            text += "\n"
        if not text.endswith("\n\n"):
            text += "\n"
        text += "| Date | Summary |\n|------|---------|\n"
    elif not text.endswith("\n"):
        text += "\n"
    return text + row + "\n"


def _record_state(index_text: str, head_text: str, work_text: str, count) -> str:
    """Whether this commit still needs the line written or only staged.

    A later commit may repeat the same sentence. That is a new row. A retry of
    this commit is not: the index already has more copies than HEAD.
    """
    head_count = count(head_text)
    if count(index_text) > head_count:
        return "ok"
    if count(work_text) > head_count:
        return "stage"
    return "write"


def _status_row(line: str) -> tuple[str, str, str | None] | None:
    parts = line.split("\t")
    if not parts:
        return None
    code = parts[0]
    if code.startswith("R") and len(parts) == 3:
        return "R", parts[2], parts[1]
    if code.startswith("C") and len(parts) == 3:
        return "A", parts[2], None
    if len(parts) != 2:
        return None
    status = code[0]
    if status == "T":
        status = "M"
    if status not in {"A", "M", "D"}:
        return None
    return status, parts[1], None


def _staged_changes(root: Path) -> list[NoteChange]:
    rules = load_rules()
    raw = _git_text(root, "diff", "--cached", "--name-status", "-M")
    changes: list[NoteChange] = []
    for line in raw.splitlines():
        parsed = _status_row(line)
        if parsed is None:
            continue
        status, path, renamed_from = parsed
        if not path.endswith(".md") or path == CHANGELOG_REL or is_excluded(path, rules):
            continue
        old_spec = f"HEAD:{renamed_from or path}"
        old_text = _show(root, old_spec) if status != "A" else ""
        new_text = "" if status == "D" else _show(root, f":{path}")
        change = NoteChange(
            path=path,
            status=status,
            old_text=old_text,
            new_text=new_text,
            renamed_from=renamed_from,
        )
        same = _meaningful(old_text) == _meaningful(new_text)
        if status == "M" and same:
            continue
        changes.append(change)
    return changes


def _ensure_bullet(
    root: Path, change: NoteChange, day: str, sentence: str
) -> tuple[bool, bool]:
    path = root / change.path
    head = _show(root, f"HEAD:{change.path}")
    index = _show(root, f":{change.path}")
    if path.is_file():
        work = path.read_text(encoding="utf-8")
    elif change.status == "A":
        work = change.new_text
    else:
        return False, False
    state = _record_state(
        index,
        head,
        work,
        lambda text: count_bullets(text, day, sentence),
    )
    if state == "ok":
        return False, False
    if state == "write":
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(insert_note_bullet(work, day, sentence), encoding="utf-8")
        return True, True
    return False, True


def _ensure_row(root: Path, day: str, summary: str) -> tuple[bool, bool]:
    path = root / CHANGELOG_REL
    head = _show(root, f"HEAD:{CHANGELOG_REL}")
    index = _show(root, f":{CHANGELOG_REL}")
    work = path.read_text(encoding="utf-8") if path.is_file() else ""
    state = _record_state(
        index,
        head,
        work,
        lambda text: count_rows(text, day, summary),
    )
    if state == "ok":
        return False, False
    if state == "write":
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(append_vault_row(work, day, summary), encoding="utf-8")
        return True, True
    return False, True


def run_hook(
    root: Path,
    *,
    today: date | None = None,
    summarizer: Summarizer | None = None,
) -> HookResult:
    """Write factual note bullets and one vault row for the staged diff.

    ``paths`` are the files whose new lines are not in the index yet. The
    pre-commit command stages those paths so the commit can continue.
    """
    root = root.resolve()
    day = (today or date.today()).isoformat()
    writer = summarizer or HeuristicSummarizer()
    messages: list[str] = []
    paths: list[str] = []
    kept: list[NoteChange] = []
    for change in _staged_changes(root):
        sentence = writer.note_change(change)
        if change.status == "D":
            kept.append(change)
            continue
        if not sentence:
            continue
        kept.append(change)
        _wrote, needs_stage = _ensure_bullet(root, change, day, sentence)
        if needs_stage:
            messages.append(f"{change.path}: {sentence}")
            paths.append(change.path)
    summary = writer.vault_batch(kept) if kept else ""
    if summary:
        _wrote, needs_stage = _ensure_row(root, day, summary)
        if needs_stage:
            messages.append(f"{CHANGELOG_REL}: {summary}")
            paths.append(CHANGELOG_REL)
    return HookResult(changed=bool(paths), messages=messages, paths=paths)


def stage_hook_paths(root: Path, paths: list[str]) -> None:
    """Stage changelog lines the hook just wrote."""
    if not paths:
        return
    _git_text(root.resolve(), "add", "--", *paths)


def added_lines_by_file(patch: str) -> dict[str, list[str]]:
    """Map each file in a unified diff to the lines that commit added."""
    found: dict[str, list[str]] = {}
    current: str | None = None
    for line in patch.splitlines():
        if line.startswith("diff --git "):
            current = None
            continue
        if line.startswith("+++ "):
            name = line[4:]
            if name.startswith("b/"):
                current = name[2:]
            elif name == "/dev/null":
                current = None
            else:
                current = name
            continue
        if current and line.startswith("+") and not line.startswith("+++"):
            found.setdefault(current, []).append(line[1:])
    return found


def stamp_added_line(line: str, sha: str) -> str | None:
    """Return the line with a short SHA, or None when it is not a changelog line."""
    cleaned = line.rstrip()
    if re.fullmatch(r"- \d{4}-\d{2}-\d{2} — .+", cleaned):
        if _TRAILING_SHA.search(cleaned):
            return None
        return f"{cleaned} `{sha}`"
    match = re.fullmatch(r"(\| \d{4}-\d{2}-\d{2} \| )(.+)( \|)", cleaned)
    if match and not _TRAILING_SHA.search(match.group(2).rstrip()):
        summary = match.group(2).rstrip()
        return f"{match.group(1)}{summary} `{sha}` |"
    return None


def _changelog_span(text: str) -> tuple[int, int] | None:
    """Start and end offsets of the ``## Changelog`` body, if that heading exists."""
    match = _CHANGELOG_HEADING.search(text)
    if not match:
        return None
    start = match.end()
    rest = text[start:]
    nxt = re.search(r"^## ", rest, re.M)
    end = start + nxt.start() if nxt else len(text)
    return start, end


def _changelog_lines(text: str) -> set[str]:
    span = _changelog_span(text)
    if span is None:
        return set()
    return {line.rstrip() for line in text[span[0] : span[1]].splitlines()}


def _replace_line_once(text: str, old: str, new: str) -> str:
    lines = text.splitlines(keepends=True)
    for index, line in enumerate(lines):
        if line.rstrip("\r\n") == old:
            ending = "\n" if line.endswith("\n") else ""
            if line.endswith("\r\n"):
                ending = "\r\n"
            lines[index] = new + ending
            return "".join(lines)
    return text


def _replace_changelog_line_once(text: str, old: str, new: str) -> str:
    """Replace one line inside ``## Changelog``. Other dated bullets stay put."""
    span = _changelog_span(text)
    if span is None:
        return text
    start, end = span
    section = text[start:end]
    replaced = _replace_line_once(section, old, new)
    if replaced == section:
        return text
    return text[:start] + replaced + text[end:]


def _stampable(path: str, rules: dict) -> bool:
    """Note files only. The vault changelog and its own edits are not stamped."""
    if path == CHANGELOG_REL or not path.endswith(".md"):
        return False
    return not is_excluded(path, rules)


def _parent_sha(root: Path, sha: str) -> str | None:
    result = _git(root, "rev-parse", "--verify", f"{sha}^")
    if result.returncode != 0:
        return None
    return result.stdout.decode("utf-8", errors="replace").strip()


def _changed_outside_changelog(root: Path, sha: str, path: str) -> bool:
    """True when the commit changed the note aside from ``## Changelog``."""
    parent = _parent_sha(root, sha)
    new = _show(root, f"{sha}:{path}")
    old = _show(root, f"{parent}:{path}") if parent else ""
    return _meaningful(old) != _meaningful(new)


def _commit_patch(root: Path, sha: str) -> str:
    parents = _git(root, "rev-parse", "--verify", f"{sha}^")
    if parents.returncode != 0:
        return _git_text(root, "diff-tree", "--root", "-r", "-M", "-U0", "--format=", sha)
    parent = parents.stdout.decode("utf-8", errors="replace").strip()
    return _git_text(root, "diff", "-M", "-U0", parent, sha)


def _commits_to_stamp(root: Path, watermark: str | None) -> list[str]:
    if not _has_head(root):
        return []
    if watermark:
        listing = _git_text(root, "log", "--reverse", "--format=%H", f"{watermark}..HEAD")
    else:
        listing = _git_text(root, "log", "--reverse", "--format=%H", "HEAD")
    return [line for line in listing.splitlines() if line]


def plan_stamp(root: Path) -> StampResult:
    """Pair note bullets with the commit that changed the note. Does not write.

    A commit that only edits ``## Changelog`` or ``changelog/CHANGELOG.md`` is
    skipped. Those edits are not a new note change. Only bullets under
    ``## Changelog`` are stamped. Other dated lines, such as provision
    Amendments, use the same shape and are left alone.
    """
    root = root.resolve()
    if not _has_head(root):
        return StampResult(edits=[], head=None)
    head = _git_text(root, "rev-parse", "HEAD").strip()
    mark_path = root / ".vault" / "changelog-stamp"
    watermark = mark_path.read_text(encoding="utf-8").strip() if mark_path.is_file() else None
    rules = load_rules()
    pending: dict[str, str] = {}
    originals: dict[str, str] = {}
    for sha in _commits_to_stamp(root, watermark):
        short = _git_text(root, "rev-parse", "--short=7", sha).strip()
        for path, lines in added_lines_by_file(_commit_patch(root, sha)).items():
            if not _stampable(path, rules) or not _changed_outside_changelog(root, sha, path):
                continue
            logged = _changelog_lines(_show(root, f"{sha}:{path}"))
            for line in lines:
                if line.rstrip() not in logged:
                    continue
                stamped = stamp_added_line(line, short)
                if stamped is None:
                    continue
                if path not in pending:
                    file_path = root / path
                    if not file_path.is_file():
                        continue
                    originals[path] = file_path.read_text(encoding="utf-8")
                    pending[path] = originals[path]
                updated = _replace_changelog_line_once(pending[path], line, stamped)
                if updated != pending[path]:
                    pending[path] = updated
    edits = [
        FileEdit(relative=path, before=originals[path], after=text)
        for path, text in pending.items()
        if text != originals[path]
    ]
    return StampResult(edits=edits, head=head)


def apply_stamp(root: Path, result: StampResult) -> None:
    """Write stamp edits and remember HEAD so the next run starts after it."""
    root = root.resolve()
    for edit in result.edits:
        destination = root / edit.relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(edit.after, encoding="utf-8")
    if result.head:
        mark = root / ".vault" / "changelog-stamp"
        mark.parent.mkdir(parents=True, exist_ok=True)
        mark.write_text(result.head + "\n", encoding="utf-8")


def render_edit(edit: FileEdit) -> str:
    return "".join(
        difflib.unified_diff(
            edit.before.splitlines(keepends=True),
            edit.after.splitlines(keepends=True),
            fromfile=f"a/{edit.relative}",
            tofile=f"b/{edit.relative}",
        )
    )
