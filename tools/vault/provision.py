"""Import one U.S. Code section into a provision note.

Official source is the Office of the Law Revision Counsel (OLRC) United States
Code XML release, not the Copyright Office PDF and not Cornell's HTML.

Discovery page (the legacy ``download.shtml`` path 404s):

    https://uscode.house.gov/download.html

That page lists the current public-law release point. Each title's XML zip
follows this pattern, which ``fetch_title_xml`` repeats:

    https://uscode.house.gov/download/releasepoints/us/pl/{congress}/{law}/xml_usc{title}@{congress}-{law}.zip

The zip holds one USLM file, ``usc{title}.xml``
(namespace ``http://xml.house.gov/schemas/uslm/1.0``).

Checked on 2026-12-12, the current release point is Public Law 119-154
(December 2, 2026). Title 17:

    https://uscode.house.gov/download/releasepoints/us/pl/119/154/xml_usc17@119-154.zip

``## Amendments`` is one bullet per source-credit public law. When a Law
Revision Counsel ``note topic="amendments"`` paragraph describes that law,
the bullet uses the paragraph (citation plus what changed) and the ISO date
from the source credit. Other counsel notes become markdown footnotes.
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from xml.etree import ElementTree as ET

import yaml

USLM_NS = "http://xml.house.gov/schemas/uslm/1.0"
DOWNLOAD_PAGE = "https://uscode.house.gov/download.html"
HOUSE_ORIGIN = "https://uscode.house.gov/"

_PROVISION_ID = re.compile(
    r"^provision/(\d+)-([A-Za-z]+)-([A-Za-z0-9]+(?:-[A-Za-z0-9]+)*)$"
)
_USC_SECTION = re.compile(r"^\d+[A-Za-z]?$")
_TITLE_ZIP = re.compile(
    r"""href=["'](?P<href>download/releasepoints/us/pl/\d+/\d+/xml_usc(?P<title>\d+)@\d+-\d+\.zip)["']"""
)
_DATE_TEXT = re.compile(
    r"\b("
    r"Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|"
    r"Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|"
    r"Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?"
    r")\.?\s+(\d{1,2}),\s+(\d{4})\b",
    re.IGNORECASE,
)
_PUB_LAW = re.compile(r"Pub\.\s*L\.\s*(\d+)\s*[–—-]\s*(\d+)")
_QUOTED = re.compile(r"[“\"]([^”\"]+)[”\"]")
_DEFINITION_VERB = re.compile(
    r"\b(means|mean|includes|include|is|are|has|have|refers|refer|comprises|comprise)\b",
    re.IGNORECASE,
)
_CONTINUATION = re.compile(r"^\((?:[0-9]+|[A-Za-z]+)\)")
_YEAR_PREFIX = re.compile(r"^(\d{4})\s*[—–-]\s*")
_CREDIT_SPLIT = re.compile(
    r";\s+(?=(?:amended\s+|added\s+)?Pub\.)",
    re.IGNORECASE,
)

_MONTHS = {
    "jan": 1,
    "january": 1,
    "feb": 2,
    "february": 2,
    "mar": 3,
    "march": 3,
    "apr": 4,
    "april": 4,
    "may": 5,
    "jun": 6,
    "june": 6,
    "jul": 7,
    "july": 7,
    "aug": 8,
    "august": 8,
    "sep": 9,
    "sept": 9,
    "september": 9,
    "oct": 10,
    "october": 10,
    "nov": 11,
    "november": 11,
    "dec": 12,
    "december": 12,
}

# Heading depth follows the designation path, capped at h6.
_LEVEL = {
    "subsection": 2,
    "paragraph": 3,
    "subparagraph": 4,
    "clause": 5,
    "subclause": 6,
    "item": 6,
    "subitem": 6,
}
_FLOW = {"chapeau", "continuation", "proviso", "quotedContent", "signature"}
_SKIP_WALK = {"sourceCredit", "notes"}

_FRONTMATTER_ORDER = (
    "id",
    "title",
    "kind",
    "first-order",
    "second-order",
    "aliases",
    "territory",
    "status",
    "sources",
    "related",
    "instrument",
    "last-checked",
    "last-updated",
)

IMPORT_LINE = "Imported from the official U.S. Code."
REFRESH_LINE = "Refreshed from the official U.S. Code."


class ProvisionError(ValueError):
    """A provision id cannot be fetched or a section cannot be read."""


@dataclass(frozen=True)
class WriteResult:
    """Outcome of writing one provision note."""

    path: Path
    action: str
    relative: str = ""

    @property
    def status(self) -> str:
        return self.action


@dataclass(frozen=True)
class _Credit:
    date: str
    text: str
    laws: frozenset[str]


@dataclass(frozen=True)
class _Paragraph:
    text: str
    laws: frozenset[str]


@dataclass(frozen=True)
class _Footnote:
    number: int
    text: str
    anchor: ET.Element


def parse_provision_id(provision_id: str) -> tuple[str, int, str]:
    """``provision/17-usc-115`` -> ``('usc', 17, '115')``.

    The code token is the letters between the title number and the section.
    A U.S. Code section is digits with an optional trailing letter (``104A``).
    Other codes may carry a hyphenated section (``provision/37-cfr-385-21``).
    Anything that is not ``provision/{title}-{code}-{section}`` raises
    ``ValueError``.
    """
    match = _PROVISION_ID.fullmatch(provision_id.strip())
    if not match:
        raise ValueError(f"not a provision id: {provision_id!r}")
    title = int(match.group(1))
    code = match.group(2).lower()
    section = match.group(3)
    if code == "usc" and not _USC_SECTION.fullmatch(section):
        raise ValueError(
            f"usc section must be digits, got {section!r} in {provision_id!r}"
        )
    return code, title, section


def fetch_title_xml(title: int, *, cache_dir: Path) -> Path:
    """Download the current OLRC XML for a U.S. Code title.

    Return the extracted XML path. ``cache_dir`` stores the zip and the
    extracted file so a later call for the same release point does not
    download again. If the download page cannot be reached and a cached
    ``usc{title}.xml`` is already present, that file is returned.
    """
    if title < 1:
        raise ProvisionError(f"invalid U.S. Code title {title}")
    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    cached = _cached_title_xml(cache_dir, title)
    try:
        url = _discover_zip_url(title)
    except (OSError, urllib.error.URLError) as exc:
        if cached is not None:
            return cached
        raise ProvisionError(
            f"could not discover OLRC XML for title {title}: {exc}"
        ) from exc
    filename = url.rsplit("/", 1)[-1]
    zip_path = cache_dir / filename
    extract_dir = cache_dir / filename[: -len(".zip")]
    existing = _find_extracted_xml(extract_dir, title)
    if zip_path.is_file() and existing is not None and _zip_has_xml(zip_path):
        return existing
    _download(url, zip_path)
    extract_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as archive:
        archive.extractall(extract_dir)
    found = _find_extracted_xml(extract_dir, title)
    if found is None:
        raise ProvisionError(f"{filename} did not contain title {title} XML")
    return found


def extract_section(title_xml: Path, section: str) -> str:
    """Return the XML string of one ``section`` element."""
    try:
        root = ET.parse(title_xml).getroot()
    except ET.ParseError as exc:
        raise ProvisionError(f"invalid XML in {title_xml}: {exc}") from exc
    want = str(section)
    matches = [
        el
        for el in root.iter()
        if _local(el.tag) == "section" and _section_key(el) == want
    ]
    if not matches:
        raise ProvisionError(f"section {want} not found in {title_xml}")
    parent = _parents(root)
    for el in matches:
        if not _inside(el, {"note", "notes"}, parent):
            return ET.tostring(el, encoding="unicode")
    return ET.tostring(matches[0], encoding="unicode")


def render_usc_section(
    section_xml: str,
    *,
    provision_id: str,
    instrument: str,
    today: str,
) -> str:
    """Full markdown note for one U.S. Code section."""
    code, title_num, section = parse_provision_id(provision_id)
    if code != "usc":
        raise ProvisionError(f"no fetcher for code {code!r}")
    try:
        root = ET.fromstring(section_xml)
    except ET.ParseError as exc:
        raise ProvisionError(f"invalid section XML: {exc}") from exc
    section_el = root if _local(root.tag) == "section" else None
    if section_el is None:
        for el in root.iter():
            if _local(el.tag) == "section":
                section_el = el
                break
    if section_el is None:
        raise ProvisionError("render_usc_section expected a section element")
    key = _section_key(section_el)
    if key and key != section:
        raise ProvisionError(
            f"{provision_id} does not match XML section {key}"
        )
    heading = _section_heading(section_el, section)
    enacted, footnotes = _render_enacted(section_el)
    bullets = _amendment_bullets(section_el)
    meta = _new_meta(
        provision_id=provision_id,
        title=heading,
        title_num=title_num,
        section=section,
        instrument=instrument,
        today=today,
        status="draft",
    )
    body = _compose_body(heading, enacted, bullets, footnotes, today, imported=True)
    return _dump_frontmatter(meta) + "\n" + body


def write_provision(
    vault_root: Path,
    title_xml: Path,
    provision_id: str,
    instrument: str,
    today: str,
) -> WriteResult:
    """Create or refresh ``sources/provisions/{slug}.md``.

    ``action`` is ``created``, ``refreshed`` (enacted text, amendments, or
    footnotes changed), or ``unchanged-text`` (those parts matched; dates
    still move to ``today``).
    """
    code, _title_num, section = parse_provision_id(provision_id)
    if code != "usc":
        raise ProvisionError(f"no fetcher for code {code!r}")
    section_xml = extract_section(title_xml, section)
    rendered = render_usc_section(
        section_xml,
        provision_id=provision_id,
        instrument=instrument,
        today=today,
    )
    slug = provision_id.split("/", 1)[1]
    relative = f"sources/provisions/{slug}.md"
    path = Path(vault_root) / "sources" / "provisions" / f"{slug}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text(rendered, encoding="utf-8")
        return WriteResult(path=path, action="created", relative=relative)

    old_meta, old_body = _split_note(path.read_text(encoding="utf-8"))
    new_meta, new_body = _split_note(rendered)
    if _substance(old_body) == _substance(new_body):
        old_meta = _coerce_meta(old_meta)
        old_meta["last-checked"] = today
        old_meta["last-updated"] = today
        path.write_text(_dump_frontmatter(old_meta) + "\n" + old_body, encoding="utf-8")
        return WriteResult(path=path, action="unchanged-text", relative=relative)

    merged = _merge_refresh_meta(old_meta, new_meta, today)
    entries = _changelog_entries(old_body)
    refresh = f"- {today} — {REFRESH_LINE}"
    log = "## Changelog\n\n" + "\n".join([*entries, refresh]) + "\n"
    head = _strip_changelog(new_body).rstrip() + "\n\n"
    path.write_text(_dump_frontmatter(merged) + "\n" + head + log, encoding="utf-8")
    return WriteResult(path=path, action="refreshed", relative=relative)


def sync_provision_id(
    vault_root: Path,
    provision_id: str,
    instrument: str,
    today: str,
    *,
    cache_dir: Path,
    title_xml: Path | None = None,
) -> WriteResult:
    """Fetch (unless ``title_xml`` is given) and write one provision id."""
    code, title, _section = parse_provision_id(provision_id)
    if code != "usc":
        raise ProvisionError(f"no fetcher for code {code!r}")
    xml_path = title_xml if title_xml is not None else fetch_title_xml(
        title, cache_dir=cache_dir
    )
    return write_provision(vault_root, xml_path, provision_id, instrument, today)


def _discover_zip_url(title: int) -> str:
    request = urllib.request.Request(
        DOWNLOAD_PAGE,
        headers={"User-Agent": "music-kb-vault/usc-importer"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        html = response.read().decode("utf-8", errors="replace")
    found: list[str] = []
    for match in _TITLE_ZIP.finditer(html):
        if int(match.group("title")) == title:
            found.append(match.group("href"))
    if not found:
        raise ProvisionError(
            f"no current OLRC XML zip for title {title} on {DOWNLOAD_PAGE}"
        )
    return HOUSE_ORIGIN + found[0]


def _download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    partial = dest.with_suffix(dest.suffix + ".partial")
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "music-kb-vault/usc-importer"},
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            partial.write_bytes(response.read())
        if not _zip_has_xml(partial):
            raise ProvisionError(f"download was not a zip: {url}")
        partial.replace(dest)
    except Exception:
        partial.unlink(missing_ok=True)
        raise


def _zip_has_xml(path: Path) -> bool:
    try:
        with zipfile.ZipFile(path) as archive:
            return any(name.lower().endswith(".xml") for name in archive.namelist())
    except zipfile.BadZipFile:
        return False


def _find_extracted_xml(directory: Path, title: int) -> Path | None:
    if not directory.is_dir():
        return None
    preferred = directory / f"usc{title}.xml"
    if preferred.is_file():
        return preferred
    xmls = sorted(directory.glob("*.xml"))
    return xmls[0] if xmls else None


def _cached_title_xml(cache_dir: Path, title: int) -> Path | None:
    direct = cache_dir / f"usc{title}.xml"
    if direct.is_file():
        return direct
    found = sorted(cache_dir.glob(f"**/usc{title}.xml"))
    return found[0] if found else None


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _parents(root: ET.Element) -> dict[ET.Element, ET.Element]:
    return {child: parent for parent in root.iter() for child in parent}


def _inside(
    el: ET.Element,
    tags: set[str],
    parent: dict[ET.Element, ET.Element],
) -> bool:
    cur = parent.get(el)
    while cur is not None:
        if _local(cur.tag) in tags:
            return True
        cur = parent.get(cur)
    return False


def _section_key(el: ET.Element) -> str:
    ident = el.attrib.get("identifier", "")
    match = re.search(r"/s([^/]+)$", ident)
    if match:
        return match.group(1)
    for child in el:
        if _local(child.tag) != "num":
            continue
        value = (child.attrib.get("value") or "").strip()
        if value:
            return value
        text = normalize_ws("".join(child.itertext()))
        text = re.sub(r"^§\s*", "", text).strip(" .")
        return text
    return ""


def normalize_ws(text: str) -> str:
    text = text.replace("\u00ad", "")
    text = re.sub(r"[\u00a0\u202f\u2000-\u200b\u205f\u3000\ufeff]", " ", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]*\n[ \t]*", " ", text)
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


def _inline_text(el: ET.Element) -> str:
    parts: list[str] = []
    if el.text:
        parts.append(el.text)
    for child in list(el):
        tag = _local(child.tag)
        if tag in {"note", "notes"}:
            if child.tail:
                parts.append(child.tail)
            continue
        parts.append(_inline_text(child))
        if child.tail:
            parts.append(child.tail)
    return normalize_ws("".join(parts))


def _parse_date_text(text: str) -> str | None:
    match = _DATE_TEXT.search(text)
    if not match:
        return None
    month = _MONTHS.get(match.group(1).lower().rstrip("."))
    if month is None:
        return None
    day = int(match.group(2))
    year = int(match.group(3))
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _law_keys(text: str) -> frozenset[str]:
    return frozenset(
        f"{match.group(1)}-{match.group(2)}" for match in _PUB_LAW.finditer(text)
    )


def _clean_credit(segment: str) -> str:
    segment = re.sub(r"\x00[^\x00]*\x00", "", segment)
    segment = normalize_ws(segment)
    segment = re.sub(r"\s+,", ",", segment)
    segment = re.sub(r",(?:\s*,)+", ",", segment)
    segment = segment.strip()
    if segment.endswith(".)"):
        segment = segment[:-2].strip()
    elif segment.endswith(")") and segment.count("(") < segment.count(")"):
        segment = segment[:-1].strip()
    if segment.startswith("(") and segment.count("(") > segment.count(")"):
        segment = segment[1:].strip()
    if segment.endswith("."):
        segment = segment[:-1].strip()
    segment = re.sub(r",(?:\s*,)+", ",", segment)
    segment = re.sub(r"\s{2,}", " ", segment)
    segment = re.sub(r"\s+,", ",", segment)
    segment = re.sub(r",\s*", ", ", segment)
    return segment.strip(" ,")


def _source_credits(section_el: ET.Element) -> list[_Credit]:
    credit_el = next(
        (child for child in section_el if _local(child.tag) == "sourceCredit"),
        None,
    )
    if credit_el is None:
        return []
    parts: list[str] = []
    if credit_el.text:
        parts.append(credit_el.text)
    for child in list(credit_el):
        if _local(child.tag) == "date":
            shown = normalize_ws("".join(child.itertext()))
            iso = child.attrib.get("date") or _parse_date_text(shown) or shown
            parts.append(f"\x00{iso}\x1f{shown}\x00")
        else:
            parts.append("".join(child.itertext()))
        if child.tail:
            parts.append(child.tail)
    flat = normalize_ws("".join(parts))
    credits: list[_Credit] = []
    for segment in _CREDIT_SPLIT.split(flat):
        marker = re.search(r"\x00([^\x1f]*)\x1f([^\x00]*)\x00", segment)
        if marker:
            when = marker.group(1) or marker.group(2)
            segment = segment[: marker.start()] + segment[marker.end() :]
        else:
            parsed = _parse_date_text(segment)
            when = parsed or ""
            if parsed:
                segment = _DATE_TEXT.sub("", segment, count=1)
        text = _clean_credit(segment)
        if not text:
            continue
        credits.append(_Credit(date=when or "undated", text=text, laws=_law_keys(text)))
    return credits


def _amendment_paragraphs(section_el: ET.Element) -> list[_Paragraph]:
    paragraphs: list[_Paragraph] = []
    for note in section_el.iter():
        if _local(note.tag) != "note":
            continue
        if note.attrib.get("topic") != "amendments":
            continue
        for child in list(note):
            if _local(child.tag) != "p":
                continue
            text = _inline_text(child)
            text = _YEAR_PREFIX.sub("", text).strip()
            if not text:
                continue
            paragraphs.append(_Paragraph(text=text, laws=_law_keys(text)))
    return paragraphs


def _amendment_bullets(section_el: ET.Element) -> list[str]:
    credits = _source_credits(section_el)
    paragraphs = _amendment_paragraphs(section_el)
    if not paragraphs:
        return [f"- {credit.date} — {credit.text}" for credit in credits]
    used: set[int] = set()
    bullets: list[str] = []
    for credit in credits:
        related = [
            index
            for index, paragraph in enumerate(paragraphs)
            if index not in used and credit.laws and credit.laws & paragraph.laws
        ]
        if not related:
            bullets.append(f"- {credit.date} — {credit.text}")
            continue
        for index in related:
            used.add(index)
            bullets.append(f"- {credit.date} — {paragraphs[index].text}")
    for index, paragraph in enumerate(paragraphs):
        if index in used:
            continue
        when = "undated"
        bullets.append(f"- {when} — {paragraph.text}")
    return bullets


def _note_substance(note: ET.Element) -> str:
    """Plain text of a counsel note, with a space between a heading and the next sentence."""
    pieces: list[tuple[str, str]] = []
    if note.text and normalize_ws(note.text):
        pieces.append(("text", normalize_ws(note.text)))
    for child in list(note):
        tag = _local(child.tag)
        if tag in {"note", "notes"}:
            tail = normalize_ws(child.tail or "")
            if tail:
                pieces.append(("text", tail))
            continue
        if tag == "num" and normalize_ws("".join(child.itertext())).isdigit():
            tail = normalize_ws(child.tail or "")
            if tail:
                pieces.append(("text", tail))
            continue
        text = _inline_text(child)
        if text:
            pieces.append(("heading" if tag == "heading" else "text", text))
        tail = normalize_ws(child.tail or "")
        if tail:
            pieces.append(("text", tail))
    if not pieces:
        return ""
    out = pieces[0][1]
    prev = pieces[0][0]
    for kind, text in pieces[1:]:
        if prev == "heading" and out[-1:] not in ".!?:":
            out += ":"
        if out and text and not out.endswith(" ") and not text.startswith(" "):
            out += " "
        out += text
        prev = kind
    out = normalize_ws(out)
    return re.sub(r"^\d+\s+", "", out).strip()


def _is_footnote(note: ET.Element) -> bool:
    if note.attrib.get("topic") == "amendments":
        return False
    if note.attrib.get("role") == "crossHeading":
        return False
    for child in list(note):
        tag = _local(child.tag)
        if tag == "heading":
            if child.tail and normalize_ws(child.tail):
                return True
            continue
        if tag in {"num", "note", "notes"}:
            if child.tail and normalize_ws(child.tail):
                return True
            continue
        if _inline_text(child):
            return True
    return bool(note.text and normalize_ws(note.text))


def _collect_footnotes(section_el: ET.Element) -> list[_Footnote]:
    parent = _parents(section_el)
    structural = set(_LEVEL) | {"section"}
    found: list[tuple[ET.Element, str]] = []

    def anchor_for(note: ET.Element, *, in_notes_block: bool) -> ET.Element:
        if in_notes_block:
            return section_el
        cur = parent.get(note)
        while cur is not None:
            if _local(cur.tag) in structural:
                return cur
            cur = parent.get(cur)
        return section_el

    def walk(el: ET.Element, *, in_notes_block: bool) -> None:
        for child in list(el):
            tag = _local(child.tag)
            if tag == "sourceCredit":
                continue
            if tag == "notes":
                walk(child, in_notes_block=True)
                continue
            if tag == "note":
                if _is_footnote(child):
                    text = _note_substance(child)
                    if text:
                        found.append((anchor_for(child, in_notes_block=in_notes_block), text))
                walk(child, in_notes_block=in_notes_block)
                continue
            walk(child, in_notes_block=in_notes_block)

    walk(section_el, in_notes_block=False)
    return [
        _Footnote(number=index, text=text, anchor=anchor)
        for index, (anchor, text) in enumerate(found, start=1)
    ]


def _section_heading(section_el: ET.Element, section: str) -> str:
    for child in section_el:
        if _local(child.tag) == "heading":
            text = _clean_section_title(_inline_text(child), section)
            if text:
                return text
    return f"Section {section}"


def _clean_section_title(text: str, section: str) -> str:
    text = normalize_ws(text)
    text = re.sub(r"^§\s*[0-9A-Za-z]+\.?\s*", "", text)
    text = re.sub(rf"^{re.escape(section)}\.\s+", "", text)
    return text.strip()


def _clean_caption(text: str) -> str:
    text = normalize_ws(text)
    text = re.sub(r"\s*(?:\.—|—)\s*$", "", text)
    return text.strip()


def _num_token(el: ET.Element) -> str:
    for child in el:
        if _local(child.tag) != "num":
            continue
        value = (child.attrib.get("value") or "").strip()
        if value:
            return f"({value})"
        text = normalize_ws("".join(child.itertext()))
        if not text:
            return ""
        if text.startswith("(") and text.endswith(")"):
            return text
        return f"({text.strip('(). ')})"
    return ""


def _caption(el: ET.Element) -> str:
    for child in el:
        if _local(child.tag) == "heading":
            return _clean_caption(_inline_text(child))
    return ""


def _defined_terms(el: ET.Element, text: str) -> list[str]:
    if not text or _CONTINUATION.match(text):
        return []
    explicit = bool(re.match(r"^The terms?\b", text, re.IGNORECASE))
    if el.attrib.get("role") != "listItem" and not explicit:
        return []
    verb = _DEFINITION_VERB.search(text)
    if not verb:
        return []
    before = _QUOTED.findall(text[: verb.start()])
    terms = before or _QUOTED.findall(text[verb.end() :])[:1]
    cleaned = [term.strip() for term in terms if term.strip() and len(term.strip()) <= 120]
    return cleaned


def _is_continuation(text: str) -> bool:
    return bool(_CONTINUATION.match(text))


class _Renderer:
    def __init__(self, section_el: ET.Element) -> None:
        self.section = section_el
        self.lines: list[str] = []
        self.stack: list[ET.Element] = [section_el]
        self.container_level = 1
        self.container_path = ""
        self.term_counts = self._count_terms(section_el)
        self.footnotes = _collect_footnotes(section_el)
        self.pending: dict[int, list[int]] = {}
        for note in self.footnotes:
            self.pending.setdefault(id(note.anchor), []).append(note.number)

    def _count_terms(self, section_el: ET.Element) -> dict[str, int]:
        parent = _parents(section_el)
        counts: dict[str, int] = {}
        for el in section_el.iter():
            if _local(el.tag) != "p":
                continue
            if _inside(el, {"note", "notes", "sourceCredit"}, parent):
                continue
            for term in _defined_terms(el, _inline_text(el)):
                counts[term] = counts.get(term, 0) + 1
        return counts

    def emit_heading(self, level: int, text: str) -> None:
        level = min(6, max(2, level))
        self.lines.append(f"{'#' * level} {text}")
        self.lines.append("")

    def emit_paragraph(self, text: str) -> None:
        if not text:
            return
        markers: list[int] = []
        for anchor in self.stack:
            nums = self.pending.pop(id(anchor), None)
            if nums:
                markers.extend(nums)
        if markers:
            text = text.rstrip() + "".join(f"[^{num}]" for num in markers)
        self.lines.append(text)
        self.lines.append("")

    def render(self) -> str:
        for child in list(self.section):
            self._render_child(child)
        self._flush(self.section, caption_line=None)
        text = "\n".join(self.lines).strip()
        return re.sub(r"\n{3,}", "\n\n", text)

    def _flush(self, el: ET.Element, caption_line: int | None) -> None:
        nums = self.pending.pop(id(el), None)
        if not nums:
            return
        suffix = "".join(f"[^{num}]" for num in nums)
        if caption_line is not None:
            self.lines[caption_line] = self.lines[caption_line] + suffix
            return
        self.lines.append(suffix)
        self.lines.append("")

    def _render_child(self, el: ET.Element) -> None:
        tag = _local(el.tag)
        if tag in {"num", "heading", "sourceCredit", "notes"}:
            return
        if tag == "note":
            return
        if tag in _LEVEL:
            self._render_subunit(el)
            return
        if tag == "content":
            self._render_content(el)
            return
        if tag == "p":
            self._render_paragraphs([el])
            return
        if tag in _FLOW:
            self._render_flow(el)
            return
        if any(_local(child.tag) in _LEVEL or _local(child.tag) in {"content", "p", "chapeau"} for child in el):
            for child in list(el):
                self._render_child(child)
            return
        text = _inline_text(el)
        if text:
            self.emit_paragraph(text)

    def _render_flow(self, el: ET.Element) -> None:
        structural = set(_LEVEL) | {"content", "p", "chapeau", "continuation", "proviso"}
        blocks = [child for child in el if _local(child.tag) in structural]
        if not blocks:
            text = _inline_text(el)
            if text:
                self.emit_paragraph(text)
            return
        if el.text and normalize_ws(el.text):
            self.emit_paragraph(normalize_ws(el.text))
        for child in list(el):
            self._render_child(child)

    def _render_content(self, el: ET.Element) -> None:
        paragraphs = [child for child in el if _local(child.tag) == "p"]
        others = [
            child
            for child in el
            if _local(child.tag) not in {"p", "note", "notes"}
        ]
        if paragraphs and not others and not (el.text and normalize_ws(el.text)):
            self._render_paragraphs(paragraphs)
            return
        if paragraphs:
            lead = _inline_text_until_p(el)
            if lead:
                self.emit_paragraph(lead)
            self._render_paragraphs(paragraphs)
            return
        text = _inline_text(el)
        if text:
            self.emit_paragraph(text)

    def _render_paragraphs(self, paragraphs: list[ET.Element]) -> None:
        index = 0
        while index < len(paragraphs):
            el = paragraphs[index]
            text = _inline_text(el)
            terms = _defined_terms(el, text)
            if terms:
                level = min(6, self.container_level + 1)
                for term in terms:
                    label = term
                    if self.term_counts.get(term, 0) > 1 and self.container_path:
                        label = f"{self.container_path} {term}"
                    self.emit_heading(level, label)
                self.emit_paragraph(text)
                index += 1
                while index < len(paragraphs):
                    nxt = _inline_text(paragraphs[index])
                    if not _is_continuation(nxt):
                        break
                    self.emit_paragraph(nxt)
                    index += 1
                continue
            if text:
                self.emit_paragraph(text)
            index += 1

    def _render_subunit(self, el: ET.Element) -> None:
        token = _num_token(el)
        path = f"{self.container_path}{token}" if token else self.container_path
        level = _LEVEL[_local(el.tag)]
        if path:
            self.emit_heading(level, path)
        caption = _caption(el)
        caption_line = None
        if caption:
            self.lines.append(f"**{caption}**")
            self.lines.append("")
            caption_line = len(self.lines) - 2
        old_level, old_path = self.container_level, self.container_path
        self.container_level = level
        self.container_path = path
        self.stack.append(el)
        for child in list(el):
            if _local(child.tag) in {"num", "heading"}:
                continue
            self._render_child(child)
        self.stack.pop()
        self.container_level = old_level
        self.container_path = old_path
        self._flush(el, caption_line)


def _inline_text_until_p(el: ET.Element) -> str:
    parts: list[str] = []
    if el.text:
        parts.append(el.text)
    for child in list(el):
        if _local(child.tag) == "p":
            break
        if _local(child.tag) in {"note", "notes"}:
            if child.tail:
                parts.append(child.tail)
            continue
        parts.append(_inline_text(child))
        if child.tail:
            parts.append(child.tail)
    return normalize_ws("".join(parts))


def _render_enacted(section_el: ET.Element) -> tuple[str, list[_Footnote]]:
    renderer = _Renderer(section_el)
    return renderer.render(), renderer.footnotes


def _compose_body(
    title: str,
    enacted: str,
    bullets: list[str],
    footnotes: list[_Footnote],
    today: str,
    *,
    imported: bool,
) -> str:
    parts = [f"# {title}", ""]
    if enacted:
        parts.append(enacted.rstrip())
        parts.append("")
    parts.append("## Amendments")
    parts.append("")
    for bullet in bullets:
        parts.append(bullet)
    if bullets:
        parts.append("")
    for note in footnotes:
        parts.append(f"[^{note.number}]: {note.text}")
        parts.append("")
    parts.append("## Changelog")
    parts.append("")
    if imported:
        parts.append(f"- {today} — {IMPORT_LINE}")
    text = "\n".join(parts).strip() + "\n"
    return re.sub(r"\n{3,}", "\n\n", text)


def _citation_alias(title_num: int, section: str) -> str:
    return f"{title_num} U.S.C. \u00a7 {section}"


def _new_meta(
    *,
    provision_id: str,
    title: str,
    title_num: int,
    section: str,
    instrument: str,
    today: str,
    status: str,
) -> dict:
    return {
        "id": provision_id,
        "title": title,
        "kind": "provision",
        "first-order": "sources",
        "second-order": "provisions",
        "aliases": [provision_id, _citation_alias(title_num, section)],
        "territory": "US",
        "status": status,
        "sources": [],
        "related": [],
        "instrument": instrument,
        "last-checked": today,
        "last-updated": today,
    }


def _yaml_scalar(value: str) -> str:
    if value == "":
        return '""'
    if (
        value.lower() in {"null", "true", "false", "yes", "no", "~"}
        or value[0] in "-?&*!|>%@`'\""
        or any(char in value for char in ":{}[]&*!|>%@`'\",#")
        or value != value.strip()
    ):
        return json.dumps(value, ensure_ascii=False)
    return value


def _as_text(value: object) -> str:
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return str(value)


def _dump_frontmatter(meta: dict) -> str:
    keys = [key for key in _FRONTMATTER_ORDER if key in meta]
    keys.extend(key for key in meta if key not in keys)
    lines = ["---"]
    for key in keys:
        value = meta[key]
        if isinstance(value, list):
            if not value:
                lines.append(f"{key}: []")
                continue
            lines.append(f"{key}:")
            for item in value:
                lines.append(f"  - {_yaml_scalar(_as_text(item))}")
            continue
        if value is None:
            lines.append(f"{key}: null")
            continue
        lines.append(f"{key}: {_yaml_scalar(_as_text(value))}")
    lines.append("---")
    return "\n".join(lines) + "\n"


def _split_note(text: str) -> tuple[dict, str]:
    if not text.startswith("---\n"):
        raise ProvisionError("provision note is missing frontmatter")
    end = text.find("\n---\n", 3)
    if end == -1:
        raise ProvisionError("provision note frontmatter is not closed")
    raw = text[4:end]
    body = text[end + len("\n---\n") :]
    loaded = yaml.safe_load(raw) or {}
    if not isinstance(loaded, dict):
        raise ProvisionError("provision frontmatter is not a mapping")
    return loaded, body


def _coerce_meta(meta: dict) -> dict:
    coerced: dict = {}
    for key, value in meta.items():
        if isinstance(value, list):
            coerced[key] = [_as_text(item) for item in value]
        elif value is None:
            coerced[key] = None
        else:
            coerced[key] = _as_text(value)
    return coerced


def _merge_refresh_meta(old: dict, new: dict, today: str) -> dict:
    merged = _coerce_meta(new)
    old_coerced = _coerce_meta(old)
    if "status" in old_coerced:
        merged["status"] = old_coerced["status"]
    aliases = list(merged.get("aliases") or [])
    for alias in old_coerced.get("aliases") or []:
        if alias not in aliases:
            aliases.append(alias)
    merged["aliases"] = aliases
    for key in ("sources", "related"):
        if key in old_coerced:
            merged[key] = old_coerced[key]
    merged["last-checked"] = today
    merged["last-updated"] = today
    return merged


def _substance(body: str) -> str:
    return re.sub(r"\s+", " ", _strip_changelog(body)).strip()


def _strip_changelog(body: str) -> str:
    match = re.search(r"^## Changelog\s*$", body, re.MULTILINE)
    if not match:
        return body
    return body[: match.start()]


def _changelog_entries(body: str) -> list[str]:
    match = re.search(r"^## Changelog\s*$", body, re.MULTILINE)
    if not match:
        return []
    return [
        line
        for line in body[match.end() :].splitlines()
        if line.startswith("- ")
    ]
