from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, TypedDict
from zoneinfo import ZoneInfo

if TYPE_CHECKING:
    from pathlib import Path

from mkdocs_zettelkasten.plugin.config import ZettelkastenConfig
from mkdocs_zettelkasten.plugin.constants import MOC_ROLES


class LinkRef(TypedDict):
    url: str
    title: str
    snippet: str | None


class SuggestionRef(TypedDict):
    url: str
    title: str
    reason: str
    confidence: str


class SequenceRef(TypedDict):
    url: str
    title: str


class SequenceTreeNode(TypedDict):
    url: str
    title: str
    current: bool
    children: list[SequenceTreeNode]


@dataclass(frozen=True)
class ZettelMeta:
    id: int
    title: str
    path: Path
    rel_path: str
    body: str
    last_update_date: str
    meta: dict
    links: list[str]
    link_snippets: dict[str, str]
    note_type: str | None = None
    maturity: str | None = None
    source: str | None = None
    role: str | None = None
    sequence_parent_id: int | None = None
    _id_key: str = "id"
    _date_key: str = "date"
    _last_update_key: str = "last_update"
    _type_key: str = "type"
    _maturity_key: str = "maturity"
    _role_key: str = "role"
    _sequence_key: str = "sequence"
    _id_format: str = r"^\d{14}$"
    _tz: ZoneInfo = field(default_factory=lambda: ZoneInfo("UTC"))
    _date_format: str = "%Y-%m-%d"

    @property
    def is_moc(self) -> bool:
        return self.role in MOC_ROLES


@dataclass
class ZettelRelationships:
    backlinks: list[LinkRef] = field(default_factory=list)
    moc_parents: list[LinkRef] = field(default_factory=list)
    unlinked_mentions: list[LinkRef] = field(default_factory=list)
    suggested_links: list[SuggestionRef] = field(default_factory=list)
    sequence_parent: SequenceRef | None = None
    sequence_children: list[SequenceRef] = field(default_factory=list)
    sequence_breadcrumb: list[SequenceRef] = field(default_factory=list)
    sequence_tree: list[SequenceTreeNode] = field(default_factory=list)


class ZettelFormatError(ValueError):
    """Exception raised for invalid zettel file format"""


class Zettel:
    def __init__(
        self,
        abs_src_path: Path,
        src_path: str,
        zettel_config: ZettelkastenConfig | None = None,
    ) -> None:
        from mkdocs_zettelkasten.plugin.services.zettel_parser import ZettelParser

        cfg = zettel_config or ZettelkastenConfig()
        meta = ZettelParser.build_meta(abs_src_path, src_path, cfg)
        self._meta = meta
        self._rels = ZettelRelationships()

    @classmethod
    def from_parts(
        cls,
        meta: ZettelMeta,
        rels: ZettelRelationships | None = None,
    ) -> Zettel:
        instance = object.__new__(cls)
        instance._meta = meta
        instance._rels = rels or ZettelRelationships()
        return instance

    def __hash__(self) -> int:
        return hash(self._meta.id)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Zettel) and self._meta.id == other._meta.id

    # -- Meta properties (read-only) ----------------------------------------------

    @property
    def id(self) -> int:
        return self._meta.id

    @property
    def last_update_date(self) -> str:
        return self._meta.last_update_date

    @property
    def meta(self) -> dict:
        return self._meta.meta

    @property
    def info(self) -> ZettelMeta:
        return self._meta

    @property
    def rels(self) -> ZettelRelationships:
        return self._rels

    @property
    def links(self) -> list[str]:
        return self._meta.links

    @property
    def note_type(self) -> str | None:
        return self._meta.note_type

    @property
    def maturity(self) -> str | None:
        return self._meta.maturity

    @property
    def is_moc(self) -> bool:
        return self._meta.is_moc

    # -- Relationship properties (read-write) --------------------------------------

    @property
    def backlinks(self) -> list[LinkRef]:
        return self._rels.backlinks

    @property
    def moc_parents(self) -> list[LinkRef]:
        return self._rels.moc_parents

    @property
    def unlinked_mentions(self) -> list[LinkRef]:
        return self._rels.unlinked_mentions

    @property
    def suggested_links(self) -> list[SuggestionRef]:
        return self._rels.suggested_links

    @property
    def sequence_children(self) -> list[SequenceRef]:
        return self._rels.sequence_children

    @property
    def sequence_breadcrumb(self) -> list[SequenceRef]:
        return self._rels.sequence_breadcrumb

    @property
    def sequence_tree(self) -> list[SequenceTreeNode]:
        return self._rels.sequence_tree
