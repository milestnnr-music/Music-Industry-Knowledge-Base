from pathlib import Path

import pytest

from vault.models import validate_frontmatter
from vault.validate import validate_vault

ROOT = Path(__file__).resolve().parents[1]


def test_vault_validate_passes() -> None:
    result = validate_vault(ROOT)
    assert result.ok, [f"{i.relative}: {i.message}" for i in result.errors]
    assert len(result.ids) >= 30


def _write(root: Path, relative: str, text: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _note(
    note_id: str,
    title: str,
    kind: str,
    first: str,
    second: str,
    *,
    territory: str | None = None,
    extra: str = "",
) -> str:
    if territory is None:
        territory = "global" if kind in ("concept", "moc") else "US"
    return f"""---
id: {note_id}
title: {title}
kind: {kind}
first-order: {first}
second-order: {second}
aliases:
  - {note_id}
territory: {territory}
status: draft
sources: []
related: []
{extra}last-updated: 2026-12-11
---

# {title}

## Changelog

- fixture
"""


def _messages(result, relative: str | None = None) -> list[str]:
    return [
        issue.message
        for issue in result.errors
        if relative is None or issue.relative == relative
    ]


def _seed_subjects(root: Path) -> None:
    _write(
        root,
        "objects/digital/composition.md",
        _note("concept/composition", "Composition", "concept", "objects", "digital"),
    )
    _write(
        root,
        "objects/digital/sound-recording.md",
        _note(
            "concept/sound-recording",
            "Sound recording",
            "concept",
            "objects",
            "digital",
        ),
    )
    _write(
        root,
        "uses/print-publication.md",
        _note(
            "concept/print-publication",
            "Print publication",
            "concept",
            "uses",
            "activity",
            extra="sides:\n  - concept/composition\n",
        ),
    )
    _write(
        root,
        "uses/reproduction.md",
        _note(
            "concept/reproduction",
            "Reproduction",
            "concept",
            "uses",
            "activity",
            extra=(
                "sides:\n"
                "  - concept/composition\n"
                "  - concept/sound-recording\n"
            ),
        ),
    )


def test_rights_note_missing_subject_and_use_fails(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "rights/monetary/bare.md",
        _note("concept/bare-right", "Bare", "concept", "rights", "monetary"),
    )
    result = validate_vault(tmp_path)
    assert not result.ok
    messages = _messages(result)
    assert any("require subject and use" in message for message in messages)
    assert any("path rule requires 'subject'" in message for message in messages)
    assert any("path rule requires 'use'" in message for message in messages)


@pytest.mark.parametrize("edge_type", ["licenses", "pays"])
def test_license_or_pay_edge_missing_subject_and_use_fails(
    tmp_path: Path, edge_type: str
) -> None:
    _write(
        tmp_path,
        f"actions/associative/{edge_type}--a--b.md",
        _note(
            f"edge/{edge_type}-bare",
            "Bare",
            "edge",
            "actions",
            "associative",
            extra=f"edge-type: {edge_type}\nfrom: entity/a\nto: entity/b\n",
        ),
    )
    result = validate_vault(tmp_path)
    assert not result.ok
    messages = _messages(result)
    assert any("require subject and use" in message for message in messages)
    assert any(
        message.startswith("edge-requirements") and "subject" in message
        for message in messages
    )
    assert any(
        message.startswith("edge-requirements") and "'use'" in message
        for message in messages
    )


def test_uses_note_missing_sides_fails(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "uses/bare.md",
        _note("concept/bare-use", "Bare", "concept", "uses", "activity"),
    )
    result = validate_vault(tmp_path)
    assert not result.ok
    messages = _messages(result)
    assert any("path rule requires 'sides'" in message for message in messages)
    assert any("non-empty sides" in message for message in messages)


def test_uses_note_rejects_subject() -> None:
    _, err = validate_frontmatter(
        {
            "id": "concept/bare-use",
            "title": "Bare",
            "kind": "concept",
            "first-order": "uses",
            "second-order": "activity",
            "aliases": ["concept/bare-use"],
            "territory": "global",
            "status": "draft",
            "sources": [],
            "related": [],
            "last-updated": "2026-12-11",
            "subject": "concept/composition",
            "sides": ["concept/composition"],
        }
    )
    assert err is not None
    assert "must not set subject or use" in err


def test_print_license_rejects_sound_recording_subject(tmp_path: Path) -> None:
    _seed_subjects(tmp_path)
    _write(
        tmp_path,
        "rights/monetary/sheet-music.md",
        _note(
            "concept/sheet-music",
            "Sheet music",
            "concept",
            "rights",
            "monetary",
            extra=(
                "subject: concept/composition\n"
                "use: concept/print-publication\n"
            ),
        ),
    )
    bad = "actions/associative/licenses--composition--sound-recording.md"
    _write(
        tmp_path,
        bad,
        _note(
            "edge/print-on-recording",
            "Print on recording",
            "edge",
            "actions",
            "associative",
            extra=(
                "edge-type: licenses\n"
                "from: concept/composition\n"
                "to: concept/sound-recording\n"
                "subject: concept/sound-recording\n"
                "use: concept/print-publication\n"
            ),
        ),
    )
    result = validate_vault(tmp_path)
    assert not result.ok
    assert _messages(result, "rights/monetary/sheet-music.md") == []
    assert any(
        "is not allowed by" in message and "concept/sound-recording" in message
        for message in _messages(result, bad)
    )


def test_use_must_point_at_a_uses_note(tmp_path: Path) -> None:
    _seed_subjects(tmp_path)
    _write(
        tmp_path,
        "rights/monetary/not-a-use.md",
        _note(
            "concept/not-a-use",
            "Not a use",
            "concept",
            "rights",
            "monetary",
            extra="subject: concept/composition\nuse: concept/composition\n",
        ),
    )
    result = validate_vault(tmp_path)
    assert not result.ok
    assert any(
        "does not point at a uses note" in message
        for message in _messages(result, "rights/monetary/not-a-use.md")
    )


def test_edge_missing_enforcement_fails(tmp_path: Path) -> None:
    text = _note(
        "edge/bare-rule",
        "Bare rule",
        "edge",
        "actions",
        "associative",
        extra="edge-type: regulates\nfrom: entity/a\nto: entity/b\n",
    )
    _write(tmp_path, "actions/associative/regulates--a--b.md", text)
    _, err = validate_frontmatter(
        {
            "id": "edge/bare-rule",
            "title": "Bare rule",
            "kind": "edge",
            "first-order": "actions",
            "second-order": "associative",
            "aliases": ["edge/bare-rule"],
            "territory": "US",
            "status": "draft",
            "sources": [],
            "related": [],
            "last-updated": "2026-12-11",
            "edge-type": "regulates",
            "from": "entity/a",
            "to": "entity/b",
        }
    )
    assert err is None
    result = validate_vault(tmp_path)
    assert not result.ok
    assert any(
        "edge-requirements requires 'enforcement'" in message
        for message in _messages(result, "actions/associative/regulates--a--b.md")
    )


def test_edge_rejects_unknown_enforcement() -> None:
    _, err = validate_frontmatter(
        {
            "id": "edge/bad-mode",
            "title": "Bad mode",
            "kind": "edge",
            "first-order": "actions",
            "second-order": "associative",
            "aliases": ["edge/bad-mode"],
            "territory": "US",
            "status": "draft",
            "sources": [],
            "related": [],
            "last-updated": "2026-12-11",
            "edge-type": "regulates",
            "from": "entity/a",
            "to": "entity/b",
            "enforcement": "concept/habit",
        }
    )
    assert err is not None
    assert "enforcement must be" in err


def test_non_edge_rejects_enforcement() -> None:
    _, err = validate_frontmatter(
        {
            "id": "concept/tagged-mode",
            "title": "Tagged",
            "kind": "concept",
            "first-order": "objects",
            "second-order": "digital",
            "aliases": ["concept/tagged-mode"],
            "territory": "global",
            "status": "draft",
            "sources": [],
            "related": [],
            "last-updated": "2026-12-11",
            "enforcement": "concept/required",
        }
    )
    assert err is not None
    assert "only allowed on edges" in err


def test_edge_with_enforcement_passes(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "enforcements/required.md",
        _note("concept/required", "Required", "concept", "enforcements", "mode"),
    )
    _write(
        tmp_path,
        "enforcements/negociated.md",
        _note(
            "concept/negociated",
            "Negociated",
            "concept",
            "enforcements",
            "mode",
        ),
    )
    _write(
        tmp_path,
        "actions/associative/regulates--negociated--required.md",
        _note(
            "edge/regulates-example",
            "Regulates",
            "edge",
            "actions",
            "associative",
            extra=(
                "edge-type: regulates\n"
                "from: concept/negociated\n"
                "to: concept/required\n"
                "enforcement: concept/required\n"
            ),
        ),
    )
    result = validate_vault(tmp_path)
    assert result.ok, [f"{i.relative}: {i.message}" for i in result.errors]


def test_non_rights_note_rejects_subject(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "objects/digital/tagged.md",
        _note(
            "concept/tagged",
            "Tagged",
            "concept",
            "objects",
            "digital",
            extra="subject: concept/composition\n",
        ),
    )
    result = validate_vault(tmp_path)
    assert not result.ok
    assert any("not allowed" in message for message in _messages(result))