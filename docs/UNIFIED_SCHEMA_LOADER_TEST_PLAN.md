# Unified Schema & Loader Test Plan

## Overview

This test plan defines the contract test suite for the unified schema and loader
operating across POJ-104 and CodeNet Batch1 datasets under Integration Strategy B
(Unified schema, separate datasets). The loader is read-only, deterministic, and
fail-closed. No source files or frozen artifacts are modified.

### Purpose

Validate that the unified schema and loader contract are upheld across all
adapters, including:

- Schema compliance (required/optional fields, field types, schema versions)
- Dataset identity preservation (qualified IDs, collision prevention, reversibility)
- Pair integrity (valid endpoints, labels, types, separation from splits)
- Adapter behavior (metadata preservation, language mapping, problem IDs, missing data)
- Lineage and hash semantics (purpose distinction, mismatch detection)
- Split semantics (CodeNet train-only, no fabricated assignments)
- Determinism and safety (stable IDs, read-only behavior, artifact immutability)

### Constraints

- No production generation.
- No dataset migration or normalization.
- No modifications to frozen POJ-104 or CodeNet Batch1 datasets.
- No fabricated metadata.
- Do not mark a test PASS without execution evidence.
- Isolated synthetic fixtures only.

### Test Categories

| Category | Focus |
|---|---|
| A. Schema validation | Required sample fields, required pair fields, optional fields, null/unavailable metadata, invalid field types, unsupported schema versions |
| B. Dataset identity | Dataset-qualified IDs, original ID preservation, cross-dataset collision prevention, duplicate ID detection, reversible identity mapping |
| C. Pair integrity | Valid pair endpoints, missing endpoints, duplicate pair IDs, invalid labels, label/split separation, POJ-104 pair metadata unavailable where unsupported |
| D. Dataset adapters | POJ-104 native metadata preservation, CodeNet Batch1 metadata preservation, language mapping, problem ID preservation, missing metadata behavior |
| E. Lineage and hashes | Original/variant relationships, missing lineage, invalid lineage references, hash purpose distinction, hash mismatch behavior |
| F. Split semantics | CodeNet Batch1 train-only, no fabricated validation/test assignments, unassigned split behavior, split never interpreted as pair label |
| G. Determinism and safety | Stable canonical IDs, stable output ordering, read-only source behavior, frozen artifact immutability, fail-closed validation behavior |

### Strategy B Principles

- POJ-104 and CodeNet Batch1 datasets remain separate; no merged output.
- Cross-dataset mappings are explicit and evidence-backed; no semantic equivalence claimed.
- Pair labels/types for POJ-104 are null/not_applicable; never inferred from split.
- CodeNet Batch1 validation/test splits are forbidden; never synthesized.
- Missing metadata is represented as null with a status/reason; never fabricated.

### Test Data Fixtures

All tests use isolated synthetic fixtures generated from the unified schema spec.
No frozen datasets are used as input. Fixtures are ephemeral and discarded after
test execution.