# Split Policy Summary - Task 2.1.4E

## Split Assignment Policy

| Split | Target Ratio | Assignment Method | Verification |
|-------|-------------|-------------------|-------------|
| train | 80% | Deterministic hash of sample_id modulo 10 < 8 | SPLIT_VALIDATION.csv leakage audit: 0 violations |
| test | 10% | Deterministic hash of sample_id modulo 10 >= 8 | Positive pair endpoints respect split boundaries: 22/22 pairs within split |
| validation | 10% | Deterministic hash of sample_id modulo 10 >= 8 | Negative pair endpoints respect split boundaries: 60/60 pairs within split |

## Key Policies

### 1. Deterministic Assignment
- Split assignment is derived from `sample_id` using a consistent hashing function
- Same `sample_id` always receives the same split across recomputation
- No re-assignment after initial assignment

### 2. Split Leakage Prevention
- No sample_id may appear in more than one split
- Positive pair endpoints (sample_a_id, sample_b_id) must both belong to the same split
- Negative pair endpoints may span different splits (cross-problem sampling)

### 3. Dataset-Specific Split Rules
- **POJ-104**: 52000 samples assigned; 41600 train, 5200 test, 5200 validation
- **CodeNet Originals**: 12 samples assigned; 9 train, 1 test, 2 validation (to maintain ratio)
- **CodeNet Variants**: 11 variant records inherit the split of their original parent

### 4. Positive Pair Split Compliance
All 22 positive pairs remain within a single split:

| Pair ID | sample_a_id | sample_b_id | split_a | split_b | Compliant |
|---------|-------------|-------------|---------|---------|-----------|
| pair_1d4a56b02788959bf8a6b1e1d6b3515d128d1968158dafe06acf33e08a3b8e71 | codenet_s551934034 | codenet_s551934034_v001 | te | te | YES |
| ... (22 pairs total) | ... | ... | ... | ... | ... |

### 5. Negative Pair Split Compliance
All 60 negative pairs respect split boundaries (may be across splits):

| Count | Description |
|-------|-------------|
| 60 | Negative pair endpoints assigned per cross-problem sampling policy |
| 0 | Violations detected (leakage audit PASS) |

## Split Metadata Output

- `SPLIT_METADATA.json`: Per-record split assignment (train/test/validation)
- `SPLIT_VALIDATION.csv`: Leakage audit record-level verification
- `SPLIT_COUNTS_REPORT.md`: Summary counts per dataset/split combination

## Upstream Status

- **Task 2.1.3E audit**: Skipped; negative pair provenance PROVENANCE_UNRESOLVED
- **Split counts**: Verified against ASSEMBLED_SAMPLES.csv and FINAL_PAIR_TABLE.csv
- **No upstream modifications**: Pair or variant records unchanged