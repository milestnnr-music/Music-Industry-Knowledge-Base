from pathlib import Path

import pytest

from vault.models import validate_frontmatter
from vault.path_rules import check_path_rule, find_matching_rule
from vault.scaffold import get_placement, plan_new_note, probe_relative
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
    )
    note, err = validate_frontmatter(plan.meta)
    assert err is None
    assert note is not None
    assert note.title == ""
    assert note.id == "concept/test-topic"
    assert note.territory == "global"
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


def test_new_concept_can_omit_changelog() -> None:
    plan = plan_new_note(
        ROOT,
        slug="bare-topic",
        folder="rights/monetary",
        kind="concept",
        bare_body=True,
    )
    assert "## Changelog" not in plan.content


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