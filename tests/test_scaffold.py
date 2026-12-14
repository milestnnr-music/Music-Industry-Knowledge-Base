from datetime import date
from pathlib import Path

import pytest

from vault.models import validate_frontmatter
from vault.path_rules import check_path_rule, find_matching_rule
from vault.scaffold import (
    build_frontmatter,
    default_id,
    default_territory,
    get_placement,
    plan_new_note,
    probe_relative,
    render_body,
)
from vault.discover import load_rules

ROOT = Path(__file__).resolve().parents[1]


def test_probe_placement_rights_monetary() -> None:
    placement = get_placement("rights/monetary")
    assert placement is not None
    assert "concept" in placement.allowed_kinds
    assert placement.second_order == "monetary"


def test_probe_placement_rights_executive() -> None:
    placement = get_placement("rights/executive")
    assert placement is not None
    assert placement.second_order == "executive"


def test_rights_contractual_folder_unmatched() -> None:
    placement = get_placement("rights/contractual")
    assert placement is None


def test_new_concept_scaffold_validates() -> None:
    plan = plan_new_note(
        ROOT,
        slug="test-topic",
        folder="rights/monetary",
        kind="concept",
        subject="concept/composition",
        use="concept/reproduction",
    )
    note, err = validate_frontmatter(plan.meta)
    assert err is None
    assert note is not None
    assert note.title == ""
    assert note.id == "concept/test-topic"
    assert note.territory == "global"
    assert note.subject == "concept/composition"
    assert note.use == "concept/reproduction"
    assert "subject: concept/composition" in plan.content
    assert "use: concept/reproduction" in plan.content
    rules = load_rules()["rules"]
    rule = find_matching_rule(plan.relative, rules)
    assert rule is not None
    assert not check_path_rule(
        plan.relative,
        note.kind.value,
        note.first_order,
        note.second_order,
        rule,
    )
    assert "## Changelog" in plan.content
    assert 'title: ""' in plan.content or "title: ''" in plan.content
    assert "# Test topic\n" in plan.content
    for heading in (
        "## Scope",
        "## Related rights and objects",
        "## Open questions",
        "## Changelog",
    ):
        assert heading in plan.content
    assert f"{date.today().isoformat()} — Created from concept template." in plan.content
    assert "REPLACE Title" not in plan.content
    assert "{{date:" not in plan.content


def test_new_concept_uses_title_for_heading() -> None:
    plan = plan_new_note(
        ROOT,
        slug="test-topic",
        folder="rights/monetary",
        kind="concept",
        title="Mechanical royalty",
        subject="concept/composition",
        use="concept/reproduction",
    )
    assert "# Mechanical royalty\n" in plan.content
    assert "title: Mechanical royalty" in plan.content


def test_new_example_uses_template_headings() -> None:
    plan = plan_new_note(
        ROOT,
        slug="sample-rate",
        folder="numbers/nominal",
        kind="example",
        territory="UK",
    )
    for heading in ("## Facts", "## Notes", "## Changelog"):
        assert heading in plan.content
    assert "# Sample rate\n" in plan.content
    assert "in **UK**" in plan.content
    assert "| Territory | UK |" in plan.content
    assert "Created from example template." in plan.content
    assert "concept/RELATED-CONCEPT" in plan.content


def test_new_edge_uses_template_headings() -> None:
    plan = plan_new_note(
        ROOT,
        slug="ignored",
        folder="actions/associative",
        kind="edge",
        edge_type="pays",
        from_id="entity/digital-service-provider",
        to_id="entity/mechanical-licensing-collective",
        subject="concept/composition",
        use="concept/reproduction",
    )
    for heading in ("## Mechanism", "## Diagrams", "## Changelog"):
        assert heading in plan.content
    assert "[[entity/digital-service-provider]]" in plan.content
    assert "[[entity/mechanical-licensing-collective]]" in plan.content
    assert "*pays*" in plan.content
    assert "# Digital service provider → Mechanical licensing collective (pays)\n" in plan.content
    assert "REPLACE" not in plan.content
    assert "Created from edge template." in plan.content


def test_new_source_uses_template_headings() -> None:
    plan = plan_new_note(
        ROOT,
        slug="some-statute",
        folder="sources/definitional",
        kind="source",
    )
    assert plan.relative == "sources/definitional/some-statute.md"
    assert plan.meta["second-order"] == "definitional"
    assert plan.meta["authority"] == "definition"
    for heading in ("## Good for", "## Do not use for", "## Takeaways", "## Changelog"):
        assert heading in plan.content
    assert "# Some statute\n" in plan.content
    assert "Created from source template." in plan.content
    assert "REPLACE Source title" not in plan.content


def test_new_moc_without_template_has_heading_and_changelog() -> None:
    plan = plan_new_note(
        ROOT,
        slug="labels",
        folder="entities/organizations/test-type",
        index=True,
        kind="moc",
    )
    assert "# Test type\n" in plan.content
    assert "## Changelog" in plan.content
    assert "Created." in plan.content


def test_missing_template_falls_back_to_heading(tmp_path: Path) -> None:
    plan = plan_new_note(
        tmp_path,
        slug="test-topic",
        folder="rights/monetary",
        kind="concept",
        subject="concept/composition",
        use="concept/reproduction",
    )
    assert "## Scope" not in plan.content
    assert "# Test topic\n" in plan.content
    assert "## Changelog" in plan.content


def test_new_concept_can_omit_changelog() -> None:
    plan = plan_new_note(
        ROOT,
        slug="bare-topic",
        folder="rights/monetary",
        kind="concept",
        bare_body=True,
        subject="concept/composition",
        use="concept/reproduction",
    )
    assert "## Changelog" not in plan.content
    assert "## Scope" not in plan.content


def test_new_entity_type_scaffold() -> None:
    plan = plan_new_note(
        ROOT,
        slug="booking-agent",
        folder="entities/organizations",
        kind="concept",
        bare_body=True,
    )
    assert plan.meta["id"] == "entity/booking-agent"
    assert plan.meta["first-order"] == "entities"


def test_new_edge_requires_endpoints() -> None:
    with pytest.raises(ValueError, match="edge notes require"):
        plan_new_note(
            ROOT,
            slug="ignored",
            folder="actions/associative",
            kind="edge",
            bare_body=True,
        )


def test_new_edge_with_endpoints() -> None:
    plan = plan_new_note(
        ROOT,
        slug="ignored",
        folder="actions/associative",
        kind="edge",
        edge_type="pays",
        from_id="entity/digital-service-provider",
        to_id="entity/mechanical-licensing-collective",
        subject="concept/composition",
        use="concept/reproduction",
        bare_body=True,
    )
    assert plan.relative.endswith("pays--digital-service-provider--mechanical-licensing-collective.md")
    note, err = validate_frontmatter(plan.meta)
    assert err is None


def test_new_moc_index() -> None:
    plan = plan_new_note(
        ROOT,
        slug="labels",
        folder="entities/organizations/test-type",
        index=True,
        kind="moc",
        bare_body=True,
    )
    assert plan.relative == "entities/organizations/test-type/_index.md"
    assert plan.meta["kind"] == "moc"
    assert plan.meta["id"] == "moc/org-type-test-type"


def test_probe_placement_licenses() -> None:
    musical = get_placement("licenses/musical")
    assert musical is not None
    assert musical.first_order == "licenses"
    assert musical.second_order == "musical"
    assert musical.allowed_kinds == ["concept"]
    assert musical.default_kind() == "concept"

    nonmusical = get_placement("licenses/nonmusical")
    assert nonmusical is not None
    assert nonmusical.first_order == "licenses"
    assert nonmusical.second_order == "nonmusical"
    assert nonmusical.allowed_kinds == ["concept"]


def test_new_musical_license_requires_subject_and_use() -> None:
    with pytest.raises(ValueError, match="--subject and --use"):
        plan_new_note(
            ROOT,
            slug="sync-license",
            folder="licenses/musical",
            kind="concept",
            bare_body=True,
        )


def test_new_musical_license_scaffold_validates() -> None:
    plan = plan_new_note(
        ROOT,
        slug="sync-license",
        folder="licenses/musical",
        kind="concept",
        subject="concept/composition",
        use="concept/audiovisual",
        bare_body=True,
    )
    assert plan.relative == "licenses/musical/sync-license.md"
    assert plan.meta["first-order"] == "licenses"
    assert plan.meta["second-order"] == "musical"
    assert plan.meta["subject"] == "concept/composition"
    assert plan.meta["use"] == "concept/audiovisual"
    note, err = validate_frontmatter(plan.meta)
    assert err is None
    assert note is not None
    rules = load_rules()["rules"]
    rule = find_matching_rule(plan.relative, rules)
    assert rule is not None
    assert rule["require"] == ["subject", "use"]
    assert not check_path_rule(
        plan.relative,
        note.kind.value,
        note.first_order,
        note.second_order,
        rule,
    )


def test_new_nonmusical_license_rejects_subject() -> None:
    with pytest.raises(ValueError, match="only for"):
        plan_new_note(
            ROOT,
            slug="likeness",
            folder="licenses/nonmusical",
            kind="concept",
            subject="concept/composition",
            use="concept/reproduction",
            bare_body=True,
        )


def test_new_nonmusical_license_scaffold_validates() -> None:
    plan = plan_new_note(
        ROOT,
        slug="likeness",
        folder="licenses/nonmusical",
        kind="concept",
        bare_body=True,
    )
    assert plan.relative == "licenses/nonmusical/likeness.md"
    assert plan.meta["first-order"] == "licenses"
    assert plan.meta["second-order"] == "nonmusical"
    assert "subject" not in plan.meta
    assert "use" not in plan.meta
    note, err = validate_frontmatter(plan.meta)
    assert err is None
    assert note is not None


def test_new_rights_note_repeats_subject() -> None:
    plan = plan_new_note(
        ROOT,
        slug="reproduction-right",
        folder="rights/executive",
        kind="concept",
        subject=["concept/composition", "concept/sound-recording"],
        use="concept/reproduction",
        bare_body=True,
    )
    assert plan.meta["subject"] == [
        "concept/composition",
        "concept/sound-recording",
    ]
    assert plan.meta["use"] == "concept/reproduction"
    note, err = validate_frontmatter(plan.meta)
    assert err is None
    assert note is not None


def test_new_license_rejects_repeated_subject() -> None:
    with pytest.raises(ValueError, match="only rights notes may repeat"):
        plan_new_note(
            ROOT,
            slug="both",
            folder="licenses/musical",
            kind="concept",
            subject=["concept/composition", "concept/sound-recording"],
            use="concept/reproduction",
            bare_body=True,
        )


def test_new_rights_note_requires_subject_and_use() -> None:
    with pytest.raises(ValueError, match="--subject and --use"):
        plan_new_note(
            ROOT,
            slug="bare-right",
            folder="rights/monetary",
            kind="concept",
            bare_body=True,
        )


def test_new_pays_edge_requires_subject_and_use() -> None:
    with pytest.raises(ValueError, match="--subject and --use"):
        plan_new_note(
            ROOT,
            slug="ignored",
            folder="actions/associative",
            kind="edge",
            edge_type="pays",
            from_id="entity/digital-service-provider",
            to_id="entity/mechanical-licensing-collective",
            bare_body=True,
        )


def test_new_collects_for_edge_omits_subject() -> None:
    plan = plan_new_note(
        ROOT,
        slug="ignored",
        folder="actions/associative",
        kind="edge",
        edge_type="collects-for",
        from_id="entity/publisher",
        to_id="concept/mechanical-royalty",
        bare_body=True,
    )
    assert "subject" not in plan.meta
    assert "use" not in plan.meta
    assert "enforcement" not in plan.meta
    note, err = validate_frontmatter(plan.meta)
    assert err is None
    assert note is not None


def test_new_use_defaults_both_sides() -> None:
    plan = plan_new_note(
        ROOT,
        slug="stage-show",
        folder="uses",
        bare_body=True,
    )
    assert plan.meta["id"] == "concept/stage-show"
    assert plan.meta["first-order"] == "uses"
    assert plan.meta["second-order"] == "activity"
    assert plan.meta["sides"] == [
        "concept/composition",
        "concept/sound-recording",
    ]
    note, err = validate_frontmatter(plan.meta)
    assert err is None


def test_provision_scaffold_sets_last_checked_without_instrument() -> None:
    placement = get_placement("sources/provisions")
    assert placement is not None
    assert placement.allowed_kinds == ["provision"]
    assert placement.first_order == "sources"
    assert placement.second_order == "provisions"
    assert placement.default_kind() == "provision"

    relative = "sources/provisions/17-usc-102.md"
    assert default_id("provision", "17-usc-102", relative) == "provision/17-usc-102"
    assert default_territory("provision") == "US"

    meta = build_frontmatter(
        relative=relative,
        kind="provision",
        slug="17-usc-102",
    )
    assert meta["id"] == "provision/17-usc-102"
    assert meta["first-order"] == "sources"
    assert meta["second-order"] == "provisions"
    assert meta["territory"] == "US"
    assert meta["status"] == "draft"
    assert meta["last-checked"] == date.today().isoformat()
    assert "instrument" not in meta
    assert "authority" not in meta
    assert "subject" not in meta
    assert "provisions" not in meta

    body = render_body(ROOT, meta, slug="17-usc-102")
    assert "Enacted text." in body
    assert "## Amendments" in body
    assert "[^1]: Footnote." in body
    assert "## Changelog" in body
    assert f"{date.today().isoformat()} — Created from provision template." in body
    assert "REPLACE Title" not in body


def test_provisions_path_rule_precedes_sources_glob() -> None:
    placement = get_placement("sources")
    assert placement is not None
    assert placement.allowed_kinds == ["moc"]
    rules = load_rules()["rules"]
    provision_rule = find_matching_rule("sources/provisions/17-usc-102.md", rules)
    assert provision_rule is not None
    assert provision_rule["kinds"] == ["provision"]
    assert provision_rule["second-order"] == "provisions"
    assert provision_rule["require"] == ["instrument"]
    source_rule = find_matching_rule(
        "sources/definitional/copyright-act-us-1976.md", rules
    )
    assert source_rule is not None
    assert source_rule["kinds"] == ["source"]
    assert source_rule["second-order"] == "definitional"
    flat = find_matching_rule("sources/copyright-act-us-1976.md", rules)
    assert flat is not None
    assert flat["kinds"] == ["moc"]


def test_source_type_folder_sets_second_order_and_authority() -> None:
    placement = get_placement("sources/summary")
    assert placement is not None
    assert placement.allowed_kinds == ["source"]
    assert placement.first_order == "sources"
    assert placement.second_order == "summary"
    assert placement.default_kind() == "source"
    plan = plan_new_note(
        ROOT,
        slug="a-blog-post",
        folder="sources/summary",
        kind="source",
        authority="summary",
        bare_body=True,
    )
    assert plan.relative == "sources/summary/a-blog-post.md"
    assert plan.meta["second-order"] == "summary"
    assert plan.meta["authority"] == "summary"
    note, err = validate_frontmatter(plan.meta)
    assert err is None


def test_new_use_index_omits_sides() -> None:
    plan = plan_new_note(
        ROOT,
        slug="uses",
        folder="uses",
        index=True,
        bare_body=True,
    )
    assert plan.meta["kind"] == "moc"
    assert plan.meta["id"] == "moc/uses"
    assert plan.meta["second-order"] == "activity"
    assert "sides" not in plan.meta
    assert "subject" not in plan.meta
    note, err = validate_frontmatter(plan.meta)
    assert err is None