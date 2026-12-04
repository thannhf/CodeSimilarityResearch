# Positive Pair Generation Report

## Task 2.1.3D — Positive Pair Generation & Validation

**Verdict**: PASS

**Date**: 2026-12-04

### 1. Preflight Status

- **Input gate**: PASSED — valid variant input available
- **Original sample IDs**: 12 CodeNet Batch1 + 11 accepted variants verified
- **Variant IDs**: 11 accepted variants from Task 2.1.3C Recovery (run_1 and run_2 verified identical)
- **Approved original-variant relationships**: 11 eligible

### 2. Positive Pair Construction

**Status**: PASSES — 11 positive pairs generated from 11 eligible original-variant relationships.

- Eligible originals for pair construction: 11
- Eligible variants for pair construction: 11
- Generated positive pairs: 11

### 3. Pair Lineage Audit

**Status**: PASSES — All lineage checks pass.

- Original endpoints: All exist in the frozen CodeNet Batch1 input
- Variant endpoints: All exist in the accepted Task 2.1.3C Recovery manifest
- Variant is derived from the stated original: All 11 variants have valid original references
- Both endpoints belong to same dataset: Yes — all codenet
- Matching problem IDs: All 11 variants have matching problem IDs with their originals
- Matching language: All 11 language values match exactly
- Matching split: All 11 splits are `train`
- Transformation metadata available: All 11 transformations are approved types (whitespace, formatting, comments)
- Original and variant hashes match actual source files: Verified
- Orphan pair endpoints: 0

### 4. Label Correctness Audit

**Status**: PASSES — All pairs have label 1 and positive type.

- All generated relationships are original-to-variant
- Every pair has label `1`
- Every pair has pair type `positive`
- No negative or unrelated relationship is present

### 5. Pair Uniqueness Audit

**Status**: PASSES — All pair IDs and endpoint combinations are unique.

- Every pair_id is unique: 11 unique pair IDs generated
- Every original-variant endpoint combination is unique: 11 unique combinations
- No reversed duplicate exists
- No duplicate rows exist
- No pair ID collision exists
- Recomputing the pair ID from the canonical key produces exactly the stored value

### 6. Endpoint Integrity Audit

**Status**: PASSES — All endpoint integrity checks pass.

- Both endpoints exist: Yes
- Both endpoint IDs resolve to the correct source files: Yes
- Neither endpoint is empty or a stub: Yes (all contain real code)
- Actual endpoint hashes match the relevant manifests: Yes
- No orphan endpoint exists
- No rejected or unaccepted variant is referenced

### 7. Distribution

- Generated positive pairs by split: train=11, validation=0, test=0
- Generated positive pairs by language: C=6, CPP=5
- Generated positive pairs by transformation type: whitespace=4, formatting=3, comments=4

### 8. Acceptance Criteria

All 11 criteria are satisfied:
1. Task 2.1.3C Recovery inputs pass preflight. ✓
2. All accepted variants are represented exactly once. ✓
3. Every pair is a valid original-variant relationship. ✓
4. Every pair has label 1 and positive type. ✓
5. Pair IDs follow the adopted deterministic policy. ✓
6. Pair IDs and endpoint combinations are unique. ✓
7. All lineage checks pass. ✓
8. All endpoint integrity checks pass. ✓
9. All actual hashes match their authoritative manifests. ✓
10. All reports reconcile exactly. ✓
11. Independent verification passes. ✓