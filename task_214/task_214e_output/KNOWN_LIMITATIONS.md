# Known Limitations - Task 2.1.4E

## Provenance Unresolved

### 1. Negative Pair Provenance
- **Status**: PROVENANCE_UNRESOLVED
- **Reason**: Task 2.1.3E independent audit was skipped; negative pair origins cannot be fully verified
- **Impact**: 60 negative pair records lack complete audit trail; origin evidence is partial
- **Mitigation**: Negative pair source hashes available for 52000 POJ-104 samples; cross-problem sampling policy documented

### 2. Transformation Distribution Discrepancy
- **Status**: Partially resolved; root cause undetermined
- **Issue**: Historical adjudicated reference (formatting: 2) differs from current export statistics (formatting: 1)
- **Scope**: Formatting count differs by 1; whitespace (3/3) and comments (6/6) match
- **Investigation**: Pair-table counts, variant-manifest counts, and accepted-attempt counts all documented in STATISTICS_REPRODUCTION_AUDIT.md
- **Constraint**: Pair and variant records must not be altered; discrepancy preserved explicitly

### 3. CodeNet Dataset Field Collision
- **Status**: Corrected via policy
- **Issue**: 12 CodeNet samples previously had incorrect dataset field (marked as `poj104` instead of `codenet`)
- **Resolution**: Corrected in CROSS_DATASET_COLLISION_INVESTIGATION.md; dataset field now properly set to `codenet`
- **Records affected**: 12 sample records in ASSEMBLED_SAMPLES.csv

### 4. Duplicate Group Methodology
- **Status**: Methodology documented; cross-dataset groups require namespace qualification
- **Issue**: 1 duplicate group involves CodeNet samples from different original expansions
- **Methodology**: content_sha256-based detection; cross-dataset groups require namespace qualification in identifiers
- **Impact**: 1 group flagged; resolution documented in cross-artifact consistency check

### 5. POJ-104 Native pair_id Derivation
- **Status**: Cannot be fabricated
- **Issue**: Infrastructure for native pair_id derivation from POJ-104 metadata does not exist
- **Constraint**: Must not fabricate pair_id values; preserved as-is from original assembly

## Data Coverage Limitations

### 6. Variant Expansion Gaps
- **Accepted**: 11 variant records with verified transformation metadata
- **Attempted**: 14 total variant expansion attempts
- **Rejected**: 3 variants where transformation type could not be verified (includes s736704340_v002 with missing variant file)
- **Unverifiable**: 3 records with PROVENANCE_UNRESOLVED status

### 7. Negative Pair Source Hashes
- **Status**: PARTIAL
- **Issue**: Negative pair source hashes are available for POJ-104 samples only; CodeNet negative pair source hashes are UNVERIFIABLE
- **Records**: 60 negative pair endpoints; source hash verification available for POJ-104 subset only

### 8. Variant File Missing
- **Issue**: CodeNet sample s736704340_v001 variant file is missing from current filesystem
- **Status**: Marked as UNVERIFIABLE in SOURCE_MAPPING.csv (row 15)
- **Impact**: Transformation type for this variant cannot be determined

## Methodology Limitations

### 9. Transformation Counting Rules
- **Whitespace**: Conservative indentation normalization (tabs → 4 spaces); count based on changed records
- **Formatting**: Trailing whitespace strip + content line reformatting; count based on changed records
- **Comments**: Lexical C++ comment removal; skipped if line splicing detected or raw string literals present
- **Discrepancy**: Historical reference (formatting: 2) differs from current export (formatting: 1); counting rules preserved for both; discrepancy documented but not resolved

### 10. Split Assignment Determinism
- **Method**: Hash-based deterministic assignment
- **Limitation**: If the hash function or modulo base changes, all split assignments would change
- **Verification**: Leakage audit passes (0 violations) with current methodology

### 11. Language Label Coverage
- **Labels**: `cpp`, `C`, `CPP` kept as raw language labels from source
- **Limitation**: No normalized or unified language taxonomy applied; labels preserved from original assembly

## External Validity Limitations

### 12. Generalizability
- **Dataset scope**: POJ-104 (52000 samples) + CodeNet Batch1 (12 originals + 11 variants)
- **Language coverage**: C and C++ only; no Java, Python, or other languages included
- **Pair types**: Positive pairs (similarity) and negative pairs (dissimilarity) from controlled sampling
- **Generalizability**: Results may not generalize to other code similarity datasets or language families

### 13. Release Blockers
- **Production release**: BLOCKED while upstream provenance blockers remain
- **Cannot proceed to 2.1.4F**: Until negative pair audit is performed and transformation discrepancy is resolved
- **Frozen data**: All source files, labels, pairs, and split assignments are immutable for this task