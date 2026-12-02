# CodeNet 2.0.3.3 — Pilot Acquisition & Extraction Checkpoint

**Project:** CodeSimilarityResearch  
**Checkpoint:** 2.0.3.3 — Pilot Acquisition & Extraction  
**Date:** 2026-11-27  
**Status:** CLOSED — PASS  
**Dataset namespace:** `codenet`  
**Languages:** C, C++ only

---

## 1. Scope

Checkpoint 2.0.3.3 covers:

- CodeNet archive acquisition.
- Dataset metadata discovery and extraction.
- Deterministic pilot problem selection.
- Pilot feasibility and distribution audits.
- Problem-level split feasibility analysis.
- Storage estimation.
- Archive member verification.
- Source readability and content-integrity audits.
- Pilot source extraction.
- Independent post-extraction verification.

This checkpoint does NOT cover:

- Full-scale dataset ingestion.
- Production ingestion pipeline implementation.
- Split-file generation.
- Pair generation.
- Variant generation.
- Training-data preparation.
- Model training.
- Scale-up approval.

---

## 2. Dataset Separation and Safety

### 2.1 CodeNet

CodeNet is introduced as an independent dataset namespace:

`codenet`

Only the following programming languages are included:

- C
- C++

C and C++ remain separate language pools throughout the selection and audit process.

### 2.2 POJ-104 protection

POJ-104 remains frozen and untouched.

No changes were made to the POJ-104 dataset during the CodeNet acquisition and pilot extraction work.

Existing POJ-104 pipeline and dataset behavior remain the regression baseline.

---

## 3. Acquisition Information

### 3.1 Official archive

Archive:

`Project_CodeNet.tar.gz`

Download location:

`data/raw/codenet/Project_CodeNet.tar.gz`

Source mirror:

https://codait-cos-dax.s3.us.cloud-object-storage.appdomain.cloud/dax-project-codenet/1.0.0/Project_CodeNet.tar.gz

Archive size:

`8,343,137,473 bytes`

Archive SHA-256:

`7E96620307F874269A62CC0225F2A5A13D2DE2B3C368CF61319C87EC276620FB`

No official checksum was located during the acquisition audit.

The archive ETag was not treated as a SHA-256 checksum because it was a multipart ETag.

### 3.2 Archive layout

Relevant source layout:

`Project_CodeNet/data/{problem_id}/{language-dir}/{submission_id}.{ext}`

Metadata layout:

`Project_CodeNet/metadata/pNNNNN.csv`

Problem list:

`Project_CodeNet/metadata/problem_list.csv`

### 3.3 Metadata schema

Observed submission metadata columns:

- `submission_id`
- `problem_id`
- `user_id`
- `date`
- `language`
- `original_language`
- `filename_ext`
- `status`
- `cpu_time`
- `memory`
- `code_size`
- `accuracy`

Problem-list metadata:

- `id`
- `name`
- `dataset`
- `time_limit`
- `memory_limit`
- `rating`
- `tags`
- `complexity`

Accepted filtering uses the exact status:

`Accepted`

User ID and submission date are retained for raw/audit purposes only and are not intended as model features.

---

## 4. Metadata Extraction

Metadata-only extraction destination:

`data/raw/codenet/_metadata_extracted/Project_CodeNet/metadata`

Extracted metadata files:

- 4,053 per-problem metadata CSV files
- 1 `problem_list.csv`

Total:

`4,054 files`

Extracted metadata size:

Approximately `1,174.28 MB`

An Accepted-per-problem inventory was generated at:

`data/raw/codenet/_metadata_extracted/accepted_per_problem.csv`

Accepted submission counts:

| Language | Accepted submissions |
|---|---:|
| C | 313,360 |
| C++ | 4,353,049 |
| **Combined** | **4,666,409** |

Problems with at least one Accepted C/C++ submission:

`4,018`

Problems without C/C++ Accepted submissions:

`35`

---

## 5. Pilot Selection Specification

Pilot selection was conducted independently for C and C++.

| Parameter | Value |
|---|---|
| Candidate problems per language | 100 |
| Minimum Accepted submissions/problem | 21 |
| Per-problem submission quota | 50 |
| Selection seed | 42 |
| Selection method | Deterministic SHA-256 ranking |
| Language pools | Independent C and C++ |

Eligibility:

A problem must have at least 21 Accepted submissions in the target language.

Quota:

At most 50 Accepted submissions per selected problem.

When a problem has more than 50 Accepted submissions, only 50 are selected.

Selection ranking uses deterministic SHA-256-based ranking with the seed, language, and problem identifier.

Conceptual ranking input:

`seed|language|problem`

The pilot selection is reproducible.

---

## 6. Pilot Selection Results

### 6.1 Selected records

| Language | Selected problems | Selected submissions |
|---|---:|---:|
| C | 100 | 4,334 |
| C++ | 100 | 4,849 |
| **Total** | **200** | **9,183** |

### 6.2 Audit 1 — Deterministic selection and quota

**Result: PASS**

C:

- Eligible pool: 1,385 problems
- Selected: 100 problems
- Selected submissions: 4,334
- Deterministic reproducibility: PASS
- Eligibility checks: PASS
- Quota checks: PASS
- Unique selected problems: PASS
- Problems capped at 50 submissions: 64

C++:

- Eligible pool: 3,469 problems
- Selected: 100 problems
- Selected submissions: 4,849
- Deterministic reproducibility: PASS
- Eligibility checks: PASS
- Quota checks: PASS
- Unique selected problems: PASS
- Problems capped at 50 submissions: 86

The quota audit was corrected to evaluate selected capped counts rather than original Accepted counts.

---

## 7. Audit 2 — Submission Distribution

**Result: PASS — Descriptive audit**

This audit compares the eligible problem pool with the selected pilot distribution.

### 7.1 C

Eligible pool:

- Mean: 218.48
- Median: 95
- Minimum: 21
- Maximum: 4,311

Selected pilot:

- Mean: 231.7
- Median: 93
- Minimum: 21
- Maximum: 2,528

| Accepted count bucket | Eligible pool | Selected |
|---|---:|---:|
| 21–50 | 32.42% | 36% |
| 51–100 | 18.99% | 15% |
| 101–500 | 39.35% | 39% |
| 501–1000 | 5.78% | 4% |
| >1000 | 3.47% | 6% |

### 7.2 C++

Eligible pool:

- Mean: 1,253.39
- Median: 299
- Minimum: 21
- Maximum: 19,541

Selected pilot:

- Mean: 1,358.23
- Median: 213.5
- Minimum: 29
- Maximum: 19,541

| Accepted count bucket | Eligible pool | Selected |
|---|---:|---:|
| 21–50 | 14.73% | 14% |
| 51–100 | 14.24% | 23% |
| 101–500 | 30.87% | 26% |
| 501–1000 | 9.40% | 8% |
| >1000 | 30.76% | 29% |

### 7.3 Interpretation

Audit 2 is descriptive only.

No stratification or sampling changes were made based on this audit.

The distribution differences, including the C++ median shift and overrepresentation of the 51–100 bucket, are documented for transparency.

This audit is not a formal statistical acceptance test.

---

## 8. Audit 3 — Problem-Level Split Feasibility

Proposed split:

- Train: 80%
- Validation: 10%
- Test: 10%

Seed:

`42`

Split unit:

`Problem-level`

Problems are assigned to splits using deterministic problem-level hashing.

Submissions belonging to a problem must remain within the same split.

### 8.1 C

| Split | Problems | Submissions | Submission ratio |
|---|---:|---:|---:|
| Train | 80 | 3,446 | 79.51% |
| Validation | 10 | 453 | 10.45% |
| Test | 10 | 435 | 10.04% |
| **Total** | **100** | **4,334** | **100%** |

### 8.2 C++

| Split | Problems | Submissions | Submission ratio |
|---|---:|---:|---:|
| Train | 80 | 3,850 | 79.40% |
| Validation | 10 | 499 | 10.29% |
| Test | 10 | 500 | 10.31% |
| **Total** | **100** | **4,849** | **100%** |

### 8.3 Audit result

**PASS — Feasibility only**

- Split reproducibility: PASS
- Missing split assignment: NONE
- Duplicate problem assignment: NONE
- Problem-level isolation: PASS
- Target ratio feasibility: PASS

The exact submission percentages are not guaranteed to be exactly 80/10/10 because split assignment is based on problems rather than individual submissions.

Cluster isolation has not yet been verified.

No actual split files were generated during this audit.

---

## 9. Audit 4 — Storage Estimation

Storage estimates were calculated using the metadata `code_size` field for the selected submissions.

These are metadata estimates and not actual extracted-source measurements.

### 9.1 C

| Metric | Value |
|---|---:|
| Selected submissions | 4,334 |
| Estimated bytes | 3,135,791 |
| Estimated MB | ~2.99 MB |
| Mean bytes | 723.53 |
| Median bytes | 458 |
| Maximum bytes | 17,943 |
| Estimate with 30% buffer | ~3.89 MB |

### 9.2 C++

| Metric | Value |
|---|---:|
| Selected submissions | 4,849 |
| Estimated bytes | 9,474,558 |
| Estimated MB | ~9.04 MB |
| Mean bytes | 1,953.92 |
| Median bytes | 1,206 |
| Maximum bytes | 64,149 |
| Estimate with 30% buffer | ~11.75 MB |

### 9.3 Combined estimate

Combined estimated source bytes:

`12,610,349 bytes`

Combined storage estimate with 30% buffer:

Approximately `15.64 MB`

C++ accounts for approximately 75.1% of estimated pilot source bytes.

Audit 4:

**PASS — Storage feasibility**

---

## 10. Audit 5.1 — Metadata Identity and Provenance

**Result: PASS**

Metadata audit covered:

- Metadata files: 4,054
- Selected C problems: 100
- Selected C submissions: 4,334
- Selected C++ problems: 100
- Selected C++ submissions: 4,849

Validation results:

| Check | Result |
|---|---:|
| Missing metadata files | 0 |
| Missing required columns | 0 |
| Missing required values | 0 |
| Duplicate submission IDs | 0 |
| Problem ID mismatch | 0 |
| Wrong language | 0 |
| Non-Accepted selected records | 0 |

User ID and submission date are not operational model features.

---

## 11. Audit 5.2 — Archive Path and Snapshot Identity

**Result: PASS**

C:

- Records: 4,334
- Invalid paths: 0
- Duplicate submission IDs: 0
- Duplicate original paths: 0

CPP:

- Records: 4,849
- Invalid paths: 0
- Duplicate submission IDs: 0
- Duplicate original paths: 0

C path examples:

First:

`Project_CodeNet/data/p03075/C/s064454854.c`

Last:

`Project_CodeNet/data/p04017/C/s052365185.c`

CPP path examples:

First:

`Project_CodeNet/data/p02430/C++/s608888785.cpp`

Last:

`Project_CodeNet/data/p03313/C++/s990793318.cpp`

This audit establishes selected path validity and archive snapshot identity.

It does not establish source readability by itself.

---

## 12. Audit 5.3 — Archive Member Existence

**Result: PASS**

Archive member scan results:

| Language | Targets | Found | Missing |
|---|---:|---:|---:|
| C | 4,334 | 4,334 | 0 |
| C++ | 4,849 | 4,849 | 0 |
| **Total** | **9,183** | **9,183** | **0** |

Archive scan exit code:

`0`

All selected targets were found inside the archive.

---

## 13. Audit 5.4 — Source Readability and Content Integrity

**Result: PASS**

Sources were read directly from the archive through a streaming audit.

No full source extraction to the pilot destination was performed during this audit.

### 13.1 C

| Check | Result |
|---|---:|
| Targets | 4,334 |
| Read errors | 0 |
| Empty files | 0 |
| UTF-8 errors | 0 |
| Size mismatch | 0 |
| Unknown outcomes | 0 |
| SHA-256 calculated | 4,334 |
| Total actual bytes | 3,135,791 |

### 13.2 C++

| Check | Result |
|---|---:|
| Targets | 4,849 |
| Read errors | 0 |
| Empty files | 0 |
| UTF-8 errors | 0 |
| Size mismatch | 0 |
| Unknown outcomes | 0 |
| SHA-256 calculated | 4,849 |
| Total actual bytes | 9,474,558 |

### 13.3 Combined

- Total source targets: 9,183
- Read errors: 0
- Empty files: 0
- UTF-8 errors: 0
- Size mismatches: 0
- Unknown outcomes: 0
- SHA-256 calculations: 9,183
- Actual source bytes: 12,610,349

The source audit validates that selected source content is readable, non-empty, UTF-8 decodable, and consistent with metadata size.

SHA-256 was calculated during the audit but had not yet been persisted in a standalone audit artifact at this stage.

---

## 14. Audit 6 — POJ Regression Safety

**Result: PASS — User-confirmed**

User ran:

`python -m pytest tests/ -q`

The existing test suite passed.

No CodeNet pipeline implementation changes were introduced during the acquisition and pilot extraction work.

POJ-104 remains unchanged.

---

## 15. Pre-Pilot Gate Review

The pre-pilot evidence was reviewed before extraction.

Evidence included:

- Deterministic selection.
- Quota compliance.
- Selected problem uniqueness.
- Metadata identity.
- Archive path validity.
- Archive member existence.
- Source readability.
- UTF-8 validation.
- Source size validation.
- SHA-256 calculation.
- Storage feasibility.
- Problem-level split feasibility.
- POJ regression safety.

Decision:

**GO — Pilot extraction approved**

Approval scope:

Exactly the selected 9,183 sources.

This approval did not authorize scale-up or pipeline implementation.

---

## 16. Pilot Extraction

### 16.1 Destination

Pilot destination:

`data/processed/codenet_pilot`

Safety check confirmed that the destination did not exist before extraction.

No pre-existing pilot directory was overwritten.

### 16.2 Extraction policy

Extraction used:

- Exclusive file creation (`xb`).
- No overwrite.
- Archive member matching against selected targets.
- Strict UTF-8 validation.
- Non-empty source validation.
- Metadata `code_size` validation.
- SHA-256 calculation.
- File write.
- Independent disk reread.
- Disk size verification.
- Disk SHA-256 verification.
- Manifest creation after the extraction loop completed.

### 16.3 Directory structure

Expected source layout:

`data/processed/codenet_pilot/C/pXXXXX/*.c`

`data/processed/codenet_pilot/CPP/pXXXXX/*.cpp`

Manifest:

`data/processed/codenet_pilot/extraction_manifest.csv`

Manifest fields:

- `sample_id`
- `problem_id`
- `submission_id`
- `language`
- `archive_path`
- `relative_path`
- `file_size_bytes`
- `sha256`
- `status`

---

## 17. Extraction Results

**Result: PASS**

### 17.1 C

| Metric | Value |
|---|---:|
| Extracted sources | 4,334 |
| Total bytes | 3,135,791 |
| SHA-256 count | 4,334 |

### 17.2 C++

| Metric | Value |
|---|---:|
| Extracted sources | 4,849 |
| Total bytes | 9,474,558 |
| SHA-256 count | 4,849 |

### 17.3 Combined

| Metric | Value |
|---|---:|
| Total sources | 9,183 |
| Total bytes | 12,610,349 |
| SHA-256 count | 9,183 |

Extraction was confirmed successful by the user.

---

## 18. Independent Post-Extraction Audit

The post-extraction audit independently reread disk files and the extraction manifest.

### 18.1 Manifest checks

| Check | Result |
|---|---:|
| Manifest records | 9,183 |
| Unique sample IDs | 9,183 |
| Unique paths | 9,183 |

### 18.2 Disk reconciliation

| Check | Result |
|---|---:|
| Actual C/C++ sources | 9,183 |
| Extra sources | 0 |
| Missing paths | 0 |
| Errors | 0 |

### 18.3 Per-language verification

| Language | Verified files | Total bytes |
|---|---:|---:|
| C | 4,334 | 3,135,791 |
| C++ | 4,849 | 9,474,558 |
| **Total** | **9,183** | **12,610,349** |

The independent audit confirms that the extracted pilot matches the manifest and expected source set.

---

## 19. Final Checkpoint Decision

### 2.0.3.3 — Pilot Acquisition & Extraction

**STATUS: CLOSED — PASS**

Verified:

- [x] CodeNet archive acquired.
- [x] Archive SHA-256 recorded.
- [x] Metadata extracted.
- [x] C/C++ metadata inventoried.
- [x] Accepted selection applied.
- [x] Deterministic pilot selection.
- [x] Selection quota verified.
- [x] Selection distribution audited.
- [x] Problem-level split feasibility verified.
- [x] Storage estimate completed.
- [x] Metadata provenance audited.
- [x] Archive paths audited.
- [x] Archive members verified.
- [x] Source readability audited.
- [x] UTF-8 validated.
- [x] Source size validated.
- [x] SHA-256 calculated.
- [x] Pilot extraction approved.
- [x] Pilot extracted.
- [x] Manifest generated.
- [x] Independent post-extraction audit passed.
- [x] POJ regression safety confirmed.

---

## 20. Limitations and Explicit Non-Claims

This checkpoint does NOT claim:

- Cluster isolation has been verified.
- Near-duplicate code has been resolved.
- Problem leakage has been evaluated beyond problem-level grouping.
- Train/validation/test files have been created.
- Pair files have been created.
- Positive or negative pair correctness has been validated.
- Variants have been generated.
- The full CodeNet dataset has been ingested.
- Production pipeline implementation is complete.
- The pilot is ready for model training.
- Scale-up has been approved.

Problem-level split feasibility is not equivalent to verified cluster-level isolation.

---

## 21. Next Recommended Checkpoint

### 2.0.3.4 — CodeNet Ingestion Pipeline: Implementation Recon & Design

Recommended scope:

1. Review current repository architecture.
2. Identify existing interfaces and compatibility constraints.
3. Inspect existing persistence and safety mechanisms.
4. Define CodeNet-specific ingestion responsibilities.
5. Define configuration boundaries.
6. Define metadata parsing behavior.
7. Define source ingestion behavior.
8. Define idempotency.
9. Define logging and error handling.
10. Define ingestion models.
11. Define CLI boundaries.
12. Define test strategy.
13. Map reusable components versus components that must remain POJ-104-specific.
14. Produce an implementation plan.
15. Obtain approval before editing source code.

No implementation should begin until the recon/design checkpoint is reviewed and explicitly approved.

---

## 22. Locked Dataset Design Principles

These decisions remain in force for subsequent CodeNet stages:

- CodeNet is isolated under the `codenet` namespace.
- Only C and C++ are included in the current dataset scope.
- C and C++ are maintained as separate language pools.
- Accepted submissions form the primary candidate pool.
- Non-Accepted submissions remain raw/audit material and are excluded from the primary dataset by default.
- Raw archive sources remain immutable.
- Provenance must be retained.
- Source SHA-256 is used for content integrity, not as a replacement for submission identity.
- Duplicate detection is an audit step; duplicates must not be silently deleted.
- Problem/cluster grouping is required to prevent leakage.
- Problem-level grouping is the fallback where verified cluster evidence is unavailable.
- Submission-level random split is prohibited.
- Split seed and assignment methodology must be recorded.
- Pair construction must respect language, split, and lineage constraints.
- Independent submissions must not automatically be treated as positive pairs.
- Negative pairs must be constructed from different eligible lineages/problems/clusters according to the approved policy.
- Pair quotas must not be met by introducing duplicates or violating isolation.
- POJ-104 must remain frozen and unaffected by CodeNet work.

---

**Checkpoint closure:** 2026-11-27  
**Next stage:** 2.0.3.4 — Implementation Recon & Design  
**Current approval status:** Pilot acquisition/extraction approved and closed; scale-up and implementation require separate approval.
