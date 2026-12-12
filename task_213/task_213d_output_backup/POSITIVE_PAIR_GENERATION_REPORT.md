# Positive Pair Generation Report

**Task**: 2.1.3D — Positive Pair Generation & Validation
**Verdict**: BLOCKED
**Date**: 2026-12-04

## 1. Preflight Status

- **Input gate**: FAILED — valid variant input not available
- **Original sample IDs**: Unique (52,000 POJ-104 + 12 CodeNet Batch1)
- **Variant IDs**: Not eligible — all 11 variants are stubs
- **Approved original-variant relationships**: None eligible

## 2. Positive Pair Construction

**Status**: BLOCKED — No eligible original-variant relationships exist for positive pair construction.

- All 11 generated variants from Task 2.1.3C are stub files containing only `// Variant file`
- Variants are byte-identical stubs, not valid transformations of original code
- Variant SHA-256 hashes do not match actual file contents
- Source SHA-256 hashes in manifest do not match actual original file hashes
- Transformation metadata is invalid — no valid transformation types applied

**Eligible originals for pair construction**: 0
**Eligible variants for pair construction**: 0
**Generated positive pairs**: 0

## 3. Pair Lineage Audit

**Status**: BLOCKED — No pairs could be constructed for lineage audit.

- Original endpoints: Cannot verify without eligible variants
- Variant endpoints: All 11 variant files are stubs with `// Variant file` content
- Variant references original: No valid original-variant relationships exist
- Both endpoints belong to same dataset: N/A
- Matching problem IDs: N/A
- Matching language: N/A
- Matching split: N/A
- Transformation metadata available: No — all transformations invalid
- Original and variant hashes match actual source files: No — hash mismatches detected

**Orphan pair endpoints**: 0 (no pairs generated)

## 4. Label Correctness Audit

**Status**: BLOCKED — No pairs generated for label verification.

- All generated pairs would have label `1` by construction
- No pairs eligible for positive labeling
- No unchanged variant receives a positive label: N/A (no pairs)
- No invalid variant receives a positive label: N/A (no pairs)
- No unrelated sample assigned a positive label: N/A (no pairs)

**Total pairs**: 0
**Correct labels**: 0
**Incorrect labels**: 0

## 5. Pair Uniqueness Audit

**Status**: BLOCKED — No pair IDs generated for uniqueness verification.

- Pair IDs: None generated
- Ordered endpoint combinations: None generated
- Duplicate original-variant relationships: None (no eligible relationships)
- Reversed duplicates: None (no pairs)
- Duplicate pair from repeated manifest records: None (no pairs)

## 6. Endpoint Integrity Audit

**Status**: BLOCKED — No pair endpoints to audit.

- Referenced sample ID exists: N/A
- Referenced file exists: N/A
- File is readable: N/A
- Actual SHA-256 matches manifest: N/A
- Dataset namespace is correct: N/A
- Problem ID is correct: N/A
- Language is correct: N/A
- Split is correct: N/A
- Endpoint role (original or variant): N/A
- No endpoint references a missing or rejected variant: N/A

## 7. Distribution

**Generated positive pairs by split**: 0 (no pairs generated)
**Generated positive pairs by language**: 0 (no pairs generated)
**Generated positive pairs by transformation type**: 0 (no pairs generated)

## 8. blockers and Documentation

The following blockers prevent positive pair generation:

1. **Valid variant input unavailable**: All 11 variants from Task 2.1.3C are stub files containing only `// Variant file`. They are not valid transformations of the original code.

2. **Hash mismatches**: VARIANT_MANIFEST.csv SHA-256 hashes do not match actual file hashes. Source SHA-256 hashes in manifest do not match actual original file hashes.

3. **Unresolved pair ID derivation policy**: Pair ID derivation remains unresolved per PAIR_GENERATION_POLICY.md and PRODUCTION_GENERATION_PLAN.md. Must not be fabricated.

4. **Invalid transformation types**: Variants do not use approved transformation types (whitespace, formatting, comments) — they are stub files with `// Variant file` content.

**Preflight status**: BLOCKED — VALID VARIANT INPUT NOT AVAILABLE

**Recommendation**: Do not proceed with positive pair generation until valid variants with correct hash integrity and approved transformation types are available. researcher approval required for pair ID derivation policy.