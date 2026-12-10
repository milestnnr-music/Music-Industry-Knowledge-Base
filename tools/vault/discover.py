from __future__ import annotations

from fnmatch import fnmatch
from pathlib import Path

import yaml

_DEFAULT_RULES = Path(__file__).resolve().parents[2] / "schema" / "rules.yaml"


def load_rules(rules_path: Path | None = None) -> dict:
    '''Loads the rules YAML file.'''
    path = rules_path or _DEFAULT_RULES
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def is_excluded(relative: str, rules: dict) -> bool:
    '''Checks if a file path is 'excluded' from any searches/validations.'''
    relative = relative.replace("\\", "/")
    exclude = rules.get("exclude") or {}
    for p in exclude.get("paths") or []:
        if relative == p.replace("\\", "/"):
            return True
    for prefix in exclude.get("prefixes") or []:
        prefix = prefix.replace("\\", "/")
        if relative == prefix.rstrip("/") or relative.startswith(prefix):
            return True
    for pattern in exclude.get("globs") or []:
        if fnmatch(relative, pattern.replace("\\", "/")):
            return True
    return False


def iter_note_paths(vault_root: Path, rules: dict | None = None) -> list[Path]:
    '''
    Returns all of the .md files by recursively searching the vault root folder.
    Omits any files excluded in the rules.
    '''
    rules = rules or load_rules()
    paths: list[Path] = []
    for path in sorted(vault_root.rglob("*.md")):
        rel = path.relative_to(vault_root).as_posix()
        if is_excluded(rel, rules):
            continue
        paths.append(path)
    return paths
