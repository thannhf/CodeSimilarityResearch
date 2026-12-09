# Task 2.1.3C Remediation Plan

**Date**: 2026-12-04
**Related analysis**: `task_213c_recovery/ROOT_CAUSE_ANALYSIS.md`
**Evidence directory**: `task_213c_output/` (immutable, not to be modified)

## 1. Source Code Changes Required

### 1.1 Variant Generator — Ensure non-empty transformation output

**File**: `src/transformations/variant_generator.py`

**Problem**: The VariantGenerator produces 0-byte variant files because transformations can return empty `transformed_text`. The CommentsTransformation explicitly skips source files containing line splicing (`\n` or `\r\n`), and if the source itself is empty or malformed, the output is also empty.

**Required changes**:
- Add validation after `transformation.transform()` to check that `transform_result.transformed_text` is non-empty and non-trivial
- If `transform_result.transformed_text` is empty or identical to `original_source`, reject the attempt with an appropriate reason and continue to the next transformation
- Add a minimum content length check before accepting a variant
- Ensure the `VariantAttempt.transformed_text` field is only set when the transformation actually produced meaningful changes

### 1.2 Manifest Generator — Include all accepted variants

**File**: Task 2.1.3C manifest generation script

**Problem**: The VARIANT_MANIFEST.csv was generated with only 11 of 13 accepted variants, omitting `codenet_s794904607_v001` and `codenet_s757445145_v001`.

**Required changes**:
- Modify the manifest generation to iterate over ALL `accepted_variants` from the `VariantGenerationResult`, not just the first N
- Ensure the manifest includes every variant where `attempt.accepted == True`
- Add a post-generation check that the manifest count matches the expected count

### 1.3 Syntax Compile Report — Fix compiler_name/command alignment

**File**: Syntax compile report generation

**Problem**: For C variants, `compiler_name` is recorded as `gcc` while the `command` field uses `g++ -std=c17 -fsyntax-only -x c`. This misalignment is a report generation bug.

**Required changes**:
- Fix the report generation code to ensure `compiler_name` matches the actual compiler used in the command
- For C language: `compiler_name = "gcc"`, `command = "gcc -std=c17 -fsyntax-only -x c"`
- For CPP language: `compiler_name = "g++"`, `command = "g++ -std=c++17 -fsyntax-only -x c++"`

### 1.4 File Writer — Add content validation before writing

**File**: `src/data/pilot_runner_codenet6.py` — variant writing section

**Problem**: The variant writing code writes `variant_text` to disk without checking if it has the expected content length (16 bytes).

**Required changes**:
- Add a content length check before writing the variant file
- If `len(record["variant_text"]) < 16`, log a warning and still write the file, but mark it as truncated/invalid

### 1.5 Attempt Logger — Ensure all attempts are recorded in CSV

**File**: `src/data/pilot_runner_codenet6.py` — attempt logging section

**Problem**: The TRANSFORMATION_ATTEMPT_LOG.csv only has 37 records while the pipeline ran 55 attempts.

**Required changes**:
- Ensure every pipeline attempt, regardless of rejection reason, is logged as a separate CSV row
- Include attempts with all failure reasons (NOT JUST NO_CHANGE)

## 2. Validation Changes Required

### 2.1 Output File Validation

**Change**: Add post-generation validation script to verify all variant files

**Requirements**:
- Script should iterate over all files in `task_213c_output/variants/C/` and `task_213c_output/variants/CPP/`
- For each file, compute: size in bytes, SHA-256 hash
- Verify size == 16 bytes
- Verify SHA-256 matches the expected value from VARIANT_MANIFEST.csv
- Report any files that fail validation
- Output a summary report listing: file path, actual size, actual SHA-256, expected SHA-256, status (PASS/FAIL)

**Script location**: `task_213c_validate.py` (new file, or added to existing audit scripts)
## 2. Validation Changes Required (continued)

### 2.2 Manifest Completeness Validation

**Change**: Verify VARIANT_MANIFEST.csv includes all accepted variants

**Requirements**:
- Script should cross-reference VARIANT_MANIFEST.csv against TRANSFORMATION_ATTEMPT_LOG.csv
- Verify that every variant with `execution_status == ACCEPTED` in the attempt log appears in the manifest
- Report any missing variants
- Verify the total count: expected = number_of_originals_with_accepted_variants × max_variants_per_original

**Script location**: `task_213c_validate.py`
## 2. Validation Changes Required (continued)

### 2.3 Compiler Invocation Validation

**Change**: Verify SYNTAX_COMPILE_REPORT.csv compiler/command alignment

**Requirements**:
- Script should read SYNTAX_COMPILE_REPORT.csv and verify that for each row:
  - If `language == "C"`, then `compiler_name == "gcc"` and `command` starts with `"gcc -std=c17 -fsyntax-only -x c"`
  - If `language == "CPP"`, then `compiler_name == "g++"` and `command` starts with `"g++ -std=c++17 -fsyntax-only -x c++"`
- Report any misalignments
- Generate a corrected report if needed
## 2. Validation Changes Required (continued)

### 2.4 Attempt Count Reconciliation

**Change**: Reconcile CSV vs JSON attempt counts

**Requirements**:
- Script should read TRANSFORMATION_ATTEMPT_LOG.csv and count: total, ACCEPTED, REJECTED_NO_CHANGE, and other rejection reasons
- Compare against TRANSFORMATION_DISTRIBUTION.json summary
- Explain any discrepancies
- Output the reconstructed counts from raw evidence
## 2. Validation Changes Required (continued)

### 2.4 SHA-256 Hash Validation

**Change**: Verify variant SHA-256 hashes against expected values

**Requirements**:
- Recompute SHA-256 from actual file bytes for all variant files
- Compare against VARIANT_MANIFEST.csv `variant_sha256` field
- Compare against OUTPUT_INTEGRITY_MANIFEST.json hashes
- Report any mismatches
## 3. Manifest/Statistics Corrections Required

### 3.1 VARIANT_MANIFEST.csv — Add 2 missing variants

**Required correction**: Add the following 2 rows to VARIANT_MANIFEST.csv (these variants are ACCEPTED but currently missing):

| variant_id | original_sample_id | dataset | problem_id | language | split | transformation_name | seed | source_sha256 | variant_sha256 | relative_path | status |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `codenet_s794904607_v001` | `codenet_s794904607` | `codenet` | `p03103` | `CPP` | `train` | `comments` | `1` | (source_sha256 from attempt log) | (variant_sha256 from attempt log) | `variants/CPP/p03103/codenet_s794904607_v001.cpp` | `ACCEPTED` |
| `codenet_s757445145_v001` | `codenet_s757445145` | `codenet` | `p03221` | `CPP` | `train` | `comments` | `1` | (source_sha256 from attempt log) | (variant_sha256 from attempt log) | `variants/CPP/p03221/codenet_s757445145_v001.cpp` | `ACCEPTED` |

**Note**: The `source_sha256` and `variant_sha256` values should be taken from the TRANSFORMATION_ATTEMPT_LOG.csv records for these variants.
- Note: Currently all files are 0 bytes, so this validation will fail until regeneration
## 3.2 SYNTAX_COMPILE_REPORT.csv — Correct compiler_name/command

**Required correction**: Fix the `compiler_name` field for all C variant rows to match the actual command:

| variant_id | compiler_name (current) | compiler_name (corrected) | command (current) | command (corrected) |
|---|---|---|---|---|
| All 6 C variants | `gcc` | `gcc` | `g++ -std=c17 -fsyntax-only -x c` | `gcc -std=c17 -fsyntax-only -x c` |
| All CPP variants | `g++` | `g++` | `g++ -std=c++17 -fsyntax-only -x c++` | `g++ -std=c++17 -fsyntax-only -x c++` (unchanged) |
## 3.3 TRANSFORMATION_DISTRIBUTION.json — Reconcile attempt counts

**Required correction**: The JSON summary should be aligned with the CSV per-attempt record counts.

**Current state**:
- CSV: 37 attempts (13 ACCEPTED, 24 REJECTED NO_CHANGE)
- JSON: 55 attempts (11 successful, 44 failed)

**Reconstructed from raw evidence**:
- Total unique attempt records: 37 (from CSV — source of truth)
- ACCEPTED: 13
- REJECTED NO_CHANGE: 24
- Of the 13 ACCEPTED, 11 are in VARIANT_MANIFEST.csv, 2 (s794904607_v001, s757445145_v001) are missing

**JSON fix**: Update the JSON to reflect the CSV counts, or add a note explaining the 55 vs 37 discrepancy.
## 3.4 OUTPUT_INTEGRITY_MANIFEST.json — Update hashes

**Required correction**: After regenerating the variant files, update the hashes in OUTPUT_INTEGRITY_MANIFEST.json to match the new file hashes. This file records SHA-256 hashes of all audit CSV/JSON files, and must be regenerated after any changes.
## 4. Reproducibility Requirements

### 4.1 Frozen Input Protection

**Requirements**:
- The 12 CodeNet Batch1 originals must remain unchanged forever
- All originals have `split=train` and `language=C` or `CPP` as specified in the preflight report
- The VARIANT_GENERATION_CONFIG.json `max_variants_per_original=2` and `max_attempts_per_variant=5` must not be changed
- The `task_213c_output/` directory must remain immutable (not modified during or after regeneration)
### 4.2 Regeneration Isolation

**Requirements**:
- New output must be written to `task_213c_recovery/regenerated_output/` — never directly to `task_213c_output/`
- The regeneration script must create the output directory if it doesn't exist
### 4.3 Deterministic Seed Usage

**Requirements**:
- Use seed 42 for deterministic transformation selection
- Transformation order derived from `stable_seed(seed, sample_id, variant_index)`
- Only approved transformation types: whitespace, formatting, comments
- If the output directory already exists and is non-empty, the script must either abort with an error or clear the directory and regenerate from scratch
### 4.3 Post-Regeneration Validation

**Requirements**:
- After regeneration, run validation before accepting the output
- Verify: file sizes are 16 bytes, SHA-256 hashes match, all 13 accepted variants are in manifest, compiler metadata is correct
- Only after all validations pass, consider the regeneration successful
## 5. Summary of Required Actions

### 5.1 Immediate Actions (before regeneration)

1. [ ] Create `task_213c_recovery/` workspace
2. [ ] Create `task_213c_recovery/ROOT_CAUSE_ANALYSIS.md` (completed)
3. [ ] Create `task_213c_recovery/REMEDIATION_PLAN.md` (in progress)
4. [ ] Fix `src/transformations/variant_generator.py` — add empty output validation
5. [ ] Fix manifest generation to include all accepted variants
6. [ ] Fix SYNTAX_COMPILE_REPORT.csv compiler_name/command alignment
7. [ ] Fix variant file writer to validate content length
8. [ ] Fix attempt logger to record all attempts in CSV

### 5.2 Regeneration Actions

9. [ ] Run generation in isolated directory: `task_213c_recovery/regenerated_output/`
10. [ ] Validate all 11 variant files have 16 bytes and correct SHA-256
11. [ ] Verify VARIANT_MANIFEST.csv has 13 accepted variants
12. [ ] Verify SYNTAX_COMPILE_REPORT.csv has correct compiler/command
13. [ ] Reconcile attempt counts: CSV 37 records (13 ACCEPTED + 24 REJECTED NO_CHANGE)

### 5.3 Post-Regeneration Actions

14. [ ] Update OUTPUT_INTEGRITY_MANIFEST.json hashes
15. [ ] Preserve task_213c_output/ as immutable evidence
16. [ ] Document lessons learned for future pipeline runs
17. [ ] Block any modification of frozen CodeNet Batch1 originals

### 5.4 Success Criteria

A successful remediation is confirmed when ALL of the following are true:
- [ ] All 11 variant files have exactly 16 bytes
- [ ] All 11 variant SHA-256 hashes match the expected values
- [ ] VARIANT_MANIFEST.csv contains all 13 accepted variants
- [ ] SYNTAX_COMPILE_REPORT.csv has correct compiler_name/command alignment
- [ ] Attempt counts are reconciled: CSV 37 records (13 ACCEPTED + 24 REJECTED NO_CHANGE)
- [ ] OUTPUT_INTEGRITY_MANIFEST.json hashes are valid
- [ ] task_213c_output/ remains unchanged (frozen inputs preserved)
- [ ] Regeneration was performed in isolated directory `task_213c_recovery/regenerated_output/`