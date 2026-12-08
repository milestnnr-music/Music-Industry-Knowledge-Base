from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import frontmatter


@dataclass
class ParsedNote:
    path: Path
    relative: str
    metadata: dict
    body: str


def parse_note(path: Path, vault_root: Path) -> ParsedNote | None:
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        return None
    post = frontmatter.loads(text)
    meta = dict(post.metadata) if post.metadata else {}
    if not meta:
        return None
    return ParsedNote(
        path=path,
        relative=path.relative_to(vault_root).as_posix(),
        metadata=meta,
        body=post.content or "",
    )