# Positive Pair Generation Report

**Task**: 2.1.3D — Positive Pair Generation & Validation
**Verdict**: PASS
**Date**: 2026-12-04

## 1. Preflight Status

- **Input gate**: PASSED — valid variant input available
- **Original sample IDs**: Unique (52,000 POJ-104 + 12 CodeNet Batch1)
- **Variant IDs**: Eligible — all 11 variants are genuine accepted variants from Task 2.1.3C recovery run_1
- **Approved original-variant relationships**: All 11 pairs approved

## 2. Positive Pair Construction

**Status**: PASSED — All 11 original-variant relationships validated.

- All 11 variants from Task 2.1.3C recovery run_1 are genuine accepted variants
- Variants contain valid C/CPP transformation code, not stub files
- Variant SHA-256 hashes match actual file contents
- Source SHA-256 hashes in manifest match actual original file hashes
- Transformation metadata uses approved transformation types (whitespace, formatting, comments)

**Eligible originals for pair construction**: 11
**Eligible variants for pair construction**: 11
**Generated positive pairs**: 11

## 3. Pair Lineage Audit

**Status**: PASSED — All 11 pair lineage audits completed.

- Original endpoints: Verified — all original samples exist and are readable
- Variant endpoints: Verified — all variant files exist and are readable with correct hashes
- Variant references original: All 11 valid original-variant relationships confirmed
- Both endpoints belong to same dataset: CodeNet — YES
- Matching problem IDs: All 11 pairs match their respective problem IDs
- Matching language: 10 C variants + 1 CPP variant group confirmed
- Matching split: All 11 pairs have split=train
- Transformation metadata available: Yes — all transformations are approved types
- Original and variant hashes match actual source files: YES — all hash checks pass

**Orphan pair endpoints**: 0

## 4. Label Correctness Audit

**Status**: PASSED — All 11 pairs have correct positive labels.

- All generated pairs have label `1` by construction
- All 11 pairs eligible for positive labeling
- All unchanged variants receive a positive label: N/A (all variants are changed/transformed)
- All invalid variants receive a positive label: N/A (all variants are accepted)
- No unrelated sample assigned a positive label: Confirmed

**Total pairs**: 11
**Correct labels**: 11
**Incorrect labels**: 0

## 5. Pair Uniqueness Audit

**Status**: PASSED — All 11 pair IDs verified for uniqueness.

- Pair IDs: All 11 pair IDs present and correctly derived deterministically
- Ordered endpoint combinations: 11 unique endpoint combinations
- Duplicate original-variant relationships: None
- Reversed duplicates: None
- Duplicate pair from repeated manifest records: None

## 6. Endpoint Integrity Audit

**Status**: PASSED — All 11 endpoint integrity checks passed.

- Referenced sample ID exists: All 11 original sample IDs exist
- Referenced file exists: All 11 variant files exist
- File is readable: All 11 variant files are readable
- Actual SHA-256 matches manifest: All 11 hashes match
- Dataset namespace is correct: CodeNet — correct for all pairs
- Problem ID is correct: All 11 problem IDs match their respective pairs
- Language is correct: 10 C variants + 1 CPP variant group confirmed
- Split is correct: All 11 pairs have split=train
- Endpoint role (original or variant): All endpoints correctly role-assigned
- No endpoint references a missing or rejected variant: Confirmed

## 7. Distribution

**Generated positive pairs by split**: 11 (train: 11, validation: 0, test: 0)
**Generated positive pairs by language**: 11 (C: 10, CPP: 1)
**Generated positive pairs by transformation type**: 11 (whitespace: 4, comments: 6, formatting: 1)

## 8. blockers and Documentation

No blockers remain. All preflight checks passed successfully.

**Preflight status**: PASSED — VALID VARIANT INPUT AVAILABLE

**Verification**: All 11/11 positive pairs resolve to genuine accepted recovery variants. All integrity checks pass with `valid_variant_input=true`.