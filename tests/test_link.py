from pathlib import Path

import pytest
from click.testing import CliRunner

from vault.cli import main
from vault.link import (
    LinkError,
    LinkOutcome,
    Phrase,
    Target,
    TargetNote,
    append_related,
    append_sources,
    find_spans,
    format_summary,
    link_note,
    link_text,
    passing_notes,
    render_diff,
    resolve_targets,
)

ROOT = Path(__file__).resolve().parents[1]


def write_note(
    root: Path,
    relative: str,
    *,
    note_id: str,
    title: str,
    kind: str,
    aliases: list[str],
    body: str,
    first: str,
    second: str,
    territory: str = "global",
    related: list[str] | None = None,
    sources: list[str] | None = None,
    subject: str | None = None,
    use: str | None = None,
    sides: list[str] | None = None,
) -> Path:
    alias_lines = "\n".join(f"  - {alias}" for alias in aliases)
    if related:
        related_block = "related:\n" + "\n".join(f"  - {item}" for item in related)
    else:
        related_block = "related: []"
    if sources:
        sources_block = "sources:\n" + "\n".join(f"  - {item}" for item in sources)
    else:
        sources_block = "sources: []"
    rendered_title = '""' if title == "" else title
    if first == "rights":
        if subject is None:
            subject = "concept/composition"
        if use is None:
            use = "concept/reproduction"
    extra = ""
    if subject:
        extra += f"subject: {subject}\n"
    if use:
        extra += f"use: {use}\n"
    if sides:
        extra += "sides:\n" + "".join(f"  - {item}\n" for item in sides)
    text = f"""---
id: {note_id}
title: {rendered_title}
kind: {kind}
first-order: {first}
second-order: {second}
aliases:
{alias_lines}
territory: {territory}
status: draft
{sources_block}
{extra}{related_block}
last-updated: 2026-12-07
---
{body}"""
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def seed_vault(root: Path) -> None:
    write_note(
        root,
        "objects/digital/composition.md",
        note_id="concept/composition",
        title="Composition",
        kind="concept",
        aliases=["concept/composition"],
        first="objects",
        second="digital",
        body="# Composition\n\n## Changelog\n\n- fixture\n",
    )
    write_note(
        root,
        "objects/digital/sound-recording.md",
        note_id="concept/sound-recording",
        title="Sound recording",
        kind="concept",
        aliases=["concept/sound-recording"],
        first="objects",
        second="digital",
        body="# Sound recording\n\n## Changelog\n\n- fixture\n",
    )
    write_note(
        root,
        "uses/reproduction.md",
        note_id="concept/reproduction",
        title="Reproduction",
        kind="concept",
        aliases=["concept/reproduction"],
        first="uses",
        second="activity",
        sides=["concept/composition", "concept/sound-recording"],
        body="# Reproduction\n\n## Changelog\n\n- fixture\n",
    )
    write_note(
        root,
        "entities/organizations/mechanical-licensing-collective.md",
        note_id="entity/mechanical-licensing-collective",
        title="Mechanical Licensing Collective (MLC)",
        kind="example",
        aliases=["entity/mechanical-licensing-collective", "MLC"],
        first="entities",
        second="organizations",
        territory="US",
        body="# Mechanical Licensing Collective (MLC)\n\n## Changelog\n\n- fixture\n",
    )
    write_note(
        root,
        "entities/organizations/label.md",
        note_id="entity/label",
        title="Record label",
        kind="concept",
        aliases=["entity/label", "record label"],
        first="entities",
        second="organizations",
        body="# Record label\n\n## Changelog\n\n- fixture\n",
    )
    write_note(
        root,
        "entities/organizations/labels/_index.md",
        note_id="moc/org-type-label",
        title="Labels",
        kind="moc",
        aliases=["moc/org-type-label", "record label"],
        first="entities",
        second="organizations",
        body="# Labels\n\n## Changelog\n\n- fixture\n",
    )
    write_note(
        root,
        "entities/organizations/digital-service-provider.md",
        note_id="entity/digital-service-provider",
        title="Digital service provider (DSP)",
        kind="concept",
        aliases=["entity/digital-service-provider", "DSP"],
        first="entities",
        second="organizations",
        body="# Digital service provider (DSP)\n\n## Changelog\n\n- fixture\n",
    )
    write_note(
        root,
        "entities/organizations/performance-rights-organization.md",
        note_id="entity/performance-rights-organization",
        title="Performance rights organization (PRO)",
        kind="concept",
        aliases=["entity/performance-rights-organization", "PRO"],
        first="entities",
        second="organizations",
        body="# Performance rights organization (PRO)\n\n## Changelog\n\n- fixture\n",
    )
    write_note(
        root,
        "entities/organizations/performance-rights-organizations/_index.md",
        note_id="moc/org-type-pro",
        title="Performance rights organizations",
        kind="moc",
        aliases=["moc/org-type-pro", "PRO"],
        first="entities",
        second="organizations",
        body="# Performance rights organizations\n\n## Changelog\n\n- fixture\n",
    )
    write_note(
        root,
        "rights/monetary/mechanical-royalty.md",
        note_id="concept/mechanical-royalty",
        title="Mechanical royalty",
        kind="concept",
        aliases=["concept/mechanical-royalty"],
        first="rights",
        second="monetary",
        body="# Mechanical royalty\n\n## Changelog\n\n- fixture\n",
    )
    write_note(
        root,
        "rights/monetary/widget-a.md",
        note_id="concept/widget-a",
        title="Widget A",
        kind="concept",
        aliases=["concept/widget-a", "widget"],
        first="rights",
        second="monetary",
        body="# Widget A\n\n## Changelog\n\n- fixture\n",
    )
    write_note(
        root,
        "rights/monetary/widget-b.md",
        note_id="concept/widget-b",
        title="Widget B",
        kind="concept",
        aliases=["concept/widget-b", "widget"],
        first="rights",
        second="monetary",
        body="# Widget B\n\n## Changelog\n\n- fixture\n",
    )
    write_note(
        root,
        "rights/monetary/blank-title.md",
        note_id="concept/blank-title",
        title="",
        kind="concept",
        aliases=["concept/blank-title"],
        first="rights",
        second="monetary",
        body="# Blank\n\n## Changelog\n\n- fixture\n",
    )


STORY_BODY = """
# Story note

The MLC, a Record Label, and a DSP provide a pro.

See concept/mechanical-royalty and not concept/mechanical-royalty-extra.

Mechanical Licensing Collective (MLC) and the MLC.

**MLC** sits in [[entities/organizations/label|record label]] already.

Use `DSP` literally.

```
MLC
```

[MLC](https://example.com/MLC)

MLC's catalogue.

## Changelog

- 2026-12-07 — fixture.
"""

EXPECTED_STORY = """---
id: concept/story
title: Story note
kind: concept
first-order: rights
second-order: monetary
aliases:
  - concept/story
territory: global
status: draft
sources: []
subject: concept/composition
use: concept/reproduction
related:
  - entity/mechanical-licensing-collective
  - entity/label
  - entity/digital-service-provider
  - entity/performance-rights-organization
  - concept/mechanical-royalty
last-updated: 2026-12-07
---

# Story note

The [[entities/organizations/mechanical-licensing-collective|MLC]], a [[entities/organizations/label|Record Label]], and a [[entities/organizations/digital-service-provider|DSP]] provide a [[entities/organizations/performance-rights-organization|pro]].

See [[rights/monetary/mechanical-royalty|concept/mechanical-royalty]] and not concept/mechanical-royalty-extra.

[[entities/organizations/mechanical-licensing-collective|Mechanical Licensing Collective (MLC)]] and the [[entities/organizations/mechanical-licensing-collective|MLC]].

**[[entities/organizations/mechanical-licensing-collective|MLC]]** sits in [[entities/organizations/label|record label]] already.

Use `DSP` literally.

```
MLC
```

[MLC](https://example.com/MLC)

MLC's catalogue.

## Changelog

- 2026-12-07 — fixture.
"""


def test_link_story_rewrites_mentions_and_related(tmp_path: Path) -> None:
    seed_vault(tmp_path)
    write_note(
        tmp_path,
        "rights/monetary/story.md",
        note_id="concept/story",
        title="Story note",
        kind="concept",
        aliases=["concept/story"],
        first="rights",
        second="monetary",
        body=STORY_BODY,
    )
    outcome = link_note(tmp_path, "rights/monetary/story.md")
    assert outcome.updated == EXPECTED_STORY
    assert outcome.links_added == 8
    assert outcome.self_skips == 0
    assert outcome.ambiguities == []
    assert "last-updated: 2026-12-07" in outcome.updated
    summary = format_summary(outcome).splitlines()
    assert summary[1] == (
        "related appended: entity/mechanical-licensing-collective, "
        "entity/label, entity/digital-service-provider, "
        "entity/performance-rights-organization, concept/mechanical-royalty"
    )
    assert summary[2] == "sources appended: (none)"


def test_second_pass_changes_nothing(tmp_path: Path) -> None:
    seed_vault(tmp_path)
    path = write_note(
        tmp_path,
        "rights/monetary/story.md",
        note_id="concept/story",
        title="Story note",
        kind="concept",
        aliases=["concept/story"],
        first="rights",
        second="monetary",
        body=STORY_BODY,
    )
    first = link_note(tmp_path, "rights/monetary/story.md")
    path.write_text(first.updated, encoding="utf-8")
    second = link_note(tmp_path, "rights/monetary/story.md")
    assert second.updated == first.updated
    assert second.links_added == 0
    assert second.appended_ids == []
    assert second.self_skips == 0


def test_ambiguous_span_does_not_block_other_links(tmp_path: Path) -> None:
    seed_vault(tmp_path)
    write_note(
        tmp_path,
        "rights/monetary/ambiguous.md",
        note_id="concept/ambiguous",
        title="Ambiguous note",
        kind="concept",
        aliases=["concept/ambiguous"],
        first="rights",
        second="monetary",
        body="The widget met the MLC.\n\n## Changelog\n\n- fixture\n",
    )
    outcome = link_note(tmp_path, "rights/monetary/ambiguous.md")
    assert "widget met" in outcome.updated
    assert "[[concept/widget-a|widget]]" not in outcome.updated
    assert "[[concept/widget-b|widget]]" not in outcome.updated
    assert "[[entities/organizations/mechanical-licensing-collective|MLC]]" in outcome.updated
    assert outcome.appended_ids == ["entity/mechanical-licensing-collective"]
    assert len(outcome.ambiguities) == 1
    assert outcome.ambiguities[0].text == "widget"
    assert outcome.ambiguities[0].ids == ["concept/widget-a", "concept/widget-b"]


def test_existing_related_id_is_not_repeated(tmp_path: Path) -> None:
    seed_vault(tmp_path)
    write_note(
        tmp_path,
        "rights/monetary/partial.md",
        note_id="concept/partial",
        title="Partial note",
        kind="concept",
        aliases=["concept/partial"],
        first="rights",
        second="monetary",
        related=["entity/label"],
        body="A Record Label and a DSP.\n\n## Changelog\n\n- fixture\n",
    )
    outcome = link_note(tmp_path, "rights/monetary/partial.md")
    assert outcome.appended_ids == ["entity/digital-service-provider"]
    related = outcome.updated.split("related:\n", 1)[1].split("last-updated:", 1)[0]
    assert related == "  - entity/label\n  - entity/digital-service-provider\n"


def test_validation_error_refuses_the_file(tmp_path: Path) -> None:
    seed_vault(tmp_path)
    path = write_note(
        tmp_path,
        "rights/monetary/bad.md",
        note_id="concept/bad",
        title="Bad",
        kind="concept",
        aliases=["concept/bad"],
        first="rights",
        second="monetary",
        territory="US",
        body="The MLC.\n\n## Changelog\n\n- fixture\n",
    )
    original = path.read_text(encoding="utf-8")
    with pytest.raises(LinkError, match="validation errors"):
        link_note(tmp_path, "rights/monetary/bad.md")
    assert path.read_text(encoding="utf-8") == original


def test_excluded_file_is_rejected(tmp_path: Path) -> None:
    seed_vault(tmp_path)
    write_note(
        tmp_path,
        "templates/concept.md",
        note_id="concept/ignored",
        title="Ignored",
        kind="concept",
        aliases=["concept/ignored"],
        first="rights",
        second="monetary",
        body="The MLC.\n\n## Changelog\n\n- fixture\n",
    )
    with pytest.raises(LinkError, match="not checked"):
        link_note(tmp_path, "templates/concept.md")


def test_cli_dry_run_does_not_write_and_write_applies(tmp_path: Path) -> None:
    seed_vault(tmp_path)
    path = write_note(
        tmp_path,
        "rights/monetary/story.md",
        note_id="concept/story",
        title="Story note",
        kind="concept",
        aliases=["concept/story"],
        first="rights",
        second="monetary",
        body=STORY_BODY,
    )
    original = path.read_text(encoding="utf-8")
    runner = CliRunner()
    preview = runner.invoke(
        main, ["link", "rights/monetary/story.md", "--root", str(tmp_path)]
    )
    assert preview.exit_code == 0, preview.output
    assert path.read_text(encoding="utf-8") == original
    assert "links added: 8" in preview.output
    assert "related appended:" in preview.output
    assert "sources appended: (none)" in preview.output
    assert "[[entities/organizations/label|Record Label]]" in preview.output

    written = runner.invoke(
        main,
        ["link", "rights/monetary/story.md", "--root", str(tmp_path), "--write"],
    )
    assert written.exit_code == 0, written.output
    assert path.read_text(encoding="utf-8") == EXPECTED_STORY
    assert "updated rights/monetary/story.md" in written.output

    again = runner.invoke(
        main,
        ["link", "rights/monetary/story.md", "--root", str(tmp_path), "--write"],
    )
    assert again.exit_code == 0, again.output
    assert "no changes" in again.output
    assert path.read_text(encoding="utf-8") == EXPECTED_STORY


def test_resolve_targets_prefers_single_content_note() -> None:
    winner, ambiguous, is_self = resolve_targets(
        [
            Target("moc/org-type-label", "moc"),
            Target("entity/label", "concept"),
        ],
        "concept/story",
    )
    assert (winner, ambiguous, is_self) == ("entity/label", [], False)


def test_resolve_targets_reports_two_content_notes() -> None:
    winner, ambiguous, is_self = resolve_targets(
        [
            Target("concept/widget-b", "concept"),
            Target("edge/widget", "edge"),
            Target("moc/widgets", "moc"),
        ],
        "concept/story",
    )
    assert winner is None
    assert is_self is False
    assert ambiguous == ["concept/widget-b", "edge/widget"]


def test_find_spans_boundaries() -> None:
    phrases = [
        Phrase(
            "PRO",
            "pro",
            False,
            [Target("entity/performance-rights-organization", "concept")],
        ),
        Phrase(
            "MLC",
            "mlc",
            False,
            [Target("entity/mechanical-licensing-collective", "example")],
        ),
        Phrase(
            "concept/mechanical-royalty",
            "concept/mechanical-royalty",
            True,
            [Target("concept/mechanical-royalty", "concept")],
        ),
    ]
    body = (
        "We provide a PRO. MLC's catalogue and the MLC. "
        "concept/mechanical-royalty-extra then concept/mechanical-royalty."
    )
    spans = find_spans(body, phrases, [])
    assert [body[start:end] for start, end, _, _ in spans] == [
        "PRO",
        "MLC",
        "concept/mechanical-royalty",
    ]


def test_link_preview_colors_diff_lines(tmp_path: Path) -> None:
    seed_vault(tmp_path)
    write_note(
        tmp_path,
        "rights/monetary/story.md",
        note_id="concept/story",
        title="Story note",
        kind="concept",
        aliases=["concept/story"],
        first="rights",
        second="monetary",
        body="The MLC.\n\n## Changelog\n\n- fixture\n",
    )
    runner = CliRunner()
    args = ["link", "rights/monetary/story.md", "--root", str(tmp_path)]
    plain = runner.invoke(main, args)
    colored = runner.invoke(main, args, color=True)
    assert plain.exit_code == 0, plain.output
    assert colored.exit_code == 0, colored.output
    assert "\x1b[" not in plain.output
    assert "\x1b[36m--- " in colored.output
    assert "\x1b[36m@@ " in colored.output
    assert "\x1b[31m-" in colored.output
    assert "\x1b[32m+The [[entities/organizations/mechanical-licensing-collective|MLC]]" in colored.output


def test_render_diff_separates_lines_when_file_has_no_trailing_newline() -> None:
    outcome = LinkOutcome(
        relative="note.md",
        path=Path("note.md"),
        original="MLC",
        updated="[[entity/mechanical-licensing-collective|MLC]]",
        links_added=1,
        appended_ids=[],
        self_skips=0,
        ambiguities=[],
    )
    lines = render_diff(outcome).splitlines()
    assert "-MLC" in lines
    assert "+[[entity/mechanical-licensing-collective|MLC]]" in lines


def test_append_related_expands_empty_list_and_appends_to_block() -> None:
    empty = "related: []\nlast-updated: 2026-12-07\n"
    expanded = append_related(empty, ["entity/label"])
    assert expanded == "related:\n  - entity/label\nlast-updated: 2026-12-07\n"

    block = "related:\n  - entity/label\nlast-updated: 2026-12-07\n"
    appended = append_related(block, ["entity/digital-service-provider"])
    assert appended == (
        "related:\n"
        "  - entity/label\n"
        "  - entity/digital-service-provider\n"
        "last-updated: 2026-12-07\n"
    )


def test_h1_line_is_not_linked(tmp_path: Path) -> None:
    seed_vault(tmp_path)
    write_note(
        tmp_path,
        "rights/monetary/overview.md",
        note_id="concept/overview",
        title="Overview",
        kind="concept",
        aliases=["concept/overview"],
        first="rights",
        second="monetary",
        body="# The MLC\n\nThe MLC collects.\n\n## The MLC section\n\n## Changelog\n\n- fixture\n",
    )
    outcome = link_note(tmp_path, "rights/monetary/overview.md")
    assert "# The MLC\n" in outcome.updated
    assert "[[entities/organizations/mechanical-licensing-collective|MLC]] collects." in outcome.updated
    assert "## The [[entities/organizations/mechanical-licensing-collective|MLC]] section" in outcome.updated
    assert outcome.links_added == 2


def test_real_label_note_can_be_linked() -> None:
    outcome = link_note(ROOT, "entities/organizations/label.md")
    assert outcome.relative == "entities/organizations/label.md"
    assert "\n# Record label\n" in outcome.updated


def test_real_template_is_rejected() -> None:
    with pytest.raises(LinkError, match="not checked"):
        link_note(ROOT, "templates/concept.md")


def make_target(
    root: Path,
    relative: str,
    *,
    note_id: str,
    title: str,
    kind: str,
    aliases: list[str],
    related: list[str] | None = None,
    sources: list[str] | None = None,
) -> TargetNote:
    return TargetNote(
        relative=relative,
        path=root / relative,
        id=note_id,
        kind=kind,
        title=title,
        aliases=aliases,
        related=list(related or []),
        sources=list(sources or []),
    )


def test_provision_title_is_plain_and_citation_links_split_lists(
    tmp_path: Path,
) -> None:
    seed_vault(tmp_path)
    path = write_note(
        tmp_path,
        "rights/monetary/cites.md",
        note_id="concept/cites",
        title="Cites",
        kind="concept",
        aliases=["concept/cites"],
        first="rights",
        second="monetary",
        body=(
            "Definitions appear in 17 U.S.C. § 101 while the MLC applies "
            "17 U.S.C. § 115(c)(1)(A).\n\n## Changelog\n\n- fixture\n"
        ),
    )
    notes, errors = passing_notes(tmp_path)
    assert "rights/monetary/cites.md" not in errors
    host = next(note for note in notes if note.relative == "rights/monetary/cites.md")
    provisions = [
        make_target(
            tmp_path,
            "provisions/17-usc-101.md",
            note_id="provision/17-usc-101",
            title="Definitions",
            kind="provision",
            aliases=["17 U.S.C. § 101", "provision/17-usc-101"],
        ),
        make_target(
            tmp_path,
            "provisions/17-usc-115.md",
            note_id="provision/17-usc-115",
            title="Scope of exclusive rights in nondramatic musical works",
            kind="provision",
            aliases=["17 U.S.C. § 115", "provision/17-usc-115"],
        ),
    ]
    outcome = link_text(host, path.read_text(encoding="utf-8"), [*notes, *provisions])
    assert (
        "Definitions appear in [[provisions/17-usc-101|17 U.S.C. § 101]] while the "
        "[[entities/organizations/mechanical-licensing-collective|MLC]] applies "
        "[[provisions/17-usc-115#(c)(1)(A)|17 U.S.C. § 115(c)(1)(A)]]."
    ) in outcome.updated
    assert "[[provision/17-usc-101|Definitions]]" not in outcome.updated
    assert "provision/17-usc-101#" not in outcome.updated
    assert outcome.appended_ids == ["entity/mechanical-licensing-collective"]
    assert outcome.appended_source_ids == [
        "provision/17-usc-101",
        "provision/17-usc-115",
    ]
    assert (
        "\nsources:\n  - provision/17-usc-101\n  - provision/17-usc-115\n"
    ) in outcome.updated
    related = outcome.updated.split("related:", 1)[1].split("last-updated:", 1)[0]
    assert "entity/mechanical-licensing-collective" in related
    assert "provision/" not in related
    summary = format_summary(outcome)
    assert (
        "related appended: entity/mechanical-licensing-collective" in summary
    )
    assert (
        "sources appended: provision/17-usc-101, provision/17-usc-115" in summary
    )


def test_citation_spelling_variants_link_the_same_section(tmp_path: Path) -> None:
    path = tmp_path / "sound-recording.md"
    host = make_target(
        tmp_path,
        "objects/digital/sound-recording.md",
        note_id="concept/sound-recording",
        title="Sound recording",
        kind="concept",
        aliases=["concept/sound-recording", "sound recording"],
    )
    path.write_text(
        "---\nid: concept/sound-recording\nsources: []\nrelated: []\n---\n"
        "As per 17 U.S.C § 102(a)(7), this is separated from compositions.\n"
        "Also 17 USC § 102 (a)(7) and Section 102 stay distinct.\n"
        "\n## Changelog\n\n- fixture\n",
        encoding="utf-8",
    )
    provision = make_target(
        tmp_path,
        "provisions/17-usc-102.md",
        note_id="provision/17-usc-102",
        title="Subject matter of copyright: In general",
        kind="provision",
        aliases=["17 U.S.C. § 102", "provision/17-usc-102"],
    )
    outcome = link_text(host, path.read_text(encoding="utf-8"), [host, provision])
    assert (
        "[[provisions/17-usc-102#(a)(7)|17 U.S.C § 102(a)(7)]]" in outcome.updated
    )
    assert (
        "[[provisions/17-usc-102#(a)(7)|17 USC § 102 (a)(7)]]" in outcome.updated
    )
    assert "Section 102" in outcome.updated
    assert "[[provision/17-usc-102|Section 102]]" not in outcome.updated
    assert outcome.appended_source_ids == ["provision/17-usc-102"]


def test_quoted_term_after_citation_links_that_heading(tmp_path: Path) -> None:
    path = tmp_path / "sound-recording.md"
    host = make_target(
        tmp_path,
        "objects/digital/sound-recording.md",
        note_id="concept/sound-recording",
        title="Sound recording",
        kind="concept",
        aliases=["concept/sound-recording", "sound recording"],
    )
    path.write_text(
        "---\nid: concept/sound-recording\nsources: []\nrelated: []\n---\n"
        "A work is fixed when it is 17 U.S.C. § 101 (\"Created\").\n"
        "The word created stays plain, and 17 U.S.C. § 101 (\"nope\") does too.\n"
        "\n## Changelog\n\n- fixture\n",
        encoding="utf-8",
    )
    provision_path = tmp_path / "sources/provisions/17-usc-101.md"
    provision_path.parent.mkdir(parents=True)
    provision_path.write_text(
        "---\nid: provision/17-usc-101\n---\n# Definitions\n\n## created\n\nA work is created.\n",
        encoding="utf-8",
    )
    provision = make_target(
        tmp_path,
        "sources/provisions/17-usc-101.md",
        note_id="provision/17-usc-101",
        title="Definitions",
        kind="provision",
        aliases=["17 U.S.C. § 101", "provision/17-usc-101"],
    )
    outcome = link_text(host, path.read_text(encoding="utf-8"), [host, provision])
    assert (
        '[[sources/provisions/17-usc-101#created|17 U.S.C. § 101 ("Created")]]'
        in outcome.updated
    )
    assert "The word created stays plain" in outcome.updated
    assert "[[sources/provisions/17-usc-101#created|created]]" not in outcome.updated
    assert '[[sources/provisions/17-usc-101|17 U.S.C. § 101]] ("nope")' in outcome.updated
    assert outcome.appended_source_ids == ["provision/17-usc-101"]


def test_existing_provision_heading_link_uses_the_file_path(tmp_path: Path) -> None:
    path = tmp_path / "sound-recording.md"
    host = make_target(
        tmp_path,
        "objects/digital/sound-recording.md",
        note_id="concept/sound-recording",
        title="Sound recording",
        kind="concept",
        aliases=["concept/sound-recording"],
    )
    path.write_text(
        "---\nid: concept/sound-recording\nsources:\n  - provision/17-usc-102\nrelated: []\n---\n"
        "As per [[provision/17-usc-102#(a)(7)|17 U.S.C. § 102(a)(7)]], "
        "and [[provision/17-usc-102|17 U.S.C. § 102]] without a heading.\n"
        "\n## Changelog\n\n- fixture\n",
        encoding="utf-8",
    )
    provision = make_target(
        tmp_path,
        "sources/provisions/17-usc-102.md",
        note_id="provision/17-usc-102",
        title="Subject matter of copyright: In general",
        kind="provision",
        aliases=["17 U.S.C. § 102", "provision/17-usc-102"],
    )
    outcome = link_text(host, path.read_text(encoding="utf-8"), [host, provision])
    assert (
        "[[sources/provisions/17-usc-102#(a)(7)|17 U.S.C. § 102(a)(7)]]"
        in outcome.updated
    )
    assert "[[sources/provisions/17-usc-102|17 U.S.C. § 102]]" in outcome.updated
    assert "[[provision/17-usc-102#" not in outcome.updated
    assert "[[provision/17-usc-102|" not in outcome.updated


def test_non_provision_does_not_swallow_designation(tmp_path: Path) -> None:
    seed_vault(tmp_path)
    write_note(
        tmp_path,
        "objects/digital/section-115.md",
        note_id="concept/section-115",
        title="Section 115 concept",
        kind="concept",
        aliases=["concept/section-115", "17 U.S.C. § 115"],
        first="objects",
        second="digital",
        body="# Section 115 concept\n\n## Changelog\n\n- fixture\n",
    )
    write_note(
        tmp_path,
        "rights/monetary/cite.md",
        note_id="concept/cite",
        title="Cite",
        kind="concept",
        aliases=["concept/cite"],
        first="rights",
        second="monetary",
        body="Read 17 U.S.C. § 115(c) now.\n\n## Changelog\n\n- fixture\n",
    )
    outcome = link_note(tmp_path, "rights/monetary/cite.md")
    assert "[[objects/digital/section-115|17 U.S.C. § 115]](c) now." in outcome.updated
    assert "#(c)" not in outcome.updated
    assert outcome.appended_ids == ["concept/section-115"]
    assert outcome.appended_source_ids == []
    assert "\nsources: []\n" in outcome.updated


def test_provision_id_does_not_grow_a_heading(tmp_path: Path) -> None:
    path = write_note(
        tmp_path,
        "rights/monetary/bare.md",
        note_id="concept/bare",
        title="Bare id",
        kind="concept",
        aliases=["concept/bare"],
        first="rights",
        second="monetary",
        body="See provision/17-usc-115(c) today.\n\n## Changelog\n\n- fixture\n",
    )
    host = make_target(
        tmp_path,
        "rights/monetary/bare.md",
        note_id="concept/bare",
        title="Bare id",
        kind="concept",
        aliases=["concept/bare"],
    )
    provision = make_target(
        tmp_path,
        "provisions/17-usc-115.md",
        note_id="provision/17-usc-115",
        title="Definitions",
        kind="provision",
        aliases=["17 U.S.C. § 115", "provision/17-usc-115"],
    )
    outcome = link_text(host, path.read_text(encoding="utf-8"), [host, provision])
    assert "[[provisions/17-usc-115|provision/17-usc-115]](c) today." in outcome.updated
    assert "provision/17-usc-115#" not in outcome.updated
    assert outcome.appended_source_ids == ["provision/17-usc-115"]
    assert outcome.appended_ids == []


def test_provision_self_mention_is_not_linked(tmp_path: Path) -> None:
    path = write_note(
        tmp_path,
        "provisions/17-usc-115.md",
        note_id="provision/17-usc-115",
        title="Definitions",
        kind="provision",
        aliases=["17 U.S.C. § 115", "provision/17-usc-115"],
        first="objects",
        second="digital",
        body="17 U.S.C. § 115(c)(1) repeats here.\n",
    )
    note = make_target(
        tmp_path,
        "provisions/17-usc-115.md",
        note_id="provision/17-usc-115",
        title="Definitions",
        kind="provision",
        aliases=["17 U.S.C. § 115", "provision/17-usc-115"],
    )
    original = path.read_text(encoding="utf-8")
    outcome = link_text(note, original, [note])
    assert outcome.updated == original
    assert outcome.links_added == 0
    assert outcome.self_skips == 1
    assert outcome.appended_source_ids == []
    assert outcome.appended_ids == []


def test_ambiguous_provision_citation_is_not_extended(tmp_path: Path) -> None:
    path = write_note(
        tmp_path,
        "rights/monetary/ambiguous-cite.md",
        note_id="concept/ambiguous-cite",
        title="Ambiguous cite",
        kind="concept",
        aliases=["concept/ambiguous-cite"],
        first="rights",
        second="monetary",
        body="See 17 U.S.C. § 115(c)(1) for the rule.\n\n## Changelog\n\n- fixture\n",
    )
    host = make_target(
        tmp_path,
        "rights/monetary/ambiguous-cite.md",
        note_id="concept/ambiguous-cite",
        title="Ambiguous cite",
        kind="concept",
        aliases=["concept/ambiguous-cite"],
    )
    provisions = [
        make_target(
            tmp_path,
            "provisions/17-usc-115.md",
            note_id="provision/17-usc-115",
            title="Definitions",
            kind="provision",
            aliases=["17 U.S.C. § 115", "provision/17-usc-115"],
        ),
        make_target(
            tmp_path,
            "provisions/17-usc-115-b.md",
            note_id="provision/17-usc-115-b",
            title="Other",
            kind="provision",
            aliases=["17 U.S.C. § 115", "provision/17-usc-115-b"],
        ),
    ]
    original = path.read_text(encoding="utf-8")
    outcome = link_text(host, original, [host, *provisions])
    assert outcome.updated == original
    assert outcome.links_added == 0
    assert outcome.appended_source_ids == []
    assert outcome.ambiguities[0].text == "17 U.S.C. § 115"
    assert outcome.ambiguities[0].ids == [
        "provision/17-usc-115",
        "provision/17-usc-115-b",
    ]


def test_existing_source_id_is_not_repeated(tmp_path: Path) -> None:
    path = write_note(
        tmp_path,
        "rights/monetary/sourced.md",
        note_id="concept/sourced",
        title="Sourced",
        kind="concept",
        aliases=["concept/sourced"],
        first="rights",
        second="monetary",
        sources=["provision/17-usc-115"],
        body="See 17 U.S.C. § 115 again.\n\n## Changelog\n\n- fixture\n",
    )
    host = make_target(
        tmp_path,
        "rights/monetary/sourced.md",
        note_id="concept/sourced",
        title="Sourced",
        kind="concept",
        aliases=["concept/sourced"],
        sources=["provision/17-usc-115"],
    )
    provision = make_target(
        tmp_path,
        "provisions/17-usc-115.md",
        note_id="provision/17-usc-115",
        title="Definitions",
        kind="provision",
        aliases=["17 U.S.C. § 115", "provision/17-usc-115"],
    )
    outcome = link_text(host, path.read_text(encoding="utf-8"), [host, provision])
    assert "[[provisions/17-usc-115|17 U.S.C. § 115]] again." in outcome.updated
    assert outcome.appended_source_ids == []
    assert outcome.updated.count("- provision/17-usc-115\n") == 1


def test_cfr_citation_grows_a_heading(tmp_path: Path) -> None:
    path = write_note(
        tmp_path,
        "rights/monetary/cfr.md",
        note_id="concept/cfr-cite",
        title="CFR cite",
        kind="concept",
        aliases=["concept/cfr-cite"],
        first="rights",
        second="monetary",
        body="See 37 C.F.R. § 210(b)(2).\n\n## Changelog\n\n- fixture\n",
    )
    host = make_target(
        tmp_path,
        "rights/monetary/cfr.md",
        note_id="concept/cfr-cite",
        title="CFR cite",
        kind="concept",
        aliases=["concept/cfr-cite"],
    )
    provision = make_target(
        tmp_path,
        "provisions/37-cfr-210.md",
        note_id="provision/37-cfr-210",
        title="Definitions",
        kind="provision",
        aliases=["37 C.F.R. § 210", "provision/37-cfr-210"],
    )
    outcome = link_text(host, path.read_text(encoding="utf-8"), [host, provision])
    assert (
        "[[provisions/37-cfr-210#(b)(2)|37 C.F.R. § 210(b)(2)]]" in outcome.updated
    )
    assert outcome.appended_source_ids == ["provision/37-cfr-210"]
    assert outcome.appended_ids == []


def test_append_sources_expands_empty_flow_and_block() -> None:
    empty = "sources: []\nlast-updated: 2026-12-07\n"
    expanded = append_sources(empty, ["provision/17-usc-115"])
    assert expanded == (
        "sources:\n  - provision/17-usc-115\nlast-updated: 2026-12-07\n"
    )

    flow = "sources: [source/title-17]\nlast-updated: 2026-12-07\n"
    appended = append_sources(flow, ["provision/17-usc-115"])
    assert appended == (
        "sources: [source/title-17, provision/17-usc-115]\n"
        "last-updated: 2026-12-07\n"
    )
    again = append_sources(appended, ["provision/17-usc-115"])
    assert again == appended

    block = "sources:\n  - source/title-17\nlast-updated: 2026-12-07\n"
    blocked = append_sources(block, ["provision/17-usc-101"])
    assert blocked == (
        "sources:\n"
        "  - source/title-17\n"
        "  - provision/17-usc-101\n"
        "last-updated: 2026-12-07\n"
    )
