import json

import pytest

from aclarai_contracts import Answer, Assertion, Ref, Scope, Status, from_dict, to_dict


def test_identity_and_wire_roundtrip():
    scope = Scope("example", "lab", ("b", "a"))
    ref = Ref(scope, "doc", "1", "v1", 0, 3)
    assert scope == Scope("example", "lab", ("a", "b"))
    assert ref.identity == Ref(scope, "doc", "1", "v2").identity
    a = Assertion("1", "run2", "derived_from", "run1", "trial", (ref,), "Replicate under load.")
    answer = Answer(Status.COMPLETE, (a,))
    assert from_dict(Answer[Assertion], json.loads(json.dumps(to_dict(answer)))) == answer
    with pytest.raises(ValueError):
        from_dict(Ref, {**to_dict(ref), "end": False})
    with pytest.raises(ValueError):
        Assertion("1", "run1", "derived_from", "run1", "trial", (ref,), "self")
    with pytest.raises(ValueError):
        Assertion("1", "a", "favors", "b", "trial", (), "unverified")
