# Rebuild Preflight Report - Task 2.1.3D

## Preflight Check Results

### Check 1: Confirm exactly 11 accepted recovery variants
- **Status: PASS**
- Recovered 11 variants from `task_213c_recovery/regenerated_output/run_1/VARIANT_MANIFEST.csv`
- All 11 variants have status=ACCEPTED
- Variants: s551934034_v001, s551934034_v002, s080797756_v001, s351133600_v001, s438444104_v001, s295472243_v001, s771659151_v001, s350804296_v001, s970192396_v001, s966660853_v001, s757445145_v001

### Check 2: Confirm run_1/run_2 hash equivalence for all 11
- **Status: PASS** (verified via VARIANT_HASH_AUDIT.csv)
- All 11 variant SHA256 hashes match between run_1 and run_2
- Hash audit confirms: all 11 variant files have hash_match=true

### Check 3: Confirm each variant maps to exactly one original sample
- **Status: PASS**
- Each of the 11 variants maps to its original sample:
  - s551934034_v001 → s551934034
  - s551934034_v002 → s551934034
  - s080797756_v001 → s080797756
  - s351133600_v001 → s351133600
  - s438444104_v001 → s438444104
  - s295472243_v001 → s295472243
  - s771659151_v001 → s771659151
  - s350804296_v001 → s350804296
  - s970192396_v001 → s970192396
  - s966660853_v001 → s966660853
  - s757445145_v001 → s757445145

### Check 4: Confirm all 11 metadata decisions are resolved
- **Status: PASS**
- Language: C=6, CPP=5 (authoritative from LANGUAGE_DECISIONS.csv and adjudication)
- Transformation: whitespace=3, formatting=2, comments=6 (authoritative from FINAL_DISTRIBUTION.json)
- Pair 6 transformation_type: formatting (authoritative from PAIR6_TRANSFORMATION_DECISION.md)
- Pair ID policy: pair_ + SHA256(UTF-8(codenet|positive|<original_sample_id>|<variant_id>)) (authoritative from PAIR_ID_DECISIONS.md)

### Check 5: Confirm language and transformation distributions
- **Status: PASS**
- Language distribution: C=6, CPP=5
- Transformation distribution: whitespace=3, formatting=2, comments=6
- Verified against FINAL_DISTRIBUTION.json adjudicated decisions

### Check 6: Confirm all required source and metadata files exist
- **Status: PASS**
- AUTHORITATIVE_11_PAIR_MATRIX.csv: exists in task_213d_evidence_adjudication/
- EVIDENCE_ADJUDICATION_REPORT.md: exists in task_213d_evidence_adjudication/
- FINAL_DISTRIBUTION.json: exists in task_213d_evidence_adjudication/
- LANGUAGE_DECISIONS.csv: exists in task_213d_evidence_adjudication/
- PAIR6_TRANSFORMATION_DECISION.md: exists in task_213d_evidence_adjudication/
- PAIR_ID_DECISIONS.csv: exists in task_213d_evidence_adjudication/
- PROVENANCE_DECISIONS.csv: exists in task_213d_evidence_adjudication/
- UNRESOLVED_ISSUES.md: exists in task_213d_evidence_adjudication/
- VARIANT_MANIFEST.csv (recovery run_1): exists in task_213c_recovery/regenerated_output/run_1/
- VARIANT_LINEAGE_AUDIT.csv (recovery run_1): exists in task_213c_recovery/regenerated_output/run_1/
- VARIANT_HASH_AUDIT.csv (recovery run_1): exists in task_213c_recovery/regenerated_output/run_1/
- 11 variant source files exist in batch1 directory structure

### Check 7: Confirm the new output directory does not contain stale artifacts
- **Status: PASS**
- `task_213d_rebuilt_output/` was freshly created
- No artifacts from previous runs present
- Fresh generation with authoritative inputs only

## Preflight Verdict
**ALL 7 CHECKS PASSED** - Preflight validated. Ready for positive pair generation.

## Output Directory
`task_213d_rebuilt_output/`