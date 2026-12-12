# Frozen Limitations - research-snapshot-2026.12.05-v1

## 1. Dataset-Level Limitations

1. **POJ-104 Full SHA-256 Verification**: Not performed on all 52,000 samples (AUDIT_RESULTS.json, INTEGRITY_VERIFICATION_REPORT.md)
2. **CodeNet Split Data Discrepancy**: codenet_pilot vs batch1 split data discrepancy source unverified (AUDIT_RESULTS.json)
3. **Native Pair Concept**: Absent in POJ-104; pair infrastructure unresolved (AUDIT_RESULTS.json, DATASET_CARD.md, policy docs)
4. **Language Distribution**: Not exhaustively counted across all POJ-104 samples (AUDIT_RESULTS.json)
5. **Invalid UTF-8 Files**: ~1,200+ POJ-104 files are invalid UTF-8; not fully integrated into metadata pipeline (DATASET_CARD.md)
6. **Transformation Statistics Discrepancy**: Historical formatting=2 vs current export formatting=1 (1 record affected); preserved explicitly (INTEGRITY_VERIFICATION_REPORT.md, DATASET_CARD.md)

## 2. Provenance Limitations

1. **Negative Pair Provenance**: Task 2.1.3E independent audit was skipped; origins cannot be fully verified (DATASET_CARD.md, INTEGRITY_VERIFICATION_REPORT.md, PAIR_PROVENANCE_REPORT.md)
2. **POJ-104 Pair ID**: No native pair_id infrastructure exists; any derivation is application-level and unresolved (DATASET_CARD.md, unified_pair_schema.md, policy docs)
3. **Transformation Counting Rules**: Changed between historical adjudication and current export; discrepancy preserved explicitly (INTEGRITY_VERIFICATION_REPORT.md)
4. **CodeNet Variant Expansion**: 3 rejected attempts where transformation type could not be verified (INTEGRITY_VERIFICATION_REPORT.md, DATASET_CARD.md)
5. **Duplicate Group Methodology**: content_sha256-based dedup; cross-dataset groups require namespace qualification (DATASET_CARD.md, SPLIT_POLICY_SUMMARY.md, policy docs)

## 3. Freeze-Specific Limitations

1. **Freeze Does Not Resolve Provenance**: The freeze operation merely documents and preserves the current state; it does not fix or resolve any provenance issues.
2. **No Upstream Modification**: Source datasets (POJ-104, CodeNet) were not modified; freeze is by copying only (Safety Constraint 3.1).
3. **Production Release Remains BLOCKED**: Even successful freeze does not authorize production release (DATASET_FREEZE_RECORD.json, task objective #3.3).
4. **Full Regeneration Not Guaranteed**: FULL_REGENERATION_NOT_GUARANTEED due to missing provenance, unavailable source files, and incomplete historical evidence (Task 9.2).
5. **Snapshot Version Time-bound**: Snapshot reflects state at creation time; future changes to source data are not captured.

## 4. Non-Reproducible Components

- Full dataset regeneration from documented inputs is not guaranteed (Task 9.2)
- Negative pair provenance cannot be fully recovered (Task 2.1.3E audit was skipped)
- Transformation counting discrepancies cannot be automatically resolved (Task 3.4)
- Native pair_id values cannot be fabricated or derived automatically (Task 2.1.3D limitations)
- Case-based language normalization (cpp -> CPP) is not semantic or generalizable (AUDIT_RESULTS.json)

## 5. Immutable Constraints Preserved

- Source datasets (POJ-104, CodeNet) remain unmodified (Safety Constraint 3.1)
- No samples or pairs were regenerated (Safety Constraint 3.1)
- All original artifacts preserved in their original location (Safety Constraint 3.1)
- Production release status remains BLOCKED (Safety Constraint 3.3)
- Unresolved provenance blockers explicitly documented and preserved (Task 2.1.5B requirement #10)