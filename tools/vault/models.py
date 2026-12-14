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
    "provision": "provision/",
    "moc": "moc/",
}


class Kind(str, Enum):
    '''The types of possible notes'''
    concept = "concept"
    example = "example"
    edge = "edge"
    source = "source"
    provision = "provision"
    moc = "moc"


class Status(str, Enum):
    '''The types of possible note statuses'''
    draft = "draft"
    reviewed = "reviewed"
    authoritative = "authoritative"
    inbox = "inbox"


class Authority(str, Enum):
    '''How far a source note can be trusted. Most authoritative first.'''
    definition = "definition"
    summary = "summary"
    speculation = "speculation"


class ChangeState(str, Enum):
    '''The types of changes being made on the database'''
    active = "active"
    proposed = "proposed"
    scheduled = "scheduled"


class EdgeType(str, Enum):
    '''How an edge note relates its endpoints.'''
    regulates = "regulates"
    licenses = "licenses"
    collects_for = "collects-for"
    owns = "owns"
    pays = "pays"
    partners_with = "partners-with"


LEGAL_SUBJECT_IDS = (
    "concept/composition",
    "concept/sound-recording",
)
ENFORCEMENT_IDS = (
    "concept/negociated",
    "concept/required",
    "concept/regular",
    "concept/standard",
)
_LEGAL_SUBJECTS = frozenset(LEGAL_SUBJECT_IDS)
_ENFORCEMENT_IDS = frozenset(ENFORCEMENT_IDS)
_LICENSE_OR_PAY = frozenset({EdgeType.licenses, EdgeType.pays})


def id_list(value: str | list[str] | None) -> list[str]:
    """One id, or several. A blank string counts as none."""
    if value is None or value == "":
        return []
    if isinstance(value, str):
        return [value]
    return [item for item in value if item]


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

    edge_type: EdgeType | None = Field(default=None, alias="edge-type")
    from_id: str | None = Field(default=None, alias="from")
    to_id: str | None = Field(default=None, alias="to")
    subject: str | list[str] | None = None
    use: str | list[str] | None = None
    sides: list[str] | None = None
    enforcement: str | None = None
    since: str | int | None = None
    until: str | int | None = None
    authority: Authority | None = None
    url: str | None = None
    last_checked: str | None = Field(default=None, alias="last-checked")
    instrument: str | None = None
    provisions: list[str] | None = None
    implements: str | None = None
    effective: str | None = None
    ceases: str | None | Literal["null"] = None
    change_state: ChangeState | None = Field(
        default=None, alias="change-state")

    @field_validator("aliases", "sources", "related", mode="before")
    @classmethod
    def lists(cls, value: Any) -> list:
        return _coerce_list(value)

    @field_validator("sides", "provisions", mode="before")
    @classmethod
    def optional_lists(cls, value: Any) -> list | None:
        if value is None:
            return None
        if isinstance(value, list):
            return value
        return [value]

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

        if self.kind == Kind.source:
            if self.authority is None:
                raise ValueError("source notes require authority")
        elif self.authority is not None:
            raise ValueError("authority is only allowed on source notes")

        if self.kind == Kind.provision:
            if not self.instrument or not str(self.instrument).strip():
                raise ValueError("provision notes require instrument")
            if not self.last_checked:
                raise ValueError("provision notes require last-checked")
        elif self.instrument is not None:
            raise ValueError("instrument is only allowed on provision notes")

        if self.provisions is not None and self.kind != Kind.source:
            raise ValueError("provisions is only allowed on source notes")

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

    @model_validator(mode="after")
    def subject_use_rules(self) -> NoteFrontmatter:
        musical_license = (
            self.first_order == "licenses" and self.second_order == "musical"
        )
        pair = (
            self.first_order == "rights"
            or musical_license
            or (self.kind == Kind.edge and self.edge_type in _LICENSE_OR_PAY)
        )
        use_concept = self.first_order == "uses" and self.kind == Kind.concept

        if pair:
            subjects = id_list(self.subject)
            uses = id_list(self.use)
            if not subjects or not uses:
                raise ValueError(
                    "rights notes, musical license notes, and licenses/pays edges "
                    "require subject and use"
                )
            rights = self.first_order == "rights"
            if not rights and (
                isinstance(self.subject, list) or isinstance(self.use, list)
            ):
                raise ValueError(
                    "only rights notes may list more than one subject or use"
                )
            invalid = [item for item in subjects if item not in _LEGAL_SUBJECTS]
            if invalid:
                raise ValueError(
                    "subject must be concept/composition or concept/sound-recording, "
                    f"got {invalid!r}"
                )
            if self.sides is not None:
                raise ValueError(
                    "rights notes, musical license notes, and licenses/pays edges "
                    "must not set sides"
                )
            return self

        if use_concept:
            if self.subject or self.use:
                raise ValueError("uses notes must not set subject or use")
            if not self.sides:
                raise ValueError("uses notes require a non-empty sides list")
            invalid = [side for side in self.sides if side not in _LEGAL_SUBJECTS]
            if invalid:
                raise ValueError(
                    "sides may only include concept/composition or "
                    f"concept/sound-recording, got {invalid!r}"
                )
            return self

        present: list[str] = []
        if self.subject:
            present.append("subject")
        if self.use:
            present.append("use")
        if self.sides is not None:
            present.append("sides")
        if present:
            raise ValueError(f"{', '.join(present)} not allowed on this note")
        return self

    @model_validator(mode="after")
    def enforcement_rules(self) -> NoteFrontmatter:
        # Presence on an edge is checked by vault validate, not here, so
        # `vault new` can write an edge without an --enforcement flag.
        if self.kind != Kind.edge:
            if self.enforcement:
                raise ValueError("enforcement is only allowed on edges")
            return self
        if self.enforcement is not None and self.enforcement not in _ENFORCEMENT_IDS:
            raise ValueError(
                "enforcement must be concept/negociated, concept/required, "
                f"concept/regular, or concept/standard, got {self.enforcement!r}"
            )
        return self


def validate_frontmatter(metadata: dict) -> tuple[NoteFrontmatter | None, str | None]:
    try:
        return NoteFrontmatter.model_validate(metadata), None
    except Exception as exc:  # pydantic ValidationError
        return None, str(exc)
