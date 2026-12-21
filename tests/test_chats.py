import json
from dataclasses import replace

import pytest

from aclarai_contracts import (
    API_VERSION,
    ChatDigest,
    ChatExcerpt,
    Document,
    Passage,
    Ref,
    Scope,
    from_dict,
    to_dict,
)


def conversation():
    return Document(
        Ref(Scope("chats", "local"), "source", "unit", "rev", 0, 17),
        "conversation",
        (Passage("source", "rev", "A café?", 6, 13, "Question", "user"),),
    )


def test_digest_round_trip_and_unicode_offsets():
    doc = conversation()
    item = ChatExcerpt(1, 2, 6, "café")
    digest = ChatDigest(doc, (item,), (item,))
    assert API_VERSION == 1 and item.resolve(doc) == "café"
    assert from_dict(ChatDigest, json.loads(json.dumps(to_dict(digest)))) == digest


@pytest.mark.parametrize(
    "turn,start,end",
    [(0, 0, 1), (2, 0, 1), (1, -1, 2), (1, 1, 1), (1, 0, 8), (True, 0, 1)],
)
def test_invalid_excerpt(turn, start, end):
    with pytest.raises(ValueError):
        ChatDigest(conversation(), (ChatExcerpt(turn, start, end),))


@pytest.mark.parametrize(
    "field",
    [
        {"revision": "other"},
        {"path": "other"},
        {"role": ""},
        {"start": -1},
        {"end": 20},
    ],
)
def test_source_must_match(field):
    doc = conversation()
    with pytest.raises(ValueError):
        ChatDigest(
            replace(doc, passages=(replace(doc.passages[0], **field),)),
            (ChatExcerpt(1, 0, 2),),
        )


def test_topic_must_occur_in_the_excerpt():
    with pytest.raises(ValueError):
        ChatDigest(
            conversation(), (ChatExcerpt(1, 0, 2),), (ChatExcerpt(1, 2, 6, "tea"),)
        )
