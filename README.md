# aclarai-contracts

This library lets the [aclarai client](https://github.com/robbiemu/aclarai) and its components exchange a passage, an exact citation or a proposed edit without importing a database driver, a model or a Markdown writer. Install the client if you want to turn exported chats into notes. Use this package directly when building or testing an integration.

## Try a citation

Use Python 3.11 or later. From the extracted 0.4.0 offline kit, install the wheel in a fresh environment.

```sh
python -m pip install --no-index --find-links ./wheels aclarai-contracts==0.4.0
```

```python
from aclarai_contracts import ChatExcerpt, Document, Passage, Ref, Scope

source = Ref(Scope("chats", "local"), "site", "trial", "r1", 0, 18)
turn = Passage("site", "r1", "A rain garden", 5, 18, "Site", "Lee")
doc = Document(source, "conversation", (turn,))
print(ChatExcerpt(1, 2, 13).resolve(doc))  # rain garden
```

A `Passage` addresses a half-open range of Unicode characters in the document. The chat importer measures this range in a normalized transcript. A `ChatExcerpt` selects a one-based turn and a zero-based, end-exclusive range **inside that turn**. A `ChatDigest` binds these selections and shared phrases to one document revision.

## What API 1 guarantees

The distribution version is 0.4.0. The interface level remains `API_VERSION = 1`. Check it before loading a component. Use `to_dict` and `from_dict` for JSON records and retain the API version in the enclosing store. Unknown record fields fail validation.

- `Scope` identifies a source, workspace and all required tags. `Ref.identity` uses that scope, source ID and unit ID. A revision and optional span identify the exact reading of that unit.
- An observation cites its backing records through `Evidence.sources`. An assertion's citations must belong to its authority. A proposed test supplies no result. A completed trial gets its own identity and can link to the original with `derived_from`.
- Only a complete answer can establish absence. Providers check authorization, currency and citation coverage. `Writer` is a separate capability. Keep private comparisons local.

## Optional evidence history

`EvidenceIdentity` names a logical item within a scope and source. `EvidenceRevision` pairs it with an exact native reference. A `Succession` records continuity (`same`), an unapproved match (`candidate`), a `correction`, a `merge`, a `split` or a `withdrawn` item. Only `same` carries the logical ID forward. Earlier citations keep their original references.

The `Continuity` interface lets a provider advance a journal from validated reads and check decisions against live evidence. Implementing `Knowledge` alone requires no journal.

For development, install the test extra from this repository in a separate environment and run `python -m pytest tests`.
