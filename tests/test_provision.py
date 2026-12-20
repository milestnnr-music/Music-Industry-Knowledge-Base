from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

from vault.provision import (
    ProvisionError,
    _defined_terms,
    extract_section,
    parse_provision_id,
    render_usc_section,
    sync_provision_id,
    write_provision,
)

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "usc" / "t17-s101-mini.xml"
PROVISION_ID = "provision/17-usc-101"
INSTRUMENT = "source/copyright-act-us-1976"
TODAY = "2026-12-12"


def _markdown() -> str:
    section_xml = extract_section(FIXTURE, "101")
    return render_usc_section(
        section_xml,
        provision_id=PROVISION_ID,
        instrument=INSTRUMENT,
        today=TODAY,
    )


def _amendment_lines(markdown: str) -> list[str]:
    start = markdown.index("## Amendments")
    rest = markdown[start:]
    end = len(rest)
    for marker in ("\n[^", "\n## Changelog"):
        found = rest.find(marker)
        if found != -1:
            end = min(end, found)
    return [line for line in rest[:end].splitlines() if line.startswith("- ")]


def _footnote_lines(markdown: str) -> list[str]:
    return [line for line in markdown.splitlines() if line.startswith("[^")]


def test_parse_provision_id() -> None:
    assert parse_provision_id("provision/17-usc-115") == ("usc", 17, "115")
    assert parse_provision_id("provision/17-usc-104A") == ("usc", 17, "104A")
    assert parse_provision_id("provision/37-cfr-385-21") == ("cfr", 37, "385-21")
    with pytest.raises(ValueError):
        parse_provision_id("concept/sound-recording")


def test_cfr_dispatcher_rejects_unknown_code(tmp_path: Path) -> None:
    with pytest.raises((ProvisionError, ValueError), match="no fetcher for code 'cfr'"):
        sync_provision_id(
            tmp_path,
            "provision/37-cfr-385-21",
            "source/cfr-title-37",
            TODAY,
            cache_dir=tmp_path,
        )


def test_fixture_renders_contract() -> None:
    markdown = _markdown()
    lines = markdown.splitlines()

    assert "id: provision/17-usc-101" in lines
    assert "instrument: source/copyright-act-us-1976" in lines
    assert "status: draft" in lines
    assert "17 U.S.C. § 101" in markdown
    assert "title: Definitions" in lines
    assert "# Definitions" in lines

    assert "## (a)" in lines
    assert "### (a)(1)" in lines
    assert "#### (a)(1)(A)" in lines
    assert "## sound recordings" in lines
    assert "## (a) Exclusive rights" not in markdown
    assert "**Exclusive rights**" in lines
    assert "**Reproduce**" in lines

    bullets = _amendment_lines(markdown)
    assert len(bullets) == 2
    assert bullets[0].startswith("- 1976-10-19 — ")
    assert "Pub. L. 94–553" in bullets[0]
    assert "90 Stat. 2541" in bullets[0]
    assert bullets[1].startswith("- 2018-10-11 — ")
    assert "Pub. L. 115–264" in bullets[1]

    footnotes = _footnote_lines(markdown)
    assert len(footnotes) == 1
    assert footnotes[0].startswith("[^1]:")
    assert "This editorial note is not an amendment credit." in footnotes[0]
    assert "Pub. L." not in footnotes[0]
    assert "90 Stat. 2541" not in footnotes[0]
    assert "sourceCredit" not in footnotes[0]

    chapeau = next(line for line in lines if line.startswith("Except as otherwise"))
    assert chapeau.endswith("[^1]")
    assert "- 2026-12-12 — Imported from the official U.S. Code." in lines


def test_refresh_identical_substance_does_not_duplicate_changelog(tmp_path: Path) -> None:
    vault = tmp_path / "vault"
    first = write_provision(vault, FIXTURE, PROVISION_ID, INSTRUMENT, TODAY)
    assert first.action == "created"
    assert first.relative == "sources/provisions/17-usc-101.md"
    original = first.path.read_text(encoding="utf-8")
    assert original.count("Imported from the official U.S. Code.") == 1

    edited = original.replace("status: draft", "status: reviewed")
    edited = edited.replace(
        "  - 17 U.S.C. § 101\n",
        "  - 17 U.S.C. § 101\n  - Definitions section\n",
    )
    first.path.write_text(edited, encoding="utf-8")

    second = write_provision(vault, FIXTURE, PROVISION_ID, INSTRUMENT, "2026-12-13")
    assert second.action == "unchanged-text"
    refreshed = second.path.read_text(encoding="utf-8")
    assert refreshed == edited
    assert refreshed.count("Imported from the official U.S. Code.") == 1
    assert "Refreshed from the official U.S. Code." not in refreshed
    assert "status: reviewed" in refreshed
    assert "Definitions section" in refreshed
    assert "last-checked: 2026-12-12" in refreshed
    assert "last-updated: 2026-12-12" in refreshed


def test_source_credit_splits_added_and_amended() -> None:
    section_xml = """
    <section xmlns="http://xml.house.gov/schemas/uslm/1.0" identifier="/us/usc/t17/s512">
      <num value="512">§ 512.</num>
      <heading>Limitations on liability relating to material online</heading>
      <subsection>
        <num value="a">(a)</num>
        <content>A service provider shall not be liable for monetary relief.</content>
      </subsection>
      <sourceCredit>(Added <ref>Pub. L. 105–304, title II, § 202(a)</ref>, <date date="1998-10-28">Oct. 28, 1998</date>, <ref>112 Stat. 2877</ref>; amended <ref>Pub. L. 106–44, § 1(d)</ref>, <date date="1999-08-05">Aug. 5, 1999</date>, <ref>113 Stat. 222</ref>; <ref>Pub. L. 111–295, § 3(a)</ref>, <date date="2010-12-09">Dec. 9, 2010</date>, <ref>124 Stat. 3180</ref>.)</sourceCredit>
      <notes>
        <note topic="amendments">
          <heading>Amendments</heading>
          <p>2010—Subsec. (c)(2). Pub. L. 111–295 struck out a clause.</p>
          <p>1999—Subsec. (e). Pub. L. 106–44 substituted a heading.</p>
        </note>
        <note topic="editorialNotes">
          <p>Counsel note placed beside the text.</p>
        </note>
      </notes>
    </section>
    """
    markdown = render_usc_section(
        section_xml,
        provision_id="provision/17-usc-512",
        instrument=INSTRUMENT,
        today=TODAY,
    )
    bullets = _amendment_lines(markdown)
    assert [line.split(" — ", 1)[0] for line in bullets] == [
        "- 1998-10-28",
        "- 1999-08-05",
        "- 2010-12-09",
    ]
    assert "Added Pub. L. 105–304" in bullets[0]
    assert "substituted a heading" in bullets[1]
    assert "struck out a clause" in bullets[2]
    footnotes = _footnote_lines(markdown)
    assert len(footnotes) == 1
    assert "Counsel note placed beside the text." in footnotes[0]
    assert "struck out a clause" not in footnotes[0]


def test_refers_and_comprises_are_definition_verbs() -> None:
    owner = ET.Element("p", {"role": "listItem"})
    owner.text = (
        "“Copyright owner”, with respect to any one of the exclusive rights "
        "comprised in a copyright, refers to the owner of that particular right."
    )
    assert _defined_terms(owner, owner.text) == ["Copyright owner"]

    states = ET.Element("p", {"role": "listItem"})
    states.text = (
        "The “United States”, when used in a geographical sense, comprises "
        "the several States."
    )
    assert _defined_terms(states, states.text) == ["United States"]


def test_refresh_changed_text_appends_changelog(tmp_path: Path) -> None:
    vault = tmp_path / "vault"
    write_provision(vault, FIXTURE, PROVISION_ID, INSTRUMENT, TODAY)
    changed = FIXTURE.read_text(encoding="utf-8").replace(
        "musical, spoken, or other sounds",
        "musical sounds only",
    )
    xml_path = tmp_path / "changed.xml"
    xml_path.write_text(changed, encoding="utf-8")

    result = write_provision(vault, xml_path, PROVISION_ID, INSTRUMENT, "2026-12-13")
    assert result.action == "refreshed"
    text = result.path.read_text(encoding="utf-8")
    assert "musical sounds only" in text
    assert "status: draft" in text
    assert "- 2026-12-12 — Imported from the official U.S. Code." in text
    assert "- 2026-12-13 — Refreshed from the official U.S. Code." in text
    assert text.count("Imported from the official U.S. Code.") == 1
    assert text.count("Refreshed from the official U.S. Code.") == 1
