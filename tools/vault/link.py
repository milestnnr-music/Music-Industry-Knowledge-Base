"""Turn plaintext titles, aliases, and ids into Obsidian wikilinks.

Provision notes match aliases and ids, not titles. A citation alias on a
provision also consumes a following designation. ``(c)(1)(A)`` is a numbered
heading. ``("created")`` is a defined-term heading whose text matches a
heading in that provision.
The heading link uses the note's file path (``sources/provisions/17-usc-115#(c)``),
because Obsidian treats a slash before ``#`` as a path and will not resolve an
alias there. A citation with no designation still links the id. Provision ids
are appended to ``sources``; every other kind is appended to ``related``.
"""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass, field
from pathlib import Path

from vault.discover import iter_note_paths, load_rules
from vault.models import validate_frontmatter
from vault.parse import parse_note
from vault.validate import validate_vault

_FRONTMATTER = re.compile(r"\A---\r?\n.*?\r?\n---\r?\n", re.S)
_FENCE = re.compile(r"(?ms)^[ \t]*(```|~~~).*?^[ \t]*\1[ \t]*$")
_INLINE_CODE = re.compile(r"`[^`\n]*`")
_WIKILINK = re.compile(r"!?\[\[.*?\]\]", re.S)
_MARKDOWN_LINK = re.compile(r"!?\[[^\]\n]+\]\([^)\s]+\)")
_URL = re.compile(r"https?://[^\s<>)\]]+")
_H1 = re.compile(r"(?m)^#(?!#)[^\n]*")
_WIKILINK_TARGET = re.compile(
    r"(!?\[\[)([^\]|#\n]+)(#[^\]|\n]*)?(\|[^\]]*)?(\]\])"
)
_RELATED_LINE = re.compile(r"^related:[ \t]*(.*)$")
_SOURCES_LINE = re.compile(r"^sources:[ \t]*(.*)$")
_LIST_ITEM = re.compile(r"^[ \t]+-[ \t]+\S")
_USC_ALIAS = re.compile(
    r"^(\d+)\s+U\.?S\.?C\.?\s*§\s*(\d+[A-Za-z]?)$",
    re.IGNORECASE,
)
_CFR_ALIAS = re.compile(
    r"^(\d+)\s+C\.?F\.?R\.?\s*§\s*(\d+(?:[.\-]\d+)*[A-Za-z]?)$",
    re.IGNORECASE,
)
_DESIGNATION_CHAIN = re.compile(r"[ \t]*((?:\([0-9A-Za-z]+\))+)")
_QUOTED_HEADING = re.compile(
    r"[ \t]*\(\s*(?:\"([^\"”]+)\"|\u201c([^\"”]+)\u201d)\)"
)
_MD_HEADING = re.compile(r"(?m)^#{1,6}[ \t]+(.+?)[ \t]*$")


class LinkError(Exception):
    """The file cannot be linked."""

    def __init__(self, message: str, details: list[str] | None = None) -> None:
        super().__init__(message)
        self.details = details or []


@dataclass(frozen=True)
class Target:
    id: str
    kind: str


@dataclass
class Phrase:
    text: str
    fold: str
    id_style: bool
    targets: list[Target] = field(default_factory=list)


@dataclass(frozen=True)
class Ambiguity:
    line: int
    text: str
    ids: list[str]


@dataclass
class TargetNote:
    relative: str
    path: Path
    id: str
    kind: str
    title: str
    aliases: list[str]
    related: list[str]
    sources: list[str] = field(default_factory=list)


@dataclass
class LinkOutcome:
    relative: str
    path: Path
    original: str
    updated: str
    links_added: int
    appended_ids: list[str]
    self_skips: int
    ambiguities: list[Ambiguity]
    appended_source_ids: list[str] = field(default_factory=list)

    @property
    def changed(self) -> bool:
        return self.original != self.updated


def link_note(
    vault_root: Path,
    path: str,
    *,
    rules_path: Path | None = None,
) -> LinkOutcome:
    """Preview wikilink rewrites for one note that passes ``vault validate``."""
    root = vault_root.resolve()
    relative, full = normalize_note_path(root, path)
    targets, errors = passing_notes(root, rules_path)
    rules = load_rules(rules_path)
    walked = {
        note_path.relative_to(root).as_posix()
        for note_path in iter_note_paths(root, rules)
    }
    if relative not in walked:
        raise LinkError(f"{relative} is not checked by vault validate")
    if relative in errors:
        raise LinkError(f"{relative} has validation errors", errors[relative])
    matched = [item for item in targets if item.relative == relative]
    if not matched:
        raise LinkError(f"{relative} does not pass vault validate")
    note = matched[0]
    original = full.read_text(encoding="utf-8")
    return link_text(note, original, targets)


def link_text(
    note: TargetNote,
    original: str,
    targets: list[TargetNote],
) -> LinkOutcome:
    """Apply the wikilink pass to ``original`` using ``targets``."""
    frontmatter, body, body_start = split_frontmatter(original)
    phrases = build_phrases(targets)
    spans = find_spans(body, phrases, protected_ranges(body))
    link_paths = note_link_paths(targets)
    headings_by_id = provision_headings(targets)

    replacements: list[tuple[int, int, str]] = []
    ambiguities: list[Ambiguity] = []
    self_skips = 0
    related_ids: list[str] = []
    source_ids: list[str] = []
    already_related = set(note.related)
    already_sources = set(note.sources)
    consumed = 0

    for start, end, chunk, phrase in spans:
        if start < consumed:
            continue
        winner, ambiguous_ids, is_self = resolve_targets(phrase.targets, note.id)
        if is_self:
            self_skips += 1
            consumed = end
            continue
        if ambiguous_ids:
            line = original.count("\n", 0, body_start + start) + 1
            ambiguities.append(Ambiguity(line, chunk, ambiguous_ids))
            consumed = end
            continue
        if winner is None:
            consumed = end
            continue
        kind = _kind_of(phrase.targets, winner)
        raw_designation = ""
        heading = ""
        if kind == "provision" and _is_citation(phrase):
            raw_designation, heading = _designation_at(body, end)
            if not heading:
                raw_designation, heading = _quoted_heading_at(
                    body, end, headings_by_id.get(winner, [])
                )
        visible = f"{chunk}{raw_designation}"
        base = link_paths.get(winner) or winner
        target = f"{base}#{heading}" if heading else base
        end += len(raw_designation)
        replacements.append((start, end, f"[[{target}|{visible}]]"))
        consumed = end
        if kind == "provision":
            if winner not in already_sources:
                already_sources.add(winner)
                source_ids.append(winner)
        elif winner not in already_related:
            already_related.add(winner)
            related_ids.append(winner)

    updated_body = retarget_wikilinks(
        apply_replacements(body, replacements),
        link_paths,
    )
    updated_frontmatter = frontmatter
    if source_ids:
        updated_frontmatter = append_sources(updated_frontmatter, source_ids)
    if related_ids:
        updated_frontmatter = append_related(updated_frontmatter, related_ids)
    return LinkOutcome(
        relative=note.relative,
        path=note.path,
        original=original,
        updated=updated_frontmatter + updated_body,
        links_added=len(replacements),
        appended_ids=related_ids,
        self_skips=self_skips,
        ambiguities=ambiguities,
        appended_source_ids=source_ids,
    )


def render_diff(outcome: LinkOutcome) -> str:
    """Unified diff whose lines stay separated even when the file has no trailing newline."""
    rendered: list[str] = []
    for line in difflib.unified_diff(
        outcome.original.splitlines(keepends=True),
        outcome.updated.splitlines(keepends=True),
        fromfile=f"a/{outcome.relative}",
        tofile=f"b/{outcome.relative}",
    ):
        if not line.endswith("\n"):
            line += "\n"
        rendered.append(line)
    return "".join(rendered)


def format_summary(outcome: LinkOutcome) -> str:
    """Human-readable counts for a link pass."""
    related = ", ".join(outcome.appended_ids) if outcome.appended_ids else "(none)"
    sources = (
        ", ".join(outcome.appended_source_ids)
        if outcome.appended_source_ids
        else "(none)"
    )
    lines = [
        f"links added: {outcome.links_added}",
        f"related appended: {related}",
        f"sources appended: {sources}",
        f"self-mentions skipped: {outcome.self_skips}",
    ]
    if outcome.ambiguities:
        lines.append("ambiguous:")
        for item in outcome.ambiguities:
            ids = ", ".join(item.ids)
            lines.append(f"  L{item.line}: {item.text!r} -> {ids}")
    else:
        lines.append("ambiguous: 0")
    return "\n".join(lines)


def normalize_note_path(root: Path, path: str) -> tuple[str, Path]:
    raw = Path(path)
    full = raw.resolve() if raw.is_absolute() else (root / raw).resolve()
    try:
        relative = full.relative_to(root)
    except ValueError as exc:
        raise LinkError(f"{path} is outside the vault") from exc
    if not full.exists():
        raise LinkError(f"{relative.as_posix()} does not exist")
    if not full.is_file():
        raise LinkError(f"{relative.as_posix()} is not a file")
    return relative.as_posix(), full


def passing_notes(
    root: Path,
    rules_path: Path | None = None,
) -> tuple[list[TargetNote], dict[str, list[str]]]:
    """Notes with no validation errors, plus error messages keyed by path."""
    root = root.resolve()
    rules = load_rules(rules_path)
    result = validate_vault(root, rules_path=rules_path)
    errors: dict[str, list[str]] = {}
    for issue in result.errors:
        errors.setdefault(issue.relative, []).append(issue.message)

    notes: list[TargetNote] = []
    for path in iter_note_paths(root, rules):
        relative = path.relative_to(root).as_posix()
        if relative in errors:
            continue
        parsed = parse_note(path, root)
        if parsed is None:
            continue
        note, err = validate_frontmatter(parsed.metadata)
        if err or note is None:
            continue
        notes.append(
            TargetNote(
                relative=relative,
                path=path,
                id=note.id,
                kind=note.kind.value,
                title=note.title,
                aliases=list(note.aliases),
                related=list(note.related),
                sources=list(note.sources),
            )
        )
    return notes, errors


def build_phrases(notes: list[TargetNote]) -> list[Phrase]:
    by_fold: dict[str, Phrase] = {}
    for note in notes:
        keys: list[str] = []
        # Official captions ("Definitions") are titles. Provisions link from
        # aliases and ids only.
        if note.kind != "provision" and note.title.strip():
            keys.append(note.title.strip())
        keys.extend(alias.strip() for alias in note.aliases if alias.strip())
        if note.id.strip():
            keys.append(note.id.strip())
        if note.kind == "provision":
            keys.extend(_extra_citation_forms(keys))
        target = Target(note.id, note.kind)
        for key in keys:
            fold = key.casefold()
            phrase = by_fold.get(fold)
            if phrase is None:
                phrase = Phrase(
                    text=key,
                    fold=fold,
                    id_style="/" in key,
                    targets=[target],
                )
                by_fold[fold] = phrase
                continue
            if target not in phrase.targets:
                phrase.targets.append(target)
            if "/" in key:
                phrase.id_style = True
    return list(by_fold.values())


def split_frontmatter(text: str) -> tuple[str, str, int]:
    match = _FRONTMATTER.match(text)
    if match is None:
        raise LinkError("missing YAML frontmatter")
    end = match.end()
    return text[:end], text[end:], end


def protected_ranges(body: str) -> list[tuple[int, int]]:
    """Spans whose text must not become a new wikilink."""
    ranges: list[tuple[int, int]] = []

    def add(found: list[re.Match[str]]) -> None:
        for match in found:
            span = (match.start(), match.end())
            if any(span[0] >= start and span[1] <= end for start, end in ranges):
                continue
            ranges.append(span)

    add(list(_FENCE.finditer(body)))
    add(list(_H1.finditer(body)))
    add(list(_INLINE_CODE.finditer(body)))
    add(list(_WIKILINK.finditer(body)))
    add(list(_MARKDOWN_LINK.finditer(body)))
    add(list(_URL.finditer(body)))
    ranges.sort()
    return _merge_ranges(ranges)


def find_spans(
    body: str,
    phrases: list[Phrase],
    blocked: list[tuple[int, int]],
) -> list[tuple[int, int, str, Phrase]]:
    """Longest non-overlapping matches, left to right."""
    ordered = sorted(phrases, key=lambda phrase: len(phrase.text), reverse=True)
    blocked = _merge_ranges(blocked)
    spans: list[tuple[int, int, str, Phrase]] = []
    index = 0
    block_index = 0
    length = len(body)
    while index < length:
        while block_index < len(blocked) and blocked[block_index][1] <= index:
            block_index += 1
        if block_index < len(blocked) and blocked[block_index][0] <= index:
            index = blocked[block_index][1]
            continue
        hit: tuple[int, int, str, Phrase] | None = None
        for phrase in ordered:
            size = len(phrase.text)
            end = index + size
            if end > length:
                continue
            chunk = body[index:end]
            if chunk.casefold() != phrase.fold:
                continue
            if not _boundary_ok(body, index, end, phrase.id_style):
                continue
            if _overlaps(index, end, blocked):
                continue
            if _unsafe_label(chunk):
                continue
            hit = (index, end, chunk, phrase)
            break
        if hit is None:
            index += 1
            continue
        spans.append(hit)
        index = hit[1]
    return spans


def resolve_targets(
    targets: list[Target],
    self_id: str,
) -> tuple[str | None, list[str], bool]:
    """Pick one note, or the ids still tied after moc notes lose to content."""
    unique: list[Target] = []
    seen: set[str] = set()
    for target in targets:
        if target.id in seen:
            continue
        seen.add(target.id)
        unique.append(target)
    content = [target for target in unique if target.kind != "moc"]
    mocs = [target for target in unique if target.kind == "moc"]
    if len(content) == 1:
        winner = content[0]
    elif len(content) > 1:
        return None, sorted(target.id for target in content), False
    elif len(mocs) == 1:
        winner = mocs[0]
    elif len(mocs) > 1:
        return None, sorted(target.id for target in mocs), False
    else:
        return None, [], False
    if winner.id == self_id:
        return None, [], True
    return winner.id, [], False


def apply_replacements(body: str, replacements: list[tuple[int, int, str]]) -> str:
    updated = body
    for start, end, text in reversed(replacements):
        updated = updated[:start] + text + updated[end:]
    return updated


def append_related(frontmatter: str, ids: list[str]) -> str:
    """Insert ids into the related list without rewriting other frontmatter lines."""
    return _append_list(frontmatter, "related", _RELATED_LINE, ids)


def append_sources(frontmatter: str, ids: list[str]) -> str:
    """Insert ids into the sources list without rewriting other frontmatter lines."""
    return _append_list(frontmatter, "sources", _SOURCES_LINE, ids)


def _append_list(
    frontmatter: str,
    key: str,
    line_re: re.Pattern[str],
    ids: list[str],
) -> str:
    """Insert ids into one frontmatter list without rewriting other lines."""
    if not ids:
        return frontmatter
    newline = "\r\n" if "\r\n" in frontmatter else "\n"
    lines = frontmatter.splitlines(keepends=True)
    for index, line in enumerate(lines):
        raw = line.rstrip("\r\n")
        match = line_re.match(raw)
        if match is None:
            continue
        value = match.group(1).strip()
        if value == "[]":
            block = [f"{key}:{newline}"]
            block.extend(f"  - {note_id}{newline}" for note_id in ids)
            lines[index : index + 1] = block
            return "".join(lines)
        if value.startswith("[") and value.endswith("]"):
            inner = value[1:-1].strip()
            existing = [
                part.strip().strip("'\"")
                for part in inner.split(",")
                if part.strip()
            ]
            added = [note_id for note_id in ids if note_id not in existing]
            rendered = ", ".join([*existing, *added])
            lines[index] = f"{key}: [{rendered}]{newline}"
            return "".join(lines)
        cursor = index + 1
        indent = "  "
        while cursor < len(lines) and _LIST_ITEM.match(lines[cursor].rstrip("\r\n")):
            indent_match = re.match(r"^([ \t]+)-", lines[cursor])
            if indent_match:
                indent = indent_match.group(1)
            cursor += 1
        addition = [f"{indent}- {note_id}{newline}" for note_id in ids]
        lines[cursor:cursor] = addition
        return "".join(lines)
    raise LinkError(f"{key} key missing from frontmatter")


def note_link_paths(notes: list[TargetNote]) -> dict[str, str]:
    """Map a note id to the vault path Obsidian opens, without ``.md``.

    The text before ``|`` in a wikilink is a file path. An id such as
    ``concept/composition`` is not that path; the file is
    ``objects/digital/composition.md``. A duplicate id maps to nothing.
    """
    found: dict[str, str | None] = {}
    for note in notes:
        path = note.relative[:-3] if note.relative.endswith(".md") else note.relative
        if note.id not in found:
            found[note.id] = path
        elif found[note.id] != path:
            found[note.id] = None
    return {note_id: path for note_id, path in found.items() if path}


def retarget_wikilinks(body: str, paths: dict[str, str]) -> str:
    """Point wikilinks whose target is a note id at that note's file path."""
    fences = [(match.start(), match.end()) for match in _FENCE.finditer(body)]

    def replace(match: re.Match[str]) -> str:
        if any(start <= match.start() < end for start, end in fences):
            return match.group(0)
        bang, target, heading, label, close = match.groups()
        path = paths.get(target.strip())
        if path is None or path == target.strip():
            return match.group(0)
        return f"{bang}{path}{heading or ''}{label or ''}{close}"

    return _WIKILINK_TARGET.sub(replace, body)


def _kind_of(targets: list[Target], winner_id: str) -> str:
    for target in targets:
        if target.id == winner_id:
            return target.kind
    return ""


def _is_citation(phrase: Phrase) -> bool:
    """True when the matched phrase is a U.S.C. or C.F.R. citation."""
    text = phrase.text.strip()
    return _USC_ALIAS.fullmatch(text) is not None or _CFR_ALIAS.fullmatch(text) is not None


def _citation_forms(text: str) -> list[str]:
    """Spellings of one citation a writer may type for the same section."""
    usc = _USC_ALIAS.fullmatch(text.strip())
    if usc:
        title, section = usc.group(1), usc.group(2)
        return [
            f"{title} U.S.C. § {section}",
            f"{title} U.S.C § {section}",
            f"{title} USC § {section}",
            f"{title} U.S.C. §{section}",
            f"{title} USC §{section}",
        ]
    cfr = _CFR_ALIAS.fullmatch(text.strip())
    if cfr:
        title, section = cfr.group(1), cfr.group(2)
        return [
            f"{title} C.F.R. § {section}",
            f"{title} C.F.R § {section}",
            f"{title} CFR § {section}",
            f"{title} C.F.R. §{section}",
            f"{title} CFR §{section}",
        ]
    return []


def _extra_citation_forms(keys: list[str]) -> list[str]:
    seen = {key.casefold() for key in keys}
    extra: list[str] = []
    for key in keys:
        for form in _citation_forms(key):
            fold = form.casefold()
            if fold in seen:
                continue
            seen.add(fold)
            extra.append(form)
    return extra


def provision_headings(notes: list[TargetNote]) -> dict[str, list[str]]:
    """Headings in each provision file, in document order."""
    found: dict[str, list[str]] = {}
    for note in notes:
        if note.kind != "provision" or note.id in found:
            continue
        if not note.path.is_file():
            found[note.id] = []
            continue
        found[note.id] = _headings_in(note.path.read_text(encoding="utf-8"))
    return found


def _headings_in(text: str) -> list[str]:
    body = text
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            body = text[end + 4 :]
    return [
        match.group(1).strip()
        for match in _MD_HEADING.finditer(body)
        if match.group(1).strip()
    ]


def _heading_for_term(headings: list[str], term: str) -> str | None:
    fold = term.casefold()
    matches = [heading for heading in headings if heading.casefold() == fold]
    if not matches:
        return None
    for heading in matches:
        if heading == term:
            return heading
    return matches[0]


def _quoted_heading_at(
    text: str, end: int, headings: list[str]
) -> tuple[str, str]:
    """``("created")`` after a citation, when that word is a heading.

    The first value is the raw slice, including a leading space. The second
    is the heading text as written in the provision, so the fragment matches
    Obsidian. A term that is not a heading is left outside the link.
    """
    found = _QUOTED_HEADING.match(text, end)
    if found is None:
        return "", ""
    term = (found.group(1) or found.group(2) or "").strip()
    if not term or any(char in term for char in "#|[]\n\r"):
        return "", ""
    heading = _heading_for_term(headings, term)
    if heading is None:
        return "", ""
    return found.group(0), heading


def _designation_at(text: str, end: int) -> tuple[str, str]:
    """Parenthetical chain after a citation, such as ``(c)(1)(A)``.

    A space or tab may sit between the section number and the chain. A line
    break may not. The first value is the raw slice to consume, including that
    space. The second is the heading path, with the space removed.
    """
    found = _DESIGNATION_CHAIN.match(text, end)
    if found is None:
        return "", ""
    return found.group(0), found.group(1)


def _boundary_ok(text: str, start: int, end: int, id_style: bool) -> bool:
    if start > 0 and _token_char(text[start - 1], id_style):
        return False
    if end < len(text) and _token_char(text[end], id_style):
        return False
    if text[end : end + 2].casefold() in ("'s", "’s"):
        return False
    return True


def _token_char(char: str, id_style: bool) -> bool:
    if char.isalnum() or char == "_":
        return True
    return id_style and char in "-/"


def _unsafe_label(chunk: str) -> bool:
    return any(char in chunk for char in "|\n\r[]")


def _overlaps(start: int, end: int, ranges: list[tuple[int, int]]) -> bool:
    for left, right in ranges:
        if start < right and end > left:
            return True
        if left >= end:
            return False
    return False


def _merge_ranges(ranges: list[tuple[int, int]]) -> list[tuple[int, int]]:
    if not ranges:
        return []
    ordered = sorted(ranges)
    merged: list[list[int]] = [[ordered[0][0], ordered[0][1]]]
    for start, end in ordered[1:]:
        if start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return [(start, end) for start, end in merged]
