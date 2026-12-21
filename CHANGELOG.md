# aclarai-contracts changelog

## 0.4.0 · Cited chat excerpts

- Add `ChatExcerpt` and `ChatDigest` for attributed selections from an exact conversation revision. Validate turn bounds, spans, source identity and shared wording.
- Preserve API 1 and the existing reader, editor and optional continuity interfaces.

## 0.2.0 · Coordinated beta

- Published interface level 1 for scopes, revision-qualified evidence, judgments, proposals and typed results.
- Included the optional evidence identity, revision and succession interfaces from the private 1.1 development line. Native revisions remain mandatory for verification.
- The library has no runtime dependencies. Check the interface level and the coordinated package set independently.

The package version is independent of the shared interface level, which remains at 1. Use the matching [coordinated release](https://github.com/robbiemu/aclarai/releases) and its exact dependency set in a fresh environment.
