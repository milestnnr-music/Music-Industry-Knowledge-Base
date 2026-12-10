from __future__ import annotations

import re
from datetime import date, datetime
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ID_PREFIX_BY_KIND = {
    "concept": "concept/",
    "example": "example/",
    "edge": "edge/",
    "source": "source/",
    "moc": "moc/",
}


class Kind(str, Enum):
    '''The types of possible notes'''
    concept = "concept"
    example = "example"
    edge = "edge"
    source = "source"
    moc = "moc"


class Status(str, Enum):
    '''The types of possible note statuses'''
    draft = "draft"
    reviewed = "reviewed"
    authoritative = "authoritative"
    inbox = "inbox"


class Authority(str, Enum):
    '''The types of note authority.'''
    historical = "historical"
    definitional = "definitional"
    speculative = "speculative"
    feed = "feed"


class ChangeState(str, Enum):
    '''The types of changes being made on the database'''
    active = "active"
    proposed = "proposed"
    scheduled = "scheduled"


def _coerce_list(value: Any) -> list:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


class NoteFrontmatter(BaseModel):
    """Validated frontmatter; extra keys allowed for future fields (networks, etc.)."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: str
    title: str
    kind: Kind
    first_order: str = Field(alias="first-order")
    second_order: str = Field(alias="second-order")
    aliases: list[str]
    territory: str
    status: Status
    sources: list[str]
    related: list[str]
    # required; coerced from YAML date
    last_updated: str = Field(alias="last-updated")

    edge_type: str | None = Field(default=None, alias="edge-type")
    from_id: str | None = Field(default=None, alias="from")
    to_id: str | None = Field(default=None, alias="to")
    since: str | int | None = None
    until: str | int | None = None
    authority: Authority | None = None
    url: str | None = None
    last_checked: str | None = Field(default=None, alias="last-checked")
    implements: str | None = None
    effective: str | None = None
    ceases: str | None | Literal["null"] = None
    change_state: ChangeState | None = Field(
        default=None, alias="change-state")

    @field_validator("aliases", "sources", "related", mode="before")
    @classmethod
    def lists(cls, value: Any) -> list:
        return _coerce_list(value)

    @field_validator("last_updated", "last_checked", "effective", mode="before")
    @classmethod
    def coerce_date_fields(cls, value: Any) -> str | None:
        if value is None or value == "":
            return None if value == "" else value
        if isinstance(value, datetime):
            return value.date().isoformat()
        if isinstance(value, date):
            return value.isoformat()
        return str(value)

    @field_validator("last_updated", "last_checked", "effective", mode="after")
    @classmethod
    def validate_optional_date(cls, value: str | None) -> str | None:
        if value is None:
            return value
        if not DATE_RE.match(value):
            raise ValueError(f"expected YYYY-MM-DD, got {value!r}")
        return value

    @model_validator(mode="after")
    def kind_rules(self) -> NoteFrontmatter:
        if self.id not in self.aliases:
            raise ValueError(f"id {self.id!r} must appear in aliases")

        if self.kind == Kind.concept and self.territory != "global":
            raise ValueError("concept notes must use territory: global")

        if self.kind == Kind.edge:
            if not self.edge_type:
                raise ValueError("edge notes require edge-type")
            if not self.from_id:
                raise ValueError("edge notes require from")
            if not self.to_id:
                raise ValueError("edge notes require to")

        if self.kind == Kind.source and self.authority is None:
            raise ValueError("source notes require authority")

        if self.id.startswith("entity/"):
            if self.kind not in (Kind.concept, Kind.example):
                raise ValueError(
                    "entity/* ids must be kind concept or example")
        else:
            expected_prefix = ID_PREFIX_BY_KIND.get(self.kind.value)
            if expected_prefix and not self.id.startswith(expected_prefix):
                raise ValueError(
                    f"kind {self.kind.value!r} usually uses id prefix {expected_prefix!r}, got {self.id!r}"
                )

        if self.kind == Kind.example and self.territory == "global":
            raise ValueError("example notes must not use territory: global")

        if self.kind == Kind.moc and self.status == Status.inbox:
            raise ValueError("moc notes should not use status: inbox")

        return self


def validate_frontmatter(metadata: dict) -> tuple[NoteFrontmatter | None, str | None]:
    try:
        return NoteFrontmatter.model_validate(metadata), None
    except Exception as exc:  # pydantic ValidationError
        return None, str(exc)
