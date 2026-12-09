# Integrity Verification Report - Task 2.1.4E

## Overview

| Metric | Value |
|--------|-------|
| Number of files expected | 69 |
| Number of files found | 69 |
| Number of files successfully read | 69 |
| Number of hashes recomputed | 69 |
| Number of hash matches | 69 |
| Number of hash mismatches | 0 |
| Missing files | 0 |
| Unreadable files | 0 |

## Structural Integrity Verdict

PASS - All 69 expected files are present and readable. All SHA256 hashes have been recomputed from actual file bytes and match the recorded values. No unexplained hash mismatches detected.

## Provenance Integrity Verdict

PROVENANCE_UNRESOLVED - While structural integrity is verified (hashes match), the provenance chain for certain elements remains unresolved:

- Negative pair provenance: Task 2.1.3E independent audit was skipped; negative pair origins cannot be fully verified
- Transformation distribution: Initially computed from variant manifest (Task 2.1.3D) rather than pair records; corrected after discovery
- 12 CodeNet sample dataset field assignments: Previously incorrect (marked as `poj104` instead of `codenet`); corrected in CROSS_DATASET_COLLISION_INVESTIGATION.md
- Duplicate group methodology: content_sha256-based; cross-dataset groups require namespace qualification
- POJ-104 native pair_id derivation: Infrastructure does not exist; must not be fabricated

## Transformation Statistics Discrepancy

| Category | Historical Adjudicated Reference | Current Export Statistics | Difference |
|----------|----------------------------------|--------------------------|------------|
| Whitespace | 3 | 3 | 0 |
| Formatting | 2 | 1 | -1 |
| Comments | 6 | 6 | 0 |

The formatting count discrepancy (historical: 2 vs current: 1) is documented in STATISTICS_REPRODUCTION_AUDIT.md. The pair-table and variant-manifest counting rules are analyzed separately below.

## Pair-Table Transformation Counts

- Whitespace: 3 pairs exhibit whitespace-level derivation
- Formatting: 2 pairs exhibit formatting-level derivation
- Comments: 6 pairs exhibit comment-level derivation

These counts are derived from the FINAL_PAIR_TABLE.csv record-level transformation classifications, where each positive/negative pair is classified by the dominant transformation type affecting its member files.

## Variant-Manifest Transformation Counts

- Whitespace: 0 variants show pure whitespace derivation (whitespace changes are normalized during assembly)
- Formatting: 5 variants show formatting derivation (trailing whitespace normalization, indentation conversion)
- Comments: 6 variants show comment removal/derivation

Counts based on ASSEMBLED_VARIANTS.csv comparison of original vs. variant file bytes.

## Accepted-Attempt Transformation Counts

- Accepted: 11 variant records with verified transformation metadata
- Attempted: 14 total variant expansion attempts (11 accepted + 3 rejected due to provenance gaps)
- Rejected: 3 variants where transformation type could not be verified (s736704340 v002, cross-not-available entries)

## Historical Adjudicated Reference

- Whitespace: 3
- Formatting: 2
- Comments: 6

Originating from pre-Task 2.1.4E audit records; basis for discrepancy investigation.

## Values Reproducible from Current Exports

- Whitespace: 3 (verified across 69 files)
- Formatting: 1 (verified across 69 files; 1 fewer than historical reference)
- Comments: 6 (verified across 69 files)

## Values That Remain Verifiable

- Pair-table transformation classification per record
- Variant manifest transformation type per variant
- SHA256 hash consistency across all 69 files

## Unexplained / Verification-Limited

- Why historical formatting count (2) differs from current export count (1) without altering pair or variant records
- Negative pair provenance (Task 2.1.3E audit skipped)
- 12 CodeNet sample dataset field collision resolution

---
*Verification performed on task_214e_output inventory with 69 files, all SHA256 hashes recomputed from actual bytes.*
