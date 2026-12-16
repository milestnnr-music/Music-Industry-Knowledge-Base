from pathlib import Path

import pytest

from vault.models import validate_frontmatter
from vault.validate import validate_vault

ROOT = Path(__file__).resolve().parents[1]


def test_vault_validate_passes() -> None:
    result = validate_vault(ROOT)
    assert result.ok, [f"{i.relative}: {i.message}" for i in result.errors]
    assert len(result.ids) >= 30
    assert (
        result.ids["concept/blanket-license"]
        == "licenses/musical/blanket-license.md"
    )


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


def test_musical_license_missing_subject_and_use_fails(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "licenses/musical/bare.md",
        _note("concept/bare-license", "Bare", "concept", "licenses", "musical"),
    )
    result = validate_vault(tmp_path)
    assert not result.ok
    messages = _messages(result, "licenses/musical/bare.md")
    assert any("require subject and use" in message for message in messages)
    assert any("path rule requires 'subject'" in message for message in messages)
    assert any("path rule requires 'use'" in message for message in messages)


def test_musical_license_subject_must_match_use_sides(tmp_path: Path) -> None:
    _seed_subjects(tmp_path)
    _write(
        tmp_path,
        "licenses/musical/sheet.md",
        _note(
            "concept/sheet-license",
            "Sheet license",
            "concept",
            "licenses",
            "musical",
            extra=(
                "subject: concept/sound-recording\n"
                "use: concept/print-publication\n"
            ),
        ),
    )
    result = validate_vault(tmp_path)
    assert not result.ok
    assert any(
        "is not allowed by" in message and "concept/sound-recording" in message
        for message in _messages(result, "licenses/musical/sheet.md")
    )


def test_nonmusical_license_rejects_subject() -> None:
    _, err = validate_frontmatter(
        {
            "id": "concept/likeness",
            "title": "Likeness",
            "kind": "concept",
            "first-order": "licenses",
            "second-order": "nonmusical",
            "aliases": ["concept/likeness"],
            "territory": "global",
            "status": "draft",
            "sources": [],
            "related": [],
            "last-updated": "2026-12-13",
            "subject": "concept/composition",
            "use": "concept/reproduction",
        }
    )
    assert err is not None
    assert "not allowed on this note" in err


def test_rights_note_accepts_both_subjects_for_reproduction(tmp_path: Path) -> None:
    _seed_subjects(tmp_path)
    _write(
        tmp_path,
        "rights/executive/reproduction-right.md",
        _note(
            "concept/reproduction-right",
            "Reproduction right",
            "concept",
            "rights",
            "executive",
            extra=(
                "subject:\n"
                "  - concept/composition\n"
                "  - concept/sound-recording\n"
                "use: concept/reproduction\n"
            ),
        ),
    )
    result = validate_vault(tmp_path)
    assert result.ok, [f"{i.relative}: {i.message}" for i in result.errors]


def test_rights_note_rejects_subject_the_use_does_not_allow(tmp_path: Path) -> None:
    _seed_subjects(tmp_path)
    _write(
        tmp_path,
        "rights/executive/print-both.md",
        _note(
            "concept/print-both",
            "Print both",
            "concept",
            "rights",
            "executive",
            extra=(
                "subject:\n"
                "  - concept/composition\n"
                "  - concept/sound-recording\n"
                "use: concept/print-publication\n"
            ),
        ),
    )
    result = validate_vault(tmp_path)
    assert not result.ok
    assert any(
        "concept/sound-recording" in message and "is not allowed by" in message
        for message in _messages(result, "rights/executive/print-both.md")
    )


def test_musical_license_rejects_a_subject_list() -> None:
    _, err = validate_frontmatter(
        {
            "id": "concept/both",
            "title": "Both",
            "kind": "concept",
            "first-order": "licenses",
            "second-order": "musical",
            "aliases": ["concept/both"],
            "territory": "global",
            "status": "draft",
            "sources": [],
            "related": [],
            "last-updated": "2026-12-13",
            "subject": ["concept/composition", "concept/sound-recording"],
            "use": "concept/reproduction",
        }
    )
    assert err is not None
    assert "only rights notes may list" in err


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


def _meta(
    note_id: str,
    kind: str,
    first: str,
    second: str,
    *,
    territory: str | None = None,
    **extra: object,
) -> dict:
    if territory is None:
        territory = "global" if kind in ("concept", "moc") else "US"
    meta: dict = {
        "id": note_id,
        "title": note_id,
        "kind": kind,
        "first-order": first,
        "second-order": second,
        "aliases": [note_id],
        "territory": territory,
        "status": "draft",
        "sources": [],
        "related": [],
        "last-updated": "2026-12-12",
    }
    meta.update(extra)
    return meta


def _source_text(
    note_id: str, title: str, *, provisions: list[str] | None = None
) -> str:
    extra = "authority: definition\n"
    if provisions is not None:
        extra += "provisions:\n" + "".join(f"  - {item}\n" for item in provisions)
    return _note(note_id, title, "source", "sources", "definitional", extra=extra)


def _provision_text(note_id: str, title: str, instrument: str) -> str:
    extra = f"instrument: {instrument}\nlast-checked: 2026-12-12\n"
    return _note(
        note_id, title, "provision", "sources", "provisions", extra=extra
    )


@pytest.mark.parametrize("authority", ["definition", "summary", "speculation"])
def test_source_authority_scale(authority: str) -> None:
    note, err = validate_frontmatter(
        _meta(
            "source/example",
            "source",
            "sources",
            "definitional",
            authority=authority,
        )
    )
    assert err is None
    assert note is not None
    assert note.authority is not None
    assert note.authority.value == authority


@pytest.mark.parametrize(
    "authority",
    ["historical", "definitional", "speculative", "feed", "authoritative"],
)
def test_source_authority_rejects_retired_values(authority: str) -> None:
    _, err = validate_frontmatter(
        _meta(
            "source/example",
            "source",
            "sources",
            "definitional",
            authority=authority,
        )
    )
    assert err is not None


def test_authority_forbidden_off_source() -> None:
    _, err = validate_frontmatter(
        _meta(
            "provision/17-usc-102",
            "provision",
            "sources",
            "provisions",
            authority="definition",
            instrument="source/copyright-act-us-1976",
            **{"last-checked": "2026-12-12"},
        )
    )
    assert err is not None
    assert "authority is only allowed on source notes" in err


def test_source_requires_authority() -> None:
    _, err = validate_frontmatter(
        _meta(
            "source/example",
            "source",
            "sources",
            "definitional",
        )
    )
    assert err is not None
    assert "source notes require authority" in err


def test_provision_accepts_draft_without_authority() -> None:
    note, err = validate_frontmatter(
        _meta(
            "provision/17-usc-102",
            "provision",
            "sources",
            "provisions",
            instrument="source/copyright-act-us-1976",
            **{"last-checked": "2026-12-12"},
        )
    )
    assert err is None
    assert note is not None
    assert note.kind.value == "provision"
    assert note.instrument == "source/copyright-act-us-1976"
    assert note.last_checked == "2026-12-12"
    assert note.authority is None
    assert note.status.value == "draft"
    assert note.territory == "US"


@pytest.mark.parametrize("territory", ["US", "UK", "global"])
def test_provision_territory_is_not_forced(territory: str) -> None:
    _, err = validate_frontmatter(
        _meta(
            "provision/17-usc-102",
            "provision",
            "sources",
            "provisions",
            territory=territory,
            instrument="source/copyright-act-us-1976",
            **{"last-checked": "2026-12-12"},
        )
    )
    assert err is None


def test_provision_requires_instrument() -> None:
    _, err = validate_frontmatter(
        _meta(
            "provision/17-usc-102",
            "provision",
            "sources",
            "provisions",
            **{"last-checked": "2026-12-12"},
        )
    )
    assert err is not None
    assert "provision notes require instrument" in err


def test_provision_rejects_blank_instrument() -> None:
    _, err = validate_frontmatter(
        _meta(
            "provision/17-usc-102",
            "provision",
            "sources",
            "provisions",
            instrument="  ",
            **{"last-checked": "2026-12-12"},
        )
    )
    assert err is not None
    assert "provision notes require instrument" in err


def test_provision_requires_last_checked() -> None:
    _, err = validate_frontmatter(
        _meta(
            "provision/17-usc-102",
            "provision",
            "sources",
            "provisions",
            instrument="source/copyright-act-us-1976",
        )
    )
    assert err is not None
    assert "provision notes require last-checked" in err


def test_provision_last_checked_is_a_date() -> None:
    _, err = validate_frontmatter(
        _meta(
            "provision/17-usc-102",
            "provision",
            "sources",
            "provisions",
            instrument="source/copyright-act-us-1976",
            **{"last-checked": "12/12/2026"},
        )
    )
    assert err is not None
    assert "YYYY-MM-DD" in err


def test_provision_id_uses_provision_prefix() -> None:
    _, err = validate_frontmatter(
        _meta(
            "source/17-usc-102",
            "provision",
            "sources",
            "provisions",
            instrument="source/copyright-act-us-1976",
            **{"last-checked": "2026-12-12"},
        )
    )
    assert err is not None
    assert "provision/" in err


@pytest.mark.parametrize(
    ("kind", "first", "second", "extra"),
    [
        ("source", "sources", "definitional", {"authority": "definition"}),
        ("concept", "objects", "digital", {}),
    ],
)
def test_instrument_forbidden_off_provision(
    kind: str, first: str, second: str, extra: dict
) -> None:
    _, err = validate_frontmatter(
        _meta(
            f"{kind}/tagged",
            kind,
            first,
            second,
            instrument="source/copyright-act-us-1976",
            **extra,
        )
    )
    assert err is not None
    assert "instrument is only allowed on provision notes" in err


def test_provisions_string_coerces_on_source() -> None:
    note, err = validate_frontmatter(
        _meta(
            "source/copyright-act-us-1976",
            "source",
            "sources",
            "definitional",
            authority="definition",
            provisions="provision/17-usc-102",
        )
    )
    assert err is None
    assert note is not None
    assert note.provisions == ["provision/17-usc-102"]


def test_source_may_omit_provisions() -> None:
    note, err = validate_frontmatter(
        _meta(
            "source/copyright-act-us-1976",
            "source",
            "sources",
            "definitional",
            authority="definition",
        )
    )
    assert err is None
    assert note is not None
    assert note.provisions is None


@pytest.mark.parametrize(
    ("kind", "first", "second", "extra"),
    [
        ("concept", "objects", "digital", {}),
        (
            "provision",
            "sources",
            "provisions",
            {
                "instrument": "source/copyright-act-us-1976",
                "last-checked": "2026-12-12",
            },
        ),
    ],
)
def test_provisions_forbidden_off_source(
    kind: str, first: str, second: str, extra: dict
) -> None:
    _, err = validate_frontmatter(
        _meta(
            f"{kind}/tagged",
            kind,
            first,
            second,
            provisions=["provision/17-usc-102"],
            **extra,
        )
    )
    assert err is not None
    assert "provisions is only allowed on source notes" in err


def test_provision_rejects_subject_and_enforcement() -> None:
    _, subject_err = validate_frontmatter(
        _meta(
            "provision/17-usc-102",
            "provision",
            "sources",
            "provisions",
            instrument="source/copyright-act-us-1976",
            subject="concept/composition",
            **{"last-checked": "2026-12-12"},
        )
    )
    assert subject_err is not None
    assert "not allowed" in subject_err

    _, enforcement_err = validate_frontmatter(
        _meta(
            "provision/17-usc-102",
            "provision",
            "sources",
            "provisions",
            instrument="source/copyright-act-us-1976",
            enforcement="concept/required",
            **{"last-checked": "2026-12-12"},
        )
    )
    assert enforcement_err is not None
    assert "only allowed on edges" in enforcement_err


def test_provision_linked_to_its_instrument_passes(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "sources/definitional/copyright-act-us-1976.md",
        _source_text(
            "source/copyright-act-us-1976",
            "Copyright Act",
            provisions=["provision/17-usc-102"],
        ),
    )
    _write(
        tmp_path,
        "sources/provisions/17-usc-102.md",
        _provision_text(
            "provision/17-usc-102",
            "Section 102",
            "source/copyright-act-us-1976",
        ),
    )
    result = validate_vault(tmp_path)
    assert result.ok, [f"{i.relative}: {i.message}" for i in result.errors]


def test_source_without_provisions_passes(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "sources/definitional/copyright-act-us-1976.md",
        _source_text("source/copyright-act-us-1976", "Copyright Act"),
    )
    result = validate_vault(tmp_path)
    assert result.ok, [f"{i.relative}: {i.message}" for i in result.errors]


def test_provision_path_requires_instrument(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "sources/provisions/17-usc-102.md",
        _note(
            "provision/17-usc-102",
            "Section 102",
            "provision",
            "sources",
            "provisions",
            extra="last-checked: 2026-12-12\n",
        ),
    )
    result = validate_vault(tmp_path)
    assert not result.ok
    messages = _messages(result, "sources/provisions/17-usc-102.md")
    assert any("provision notes require instrument" in message for message in messages)
    assert any("path rule requires 'instrument'" in message for message in messages)


def test_instrument_must_point_at_a_source(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "objects/digital/composition.md",
        _note("concept/composition", "Composition", "concept", "objects", "digital"),
    )
    _write(
        tmp_path,
        "sources/provisions/17-usc-102.md",
        _provision_text("provision/17-usc-102", "Section 102", "concept/composition"),
    )
    result = validate_vault(tmp_path)
    assert not result.ok
    assert any(
        "does not point at a source note" in message
        for message in _messages(result, "sources/provisions/17-usc-102.md")
    )


def test_instrument_unknown_id_fails(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "sources/provisions/17-usc-102.md",
        _provision_text("provision/17-usc-102", "Section 102", "source/missing"),
    )
    result = validate_vault(tmp_path)
    assert not result.ok
    assert any(
        "instrument references unknown id 'source/missing'" in message
        for message in _messages(result, "sources/provisions/17-usc-102.md")
    )


def test_provisions_must_point_at_provision_notes(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "objects/digital/composition.md",
        _note("concept/composition", "Composition", "concept", "objects", "digital"),
    )
    _write(
        tmp_path,
        "sources/definitional/copyright-act-us-1976.md",
        _source_text(
            "source/copyright-act-us-1976",
            "Copyright Act",
            provisions=["concept/composition"],
        ),
    )
    result = validate_vault(tmp_path)
    assert not result.ok
    assert any(
        "does not point at a provision note" in message
        for message in _messages(result, "sources/definitional/copyright-act-us-1976.md")
    )


def test_provisions_instrument_must_match_source(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "sources/definitional/other-act.md",
        _source_text("source/other-act", "Other Act"),
    )
    _write(
        tmp_path,
        "sources/definitional/copyright-act-us-1976.md",
        _source_text(
            "source/copyright-act-us-1976",
            "Copyright Act",
            provisions=["provision/17-usc-102"],
        ),
    )
    _write(
        tmp_path,
        "sources/provisions/17-usc-102.md",
        _provision_text("provision/17-usc-102", "Section 102", "source/other-act"),
    )
    result = validate_vault(tmp_path)
    assert not result.ok
    messages = _messages(result, "sources/definitional/copyright-act-us-1976.md")
    assert any("instrument is 'source/other-act'" in message for message in messages)
    assert any("expected 'source/copyright-act-us-1976'" in message for message in messages)
    assert _messages(result, "sources/provisions/17-usc-102.md") == []


def test_provisions_unknown_id_fails(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "sources/definitional/copyright-act-us-1976.md",
        _source_text(
            "source/copyright-act-us-1976",
            "Copyright Act",
            provisions=["provision/missing"],
        ),
    )
    result = validate_vault(tmp_path)
    assert not result.ok
    assert any(
        "provisions references unknown id 'provision/missing'" in message
        for message in _messages(result, "sources/definitional/copyright-act-us-1976.md")
    )


def test_flat_source_note_is_rejected(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "sources/some-statute.md",
        _source_text("source/some-statute", "Some statute"),
    )
    result = validate_vault(tmp_path)
    assert not result.ok
    assert any(
        "not allowed here" in message
        for message in _messages(result, "sources/some-statute.md")
    )


def test_provision_kind_rejected_outside_provisions_folder(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "sources/definitional/copyright-act-us-1976.md",
        _source_text("source/copyright-act-us-1976", "Copyright Act"),
    )
    _write(
        tmp_path,
        "sources/17-usc-102.md",
        _provision_text(
            "provision/17-usc-102",
            "Section 102",
            "source/copyright-act-us-1976",
        ),
    )
    result = validate_vault(tmp_path)
    assert not result.ok
    assert any(
        "not allowed here" in message
        for message in _messages(result, "sources/17-usc-102.md")
    )


def _changelog(*rows: str) -> str:
    body = "\n".join(f"| {row} |" for row in rows)
    return f"# Changelog\n\n| Date | Summary |\n| --- | --- |\n{body}\n"


def test_changelog_dates_in_order_pass(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "changelog/CHANGELOG.md",
        _changelog(
            "2026-12-07 | First day.",
            "2026-12-07 | Same day again.",
            "2026-12-11 | Later day.",
        ),
    )
    result = validate_vault(tmp_path)
    assert result.ok, [f"{i.relative}: {i.message}" for i in result.errors]


def test_changelog_dates_out_of_order_fail(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "changelog/CHANGELOG.md",
        _changelog(
            "2026-12-14 | Later day first.",
            "2026-12-11 | Earlier day after.",
        ),
    )
    result = validate_vault(tmp_path)
    assert not result.ok
    assert any(
        "2026-12-11" in message and "before 2026-12-14" in message
        for message in _messages(result, "changelog/CHANGELOG.md")
    )


def test_changelog_rejects_invalid_date(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "changelog/CHANGELOG.md",
        _changelog("2026-13-40 | Not a calendar day."),
    )
    result = validate_vault(tmp_path)
    assert not result.ok
    assert any(
        "not a YYYY-MM-DD date" in message
        for message in _messages(result, "changelog/CHANGELOG.md")
    )


def test_changelog_rejects_date_heading(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "changelog/CHANGELOG.md",
        "# Changelog\n\n## 2026-12-11\n\n- A heading is not a row.\n",
    )
    result = validate_vault(tmp_path)
    assert not result.ok
    messages = _messages(result, "changelog/CHANGELOG.md")
    assert any("heading" in message and "2026-12-11" in message for message in messages)
    assert any("missing a Date and Summary table" in message for message in messages)


def test_changelog_requires_summary_column(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "changelog/CHANGELOG.md",
        "# Changelog\n\n| Date | Notes |\n| --- | --- |\n| 2026-12-11 | Wrong column. |\n",
    )
    result = validate_vault(tmp_path)
    assert not result.ok
    assert any(
        "Date and Summary" in message
        for message in _messages(result, "changelog/CHANGELOG.md")
    )


def test_missing_changelog_file_is_ignored(tmp_path: Path) -> None:
    result = validate_vault(tmp_path)
    assert result.ok, [f"{i.relative}: {i.message}" for i in result.errors]
    assert _messages(result, "changelog/CHANGELOG.md") == []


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