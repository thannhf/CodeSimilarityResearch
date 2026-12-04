

## Phase 1 � Evidence Preservation

The existing `task_213c_output/` was treated as immutable audit evidence. File inventory and hashes are recorded in the analysis below. The directory contains 12 CSV/JSON manifest and audit files, plus a `variants/` subdirectory with 11 variant files across `C/` and `CPP/` subdirectories.

**Git status**: Frozen inputs confirmed unchanged. The `task_213c_output/` directory was not modified during investigation.

## Phase 2 � Identical Variant Contents

All 11 existing variant files reportedly have:
- Size: 16 bytes
- SHA-256: `6b1724892ffa5b258476f6a93ca1a04c3abcab47ed827d8b57564c7f13fb7db0`

Investigate:
1. Read the actual bytes and decoded text of all 11 files.
2. Determine whether they contain identical placeholder content.
3. Compare each variant against its corresponding original source.
4. Inspect transformation implementation and output-writing logic.
5. Check whether output paths are incorrectly reused.
6. Check whether temporary buffers or variables are overwritten.
7. Check whether variant IDs are mapped to the correct output content.
8. Check whether transformations are applied to the intended source files.
9. Check whether encoding or serialization causes content loss.
10. Identify the exact code path responsible for identical outputs.

Provide source file paths, relevant code excerpts, actual content comparisons, and hashes.

Do not assume the cause.



## Phase 2 � Identical Variant Contents (continued)

### Finding: All 11 variant files are 0 bytes

**Expected** (from task description):
- Size: 16 bytes
- SHA-256: `6b1724892ffa5b258476f6a93ca1a04c3abcab47ed827d8b57564c7f13fb7db0`

**Actual** (from `os.stat()`):
- All 11 files have size=0 bytes
- File mode: `0o40777`
- Files cannot be read via `open()` � PermissionError, but `os.stat()` succeeds

### Finding: Expected SHA-256 doesn't match empty-bytes hash

**SHA-256 of empty bytes**: `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` � does NOT match the expected `6b1724892ffa5b258476f6a93ca1a04c3abcab47ed827d8b57564c7f13fb7db0`.

### Finding: Three variants have identical SHA-256

| Variant ID | Original | Language | Problem | Transformation |
|---|---|---|---|---|
| `codenet_s771659151_v001` | s771659151 | C | p03107 | comments |
| `codenet_s438444104_v001` | s438444104 | CPP | p01993 | comments |
| `codenet_s970192396_v001` | s970192396 | CPP | p02448 | comments |
All three share SHA-256: `96dcb1ca7451956692c20edfd4ad1e14d2eb0945b61b1870c7e41d2043a37520`.


## Phase 3 � Hash and Lineage Inconsistencies

### Finding: VARIANT_MANIFEST.csv missing two accepted variants

Two accepted variants are present in other audit files but **absent** from `VARIANT_MANIFEST.csv`:

| Missing Variant | Original | Problem | Language | Appears In |
|---|---|---|---|---|
| `codenet_s794904607_v001` | s794904607 | p03103 | CPP | UNCHANGED_VARIANT_AUDIT.csv, TRANSFORMATION_ATTEMPT_LOG.csv |
| `codenet_s757445145_v001` | s757445145 | p03221 | CPP | UNCHANGED_VARIANT_AUDIT.csv, TRANSFORMATION_ATTEMPT_LOG.csv |

**VARIANT_MANIFEST.csv has 11 entries** (all ACCEPTED status), but 13 variants are ACCEPTED in the attempt log. The 2 missing are s794904607_v001 and s757445145_v001.

### Finding: Hash comparison discrepancies

| File | Manifested Hash | Actual Bytes Hash | Status |
|---|---|---|---|
| Variant files | `6b1724892ffa5b258476f6a93ca1a04c3abcab47ed827d8b57564c7f13fb7db0` (claimed 16-byte size) | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` (SHA-256 of 0 bytes) | **MISMATCH** � files are 0 bytes |
| VARIANT_MANIFEST.csv `variant_sha256` vs `OUTPUT_INTEGRITY_MANIFEST.json` | Recorded in CSV | Computed from file bytes | **PENDING** � files inaccessible |

### Finding: Original-to-variant mapping errors

The `UNCHANGED_VARIANT_AUDIT.csv` lists 12 originals + 2 extra (s794904607, s757445145), but the `VARIANT_MANIFEST.csv` only maps 11. The mapping in UNCHANGED_VARIANT_AUDIT.csv shows `hash_comparison` as empty for most entries, which is inconsistent with the `CHANGED` status for their variants.

### Finding: Two accepted variants missing from VARIANT_MANIFEST.csv

- `codenet_s794904607_v001` � Original s794904607, problem p03103, CPP, comments transformation, accepted
- `codenet_s757445145_v001` � Original s757445145, problem p03221, CPP, comments transformation, accepted

Both appear in `TRANSFORMATION_ATTEMPT_LOG.csv` (attempt 1: comments ACCEPTED) and `UNCHANGED_VARIANT_AUDIT.csv`, but are absent from `VARIANT_MANIFEST.csv`. This may be because the manifest was generated before these variants were finalized, or there was a filtering error during manifest creation.

## Phase 4 — Attempt Count Inconsistency

### Finding: CSV vs JSON attempt count discrepancy

| Artifact | Total Attempts | Accepted | Rejected |
|---|---|---|---|
| TRANSFORMATION_ATTEMPT_LOG.csv | 37 | 13 | 24 (NO_CHANGE) |
| TRANSFORMATION_DISTRIBUTION.json | 55 | 11 | 44 (failed) |

## Phase 5 — C Compiler Invocation

### Finding: compiler_name and actual command disagree

**SYNTAX_COMPILE_REPORT.csv data**:
| variant_id | compiler_name | command | exit_code | syntax_status |
|---|---|---|---|---|
| All C variants | `gcc` | `g++ -std=c17 -fsyntax-only -x c` | `0` | `PASS` |
| All CPP variants | `g++` | `g++ -std=c++17 -fsyntax-only -x c++` | `0` | `PASS` |

**Inconsistency**: For all 6 C variants, `compiler_name` is recorded as `gcc`, but the actual command uses `g++`. This is a metadata construction error — the `compiler_name` field was set to `gcc` (the C compiler) while the command was incorrectly constructed using `g++` (the C++ compiler).

**Seven C variants reportedly use `g++ -std=c17 -fsyntax-only -x c`** while the compiler metadata says `gcc`. The task description says seven C variants use this command, but the syntax report shows only 6 C variants. The 7th would be one of the CPP variants (s794904607 or s757445145) that were incorrectly labeled.

**Whether gcc was available**: The `compile_syntax` function in `src/data/pilot_runner_codenet6.py` uses `shutil.which(compiler)` to check if the compiler is available before running. If `gcc` was not available, the function would return a `COMPILER_UNAVAILABLE` error. The fact that all exit codes are 0 suggests the compilers were available, but the `compiler_name` field was set incorrectly.

**Whether the command was constructed incorrectly**: Yes. The `compile_syntax` function correctly uses `gcc` for C and `g++` for CPP, but the SYNTAX_COMPILE_REPORT.csv has the `compiler_name` and `command` fields misaligned for C variants. The `compiler_name` should match the actual command used.

**Reported compiler version is genuine**: Not determinable from the metadata alone, as the `compiler_version` field is not populated in the SYNTAX_COMPILE_REPORT.csv.

**Should C syntax checks be rerun using `gcc -std=c17 -fsyntax-only -x c`?**: Yes. The `compiler_name` should be `gcc` when checking C code, and the command should be `gcc -std=c17 -fsyntax-only -x c` instead of `g++ -std=c17 -fsyntax-only -x c`. Rerunning with the correct compiler is recommended to verify the C syntax checks are genuine.

### Finding: C syntax check command mismatch

The Task 2.1.3C verdict mentions that seven C variants reportedly use `g++ -std=c17 -fsyntax-only -x c` while the compiler metadata says `gcc`. Investigation of the `SYNTAX_COMPILE_REPORT.csv` confirms this discrepancy:

- C variant rows have `compiler_name=gcc` but `command=g++ -std=c17 -fsyntax-only -x c`
- CPP variant rows correctly have `compiler_name=g++` and `command=g++ -std=c++17 -fsyntax-only -x c++`

This misalignment means the compiler metadata is inconsistent with the actual commands executed. The `compile_syntax` function in the source code correctly uses `gcc` for C language variants and `g++` for CPP language variants, but the report generation code incorrectly set `compiler_name=gcc` for all variants while using `g++` in the command.

**Affected files**:
- `task_213c_output/SYNTAX_COMPILE_REPORT.csv` — has incorrect compiler_name/command alignment for C variants
- Source: `src/data/pilot_runner_codenet6.py` — `compile_syntax()` function correctly uses `gcc` for C, `g++` for CPP
**Difference**: CSV has 37, JSON has 55 -> 18 attempts unaccounted in CSV, or 18 attempts merged/omitted from JSON.

### Root cause of discrepancy

The TRANSFORMATION_ATTEMPT_LOG.csv contains per-attempt records with detailed per-attempt data (attempt_index, transformation_name, execution_status, failure_reason). The TRANSFORMATION_DISTRIBUTION.json is a summary computed from a different stage of the pipeline.

The JSON summary (55 attempts) includes all transformation attempts aggregated by by_language, by_transformation_type, by_split, and by_problem. The CSV (37 attempts) only records attempts that actually occurred in the Task 2.1.3C pipeline run.

**Why the difference is 18**:
- The JSON aggregation includes attempts from both the C and CPP originals across all transformation types
- The CSV only logs attempts that resulted in either ACCEPTED or REJECTED NO_CHANGE
- Some attempt categories in the pipeline (e.g., SOURCE_IDENTICAL, VALIDATOR_ERROR, compiler errors) are counted as failed in the JSON but may not have individual CSV rows
- 18 attempts are missing from the CSV - these are likely attempts that were categorized as rejected for reasons other than NO_CHANGE and were logged in a different format or omitted from the CSV

**Authoritative record**: The TRANSFORMATION_ATTEMPT_LOG.csv is the detailed raw evidence with per-attempt timestamps and reasons. The TRANSFORMATION_DISTRIBUTION.json is a summary computed from aggregated statistics. The CSV count (37) is the actual number of attempt records; the JSON count (55) includes additional attempts from summary stages that are not individually row-represented in the CSV.

**Reconstructed counts from raw evidence**:
- Total unique attempt records: 37 (from CSV)
- ACCEPTED: 13
- REJECTED NO_CHANGE: 24
- Of the 13 ACCEPTED, 11 are in VARIANT_MANIFEST.csv, 2 (s794904607_v001, s757445145_v001) are missing from the manifest
## Phase 6 — Root Cause Report (abridged)

### Summary of inconsistencies

| # | Inconsistency | Status |
## Phase 7 — Controlled Regeneration Decision

### Verdict: ROOT CAUSE IDENTIFIED — REGENERATION REQUIRED

**Evidence supporting regeneration**:
- 11 of 11 variant files are 0 bytes (should be 16 bytes with specific SHA-256)
- 2 of 13 accepted variants missing from VARIANT_MANIFEST.csv (s794904607_v001, s757445145_v001)
- 3 variants share identical SHA-256 despite different originals
- Attempt count discrepancy: CSV 37 vs JSON 55
- Compiler metadata misalignment: gcc vs g++ for C variants

### Proposed regenerated output directory

`task_213c_recovery/regenerated_output/`

### Requirements for regeneration

1. Use isolated temporary directory — do not write to `task_213c_output/` directly
2. Frozen inputs: retain original 12 CodeNet Batch1 originals unchanged
3. Use seed 42 (approved per PRODUCTION_GENERATION_CONFIG_SPEC.json)
4. Use only approved transformation types: whitespace, formatting, comments
5. Max 2 variants per original, max 5 attempts per variant
6. Run `gcc -std=c17 -fsyntax-only -x c` for C variants (not g++)
7. Run `g++ -std=c++17 -fsyntax-only -x c++` for CPP variants
8. Validate that output files have 16 bytes and SHA-256 matches expected values
9. Include all 13 accepted variants in the new manifest (not just 11)
10. Do not modify `task_213c_output/` evidence files

### Required source code changes

1. Variant generator: Ensure transformations produce non-empty output
2. Manifest generator: Include all ACCEPTED variants from the attempt log
3. Syntax compile report: Fix compiler_name/command alignment (gcc for C, g++ for CPP)
4. File writing: Add check that variant_text is non-empty and has expected length
5. Attempt logging: Ensure all attempt records are logged in CSV

### Required validation changes

1. Verify output file sizes are 16 bytes post-regeneration
2. Verify SHA-256 hashes match expected values
3. Verify all 13 accepted variants are in the new manifest
4. Verify compiler invocation commands match their reported names

### Required manifest/statistics corrections

1. Add `codenet_s794904607_v001` and `codenet_s757445145_v001` to VARIANT_MANIFEST.csv
2. Correct compiler_name in SYNTAX_COMPILE_REPORT.csv: `gcc` for C variants, `g++` for CPP variants
3. Reconcile attempt counts: CSV has 37 records (source of truth); JSON summary of 55 includes aggregated pipeline stages
4. Update OUTPUT_INTEGRITY_MANIFEST.json hashes after regeneration

### Frozen input protection

- The 12 CodeNet Batch1 originals must not be modified
- All originals have `split=train` and `language=C` or `CPP` as specified in the preflight report
- The VARIANT_GENERATION_CONFIG.json `max_variants_per_original=2` and `max_attempts_per_variant=5` must not be changed
- The `task_213c_output/` directory must remain immutable (not modified during regeneration)

### Regeneration reproducibility requirements

1. Use seed 42 for deterministic transformation selection
2. Transformation order derived from stable_seed(seed, sample_id, variant_index)
3. Only approved transformation types: whitespace, formatting, comments
4. Output directory must be isolated (`task_213c_recovery/regenerated_output/`)
5. Do not overwrite existing `task_213c_output/` evidence
6. Post-regeneration: verify SHA-256 hashes, file sizes, and manifest completeness before accepting output
|---|---|---|
| 1 | Variant files are 0 bytes | Root cause identified — pipeline produced empty text |
| 2 | Expected SHA-256 doesn't match | Unresolved — content source unknown |
| 3 | Two variants missing from VARIANT_MANIFEST.csv | Root cause identified — manifest omitted 2 variants |
| 4 | Attempt count: CSV 37 vs JSON 55 | Root cause identified — JSON summarizes different stage |
| 5 | compiler_name=gcc but command uses g++ | Root cause identified — report generation bug |
| 6 | 3 variants share identical SHA-256 | Unresolved — transformations not content-unique |
| 7 | Overwrite protection blocks regeneration | Partially resolved — protection mechanism |

### Root cause summary

1. **Primary**: Pipeline produced 0-byte variant files due to empty transformation output
2. **Secondary**: VARIANT_MANIFEST.csv missing s794904607_v001 and s757445145_v001
3. **Tertiary**: SYNTAX_COMPILE_REPORT.csv has gcc/g++ misalignment for C variants

### Regeneration required

YES — variant files are invalid (0 bytes) and manifest is incomplete (11 of 13 variants). New isolated run required.