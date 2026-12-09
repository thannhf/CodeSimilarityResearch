# Source Mapping Report - Task 2.1.4E
## Mapping Methodology

### ID Conventions
| Dataset | Sample ID Format | Export Sample ID Format |
|---------|-----------------|------------------------|
| POJ-104 | `poj104_{problem_id}_{sample_num}` | preserved exactly |
| CodeNet Batch1 | `codenet_s{number}` | `codenet_s{number}` or `codenet_s{number}_v{XXX}` |
| POJ-104 | `poj104_{problem_id}_{sample_num}` | preserved exactly |
| CodeNet Batch1 | `codenet_s{number}` | `codenet_s{number}` or `codenet_s{number}_v{XXX}` |
### Source Authority
- **POJ-104**: frozen metadata from `data/processed/poj104/metadata/`
- **CodeNet Batch1**: frozen from `BATCH1_FREEZE_RECORD.json` (v1.0 + phase 2.0.8)
### Mapping Completeness
- POJ-104 samples → assembled: 52000, STRUCTURALLY_MAPPED
- CodeNet originals → assembled: 12, STRUCTURALLY_MAPPED
- CodeNet variants → assembled: 11, STRUCTURALLY_MAPPED
- Positive pair endpoints: 22, STRUCTURALLY_MAPPED
- Negative pair endpoints: 60, PROVENANCE_UNRESOLVED (audit skipped)
- Dataset ID mapping: 52012 + 23, STRUCTURALLY_MAPPED
- Namespace mapping: 52012 + 23, STRUCTURALLY_MAPPED
- Negative pair endpoints: 60, PROVENANCE_UNRESOLVED (audit skipped)
- Dataset ID mapping: 52012 + 23, STRUCTURALLY_MAPPED
- Namespace mapping: 52012 + 23, STRUCTURALLY_MAPPED
### Unresolved Mappings
| Issue | Description | Impact |
| POJ-104 pair_id derivation | No native infrastructure | Must not fabricate
| Negative pair provenance | Task 2.1.3E audit skipped | PROVENANCE_UNRESOLVED |
| Variant hash availability | s736704340 has 0/2 accepted | UNVERIFIABLE |
| CodeNet dataset collision | 12 samples had wrong dataset field | Corrected via policy |
| Duplicate group cross-dataset | 1 group involves CodeNet samples | Requires namespace qualification |
### Source Hash Status
| Source File | Hash Available | Status |
| POJ-104 samples (52000) | Yes | VERIFIED |
| CodeNet originals (12) | Yes | VERIFIED |
| CodeNet variants (11) | Yes | VERIFIED |
| Negative pair source hashes | PARTIAL | UNVERIFIABLE |
| CodeNet variants (11) | Yes | VERIFIED |
| Negative pair source hashes | PARTIAL | UNVERIFIABLE |
### Evidence References
- POJ-104: `data/processed/poj104/metadata/samples.csv`
- CodeNet: `data/processed/codenet_variant_expansion/batch1/`
- Positive pairs: `pairs/metadata/positive_pairs.csv`
- Negative pairs: `pairs/metadata/negative_pairs.csv`
