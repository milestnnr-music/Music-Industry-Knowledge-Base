from __future__ import annotations

from fnmatch import fnmatch
from pathlib import PurePosixPath


def match_pattern(relative: str, pattern: str) -> bool:
    rel = relative.replace("\\", "/")
    pat = pattern.replace("\\", "/")
    if fnmatch(rel, pat):
        return True
    # ** in rules.yaml
    if "**" in pat:
        return fnmatch(rel, pat)
    return False


def expected_second_order(rule: dict, relative: str) -> str | None:
    if rule.get("second-order"):
        return rule["second-order"]
    seg = rule.get("second-order_from_segment")
    if seg is None:
        return None
    parts = PurePosixPath(relative).parts
    idx = int(seg) - 1
    if idx < 0 or idx >= len(parts):
        return None
    return PurePosixPath(parts[idx]).stem


def check_path_rule(
    relative: str, note_kind: str, first_order: str, second_order: str, rule: dict
) -> list[str]:
    errors: list[str] = []
    kinds = rule.get("kinds")
    if kinds and note_kind not in kinds:
        errors.append(
            f"kind {note_kind!r} not allowed here (expected one of {kinds})"
        )

    expected_fo = rule.get("first-order")
    if expected_fo and first_order != expected_fo:
        errors.append(
            f"first-order {first_order!r} does not match path rule {expected_fo!r}"
        )

    is_index = relative.endswith("_index.md")
    if not is_index:
        expected_so = expected_second_order(rule, relative)
        if expected_so and second_order != expected_so:
            errors.append(
                f"second-order {second_order!r} does not match path (expected {expected_so!r})"
            )

    return errors


def find_matching_rule(relative: str, rules: list[dict]) -> dict | None:
    rel = relative.replace("\\", "/")
    for rule in rules:
        if match_pattern(rel, rule["match"]):
            return rule
    return None