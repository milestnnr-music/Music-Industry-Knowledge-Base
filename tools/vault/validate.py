from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from vault.discover import iter_note_paths, load_rules
from vault.models import Kind, NoteFrontmatter, id_list, validate_frontmatter
from vault.parse import parse_note
from vault.path_rules import (
    check_edge_requirements,
    check_path_rule,
    check_required_fields,
    find_matching_rule,
)

REF_FIELDS = (
    "related",
    "sources",
    "implements",
    "from",
    "to",
    "subject",
    "use",
    "sides",
    "enforcement",
    "instrument",
    "provisions",
)

CHANGELOG_REL = "changelog/CHANGELOG.md"
_ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_HEADING_DATE = re.compile(r"^#{2,6}\s+(\d{4}-\d{2}-\d{2})\b")


@dataclass
class Issue:
    relative: str
    message: str
    severity: str  # error | warning


@dataclass
class ValidationResult:
    issues: list[Issue] = field(default_factory=list)
    ids: dict[str, str] = field(default_factory=dict)  # id -> relative

    @property
    def errors(self) -> list[Issue]:
        return [i for i in self.issues if i.severity == "error"]

    @property
    def warnings(self) -> list[Issue]:
        return [i for i in self.issues if i.severity == "warning"]

    @property
    def ok(self) -> bool:
        return not self.errors


def _collect_ref_ids(note: NoteFrontmatter) -> list[tuple[str, str]]:
    pairs: list[tuple[str, str]] = []
    pairs.extend(("related", r) for r in note.related)
    pairs.extend(("sources", s) for s in note.sources)
    if note.implements:
        pairs.append(("implements", note.implements))
    if note.from_id:
        pairs.append(("from", note.from_id))
    if note.to_id:
        pairs.append(("to", note.to_id))
    pairs.extend(("subject", item) for item in id_list(note.subject))
    pairs.extend(("use", item) for item in id_list(note.use))
    if note.enforcement:
        pairs.append(("enforcement", note.enforcement))
    for side in note.sides or []:
        pairs.append(("sides", side))
    if note.instrument:
        pairs.append(("instrument", note.instrument))
    for provision_id in note.provisions or []:
        pairs.append(("provisions", provision_id))
    return pairs


def _parse_iso_date(value: str) -> date | None:
    if not _ISO_DATE.fullmatch(value):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _table_cells(line: str) -> list[str] | None:
    stripped = line.strip()
    if not stripped.startswith("|"):
        return None
    return [cell.strip() for cell in stripped.strip("|").split("|")]


def _is_separator_row(cells: list[str]) -> bool:
    return bool(cells) and all(cell and set(cell) <= set("-:") for cell in cells)


def check_changelog_dates(vault_root: Path) -> list[Issue]:
    """Dates in changelog/CHANGELOG.md must be YYYY-MM-DD and oldest first.

    A missing file is ignored so fixture vaults without a changelog still pass.
    When the file is present it must be a Date / Summary table. A later row
    whose date is earlier than the previous row is an error. The same date may
    repeat. This is separate from the per-note ``## Changelog`` warning.
    """
    path = vault_root / CHANGELOG_REL
    if not path.is_file():
        return []

    issues: list[Issue] = []
    previous: tuple[int, date] | None = None
    saw_table = False
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        heading = _HEADING_DATE.match(line.strip())
        if heading:
            issues.append(
                Issue(
                    CHANGELOG_REL,
                    f"line {lineno}: date {heading.group(1)} is a heading; "
                    "put it in the Date column",
                    "error",
                )
            )
            continue

        cells = _table_cells(line)
        if cells is None or _is_separator_row(cells):
            continue

        if cells[0].lower() == "date":
            saw_table = True
            if len(cells) < 2 or cells[1].lower() != "summary":
                issues.append(
                    Issue(
                        CHANGELOG_REL,
                        f"line {lineno}: changelog table needs Date and Summary columns",
                        "error",
                    )
                )
            continue

        if not saw_table:
            continue

        parsed = _parse_iso_date(cells[0])
        if parsed is None:
            issues.append(
                Issue(
                    CHANGELOG_REL,
                    f"line {lineno}: {cells[0]!r} is not a YYYY-MM-DD date",
                    "error",
                )
            )
            continue

        if previous is not None and parsed < previous[1]:
            issues.append(
                Issue(
                    CHANGELOG_REL,
                    f"line {lineno}: date {parsed.isoformat()} is before "
                    f"{previous[1].isoformat()} on line {previous[0]}",
                    "error",
                )
            )
            continue
        previous = (lineno, parsed)

    if not saw_table:
        issues.append(
            Issue(CHANGELOG_REL, "missing a Date and Summary table", "error")
        )
    return issues


def validate_vault(
    vault_root: Path,
    *,
    rules_path: Path | None = None,
    check_refs: bool = True,
    check_changelog: bool = True,
) -> ValidationResult:
    vault_root = vault_root.resolve()
    rules_doc = load_rules(rules_path)
    path_rules = rules_doc.get("rules") or []
    result = ValidationResult()
    parsed_notes: list[tuple[str, NoteFrontmatter, str]] = []

    for path in iter_note_paths(vault_root, rules_doc):
        rel = path.relative_to(vault_root).as_posix()
        parsed = parse_note(path, vault_root)
        if parsed is None:
            result.issues.append(
                Issue(rel, "empty file or missing YAML frontmatter", "warning")
            )
            continue

        note, err = validate_frontmatter(parsed.metadata)
        if err:
            result.issues.append(Issue(rel, f"frontmatter: {err}", "error"))

        if note is not None:
            if note.id in result.ids:
                other = result.ids[note.id]
                result.issues.append(
                    Issue(rel, f"duplicate id {note.id!r} (also in {other})", "error")
                )
            else:
                result.ids[note.id] = rel

        rule = find_matching_rule(rel, path_rules)
        if note is not None:
            if rule is None:
                result.issues.append(
                    Issue(
                        rel,
                        "no path rule matched (add rule in schema/rules.yaml)",
                        "warning",
                    )
                )
            else:
                for msg in check_path_rule(
                    rel,
                    note.kind.value,
                    note.first_order,
                    note.second_order,
                    rule,
                ):
                    result.issues.append(Issue(rel, msg, "error"))
        if rule is not None:
            for msg in check_required_fields(parsed.metadata, rule):
                result.issues.append(Issue(rel, msg, "error"))
        for msg in check_edge_requirements(parsed.metadata, rules_doc):
            result.issues.append(Issue(rel, msg, "error"))

        if note is None:
            continue

        if check_changelog and "## Changelog" not in parsed.body:
            result.issues.append(
                Issue(rel, "body missing ## Changelog section", "warning")
            )

        parsed_notes.append((rel, note, parsed.body))

    if check_refs and parsed_notes:
        id_set = set(result.ids.keys())
        for rel, note, _ in parsed_notes:
            for field_name, ref in _collect_ref_ids(note):
                if ref and ref not in id_set:
                    result.issues.append(
                        Issue(
                            rel,
                            f"{field_name} references unknown id {ref!r}",
                            "error",
                        )
                    )

        notes_by_id = {note.id: note for _, note, _ in parsed_notes}
        for rel, note, _ in parsed_notes:
            uses = id_list(note.use)
            subjects = id_list(note.subject)
            if not uses:
                continue
            for use_id in uses:
                target = notes_by_id.get(use_id)
                if target is None:
                    continue
                if target.first_order != "uses":
                    result.issues.append(
                        Issue(
                            rel,
                            f"use {use_id!r} does not point at a uses note "
                            f"(first-order is {target.first_order!r})",
                            "error",
                        )
                    )
                    continue
                allowed = list(target.sides or [])
                for subject in subjects:
                    if subject not in allowed:
                        result.issues.append(
                            Issue(
                                rel,
                                f"subject {subject!r} is not allowed by {use_id} "
                                f"(sides: {allowed})",
                                "error",
                            )
                        )

        for rel, note, _ in parsed_notes:
            if not note.enforcement:
                continue
            target = notes_by_id.get(note.enforcement)
            if target is None:
                continue
            if target.first_order != "enforcements":
                result.issues.append(
                    Issue(
                        rel,
                        f"enforcement {note.enforcement!r} does not point at an "
                        f"enforcements note (first-order is {target.first_order!r})",
                        "error",
                    )
                )

        for rel, note, _ in parsed_notes:
            if not note.instrument:
                continue
            target = notes_by_id.get(note.instrument)
            if target is None:
                continue
            if target.kind != Kind.source:
                result.issues.append(
                    Issue(
                        rel,
                        f"instrument {note.instrument!r} does not point at a source note "
                        f"(kind is {target.kind.value!r})",
                        "error",
                    )
                )

        for rel, note, _ in parsed_notes:
            if note.kind != Kind.source or not note.provisions:
                continue
            for provision_id in note.provisions:
                target = notes_by_id.get(provision_id)
                if target is None:
                    continue
                if target.kind != Kind.provision:
                    result.issues.append(
                        Issue(
                            rel,
                            f"provisions {provision_id!r} does not point at a "
                            f"provision note (kind is {target.kind.value!r})",
                            "error",
                        )
                    )
                    continue
                if target.instrument != note.id:
                    result.issues.append(
                        Issue(
                            rel,
                            f"provisions {provision_id!r} instrument is "
                            f"{target.instrument!r}, expected {note.id!r}",
                            "error",
                        )
                    )

    result.issues.extend(check_changelog_dates(vault_root))
    return result
