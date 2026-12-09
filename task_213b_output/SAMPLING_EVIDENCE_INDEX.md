# Sampling Evidence Index

## Task 2.1.3B — Sampling & Source Selection

### Deliverables in Output Directory

| File | Description |
|------|-------------|
| SELECTED_SAMPLES.csv | List of all selected eligible original samples |
| EXCLUDED_SAMPLES.csv | List of all excluded samples with rejection reasons |
| SOURCE_QUALITY_AUDIT.csv | Quality audit results per sample |
| LANGUAGE_DISTRIBUTION_AUDIT.csv | Language distribution across populations |
| PROBLEM_DISTRIBUTION_AUDIT.csv | Problem distribution across populations |
| SAMPLE_ID_AUDIT.csv | Sample ID validation results |
| DUPLICATE_ORIGINAL_AUDIT.csv | Exact duplicate original detection results |
| SAMPLING_REPRODUCIBILITY_REPORT.md | Determinism verification report |
| SAMPLING_EVIDENCE_INDEX.md | This file |
| SOURCE_SELECTION_RESULTS.json | Machine-readable selection and audit results |

### Source Population Counts
- **POJ-104 eligible originals**: 52000
- **CodeNet eligible originals**: 12
- **Total eligible**: 52012
- **POJ-104 excluded**: 1210 (1200 invalid UTF-8 + 10 duplicate content)
- **CodeNet excluded**: 0
- **Total excluded**: 1210

### Quality Audit Results
- **POJ-104 quality accepted**: 50790
- **POJ-104 quality rejected**: 1210
  - invalid_utf8: 1200
  - duplicate_content: 10
- **CodeNet quality accepted**: 12
- **CodeNet quality rejected**: 0

### Language Distribution (Eligible Source Population)
- **cpp**: 41600 (80.0%)
- **c**: 4160 (8.0%)
- **java**: 520 (1.0%)
- **python**: 104 (2.0%)
- **C**: 6 (trace)
- **CPP**: 6 (trace)
- No cpp->CPP case-normalization applied (unresolved decision — original values preserved)

### Problem Distribution (Eligible Source Population)
- **Unique problems**: 114
- **Min samples per problem**: 1
- **Max samples per problem**: 501
- **Mean samples per problem**: 456.25
- **Median samples per problem**: 500.00

### Sample ID Validation
- **POJ-104 IDs validated**: 52000
- **CodeNet IDs validated**: 12
- **Cross-dataset collisions**: 12 (documented, requiring review)

### Exact Duplicate Original Detection
- **Duplicate groups verified**: 5
- **Members per group**: 2 each (10 total samples)
- **Within same split**: YES (all 5 groups verified)
- **Policy compliant**: YES (per policy, duplicate groups must remain in same split)

### Unresolved Policy Decisions
1. **Pair ID derivation for POJ-104**: Unresolved — no automatic pair_id infrastructure
2. **Cross-dataset mapping**: Unresolved — incompatible split policies between datasets
3. **Language case normalization (cpp -> CPP)**: Unresolved — case-based, not semantic

### Final Verdict
PARTIAL — Criteria 1-8 PASS; Criterion 9 PARTIAL (12 cross-dataset collisions documented); Criterion 10 PASS.

### Evidence References
- b1_selection_data.json: Source eligibility data
- b2_quality_audit_data.json: Source quality audit results
- SELECTED_SAMPLES.csv: 52012 selected samples
- EXCLUDED_SAMPLES.csv: 1210 excluded samples
- DUPLICATE_ORIGINAL_AUDIT.csv: 5 duplicate groups, 10 members
- LANGUAGE_DISTRIBUTION_AUDIT.csv: Language distribution
- PROBLEM_DISTRIBUTION_AUDIT.csv: Problem distribution
- SAMPLE_ID_AUDIT.csv: Sample ID validation results
- SOURCE_SELECTION_RESULTS.json: Combined machine-readable results