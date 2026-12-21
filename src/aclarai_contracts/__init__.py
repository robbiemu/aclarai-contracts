"""Version 1. Stable identities are scoped. A revision pins a particular reading."""

from __future__ import annotations

from dataclasses import dataclass, field, fields, is_dataclass
from enum import Enum
from functools import cache
from types import UnionType
from typing import Any, Generic, Protocol, TypeVar, get_args, get_origin, get_type_hints

API_VERSION = 1
T = TypeVar("T")


def _required(*values: str) -> None:
    if any(
        not isinstance(value, str) or not value.strip() or "\0" in value
        for value in values
    ):
        raise ValueError("missing identity or required value")


@dataclass(frozen=True)
class Scope:
    provider: str
    workspace: str
    tags: tuple[str, ...] = ()

    def __post_init__(self):
        _required(self.provider, self.workspace, *self.tags)
        object.__setattr__(self, "tags", tuple(sorted(set(self.tags))))


@dataclass(frozen=True)
class Ref:
    scope: Scope
    source_id: str
    unit_id: str
    revision: str
    start: int | None = None
    end: int | None = None

    def __post_init__(self):
        _required(self.source_id, self.unit_id, self.revision)
        if (self.start is None) != (self.end is None) or (
            self.start is not None and not 0 <= self.start < self.end
        ):
            raise ValueError("invalid half-open source span")

    @property
    def identity(self) -> tuple[Scope, str, str]:
        return self.scope, self.source_id, self.unit_id


@dataclass(frozen=True)
class Evidence:
    ref: Ref
    text: str
    conditions: str = ""
    observed_at: str = ""
    tags: tuple[str, ...] = ()
    kind: str = "fact"
    sources: tuple[Ref, ...] = ()
    valid: bool = True
    metadata: dict = field(default_factory=dict, hash=False)


@dataclass(frozen=True)
class EvidenceIdentity:
    """A logical evidence ID local to one source in one scope."""

    scope: Scope
    source_id: str
    id: str

    def __post_init__(self):
        if not isinstance(self.scope, Scope):
            raise TypeError("an evidence identity requires a scope")
        _required(self.source_id, self.id)


@dataclass(frozen=True)
class EvidenceRevision:
    """Bind a logical identity to an exact, whole native unit."""

    identity: EvidenceIdentity
    ref: Ref

    def __post_init__(self):
        if not isinstance(self.identity, EvidenceIdentity) or not isinstance(
            self.ref, Ref
        ):
            raise TypeError("expected an evidence identity and a native ref")
        if (
            self.identity.scope != self.ref.scope
            or self.identity.source_id != self.ref.source_id
            or self.ref.start is not None
        ):
            raise ValueError("expected a whole unit in the identity's scope and source")


@dataclass(frozen=True)
class Succession:
    """A transition within one source. A candidate is an unapproved proposal."""

    predecessors: tuple[EvidenceRevision, ...]
    successors: tuple[EvidenceRevision, ...]
    relation: str

    def __post_init__(self):
        _required(self.relation)
        for side in (self.predecessors, self.successors):
            if not isinstance(side, tuple) or not all(
                isinstance(item, EvidenceRevision) for item in side
            ):
                raise TypeError("expected a tuple of evidence revisions")
            if len({item.ref.unit_id for item in side}) != len(side):
                raise ValueError("duplicate native unit on one side of succession")

        before, after = len(self.predecessors), len(self.successors)
        if not (
            (
                self.relation in ("same", "candidate", "correction")
                and before == after == 1
            )
            or (self.relation == "merge" and before > 1 and after == 1)
            or (self.relation == "split" and before == 1 and after > 1)
            or (self.relation == "withdrawn" and before == 1 and after == 0)
        ):
            raise ValueError("invalid succession relation or cardinality")

        revisions = self.predecessors + self.successors
        if len({(item.ref.scope, item.ref.source_id) for item in revisions}) != 1:
            raise ValueError("succession requires one scope and source")
        if len({item.ref for item in revisions}) != len(revisions):
            raise ValueError("succession requires distinct native refs")
        if self.relation == "same":
            if self.predecessors[0].identity != self.successors[0].identity:
                raise ValueError("same requires a shared logical identity")
        elif len({item.identity for item in revisions}) != len(revisions):
            raise ValueError(
                "logical identities must be distinct unless relation is same"
            )


@dataclass(frozen=True)
class Subject:
    scope: Scope
    id: str
    role: str
    title: str


@dataclass(frozen=True)
class Assertion:
    id: str
    subject: str
    predicate: str
    object: str
    scope: str
    citations: tuple[Ref, ...]
    rationale: str
    status: str = "reviewed"
    conditions: str = ""

    def __post_init__(self):
        _required(
            self.id,
            self.subject,
            self.predicate,
            self.object,
            self.scope,
            self.rationale,
        )
        if not self.citations or len({r.scope for r in self.citations}) != 1:
            raise ValueError("a judgment requires citations in one authority")
        if len(set(self.citations)) != len(self.citations):
            raise ValueError("duplicate citation")
        if self.predicate == "derived_from" and self.subject == self.object:
            raise ValueError("a rerun needs a new identity")
        if self.predicate == "proposed_test" and self.status != "pending":
            raise ValueError("a plan is not an outcome")


class Status(str, Enum):
    COMPLETE = "complete"
    INCOMPLETE = "incomplete"
    STALE = "stale"
    UNSUPPORTED = "unsupported"
    DENIED = "denied"
    FAILED = "failed"


@dataclass(frozen=True)
class Answer(Generic[T]):
    status: Status
    items: tuple[T, ...] = ()
    reason: str = ""


@dataclass(frozen=True)
class Page:
    id: str
    title: str
    body: str
    kind: str
    citations: tuple[Ref, ...]
    tags: tuple[str, ...] = ()
    origin: str = "derived"
    revision: str = ""


@dataclass(frozen=True)
class Hold:
    id: str
    reason: str


@dataclass(frozen=True)
class Inventory:
    scope: Scope
    evidence: tuple[Evidence, ...]
    pages: tuple[Page, ...] = ()
    holds: tuple[Hold, ...] = ()
    complete: bool = True
    cursor: str = ""


@dataclass(frozen=True)
class Passage:
    path: str
    revision: str
    text: str
    start: int
    end: int
    title: str = ""
    role: str = ""


@dataclass(frozen=True)
class Document:
    ref: Ref
    kind: str
    passages: tuple[Passage, ...]
    author: str = ""
    metadata: dict = field(default_factory=dict)


@dataclass(frozen=True)
class ChatExcerpt:
    """One-based turn and exact half-open character range within that turn."""

    turn: int
    start: int
    end: int
    topic: str = ""

    def __post_init__(self):
        if (
            not all(type(n) is int for n in (self.turn, self.start, self.end))
            or self.turn < 1
            or not 0 <= self.start < self.end
            or not isinstance(self.topic, str)
        ):
            raise ValueError("invalid conversation excerpt")

    def resolve(self, document: Document) -> str:
        if not 1 <= self.turn <= len(document.passages):
            raise ValueError("missing conversation turn")
        text = document.passages[self.turn - 1].text
        if not 0 <= self.start < self.end <= len(text):
            raise ValueError("invalid excerpt range")
        return text[self.start : self.end]


@dataclass(frozen=True)
class ChatDigest:
    """Selections refer to the attached source revision. No generated claims."""

    document: Document
    highlights: tuple[ChatExcerpt, ...]
    connections: tuple[ChatExcerpt, ...] = ()

    def __post_init__(self):
        doc = self.document
        if (
            doc.kind != "conversation"
            or not self.highlights
            or any(
                part.path != doc.ref.source_id
                or part.revision != doc.ref.revision
                or not part.role.strip()
                or not part.text.strip()
                or part.start < 0
                or part.end - part.start != len(part.text)
                or (doc.ref.start is not None and part.start < doc.ref.start)
                or (doc.ref.end is not None and part.end > doc.ref.end)
                for part in doc.passages
            )
        ):
            raise ValueError("invalid conversation provenance")
        for excerpt in (*self.highlights, *self.connections):
            _required(excerpt.resolve(doc))
        for connection in self.connections:
            _required(connection.topic)
            if connection.topic.casefold() not in " ".join(
                connection.resolve(doc).casefold().split()
            ):
                raise ValueError("shared wording absent from excerpt")


@dataclass(frozen=True)
class Edit:
    target: Passage
    replacement: str
    citations: tuple[Ref, ...]
    supporting: tuple[Passage, ...]
    rationale: str
    limits: str


@dataclass(frozen=True)
class EditGroup:
    id: str
    edits: tuple[Edit, ...]
    rationale: str
    status: str = "pending"


class Knowledge(Protocol):
    def inventory(self) -> Inventory: ...
    def find_candidates(self, query: str, limit: int) -> Answer[Evidence]: ...
    def resolve_evidence(self, refs: tuple[Ref, ...]) -> Answer[Evidence]: ...
    def related_to(self, goal: str) -> Answer[Assertion]: ...
    def evidence_for(self, target: str, scope: str) -> Answer[Assertion]: ...
    def proposed_tests(self, goal: str) -> Answer[Assertion]: ...


class Continuity(Protocol):
    """Optional workspace journal. Native lookups still go through Knowledge."""

    def can_supersede(
        self,
        source_id: str,
        old: frozenset[tuple[str, str]],
        current: tuple[Evidence, ...],
        inventory: Inventory,
    ) -> bool: ...

    def advance(
        self,
        heads: dict,
        inventory: Inventory,
        provider: Knowledge,
        *,
        unchanged: bool = False,
    ) -> dict: ...

    def describe(self, source: str, head: str) -> dict: ...

    def resolve(
        self,
        source: str,
        head: str,
        logical_id: str,
        inventory: Inventory,
        provider: Knowledge,
    ) -> dict | None: ...

    def decide(
        self,
        source: str,
        head: str,
        inventory: Inventory,
        provider: Knowledge,
        relation: str,
        before: list[str],
        after: list[str],
        confirm_occurrence: bool = False,
        base: str | None = None,
    ) -> dict: ...


class Writer(Protocol):
    def approve(self, assertion: Assertion) -> Any: ...


class Editor(Protocol):
    def plan_edits(
        self,
        evidence: tuple[Evidence, ...],
        passages: tuple[Passage, ...],
        links: dict[str, str] | None = None,
    ) -> Answer[EditGroup]: ...


class Extractor(Protocol):
    def extract(self, document: Document) -> Answer[Evidence]: ...


def to_dict(value):
    """Convert contracts and nested tuples to plain JSON values."""
    if isinstance(value, Enum):
        return value.value
    if is_dataclass(value):
        return {f.name: to_dict(getattr(value, f.name)) for f in fields(value)}
    if isinstance(value, (tuple, list)):
        return [to_dict(v) for v in value]
    if isinstance(value, dict):
        return {k: to_dict(v) for k, v in value.items()}
    return value


_hints = cache(get_type_hints)


def from_dict(cls: type[T], data: Any) -> T:
    """Decode v1 records strictly. The caller chooses a known type, never the wire."""
    origin = get_origin(cls)
    args = get_args(cls)
    if origin is tuple and isinstance(data, (list, tuple)):
        return tuple(from_dict(args[0], v) for v in data)
    if origin is UnionType and type(None) in args:
        return None if data is None else from_dict(args[0], data)
    if origin is Answer and isinstance(data, dict):
        if set(data) - {"status", "items", "reason"}:
            raise ValueError("unexpected answer field")
        return Answer(
            Status(data["status"]),
            from_dict(tuple[args[0], ...], data.get("items", [])),
            from_dict(str, data.get("reason", "")),
        )
    if is_dataclass(cls) and isinstance(data, dict):
        types = _hints(cls)
        if set(data) - types.keys():
            raise ValueError("unexpected record field")
        return cls(**{k: from_dict(types[k], v) for k, v in data.items()})
    if cls is Status:
        return Status(data)
    if cls is Any or type(data) is cls:
        return data
    raise ValueError(f"invalid value for {cls}")


__all__ = [
    "API_VERSION",
    "Answer",
    "Assertion",
    "ChatDigest",
    "ChatExcerpt",
    "Continuity",
    "Document",
    "Edit",
    "EditGroup",
    "Editor",
    "Evidence",
    "EvidenceIdentity",
    "EvidenceRevision",
    "Extractor",
    "Hold",
    "Inventory",
    "Knowledge",
    "Page",
    "Passage",
    "Ref",
    "Scope",
    "Status",
    "Subject",
    "Succession",
    "Writer",
    "from_dict",
    "to_dict",
]
