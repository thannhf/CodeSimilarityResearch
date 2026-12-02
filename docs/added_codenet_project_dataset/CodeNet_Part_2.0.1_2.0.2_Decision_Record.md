# Project CodeNet Integration --- Part 2.0.1 & 2.0.2 Decision Record

**Project:** CodeSimilarityResearch\
**Dataset:** Project CodeNet\
**Scope:** C and C++ only\
**Status:** 2.0.1 Reconnaissance completed; 2.0.2 Specification
decisions approved in principle, with explicitly open details\
**Date:** 2026-11-27

------------------------------------------------------------------------

## 1. Purpose and boundaries

This record consolidates the reconnaissance evidence and specification
decisions for integrating Project CodeNet as a second dataset alongside
POJ-104.

-   Project CodeNet is an independent dataset namespace.
-   Only C and C++ are in scope; Python, Java, and other languages are
    excluded.
-   POJ-104 remains frozen and untouched.
-   This document does not authorize implementation, download, folder
    creation, or repository edits.
-   Recommendations and open decisions are distinguished from approved
    baseline decisions.

## 2. Part 2.0.1 --- Dataset Reconnaissance

### 2.1 Local repository findings

The local repository has existing dataset namespaces and POJ-104 data.
At the time of reconnaissance, no CodeNet data had been downloaded and
no CodeNet integration footprint was detected in the searched repository
areas.

Observed POJ-104 layout included:

-   `data/raw/poj104/ProgramData/`
-   `data/raw/poj104/programs.tar.gz`
-   `data/processed/poj104/` with `audit/`, `metadata/`, `source/`,
    `test_problem_1/`, and `preprocessing_report.json`
-   `data/metadata/poj104/` with quality, duplicate-review, encoding,
    inspection, and non-code review reports

These observations are based on directory/file listings; report contents
were not fully inspected during that reconnaissance.

### 2.2 CodeNet source and scale notes

Reconnaissance used the official Project_CodeNet repository and related
project documentation as primary reference points.

Evidence gathered during reconnaissance included:

-   CodeNet contains submissions across many programming languages; the
    integration scope is restricted to C and C++.
-   CodeNet metadata includes fields such as `submission_id`,
    `problem_id`, `user_id`, `date`, `language`, `original_language`,
    `filename_ext`, `status`, `cpu_time`, `memory`, `code_size`, and
    \`accuracy.
-   Metadata language values can be normalized (e.g., C++ compiler
    variants grouped as `C++`), while original language/compiler
    information is retained for audit.
-   The official project describes derived duplicate/near-duplicate
    information and problem-cluster information that may help leakage
    auditing.
-   The full archive was described in the project README as
    approximately 7.8 GB; archive URL and availability, integrity
    information, and exact acquisition details must be re-verified at
    download time.

Scale details that remained unverified during reconnaissance:

-   Exact C submission count.
-   Exact C Accepted count.
-   Exact C/C++ problem counts and detailed breakdown.
-   Whether the eventual selected subset should be full eligible data or
    a bounded scale.

Do not treat unverified counts as confirmed dataset statistics.

### 2.3 Language classification proposal

-   Use normalized `language` as the primary language classification
    field.
-   Accept only exact normalized C and C++ pool values after validating
    the mapping.
-   Preserve `original_language` for compiler/version audit.
-   Use `filename_ext` as a consistency check, not as the sole
    classification source.
-   Invalid, missing, or inconsistent metadata must be recorded for
    audit rather than silently coerced.

### 2.4 Submission status policy

**Approved baseline: Hybrid policy.**

-   **Primary pool:** Accepted-only.
-   **Secondary pool:** Non-Accepted submissions retained separately for
    audit or future robustness analysis.
-   Non-Accepted submissions do not enter primary pair generation by
    default.
-   Raw data is not deleted based on status filtering.

### 2.5 Pair and leakage considerations (preliminary)

Candidate pair rules proposed for later protocol work:

-   Candidate positives: same problem, same language pool, Accepted,
    with duplicate/content controls.
-   Candidate negatives: different problems, same language pool,
    Accepted, subject to duplicate/near-duplicate problem-cluster
    controls.
-   Do not assume same problem automatically makes every pair a valid
    positive label.
-   Keep C and C++ pair pools separate by default to avoid language
    shortcuts.
-   Audit user/submission relationships; do not blanket-exclude users
    without a research rationale.

Leakage risks identified:

1.  Identical or near-duplicate problems under different IDs.
2.  Exact or near-duplicate source code across splits.
3.  Problem-level leakage if the evaluation target is unseen problems.
4.  Cross-language shortcut if pair labels are confounded with language.
5.  Same-user style/template similarity.

Recommended high-level flow: filter/audit → duplicate/problem-cluster
audit → build leakage groups → split → generate pairs within each split
→ verify invariants.

------------------------------------------------------------------------

## 3. Part 2.0.2 --- Dataset Specification

### 3.1 Dataset scope --- approved

  Attribute                    Decision
  ---------------------------- -----------------------
  Dataset                      Project CodeNet
  Internal dataset namespace   `codenet`
  Languages                    C and C++ only
  C pool                       Separate
  C++ pool                     Separate
  Other languages              Excluded
  POJ-104                      Frozen; do not modify
  Raw dataset                  Preserve/immutable

### 3.2 Subset strategy --- approved

**Staged subset (Pilot → Scale-up)** is approved as the strategy.

-   Use the same selection criteria for pilot and scale-up.
-   Select/sample C and C++ pools independently.
-   Primary pool is Accepted-only.
-   Use deterministic selection with a fixed seed.
-   Audit before scale-up.
-   Exact submission cap, sample count, and scale thresholds are not yet
    locked.
-   Do not invent arbitrary thresholds before examining the
    eligible-data distribution.

### 3.3 Metadata mapping --- approved direction, schema-aware

The existing internal sample contract was inspected in
`src/data/variant_source_loader.py`.

Existing `LoadedSample` fields:

-   `sample_id: str`
-   `problem_id: str`
-   `filename: str`
-   `language: str`
-   `split: str`
-   `source_path: Path`
-   `source_text: str`
-   `file_size_bytes: int`

Existing metadata CSV contract in `src/data/metadata_generator.py`:

-   `sample_id`
-   `problem_id`
-   `filename`
-   `language`
-   `source_path`
-   `original_path`
-   `file_size_bytes`
-   `status`

Important distinction:

-   Existing metadata `status` represents source-processing outcome
    (`success` / `failed`).
-   CodeNet `status` represents submission verdict (Accepted, Wrong
    Answer, Compile Error, etc.).
-   These meanings must not be conflated. CodeNet verdict should have a
    distinct field (proposed `submission_status`) while internal
    processing status retains its existing meaning.

Revised proposed mapping:

  -----------------------------------------------------------------------
  CodeNet / source        Internal field          Rule
  ----------------------- ----------------------- -----------------------
  `submission_id`         `sample_id`             Namespace as
                                                  `codenet_` + original
                                                  ID

  `problem_id`            `problem_id`            Preserve original ID

  Source filename         `filename`              Preserve actual
                                                  filename

  normalized `language`   `language`              Normalize to C or C++

  Processed source file   `source_path`           Relative path under
                                                  processed source root

  Original archive        `original_path`         Preserve relative
  location                                        provenance

  Actual source byte size `file_size_bytes`       Measure from source
                                                  bytes

  Ingestion outcome       `status`                Existing success/failed
                                                  convention

  CodeNet verdict         `submission_status`     Separate field

  `original_language`     `original_language`     Audit

  `filename_ext`          `filename_ext`          Audit

  `user_id`               `source_user_id`        Audit; retention detail
                                                  open

  `date`                  `submission_date`       Preserve original value
  -----------------------------------------------------------------------

Reuse existing downstream `LoadedSample` contract; do not create a new
sample model without evidence that one is needed.

The existing POJ-104 `metadata_generator` is not assumed to be reusable
as-is for CodeNet because it has dataset-specific assumptions, including
`*.txt` source scanning, a POJ-104 ID prefix, and hardcoded language.

Open storage details: whether source text is stored inline or loaded by
path, and whether raw metadata is preserved per sample or as source
metadata files plus mapped records.

### 3.4 Sample identity --- approved

Canonical ID proposal:

`codenet_<submission_id>`

Rules:

-   Deterministic and stable across ingestion, preprocessing, split, and
    pair generation.
-   Re-ingesting the same submission yields the same ID.
-   Unique across the CodeNet processed pool.
-   Does not depend on split or source path.
-   Does not collide with POJ-104 namespace.
-   Missing/invalid identity is rejected and audited; no random fallback
    identity.
-   Source content changes across snapshots do not silently overwrite a
    prior record; audit the change.

### 3.5 Provenance --- approved baseline

Maintain traceability across four layers:

1.  **Dataset provenance:** dataset name/namespace, dataset
    snapshot/version, acquisition origin/reference.
2.  **Source provenance:** submission ID, problem ID, original path,
    filename, original language.
3.  **Content provenance:** SHA-256 source hash, file size, extension,
    encoding/read audit.
4.  **Processing provenance:** processing status, inclusion/exclusion
    decision and reason, split reference.

Path rules:

-   `original_path` is relative to the raw CodeNet root.
-   `source_path` is relative to the processed source root.
-   Do not use absolute paths as canonical metadata.
-   Preserve raw metadata for audit.
-   Hash source bytes using SHA-256.
-   Duplicate content is detected and audited; no silent automatic
    removal is authorized here.

Illustrative path only (not verified against archive layout):

-   `sample_id`: `codenet_s123456789`
-   `original_path`: `Project_CodeNet/data/p00001/C/s123456789.c`
-   `source_path`: `codenet/source/C/p00001/s123456789.c`
-   `source_hash`: SHA-256 digest

### 3.6 Split strategy --- approved direction

**Problem-cluster-aware split**, with problem-level fallback for
problems without cluster membership.

Rules:

-   Split unit is a problem cluster.
-   If no cluster membership is available, use the individual
    `problem_id` as the group.
-   All submissions from a problem/group remain in one split.
-   Do not use random submission-level splitting.
-   Split before pair generation.
-   C and C++ pools are split/audited independently.
-   No pair may cross splits.
-   Split assignments must be deterministic and recorded.

Required split invariants:

-   A problem cannot span splits.
-   A duplicate/near-duplicate problem cluster cannot span splits.
-   Sample IDs are unique.
-   Each sample has exactly one split.
-   Pair endpoints belong to the same split.
-   Same inputs and seed reproduce split assignments.
-   C and C++ split distributions are audited separately.
-   Report problem/sample distribution across Train/Validation/Test.

Still open: split ratios, exact seed, group-assignment algorithm,
accepted cluster evidence/source, handling of very large groups or
imbalance.

------------------------------------------------------------------------

## 4. Approved decision summary

  -----------------------------------------------------------------------
  Decision                            Status
  ----------------------------------- -----------------------------------
  CodeNet as second dataset           Approved scope

  C and C++ only                      Approved

  Separate language pools             Approved

  Accepted-only primary pool          Approved

  Non-Accepted secondary/audit pool   Approved

  Staged subset Pilot → Scale-up      Approved

  Deterministic selection             Approved direction

  Internal sample schema reuse        Approved direction

  CodeNet verdict separate from       Approved
  processing `status`                 

  Canonical ID                        Approved
  `codenet_<submission_id>`           

  SHA-256 provenance                  Approved

  Relative paths in canonical         Approved
  metadata                            

  Raw preservation                    Approved

  Duplicate detection and audit       Approved direction

  Problem-cluster-aware split,        Approved direction
  problem-level fallback              

  Split before pair generation        Approved

  No cross-split pairs                Approved
  -----------------------------------------------------------------------

## 5. Open decisions / not yet locked

### Pair protocol (D4)

-   Positive-pair labeling definition.
-   Positive sampling strategy and counts.
-   Negative sampling strategy, including controls for related/duplicate
    problems.
-   Pair ratio/class balance.
-   User-related controls, if any.

Same problem is a candidate-positive relation, not an automatic
universal positive label.

### Scale (D5 details)

-   Exact C and C++ counts/distribution.
-   Pilot size.
-   Scale-up target.
-   Submission cap per problem (if any).
-   Resource-based stopping/expansion thresholds.

### Specification details

-   Train/Validation/Test ratios.
-   Exact split seed.
-   Assignment algorithm.
-   Approved duplicate/problem-cluster evidence source.
-   Source-text/path storage detail.
-   Raw metadata retention layout.
-   Retention of user identifiers in processed/audit outputs.
-   Archive URL/checksum/license/acquisition details re-verification at
    download time.

------------------------------------------------------------------------

## 6. Proposed data layout (not created)

``` text
data/
├── raw/
│   ├── poj104/                    # Existing, frozen
│   └── codenet/
│       ├── archive/
│       └── Project_CodeNet/
├── processed/
│   ├── poj104/
│   └── codenet/
│       ├── source/
│       ├── metadata/
│       ├── audit/
│       └── split/
├── metadata/
│   ├── poj104/
│   └── codenet/
├── pairs/
│   ├── poj104/
│   └── codenet/
└── validation/
    ├── poj104/
    └── codenet/
```

No folders have been created by this specification.

## 7. Phase boundaries and next steps

### 2.0.1 --- Reconnaissance

Reconnaissance is considered completed for the current review, with
scale details and acquisition specifics still unverified as listed
above.

### 2.0.2 --- Dataset Specification

Baseline decisions above have been approved by the user. Remaining open
items are documented and must not be silently assumed closed.

### 2.0.3 --- CodeNet Ingestion Pipeline

Not started. No adapter code, implementation edits, or downloads are
authorized by this document.

### 2.0.4 --- Data Quality & Integrity

Not started. Planned audit areas include duplicate source, encoding,
metadata/source mismatch, missing sources, and ingestion quality.

------------------------------------------------------------------------

## 8. Safety and workflow constraints

-   One terminal command per turn when following command-driven
    workflow; wait for user output before issuing the next.
-   Prefer read-only reconnaissance until the phase explicitly
    authorizes implementation or acquisition.
-   No destructive Git actions (reset, clean, revert, stash, commit)
    without explicit user authorization.
-   Preserve the existing dirty working tree.
-   Do not modify POJ-104.
-   Do not claim broad test-suite success without evidence.
-   Verify official download source, checksum/integrity if available,
    file size, and download success before extraction when acquisition
    is eventually approved.
-   No dataset download, code edits, or repository file creation
    occurred during 2.0.1/2.0.2 specification work.

------------------------------------------------------------------------

## 9. Next phase gate

Before beginning implementation, review and resolve the remaining
specification open items that materially affect ingestion scope and
experiment design---especially pair labeling/sampling (D4), dataset
scale (D5 details), split parameters, and metadata retention.

**This document is a decision record and specification baseline, not an
implementation or final experimental protocol.**
