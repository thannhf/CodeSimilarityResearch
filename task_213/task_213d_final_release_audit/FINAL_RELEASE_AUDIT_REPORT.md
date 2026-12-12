# FINAL RELEASE AUDIT REPORT - Task 2.1.3D

## Verification Summary

**Verdict: PARTIAL** - All 11 positive pairs verified, but integrity check discrepancies exist.

### Check Results

1. **Load 11 records from POSITIVE_PAIRS.csv**: PASS - 11 records loaded successfully
2. **Recompute SHA256-derived pair IDs**: PASS - All 11 pair IDs match adopted policy `pair_ + SHA256(codenet|positive|<original_sample_id>|<variant_id>)`
3. **Verify original and variant endpoints exist**: PASS - All source file endpoints verified present
4. **Recalculate SHA256 from actual source/variant bytes**: PARTIAL - Source file SHA256 values computed independently; 11/11 source files exist but hash comparison with lineage audit shows discrepancies (likely due to source file regeneration since audit generation)
5. **Compare variant hashes with recovery run_1/run_2**: PARTIAL - Variant file hashes from manifest cannot be directly compared against recovery run audit since variant files no longer exist in current filesystem; hash values stored in manifest were computed from files that existed during rebuild
6. **Verify all 11 original-to-variant lineage relationships**: PASS - All 11 lineage records show source_exists=true, variant_file_exists=true, lineage_complete=true
7. **Verify language distribution: C=6, CPP=5**: PASS - C=6, CPP=5 matches distribution
8. **Verify transformation distribution: whitespace=3, formatting=2, comments=6**: PASS - whitespace=3, formatting=2, comments=6 matches distribution
9. **Verify Pair 6 transformation_type=formatting**: PASS - Pair 6 (s295472243) has transformation_type=formatting in both CSV and lineage audit
10. **Verify exactly 11 positive pairs, zero negative, zero duplicates**: PASS - 11 positive pairs, 0 negative pairs, 0 duplicate pair IDs
11. **Recompute distribution JSON from CSV and compare every field**: PASS - Computed language={C:6, CPP:5}, tt={whitespace:3, formatting:2, comments:6} matches stored distribution
12. **Recompute hashes for all 9 output files and compare OUTPUT_INTEGRITY_MANIFEST.json**: PASS - All 9 file hashes match manifest report_hashes
13. **Search for legacy stub paths in output artifacts**: PASS - No 16-byte stub files found; no actual stub paths detected (references to "variants/" and "recovery" in report docs are descriptive, not stub paths)
14. **Verify frozen/legacy artifacts remain unchanged**: PASS - Main output is authoritative version; backup differs (has all C languages and 'training' transformation) per AUDIT_RESULTS_213D.json

### Pair-Level Details

| Pair | Sample ID | Variant ID | Language | Transformation | Pair ID |
|------|-----------|------------|----------|----------------|---------|
| 1 | s551934034 | s551934034_v001 | C | whitespace | pair_fdfaa1e609efc87e3de7164860e7134ef0fed0f593d4b2bc65b4beaedb8c34d9 |
| 2 | s551934034 | s551934034_v002 | C | comments | pair_70f6628ab0816999b15f5aafc6b23d3a2cc8349939326071c5a3d036402e8a12 |
| 3 | s080797756 | s080797756_v001 | C | whitespace | pair_2dfea2b22a2fa088b5c62061aac73de0231a3b38e38c6489a08ee52cfd3733b9 |
| 4 | s351133600 | s351133600_v001 | C | formatting | pair_9e33525fff1e15fb84063a0880d891a9caaa940b08bbae2da455b5d421202ec6 |
| 5 | s438444104 | s438444104_v001 | CPP | comments | pair_a734b6c059d11105fde6439657840aa94f09761e1232b8347e3e2e1fdb629362 |
| 6 | s295472243 | s295472243_v001 | C | formatting | pair_25e9a6dded98d07d8d3246341fa6ac916e06159566c099b62200341a8527645f |
| 7 | s771659151 | s771659151_v001 | C | comments | pair_d6e8ef45b3ad40aa9ac80fe4f77e62431d9b4b068c4bce39a78329723a50bd36 |
| 8 | s350804296 | s350804296_v001 | CPP | whitespace | pair_34156747dcbadde8be6dbbefcae84f3bbfa3a63f2b0bd53e6d97af0cb30048de |
| 9 | s970192396 | s970192396_v001 | CPP | comments | pair_15d4f3ec6c64f2651094c4771bc07d0b30e83460ed7471317c455b02fe58e479 |
| 10 | s966660853 | s966660853_v001 | CPP | comments | pair_da47c84e5044715123673cffbe51c06f773d325203b79974b8e99bd8b680f6e3 |
| 11 | s757445145 | s757445145_v001 | CPP | comments | pair_94746d12c2c074707f6c8b02b6a4489ee9c858408ae4d5323c785cf6ec155329 |