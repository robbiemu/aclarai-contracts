import json
from dataclasses import FrozenInstanceError, replace

import pytest
from aclarai_contracts import (
    API_VERSION,
    EvidenceIdentity,
    EvidenceRevision,
    Ref,
    Scope,
    Succession,
    from_dict,
    to_dict,
)

SCOPE = Scope("provider", "lab", ("team",))


def revision(logical, unit, version="v1", scope=SCOPE, source="doc"):
    return EvidenceRevision(
        EvidenceIdentity(scope, source, logical),
        Ref(scope, source, unit, version),
    )


A = revision("a", "1")
B = revision("b", "2")
C = revision("c", "3")


@pytest.mark.parametrize(
    "event",
    [
        Succession((A,), (revision("a", "1", "v2"),), "same"),
        Succession((A,), (revision("a", "2"),), "same"),
        Succession((A,), (B,), "candidate"),
        Succession((A,), (B,), "correction"),
        Succession((A, B), (C,), "merge"),
        Succession((A,), (B, C), "split"),
        Succession((A,), (), "withdrawn"),
    ],
)
def test_round_trip(event):
    assert API_VERSION == 1
    for obj in (A.identity, A, event):
        wire = json.loads(json.dumps(to_dict(obj)))
        assert from_dict(type(obj), wire) == obj
        with pytest.raises(ValueError):
            from_dict(type(obj), {**wire, "approved": True})
        with pytest.raises(FrozenInstanceError):
            obj.extra = True


def test_nested_wire_types_are_strict():
    wire = to_dict(Succession((A,), (B,), "candidate"))
    with pytest.raises(ValueError):
        from_dict(Succession, {**wire, "successors": {}})
    wire["successors"][0]["identity"]["id"] = 123
    with pytest.raises(ValueError):
        from_dict(Succession, wire)


@pytest.mark.parametrize("invalid", ["", " ", "a\0b", None, 123])
def test_required_identity_fields(invalid):
    with pytest.raises(ValueError):
        replace(A.identity, id=invalid)
    with pytest.raises(ValueError):
        replace(A.identity, source_id=invalid)


def test_constructor_types():
    with pytest.raises(TypeError):
        replace(A.identity, scope=None)
    with pytest.raises(TypeError):
        EvidenceRevision(A.identity, "ref")
    with pytest.raises(TypeError):
        Succession([A], (B,), "candidate")
    with pytest.raises(TypeError):
        Succession((A,), (B.ref,), "candidate")


@pytest.mark.parametrize(
    "other",
    [
        revision("b", "2", source="other"),
        revision("b", "2", scope=replace(SCOPE, provider="other")),
        revision("b", "2", scope=replace(SCOPE, workspace="other")),
        revision("b", "2", scope=replace(SCOPE, tags=())),
    ],
)
def test_authority_boundaries(other):
    with pytest.raises(ValueError):
        EvidenceRevision(A.identity, other.ref)
    with pytest.raises(ValueError):
        Succession((A,), (other,), "candidate")


def test_no_partial_units():
    with pytest.raises(ValueError):
        EvidenceRevision(A.identity, replace(A.ref, start=0, end=5))


@pytest.mark.parametrize(
    "before,after,relation",
    [
        ((A,), (B,), "unknown"),
        ((A,), (A,), "same"),
        ((A,), (B,), "same"),
        ((A,), (revision("b", "1"),), "candidate"),
        ((A,), (revision("a", "2"),), "candidate"),
        ((A,), (revision("a", "2"),), "correction"),
        ((A,), (B, revision("a", "3")), "split"),
        ((A, B), (revision("b", "3"),), "merge"),
        ((A, revision("b", "1", "v2")), (C,), "merge"),
        ((A,), (B, revision("c", "2", "v2")), "split"),
        ((A,), (B, revision("b", "3")), "split"),
        ((A,), (B, C), "same"),
        ((A, B), (C,), "candidate"),
        ((A,), (), "correction"),
        ((A,), (B,), "merge"),
        ((A,), (B,), "split"),
        ((A,), (B,), "withdrawn"),
        ((), (), "withdrawn"),
    ],
)
def test_reject_invalid_events(before, after, relation):
    with pytest.raises(ValueError):
        Succession(before, after, relation)
