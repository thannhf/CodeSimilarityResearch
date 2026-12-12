# Freeze Scope Report - research-snapshot-2026.12.05-v1

## 1. Freeze Scope Definition

### A. Final Dataset Exports

The following artifacts from task_214e_output are included in the freeze scope:

- DATASET_MANIFEST.json - Dataset manifest with 69 files
- FILE_INTEGRITY_MANIFEST.csv - File integrity manifest with SHA256 hashes
- INTEGRITY_VERIFICATION_REPORT.md - Integrity verification report
- SOURCE_MAPPING.csv - Source mapping records
- SOURCE_MAPPING_REPORT.md - Source mapping investigation report
- DATASET_CARD.md - Dataset card with composition and pair information
- DATASET_METHODOLOGY.md - Dataset methodology and split policy
- PROCESSING_PIPELINE.md - Processing pipeline description
- SPLIT_POLICY_SUMMARY.md - Split policy summary (80/10/10 for POJ-104, train-only for CodeNet)
- REPRODUCIBILITY_METADATA.json - Reproducibility metadata
- KNOWN_LIMITATIONS.md - Known limitations documentation
- RELEASE_STATUS.json - Release status (BLOCKED)
- DATASET_CARD_VALIDATION_REPORT.md - Dataset card validation report
- MANIFEST_VALIDATION_REPORT.md - Manifest validation report
- STATISTICS_REPRODUCTION_AUDIT.md - Statistics reproduction audit
- TASK_214E_FINAL_REPORT.md - Task 2.1.4E final report

### B. Dataset Documentation

From Task 2.1.4E (17 deliverables):

- DATASET_MANIFEST.json
- FILE_INTEGRITY_MANIFEST.csv
- INTEGRITY_VERIFICATION_REPORT.md
- SOURCE_MAPPING.csv
- SOURCE_MAPPING_REPORT.md
- DATASET_CARD.md
- DATASET_METHODOLOGY.md
- PROCESSING_PIPELINE.md
- SPLIT_POLICY_SUMMARY.md
- REPRODUCTION_GUIDE.md (this file)
- REPRODUCIBILITY_METADATA.json
- KNOWN_LIMITATIONS.md
- RELEASE_STATUS.json
- DATASET_CARD_VALIDATION_REPORT.md
- MANIFEST_VALIDATION_REPORT.md
- STATISTICS_REPRODUCTION_AUDIT.md
- TASK_214E_FINAL_REPORT.md

### C. Final Pre-Release Audit Evidence

From Task 2.1.5A (19 deliverables):

- ARTIFACT_INVENTORY.csv
- HASH_VERIFICATION.csv
- HASH_AUDIT_REPORT.md
- SCHEMA_VALIDATION.csv
- SCHEMA_AUDIT_REPORT.md
- SPLIT_AUDIT.csv
- SPLIT_AUDIT_REPORT.md
- LEAKAGE_FINDINGS.csv
- LEAKAGE_AUDIT_REPORT.md
- PAIR_AUDIT.csv
- PAIR_QUALITY_REPORT.md
- PAIR_PROVENANCE_REPORT.md
- STATISTICS_REPRODUCTION.csv
- REPRODUCIBILITY_AUDIT_REPORT.md
- DOCUMENTATION_CONSISTENCY_AUDIT.md
- LIMITATIONS_REGISTER.csv
- FINAL_PRE_RELEASE_AUDIT_REPORT.md
- RELEASE_READINESS_MATRIX.csv
- TASK_215A_FINAL_REPORT.md

### D. Upstream Provenance and Lineage Evidence

- CodeNet Variant Batch1 freeze record
- Positive-pair generation and recovery evidence
- Negative-pair generation evidence (PROVENANCE_UNRESOLVED - Task 2.1.3E audit skipped)
- Pair-selection and balancing reports
- Dataset assembly and split records (task_214a through task_214d)
- Source mappings
- Transformation lineage
- Historical adjudication and investigation reports

### E. Scope Classification

Each artifact is classified as one of:
- `FROZEN_INCLUDED` - Present in snapshot, hash verified
- `FROZEN_REFERENCE_ONLY` - Referenced by immutable path and SHA256
- `EXCLUDED_WITH_REASON` - Outside freeze scope
- `MISSING` - Source file not found
- `UNVERIFIABLE` - Hash could not be computed or verified

## 2. Freeze Scope Details

### Included Artifacts

Total: To be populated from FROZEN_ARTIFACT_MANIFEST.csv

- FROZEN_INCLUDED: Artifacts present in the frozen destination with verified SHA256 hashes
- FROZEN_REFERENCE_ONLY: Artifacts referenced by immutable path and SHA256 (not value-copied)

### Excluded Artifacts

- Source datasets (POJ-104 original data files, CodeNet Batch1 original artifacts)
- Any modifications to upstream artifacts
- Regenerated samples or pairs
- Files outside the defined freeze scope

### Artifacts with Special Classification

- **Upstream provenance records**: FROZEN_REFERENCE_ONLY - referenced by path and SHA256, not copied by value
- **Task 2.1.3E audit outputs**: EXCLUDED_WITH_REASON - audit was skipped; records preserved for documentation only
- **Transformation discrepancy analyses**: FROZEN_INCLUDED - documented and verified but discrepancy preserved

## 3. Classification Matrix

| Artifact ID | Category | Inclusion Classification | Reason |
|-------------|----------|------------------------|--------|
| (to be populated) | (various) | FROZEN_INCLUDED / FROZEN_REFERENCE_ONLY / EXCLUDED / MISSING / UNVERIFIABLE | (description) |

## 4. Key Decisions

1. **Snapshot by copy, not move**: All frozen artifacts are copies; originals preserved intact.
2. **Upstream artifacts preserved**: Source datasets (POJ-104, CodeNet) are not modified or moved.
3. **Provenance blockers documented**: All 6 unresolved provenance blockers explicitly recorded in freeze metadata.
4. **Production release remains BLOCKED**: SNAPSHOT_FREEZE_STATUS = FROZEN does not imply PRODUCTION_RELEASE_STATUS = APPROVED.
5. **No false release declaration**: Freeze record clearly states FROZEN_RESEARCH_SNAPSHOT_NOT_APPROVED_FOR_PRODUCTION_RELEASE.