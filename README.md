# aclarai-contracts
Shared Python types and provider interfaces for evidence, citations, relationships and reviewed edits in aclarai.

## Version 1

Install with `python -m pip install .` on Python 3.11 or newer. The distribution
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

Passage spans are half-open code point offsets into the exact UTF-8 file revision.
Local edit supports and private comparisons stay local. Metadata uses the
provider name as a namespace. Run tests with `python -m pytest tests` after installation.
