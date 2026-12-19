# aclarai-contracts
Shared Python types and provider interfaces for evidence, citations, relationships and reviewed edits in aclarai.

## Version 1

Use the local candidate wheel or, once published, install with `python -m pip install aclarai-contracts==0.2.0` on Python 3.11 or newer. The distribution
has no runtime dependencies. Consumers check API_VERSION before invoking a plugin.
Use to_dict and from_dict for JSON data. Retain the API version in the enclosing
store or transport. Unknown fields fail closed.

A Scope selects a provider, workspace and all required tags. Ref.identity excludes
the revision and optional half-open Unicode code point span. Each ref in an
assertion must belong to that authority. An observation points at its constituent
refs through Evidence.sources. A new trial uses a new subject and a derived_from
assertion to the original. A proposed_test is pending. Only complete answers
establish absence. Writer is a separate capability. Providers remain responsible
for access checks, complete citation sets and currentness.

Package 0.2.0 includes optional evidence succession types under `API_VERSION = 1`.
`EvidenceIdentity` names a logical item within a scope and source.
`EvidenceRevision` pairs it with a whole, exact native `Ref`. Existing citations
keep their original refs. A `Succession` records one-to-one continuity (`same`),
an unapproved one-to-one proposal (`candidate`), a one-to-one `correction`,
a many-to-one `merge`, a one-to-many `split`, or one item `withdrawn` without a
successor. Only `same` carries the logical ID forward. Providers verify continuity
and review decisions. A candidate never authorizes redirecting a citation.
The optional `Continuity` protocol describes the journal used by the host.
The provider decides whether a source may supersede a previous synthesis,
derives history from validated scans, and checks any resolution or decision
against live evidence. Existing `Knowledge` implementations need no new methods.

Passage spans are half-open code point offsets into the exact UTF-8 file revision.
Local edit supports and private comparisons stay local. Metadata uses the
provider name as a namespace. Run tests with `python -m pytest tests` after installation.
