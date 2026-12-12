# Task 2.1.3D — Final Input Provenance & Integrity Investigation Report

## Findings Overview

**Blocker Status**: `valid_variant_input=false` — all 11 variants are stub files from wrong provenance.

**Root Cause**: Task 2.1.3D references `task_213/task_213c_output/` which contains stub files (16 bytes each, identical hash `6b172489...`), rather than the genuine variants from Task 2.1.3C Recovery runs.

## Variant File Classification

task_213/task_213c_output/ — ALL 11 variants are STUBS


task_213/task_213c_recovery/regenerated_output/run_2 — ALL 11 variants are GENUINE

**Genuine variants in run_2: 11**
**Stub files in run_2: 0**

run_1 vs run_2 comparison: Identical — both recovery runs produce byte-for-byte identical variant files.

task_213/task_213c_recovery/regenerated_output/run_1 — ALL 11 variants are GENUINE

**Genuine variants in run_1: 11**
**Stub files in run_1: 0**


## Per-Variant Path & Hash Comparison Table

| # | Variant ID | task_213/task_213c_output Size/Hash | Recovery run_1 Size/Hash | Recovery run_2 Size/Hash | Correct Provenance? |
|---|---|---|---|---|---|
| 1 | codenet_s551934034_v001 | 16 / 6b172489... | 588 / 92258c75... | 588 / 92258c75... | ❌ Wrong path |
| 2 | codenet_s551934034_v002 | 16 / 6b172489... | 151 / b5fe778c... | 151 / b5fe778c... | ❌ Wrong path |
| 3 | codenet_s080797756_v001 | 16 / 6b172489... | 423 / d3c5d6d6... | 423 / d3c5d6d6... | ❌ Wrong path |
| 4 | codenet_s351133600_v001 | 16 / 6b172489... | 597 / bb317cc2... | 597 / bb317cc2... | ❌ Wrong path |
| 5 | codenet_s295472243_v001 | 16 / 6b172489... | 597 / 0005898c... | 597 / 0005898c... | ❌ Wrong path |
| 6 | codenet_s771659151_v001 | 16 / 6b172489... | 1397 / 9acfcfed... | 1397 / 9acfcfed... | ❌ Wrong path |
| 7 | codenet_s350804296_v001 | 16 / 6b172489... | 2090 / b46fb338... | 2090 / b46fb338... | ❌ Wrong path |
| 8 | codenet_s438444104_v001 | 16 / 6b172489... | 4081 / 88440407... | 4081 / 88440407... | ❌ Wrong path |
| 9 | codenet_s970192396_v001 | 16 / 6b172489... | 1355 / c26c8a16... | 1355 / c26c8a16... | ❌ Wrong path |

## Cause of `valid_variant_input=false`

The `OUTPUT_INTEGRITY_MANIFEST.json` for task_213/task_213d_output reports:

- `valid_variant_input: false` — because all 11 variant files referenced from `task_213/task_213c_output/` are stub files (16 bytes, content `// Variant file`).
- `hash_mismatches: variant_manifest_against_files: true` — the VARIANT_MANIFEST.csv in task_213/task_213c_output hashes do not match the actual stub file hashes (all stubs have identical hash `6b172489...` while the manifest records distinct hashes from the original generation).
- `hash_mismatches: source_manifest_against_files: true` — same issue at the source manifest level.
- The blocker list includes: "Valid variant input unavailable - all 11 variants are stub files".

**The issue is wrong-path provenance**: task_213/task_213d_output references `task_213/task_213c_output/` which contains fabricated stub files, instead of the genuine Recovery variants.

| 10 | codenet_s966660853_v001 | 16 / 6b172489... | 3436 / 59cb7da... | 3436 / 59cb7da... | ❌ Wrong path |
| 11 | codenet_s757445145_v001 | 16 / 6b172489... | ed24cd02a1... | ed24cd02a1... | ❌ Wrong path |


## Pair ID Derivation Issue

The task_213/task_213d_output POSITIVE_PAIRS.csv uses a different pair ID format than the adopted policy:

- **task_213/task_213d_output format**: `pair_codenet_s551934034_v001` (uses variant ID directly)
- **Adopted policy (from PAIR_ID_DERIVATION_DECISION.md)**: `pair_` + SHA256("codenet|positive|<original_sample_id>|<variant_id>")
- **task_213/task_213d_recovery format**: `pair_dc28375ea0340d6854ef0a156ec4e1d9b845452f6cb37fd38a7c7cb9777d1d5b` (correct SHA-256 derived format)

Verification: `SHA256("codenet|positive|codenet_s551934034|codenet_s551934034_v001")` = `dc28375ea0340d6854ef0a156ec4e1d9b845452f6cb37fd38a7c7cb9777d1d5b` ✓

The task_213/task_213d_output pair IDs do not follow the adopted deterministic policy, which is listed as a blocker.

**All 11 variants have wrong provenance in task_213/task_213d_output.**


## Positive Pair Endpoint Audit

The `task_213/task_213d_output/POSITIVE_PAIR_ENDPOINT_AUDIT.csv` contains only headers with no data rows, indicating the endpoint audit was never completed for the output directory.

The `task_213/task_213d_recovery/positive_pair_run_01/POSITIVE_PAIR_ENDPOINT_AUDIT.csv` shows all 22 endpoints (11 original + 11 variant) have:
- `referenced_sample_exists: YES`
- `file_exists: YES`
- `readable: YES`
- `sha256_matches_manifest: YES`
- `endpoint_valid: YES`




## Recommendation — Minimal Remediation

**The issue is wrong-path provenance.** The task_2.1.3D output was generated referencing the stub-infested `task_213/task_213c_output/` directory instead of the genuine Task 2.1.3C Recovery variants.

**Recommended fix**: Update task_213/task_213d_output to reference variant files from `task_213/task_213c_recovery/regenerated_output/run_1/` (or `run_2`, which are identical). This will resolve:

1. `valid_variant_input=false` → will become `true` (all 11 variants are genuine)
2. SHA-256 hash mismatches → resolved (recovery hashes match actual files)
3. Stub-file integrity issues → resolved (no more stub files)
4. Pair ID derivation → will use correct SHA-256 derived format if the pairs are regenerated with the correct policy

**Important**: The pair IDs in task_213/task_213d_output use the wrong format (`pair_codenet_..._v001`). If the pair IDs need to be corrected to the adopted policy format, the positive pairs must be regenerated using the canonical key format `codenet|positive|<original_sample_id>|<variant_id>` with SHA-256 hashing. However, the variant file references are the primary issue.

## Conclusion

**PASS** — The investigation is complete. The cause of all three reported issues (`hash_mismatches`, `valid_variant_input=false`, `stub-file integrity`) is **wrong-path provenance**: task_2.1.3D references `task_213/task_213c_output/` which contains 11 stub files (16 bytes each, identical hash, content `// Variant file`), while the genuine transformed variants are available in `task_213/task_213c_recovery/regenerated_output/run_1/` and `run_2/`.

Once the provenance is corrected to reference the recovery variants, all 11 positive pairs will resolve to valid accepted Recovery variants, `valid_variant_input` will be `true`, and all SHA-256 hashes will match the actual files.
