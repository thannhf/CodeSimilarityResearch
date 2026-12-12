# Positive Pair Generation Report - Task 2.1.3D Rebuild

## Summary
Generated exactly 11 positive pairs for Task 2.1.3D controlled reconstruction. All pairs derived from authoritative adjudication matrix and recovery lineage evidence.

## Authoritative Inputs Used
- `task_213d_evidence_adjudication/AUTHORITATIVE_11_PAIR_MATRIX.csv`: Primary pair matrix
- `task_213d_evidence_adjudication/LANGUAGE_DECISIONS.csv`: Authoritative language assignments
- `task_213d_evidence_adjudication/PAIR6_TRANSFORMATION_DECISION.md`: Pair 6 transformation type (formatting)
- `task_213d_evidence_adjudication/PAIR_ID_DECISIONS.csv`: Pair ID policy decisions
- `task_213d_evidence_adjudication/PROVENANCE_DECISIONS.csv`: Source file provenance
- `task_213c_recovery/regenerated_output/run_1/VARIANT_MANIFEST.csv`: Accepted variant endpoints
- `task_213c_recovery/regenerated_output/run_1/VARIANT_LINEAGE_AUDIT.csv`: Lineage validation

## Adjudicated Decisions Applied
- Language: C=6, CPP=5 (pairs 1,2,3,4,6,7 are C; pairs 5,8,9,10,11 are CPP)
- Transformation: whitespace=3, formatting=2, comments=6
- Pair 6 transformation_type: formatting (primary batch1 evidence, not whitespace as in current CSV/recovery)
- Pair ID policy: pair_ + SHA256(UTF-8(codenet|positive|<original_sample_id>|<variant_id>))

## Pair Generation Details
| Pair | Original Sample | Variant | Language | Transformation | Problem ID | pair_id |
|------|----------------|---------|----------|---------------|------------|---------|
| 1 | s551934034 | s551934034_v001 | C | whitespace | p00040 | pair_fdfaa1e609efc87e3de7164860e7134ef0fed0f593d4b2bc65b4beaedb8c34d9 |
| 2 | s551934034 | s551934034_v002 | C | comments | p00040 | pair_70f6628ab0816999b15f5aafc6b23d3a2cc8349939326071c5a3d036402e8a12 |
| 3 | s080797756 | s080797756_v001 | C | whitespace | p00312 | pair_2dfea2b22a2fa088b5c62061aac73de0231a3b38e38c6489a08ee52cfd3733b9 |
| 4 | s351133600 | s351133600_v001 | C | formatting | p02525 | pair_9e33525fff1e15fb84063a0880d891a9caaa940b08bbae2da455b5d421202ec6 |
| 5 | s438444104 | s438444104_v001 | CPP | comments | p01993 | pair_a734b6c059d11105fde6439657840aa94f09761e1232b8347e3e2e1fdb629362 |
| 6 | s295472243 | s295472243_v001 | C | formatting | p02619 | pair_25e9a6dded98d07d8d3246341fa6ac916e06159566c099b62200341a8527645f |
| 7 | s771659151 | s771659151_v001 | C | comments | p03107 | pair_d6e8ef45b3ad40aa9ac80fe4f77e62431d9b4b068c4bce39a78329723a50bd36 |
| 8 | s350804296 | s350804296_v001 | CPP | whitespace | p00899 | pair_34156747dcbadde8be6dbbefcae84f3bbfa3a63f2b0bd53e6d97af0cb30048de |
| 9 | s970192396 | s970192396_v001 | CPP | comments | p02448 | pair_15d4f3ec6c64f2651094c4771bc07d0b30e83460ed7471317c455b02fe58e479 |
| 10 | s966660853 | s966660853_v001 | CPP | comments | p02776 | pair_da47c84e5044715123673cffbe51c06f773d325203b79974b8e99bd8b680f6e3 |
| 11 | s757445145 | s757445145_v001 | CPP | comments | p03221 | pair_94746d12c2c074707f6c8b02b6a4489ee9c858408ae4d5323c785cf6ec155329 |

## Distribution Verification
- Language: C=6, CPP=5 ✓
- Transformation: whitespace=3, formatting=2, comments=6 ✓
- Total pairs: 11 ✓
- No negative pairs generated ✓
- No duplicate pairs ✓

## Notes
- All variant endpoints are from accepted recovery run_1 variants
- All source files are from authoritative batch1 metadata
- Pair 6 transformation_type=formatting overrides current CSV and recovery run_1 which both erroneously record whitespace
- All pair IDs independently recomputed via adopted SHA256 policy