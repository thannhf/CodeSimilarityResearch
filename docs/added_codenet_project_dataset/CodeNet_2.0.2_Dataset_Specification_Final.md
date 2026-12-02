# CodeNet 2.0.2 — Dataset Specification (FINAL)

**Project:** CodeSimilarityResearch  
**Phase:** 2.0.2 — Dataset Specification  
**Dataset:** Project CodeNet  
**Namespace:** `codenet`  
**Languages:** C and C++ only  
**Status:** APPROVED — FINAL / CLOSED  
**Next Phase:** 2.0.3 — CodeNet Ingestion Pipeline

---

## 1. Purpose and Scope

Integrate Project CodeNet as the second dataset for the code similarity research project, alongside POJ-104.

The research pipeline will support:

- C
- C++

The following rules are locked:

- C and C++ are processed as separate language pools.
- No cross-language sample or pair generation.
- CodeNet namespace is `codenet`.
- POJ-104 remains frozen and untouched.
- CodeNet raw data must remain preserved and immutable.
- Existing downstream contracts should be reused where compatible.
- CodeNet-specific ingestion must not blindly reuse POJ-104 assumptions.

This phase defines the dataset specification only. It does not authorize downloading data, implementing ingestion, or modifying repository files.

---

## 2. Dataset Selection Strategy

### 2.1 Staged Selection

Adopt a staged dataset acquisition strategy:

1. Pilot
2. Pilot audit
3. Scale-up evaluation
4. Scale-up approval or hold

The same selection criteria must apply to both pilot and scale-up.

### 2.2 Language Pools

C and C++ are sampled independently.

Each language has its own:

- Candidate pool
- Sampling process
- Selection report
- Split assignment
- Pair-generation process
- Quality evaluation
- Scale-up decision

### 2.3 Submission Eligibility

Primary dataset:

- Accepted submissions only.

Non-Accepted submissions:

- Retained in raw data and audit metadata.
- Available for secondary research when explicitly authorized.
- Excluded from primary pair generation by default.

CodeNet verdict must never be confused with the ingestion process status.

### 2.4 Deterministic Sampling

Sampling must be deterministic and reproducible.

Every sampling run must record:

- Dataset snapshot/version
- Sampling configuration
- Seed
- Language pool
- Selection criteria
- Selected sample IDs
- Exclusions
- Audit results

Seed is configurable.

No arbitrary pilot size or scale-up cap is fixed in this phase.

### 2.5 Scale-up Gate

Scale-up is evidence-based.

Possible decisions:

- GO
- HOLD
- PARTIAL GO

C and C++ may receive different decisions.

Scale-up evaluation must consider:

- Source integrity
- Language purity
- Metadata correctness
- Accepted eligibility
- Duplicate rates
- Problem and cluster integrity
- Split integrity
- Pair yield
- Pair shortages
- Distribution imbalance
- Exclusion statistics
- Storage and processing feasibility
- Reproducibility

---

## 3. Metadata Contract

The existing internal sample metadata contract is:

`sample_id, problem_id, filename, language, source_path, file_size_bytes, status`

Additional CodeNet metadata must be preserved where required.

### 3.1 Mapping

| CodeNet Field / Source | Internal Field | Rule |
|---|---|---|
| `submission_id` | `sample_id` | Canonical ID |
| `problem_id` | `problem_id` | Preserve |
| Original filename | `filename` | Preserve |
| Language | `language` | Normalize to `c` or `cpp` |
| Processed path | `source_path` | Relative path |
| Archive-relative path | `original_path` | Preserve provenance |
| Source bytes | `file_size_bytes` | Actual source size |
| Ingestion result | `status` | Processing status |
| CodeNet verdict | `submission_status` | Separate field |
| Original language | `original_language` | Preserve |
| Filename extension | `filename_ext` | Preserve |

### 3.2 Status Separation

Two different concepts must exist:

**`status`**

Describes ingestion and processing outcome.

Examples:

- success
- failed
- rejected
- invalid source

**`submission_status`**

Describes the original CodeNet verdict.

Examples:

- Accepted
- Wrong Answer
- Time Limit Exceeded
- Compilation Error
- Runtime Error

The CodeNet verdict must not overwrite or replace the ingestion status.

### 3.3 User and Date Metadata

- `user_id` is retained in raw data.
- Contributor IDs are excluded from the processed operational dataset by default.
- `date` may be retained for provenance, audit, and temporal distribution analysis.
- `date` is not a model-facing feature by default.

### 3.4 Existing Contract Compatibility

Reuse the existing `LoadedSample` downstream contract when compatible.

Existing POJ-104-specific metadata assumptions must not be reused blindly.

---

## 4. Canonical Sample Identity

### 4.1 ID Format

Canonical sample ID:

`codenet_<submission_id>`

Example:

`codenet_123456789`

### 4.2 Identity Rules

- Stable and deterministic.
- Independent of split.
- Independent of processed path.
- Independent of filename.
- Independent of sampling run.
- Independent of pair generation.

### 4.3 Invalid IDs

Missing or invalid submission IDs must:

- Be rejected from canonical sample creation.
- Be recorded in the audit report.
- Never receive an arbitrary fallback ID.

---

## 5. Provenance and Storage Rules

### 5.1 Raw Data

Raw CodeNet data must be:

- Preserved unchanged.
- Immutable during processing.
- Auditable.
- Never silently overwritten.

### 5.2 Paths

Use relative paths in canonical metadata.

- `original_path`: relative to the raw CodeNet root.
- `source_path`: relative to the processed source root.

Absolute machine-specific paths must not be used as canonical metadata values.

### 5.3 Content Integrity

Every processed source must have:

- SHA-256
- File size
- Extension
- Encoding/readability information where applicable

SHA-256 describes source content, not sample identity.

### 5.4 Provenance Layers

The pipeline must preserve traceability across:

1. Dataset snapshot/source
2. Submission identity
3. Problem identity
4. Original filename and path
5. Language
6. Source content hash
7. File size
8. Processing outcome
9. Inclusion/exclusion reason
10. Split assignment
11. Pair references
12. Transformation lineage

### 5.5 Lineage

Required lineage:

`Raw Submission → Processed Sample → Split → Pair References → Variants`

A generated variant must retain the lineage of its original sample.

---

## 6. Split Strategy

### 6.1 Split Unit

Splitting must be problem-cluster-aware.

Fallback hierarchy:

1. Verified problem cluster
2. Problem-level grouping when cluster evidence is unavailable

Submission-level random splitting is prohibited.

### 6.2 Split Ratios

Target:

- Train: 80%
- Validation: 10%
- Test: 10%

These are targets, not exact guarantees.

Problem groups must not be broken to force exact percentages.

### 6.3 Deterministic Assignment

- Baseline seed: `42`
- Seed is configurable.
- Assignment must be deterministic.
- C and C++ are split independently.
- Group assignment should approach target proportions while preserving group integrity.

### 6.4 Split Integrity

The following invariants are mandatory:

- A problem/cluster must never cross splits.
- Every eligible sample belongs to exactly one split.
- Pair members must belong to the same split.
- Split assignment must be recorded and auditable.
- Variants inherit the original sample's split.
- Variants must never be independently reassigned.

### 6.5 Versioning

Changes in:

- Dataset snapshot
- Sampling configuration
- Cluster evidence
- Split configuration
- Seed

must produce a new auditable version/report.

No silent overwrite of previous assignments.

---

## 7. Cluster Evidence Policy

### 7.1 Accepted Evidence

Cluster assignment may rely on:

- Official cluster metadata after provenance and definition are verified.
- Exact duplicate problem statements when canonicalization and evidence are reproducible.
- Validated clustering methodology with recorded evidence.

### 7.2 Unverified Evidence

Near-duplicate candidates alone are insufficient for automatic cluster assignment.

They require:

- Review
- Verification
- Evidence recording

### 7.3 Fallback

When no reliable cluster evidence exists:

- Use problem-level grouping.

When evidence conflicts:

- Hold for review.
- Do not silently assign a cluster.

### 7.4 Distinction Between Duplicate Types

Problem-statement duplicates and source-code duplicates are different concepts.

Source-code duplication must not be used as a substitute for problem-cluster evidence.

### 7.5 Cluster Audit Record

Proposed cluster audit fields:

- `cluster_id`
- `problem_ids`
- `evidence_type`
- `evidence_source`
- `evidence_reference`
- `verification_status`
- `method_version`
- `timestamp`
- `notes`

Cluster assignment must be traceable and versioned.

---

## 8. Pair Generation Protocol (D4)

Pair generation must occur only after dataset selection, quality checks, and split assignment.

---

### 8.1 Positive Pairs — D4-C

Positive pairs are lineage-based.

Eligible relationships include:

- Original ↔ validated transformation variant
- Original ↔ another validated variant from the same lineage
- Variants from the same original lineage, when the validation policy allows

Requirements:

- Original anchor must be eligible.
- Variant must pass the transformation validation gate.
- Lineage must be traceable.
- C and C++ pools remain separate.
- Independent CodeNet submissions are not automatically positive pairs.
- Duplicates are not treated as independent evidence.

---

### 8.2 Negative Pairs — D4-N1

Negative pairs are candidate-based and must satisfy:

- Different original lineage
- Different problem ID
- Different verified problem cluster
- Same language
- Same split
- Eligible original or validated lineage sample

Negative pairs require audit.

A pair is not automatically valid merely because its samples have different IDs.

---

### 8.3 Pair Balance — D4-B

Target balance:

`1:1 positive : negative`

Balance is applied independently per:

- Language
- Split

Rules:

- Deterministic selection.
- No duplication of pairs to artificially fill quotas.
- Natural shortages must be reported.
- Preserve actual available pair yield.

---

### 8.4 Duplicate Policy — D4-D

Exact duplicates:

- Detect using SHA-256.
- Audit explicitly.
- Do not count as independent samples.
- Do not silently delete.

Near-duplicates:

- Flag for review.
- No automatic deletion or classification without validated evidence.

Transformation duplicates:

- Must follow transformation lineage and positive-pair policy.

Duplicate audit must occur before final pair assembly.

---

## 9. Pair Integrity Invariants

The following rules are mandatory:

- No same-lineage negative pair.
- No cross-language pair.
- No cross-split pair.
- No pair referencing an invalid sample.
- Pair references use canonical sample IDs.
- Pair generation is deterministic under identical input/configuration/seed.
- Duplicate samples are not treated as independent evidence.
- Variants inherit original lineage and split.
- Negative pairs must satisfy problem and cluster separation requirements.

---

## 10. Metadata Retention Policy

### Raw Layer

Preserve raw dataset and original metadata unchanged.

### Processed Layer

Retain only metadata necessary for:

- Pipeline operations
- Dataset audits
- Reproducibility
- Provenance
- Integrity checks
- Pair generation
- Split tracking

### Privacy/Model Features

- `user_id`: raw/audit only by default.
- `date`: provenance/audit only by default.
- Contributor identity must not become a model-facing feature.
- Temporal metadata must not become a model-facing feature without separate approval.

---

## 11. Pilot Audit Requirements

Pilot audit must evaluate:

### Identity and Metadata

- Sample ID correctness
- Submission ID validity
- Problem ID correctness
- Metadata completeness
- Language normalization

### Source Integrity

- File readability
- Encoding
- File size
- SHA-256 consistency
- Path correctness

### Eligibility

- Accepted-only primary eligibility
- Ineligible submission audit
- Inclusion/exclusion reason traceability

### Language Purity

- C pool purity
- C++ pool purity
- Cross-language contamination detection

### Duplicate Integrity

- Exact duplicates
- Near-duplicate candidates
- Duplicate problem statements
- Duplicate source submissions

### Lineage

- Original sample
- Generated variants
- Transformation validation
- Lineage integrity

### Split Integrity

- Problem/cluster isolation
- Group assignment correctness
- Split distribution
- Imbalance report

### Pair Integrity

- Positive validity
- Negative eligibility
- Pair references
- Language isolation
- Split isolation
- Pair balance
- Shortage reporting

### Reproducibility

- Dataset snapshot
- Config
- Seed
- Sampling results
- Split results
- Pair results

---

## 12. Required Audit Reports

Reports should include:

- Submission count per problem and language
- Accepted submission count
- Eligible submission count
- Problem groups and clusters
- Cluster evidence and verification status
- Exact duplicate findings
- Near-duplicate findings
- Exclusion counts and reasons
- Source size distribution and outliers
- Language distribution
- Split distribution
- Split imbalance
- Pair yield per language and split
- Positive/negative pair counts
- Pair shortages
- Integrity violations
- Reproducibility information
- Scale-up recommendation

---

## 13. Deferred Decisions

The following decisions are intentionally deferred until distribution audits or pilot evidence are available.

### Dataset Quantities

- Pilot sample size
- Scale-up cap
- Final sample counts per language

### Quantitative Thresholds

- Duplicate rate thresholds
- Pair yield thresholds
- Imbalance thresholds
- Storage thresholds
- Processing performance thresholds

### Implementation Details

- Exact split assignment algorithm beyond deterministic grouped assignment
- Exact cluster source and validation methodology
- Problem-statement canonicalization implementation
- Near-duplicate review protocol
- Near-duplicate thresholds
- Positive-pair quantities
- Variant selection details
- Negative candidate sampling implementation
- Additional raw metadata retention fields

These are not specification blockers.

They must be decided using empirical evidence rather than arbitrary assumptions.

---

## 14. Final Phase Decision

### 2.0.2 Dataset Specification

**Status: CLOSED — APPROVED**

All core dataset policies have been agreed upon.

The specification establishes:

- Scope
- C/C++ language separation
- Sampling strategy
- Accepted-only primary eligibility
- Metadata mapping
- Canonical sample identity
- Provenance
- SHA-256 integrity
- Split strategy
- Cluster evidence policy
- Positive pair protocol
- Negative pair protocol
- Pair balancing
- Duplicate handling
- Lineage
- Audit requirements
- Scale-up gate
- Deferred decisions

No dataset download, repository modification, or implementation was performed during this phase.

---

## 15. Next Phase

### 2.0.3 — CodeNet Ingestion Pipeline

Next phase will begin with scope and implementation planning.

Initial intended scope:

- CodeNet-specific ingestion adapter
- Raw dataset boundary
- Metadata parsing and mapping
- C/C++ filtering and normalization
- Canonical sample IDs
- Source integrity and SHA-256
- Relative path handling
- Submission verdict preservation
- Audit/reporting
- Compatibility with existing downstream contracts
- POJ-104 isolation

**Implementation is not automatically authorized by this document.**

The 2.0.3 implementation scope, file boundaries, architecture, test plan, and acceptance criteria must be agreed upon before code changes begin.

---

**Document status:** FINAL  
**Specification phase:** 2.0.2 CLOSED  
**Implementation:** NOT STARTED  
**Dataset acquisition:** NOT STARTED  
**POJ-104:** FROZEN / UNTOUCHED
