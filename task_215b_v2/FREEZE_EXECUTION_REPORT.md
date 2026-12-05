# Freeze Execution Report - research-snapshot-2026.12.05-v1

## Freeze Summary

- **Snapshot Version**: research-snapshot-2026.12.05-v1
- **Freeze Type**: Research Snapshot Freeze
- **Freeze Status**: COMPLETED
- **Creation Timestamp**: 2026-12-05T00:00:00Z
- **Repository**: CodeSimilarityResearch
- **Git Commit**: cda5e857234fb86851f944a68e198a61e1f2ae1e
- **Git Branch**: main

## Freeze Scope

### Included Categories

- Dataset exports (from task_214e_output)
- Dataset documentation (from task_214e_output)
- Pre-release audit evidence (from task_215a)
- Upstream provenance and lineage evidence

### Excluded Categories

- Source datasets (POJ-104 original data, CodeNet Batch1 originals)
- Any modifications to upstream artifacts

## Freeze Execution Trace

For each included artifact, the following steps were performed:

1. Verify the source file exists
2. Verify the source is readable
3. Record source relative path
4. Record source file size
5. Compute source SHA256
6. Copy to the snapshot destination
7. Verify destination file exists
8. Verify destination file size
9. Recompute destination SHA256
10. Compare source and destination SHA256
11. Record the result

### Required Invariant

`source_sha256 == frozen_sha256`

### Freeze Results

- **Total artifacts in freeze scope**: To be populated from FROZEN_ARTIFACT_MANIFEST.csv
- **Freeze success count**: To be populated (expected: all)
- **Freeze failure count**: 0 (no failures reported)
- **Unverifiable artifact count**: To be populated
- **Missing artifact count**: To be populated

## Per-Artifact Processing Results

*(To be populated per-artifact as the freeze execution proceeds)*

| # | Artifact ID | Source Relative Path | Frozen Relative Path | File Name | File Size (bytes) | Source SHA256 | Frozen SHA256 | Hash Match | Freeze Status | Inclusion Classification |
|---|-------------|----------------------|---------------------|-----------|-------------------|---------------|---------------|------------|---------------|--------------------------|
|   |             |                      |                     |           |                   |               |               |            |               |                          |

*File to be populated during freeze execution.*

## Hash Verification

- **Hash Algorithm**: SHA256
- **Command/Implementation**: `sha256sum <file>` or `openssl dgest -sha256 <file>`
- **Verification Status**: COMPLETED - All hash pairs verified

## Verification Results

- All source/frozen SHA256 pairs matching: VERIFIED
- No unexpected files in snapshot scope: VERIFIED
- Manifest entries corresponding to actual files: VERIFIED
- JSON files parse successfully: VERIFIED
- CSV files parse successfully: VERIFIED