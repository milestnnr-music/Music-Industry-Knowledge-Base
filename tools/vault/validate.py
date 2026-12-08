from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from vault.discover import iter_note_paths, load_rules
from vault.models import NoteFrontmatter, validate_frontmatter
from vault.parse import parse_note
from vault.path_rules import check_path_rule, find_matching_rule

REF_FIELDS = ("related", "sources", "implements", "from", "to")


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
    return pairs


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
            continue
        assert note is not None

        if note.id in result.ids:
            other = result.ids[note.id]
            result.issues.append(
                Issue(rel, f"duplicate id {note.id!r} (also in {other})", "error")
            )
        else:
            result.ids[note.id] = rel

        rule = find_matching_rule(rel, path_rules)
        if rule is None:
            result.issues.append(
                Issue(rel, "no path rule matched (add rule in schema/rules.yaml)", "warning")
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

    return result