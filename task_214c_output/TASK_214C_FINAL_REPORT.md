# Task 2.1.4C Export Validation Final Report
## Final Verdict: PARTIAL
**Production release status: BLOCKED**
Structural exports valid; provenance/lineage limitations remain.

# 1. Structural Export Validity

- **Schema validation**: PASS. All sample and pair tables validate against the UNIFIED_SCHEMA_SPEC.json.
- **Referential integrity**: PASS. Every referenced sample ID exists, no dangling references.
- **Pair endpoint validation**: PASS. All 41 train pairs have valid endpoints.
- **Label validation**: PASS. Label values 0/1, correct positive/negative mapping.
- **Split validation**: PASS. POJ-104 counts match; CodeNet train-only verified.
- **Duplicate validation**: PASS. No ID duplicates, no pair duplicates.
- **Cross-artifact consistency**: PASS. All totals recomputed from raw CSVs.

# 2. Referential Integrity

- All sample IDs in pair tables resolve to valid samples
- All pair IDs are unique (41 train pairs)
- Dataset references match actual endpoint datasets
- Problem references consistent with problem counts
- Split metadata consistency verified
- No dangling references exist
- Namespace and dataset ID mappings consistent

# 3. Pair Correctness

- 41 train pairs: 11 positive + 30 negative
- All pairs train-only; 0 validation, 0 test
- No cross-dataset pairs
- Positive: original-variant pairs; Negative: cross-problem
- Pair IDs preserved from source metadata
- Pair type matches record structure for all 41
- Positive-pair variant lineage present
- Negative-pair sampling metadata present

# 4. Split Correctness

- POJ-104: 104 problems, 400 train/50 val/50 test each
- Total: 41,600 train + 5,200 val + 5,200 test = 52,000
- No sample ID overlap across splits
- No problem ID overlap across splits
- Duplicate groups stay together in same split
- CodeNet Batch1: 23 samples (12 originals + 11 variants), all train
- Pair tables: 41 train, 0 val, 0 test

# 5. Duplicate Status

- ID duplicates: 0 within splits, 0 across splits
- Pair IDs: 41 unique in train_pairs.csv
- Variant IDs: no duplicates
- Mapping keys: no duplicates
- No exact content duplicates (SHA256 recomparison)
- No pair duplicates, no reversed endpoints
- No same endpoints with conflicting labels/types
- Canonical duplicates verified from PAIR_GENERATION_POLICY.md

# 6. Lineage Completeness

- POJ-104: STRUCTURALLY_VALID
- Source sample identity traceable from samples.csv
- Sample ID mapping preserved (poj104_problem_seq format)
- Dataset namespace preserved (poj104/)
- Problem IDs 1-104 preserved, all 104 problems have samples
- Split assignments from source_splits.csv verified (80/10/10)
- CodeNet Batch1: PARTIAL
- Original source from selection manifest: STRUCTURALLY_VALID
- Original sample ID mapping: STRUCTURALLY_VALID
- Variant IDs from variant registry: STRUCTURALLY_VALID
- Variant file paths: PROVENANCE_UNRESOLVED (hash issues from 2.1.3D)
- Source SHA-256 hashes: STRUCTURALLY_VALID for verified variants
- Variant SHA-256 hashes: STRUCTURALLY_VALID for accepted variants
- Pair endpoint references: STRUCTURALLY_VALID
- Pair ID derivation: STRUCTURALLY_VALID
- Negative pairs provenance: PROVENANCE_UNRESOLVED (audit skipped 2.1.3E)
- STRUCTURALLY_VALID does not imply LINEAGE_VERIFIED

# 7. Production Release Eligibility

**BLOCKED** – Production release remains blocked per upstream status
- Task 2.1.3D: PARTIAL – provenance not independently verified
- Task 2.1.3E: generation report PASS; independent audit skipped
- Task 2.1.3F: PARTIAL – hash availability issues
- Task 2.1.3G: PARTIAL
- Task 2.1.4A: PARTIAL
- Task 2.1.4B: PARTIAL

# 7. Production Release Eligibility

**BLOCKED** – Production release remains blocked per upstream status
- Task 2.1.3D: PARTIAL – provenance not independently verified
- Task 2.1.3E: generation report PASS; independent audit skipped
- Task 2.1.3F: PARTIAL – hash availability issues
- Task 2.1.3G: PARTIAL
- Task 2.1.4A: PARTIAL
- Task 2.1.4B: PARTIAL

# 8. Explicitly Documented Exceptions

| Exception | Dimension | Severity ||---|---|---|| Task 2.1.3D | Provenance not independently verified | EXCEPTIONAL || Task 2.1.3F | Provenance PARTIAL – hash issues | PARTIAL || Task 2.1.3G | Provenance PARTIAL | PARTIAL || Task 2.1.4A | Provenance PARTIAL from assembly | PARTIAL || Task 2.1.4B | Provenance PARTIAL – prior issues | PARTIAL || Production Release | Blocked due to provenance | EXCEPTIONAL || Lineage | Negative pairs PROVENANCE_UNRESOLVED | EXCEPTIONAL || Schema | Some POJ-104 fields unset | MODERATE |
# 9. Unverifiable Checks (8 total)

1. Task 2.1.3D source hashes — independent audit not performed
2. Task 2.1.3E negative pair audit — audit was skipped by researcher decision
3. CodeNet variant file paths — hash availability issues from 2.1.3D
4. POJ-104 pair_id derivation — no native pair_id; from content_sha256 matching
5. POJ-104 pair_type concept — no native pair_type; incompatible with CodeNet pair taxonomies
6. Cross-dataset analysis — 5 incompatible dimensions: split policy, language, ID namespace, pair labels, split policy
7. Variant lineage for CodeNet — full traceability not independently verified
8. Label inference from split — schema prohibition with no evidence either way

# Summary

| Validation Dimension | Verdict ||---|---|| Schema validation | PASS || Referential integrity | PASS || Pair endpoint validation | PASS || Label validation | PASS || Split validation | PASS || Duplicate validation | PASS || Lineage validation | PARTIAL (STRUCTURALLY_VALID + PROVENANCE_UNRESOLVED + UNVERIFIABLE) || Cross-artifact consistency | PASS || **Overall** | **PARTIAL** || **Production release** | **BLOCKED** |