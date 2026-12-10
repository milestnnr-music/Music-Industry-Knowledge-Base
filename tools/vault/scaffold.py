from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path, PurePosixPath

import yaml

from vault.discover import load_rules
from vault.models import Kind, validate_frontmatter
from vault.path_rules import expected_second_order, find_matching_rule

SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def slugify(value: str) -> str:
    value = value.lower().strip()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    value = value.strip("-")
    return value or "untitled"


def _today() -> str:
    return date.today().isoformat()


def probe_relative(folder: str, *, index: bool = False) -> str:
    folder = folder.replace("\\", "/").strip("/")
    if index:
        return f"{folder}/_index.md"
    return f"{folder}/placeholder.md"


@dataclass
class Placement:
    relative_probe: str
    rule: dict
    allowed_kinds: list[str]
    first_order: str | None
    second_order: str | None

    def default_kind(self) -> str:
        kinds = self.allowed_kinds
        if len(kinds) == 1:
            return kinds[0]
        rel = self.relative_probe
        if rel.endswith("_index.md"):
            return Kind.moc.value
        if "entities/organizations/" in rel and "/_index.md" not in rel:
            parts = PurePosixPath(rel).parts
            if len(parts) == 3 and parts[1] == "organizations":
                return Kind.concept.value
            if len(parts) == 4 and parts[1] == "organizations":
                return Kind.example.value
        if rel.startswith("numbers/"):
            return Kind.example.value
        if rel.startswith("jargon/"):
            return Kind.concept.value
        if rel.startswith("actions/"):
            return Kind.edge.value
        if rel.startswith("inbox/") and not rel.endswith("_index.md"):
            return Kind.example.value
        return Kind.concept.value


def get_placement(
    folder: str, *, index: bool = False, rules_path: Path | None = None
) -> Placement | None:
    rules_doc = load_rules(rules_path)
    rel = probe_relative(folder, index=index)
    rule = find_matching_rule(rel, rules_doc.get("rules") or [])
    if rule is None:
        return None
    kinds = list(rule.get("kinds") or [])
    fo = rule.get("first-order")
    so = expected_second_order(rule, rel)
    if rel.endswith("_index.md") and so == "_index":
        so = _default_index_second_order(rel)
    return Placement(rel, rule, kinds, fo, so)


def _default_index_second_order(relative: str) -> str:
    if relative == "inbox/_index.md":
        return "pipeline"
    if relative == "sources/_index.md" or relative == "networks/_index.md":
        return "index"
    return "index"


def _fallback_second_order(relative: str, first_order: str) -> str | None:
    if first_order == "inbox" and not relative.endswith("_index.md"):
        return "raw"
    if first_order == "sources" and not relative.endswith("_index.md"):
        return "definitional"
    return None


def default_moc_id(relative: str) -> str:
    path = PurePosixPath(relative)
    if path.name != "_index.md":
        if path.parent.as_posix() == "networks":
            return f"moc/{path.stem}-network"
        return f"moc/{path.stem}"

    parent = path.parent.as_posix()
    if parent == "entities/organizations":
        return "moc/entities-organizations"
    if parent.startswith("entities/organizations/"):
        folder = path.parent.name
        singular = _org_folder_singular(folder)
        return f"moc/org-type-{singular}"
    if parent:
        return f"moc/{parent.replace('/', '-')}"
    return "moc/index"


def _org_folder_singular(folder: str) -> str:
    mapping = {
        "labels": "label",
        "publishers": "publisher",
        "distributors": "distributor",
        "regulators": "regulator",
        "rights-holders": "rights-holder",
        "digital-service-providers": "digital-service-provider",
        "performance-rights-organizations": "performance-rights-organization",
        "terrestrial-radio-providers": "terrestrial-radio-provider",
        "web-radio-providers": "web-radio-provider",
        "equity-holders": "equity-holder",
        "mechanical-licensing-collectives": "mechanical-licensing-collective",
    }
    if folder in mapping:
        return mapping[folder]
    if folder.endswith("s") and not folder.endswith("ss"):
        return folder[:-1]
    return folder


def default_id(kind: str, slug: str, relative: str) -> str:
    if kind == Kind.moc.value:
        return default_moc_id(relative)
    if kind == Kind.edge.value:
        return f"edge/{slug}"
    if kind in (Kind.concept.value, Kind.example.value):
        parts = PurePosixPath(relative).parts
        if (
            kind == Kind.concept.value
            and len(parts) >= 2
            and parts[0] == "entities"
            and parts[1] == "organizations"
            and not relative.endswith("_index.md")
            and len(parts) == 3
        ):
            return f"entity/{slug}"
        prefix = Kind(kind).value
        return f"{prefix}/{slug}"
    return f"{kind}/{slug}"


def default_territory(kind: str, *, inbox_raw: bool = False) -> str:
    if kind == Kind.concept.value or kind == Kind.moc.value:
        return "global"
    if inbox_raw:
        return "US"
    if kind in (Kind.example.value, Kind.edge.value, Kind.source.value):
        return "US"
    return "global"


def build_frontmatter(
    *,
    relative: str,
    kind: str,
    slug: str,
    note_id: str | None = None,
    title: str = "",
    territory: str | None = None,
    edge_type: str | None = None,
    from_id: str | None = None,
    to_id: str | None = None,
    authority: str | None = None,
    inbox_capture: bool = False,
) -> dict:
    rules_doc = load_rules()
    rule = find_matching_rule(relative, rules_doc.get("rules") or [])
    if rule is None:
        raise ValueError(f"no path rule for {relative}")

    fo = rule.get("first-order")
    if not fo:
        raise ValueError(f"path rule missing first-order for {relative}")

    so = expected_second_order(rule, relative)
    if relative.endswith("_index.md"):
        so = so if so and so != "_index" else _default_index_second_order(
            relative)
    if not so:
        so = _fallback_second_order(relative, fo)
    if not so:
        raise ValueError(f"cannot infer second-order for {relative}")

    kinds = rule.get("kinds") or []
    if kind not in kinds:
        raise ValueError(
            f"kind {kind!r} not allowed at {relative}; use one of {kinds}")

    resolved_id = note_id or default_id(kind, slug, relative)
    inbox_raw = inbox_capture or (
        fo == "inbox" and kind == Kind.example.value and not relative.endswith(
            "_index.md")
    )

    meta: dict = {
        "id": resolved_id,
        "title": title,
        "kind": kind,
        "first-order": fo,
        "second-order": so,
        "aliases": [resolved_id],
        "territory": territory or default_territory(kind, inbox_raw=inbox_raw),
        "status": "inbox" if inbox_raw else "draft",
        "sources": [],
        "related": [],
        "last-updated": _today(),
    }

    if kind == Kind.edge.value:
        if not edge_type or not from_id or not to_id:
            raise ValueError(
                "edge notes require --edge-type, --from, and --to")
        meta["edge-type"] = edge_type
        meta["from"] = from_id
        meta["to"] = to_id

    if kind == Kind.source.value:
        meta["authority"] = authority or "definitional"
        meta["url"] = ""
        meta["last-checked"] = _today()

    if inbox_raw:
        meta["confidence"] = "low"
        meta["promoted-to"] = []

    return meta


def render_note(meta: dict, *, bare_body: bool = False) -> str:
    body = "" if bare_body else "## Changelog\n\n"
    dumped = yaml.dump(
        meta,
        default_flow_style=False,
        allow_unicode=True,
        sort_keys=False,
    ).rstrip()
    return f"---\n{dumped}\n---\n{body}"


@dataclass
class NewNotePlan:
    relative: str
    absolute: Path
    meta: dict
    content: str


def plan_new_note(
    vault_root: Path,
    *,
    slug: str,
    folder: str | None = None,
    relative_path: str | None = None,
    index: bool = False,
    kind: str | None = None,
    note_id: str | None = None,
    title: str = "",
    territory: str | None = None,
    edge_type: str | None = None,
    from_id: str | None = None,
    to_id: str | None = None,
    authority: str | None = None,
    inbox_capture: bool = False,
    bare_body: bool = False,
) -> NewNotePlan:
    slug = slugify(slug)
    if not SLUG_RE.match(slug) and not index:
        raise ValueError(
            f"invalid slug {slug!r}; use lowercase letters, numbers, and hyphens")

    if relative_path:
        rel = relative_path.replace("\\", "/").lstrip("/")
    elif folder:
        folder = folder.replace("\\", "/").strip("/")
        if index:
            rel = f"{folder}/_index.md"
        else:
            rel = f"{folder}/{slug}.md"
    else:
        raise ValueError("provide --folder or --path")

    if index and relative_path is None:
        assert folder is not None
        slug_for_meta = slugify(folder.split("/")[-1] or "index")
    else:
        slug_for_meta = slug

    placement = get_placement(
        str(PurePosixPath(rel).parent.as_posix()),
        index=index or rel.endswith("_index.md"),
    )
    resolved_kind = kind or (placement.default_kind()
                             if placement else Kind.concept.value)

    if resolved_kind == Kind.edge.value and edge_type and from_id and to_id:
        from_slug = from_id.split("/")[-1]
        to_slug = to_id.split("/")[-1]
        if not relative_path and folder and not rel.endswith(f"{edge_type}--{from_slug}--{to_slug}.md"):
            edge_slug = f"{edge_type}--{from_slug}--{to_slug}"
            rel = f"{folder.rstrip('/')}/{edge_slug}.md"

    meta = build_frontmatter(
        relative=rel,
        kind=resolved_kind,
        slug=slug_for_meta,
        note_id=note_id,
        title=title,
        territory=territory,
        edge_type=edge_type,
        from_id=from_id,
        to_id=to_id,
        authority=authority,
        inbox_capture=inbox_capture,
    )

    _, err = validate_frontmatter(meta)
    if err:
        raise ValueError(f"scaffold failed validation: {err}")

    absolute = vault_root / rel
    content = render_note(meta, bare_body=bare_body)
    return NewNotePlan(relative=rel, absolute=absolute, meta=meta, content=content)


def write_new_note(plan: NewNotePlan, *, force: bool = False) -> None:
    if plan.absolute.exists() and not force:
        raise FileExistsError(plan.relative)
    plan.absolute.parent.mkdir(parents=True, exist_ok=True)
    plan.absolute.write_text(plan.content, encoding="utf-8")
