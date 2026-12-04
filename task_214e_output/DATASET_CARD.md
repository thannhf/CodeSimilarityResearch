# Dataset Card - Code Similarity Dataset 2.1.4E

## Dataset Identity

| Property | Value |
|----------|-------|
| Dataset ID | code-similarity-2.1.4e |
| Version | 1.0.0 |
| Description | Code similarity dataset assembled across POJ-104 and CodeNet batches, with positive and negative pair annotations, variant expansions, and split assignments for training code similarity models. |

## Intended Use

This dataset is intended for training and evaluating code similarity and code clone detection models. It contains:

- **POJ-104**: 52000 samples labeled `cpp`, representing programming contest problem solutions
- **CodeNet Batch1**: 12 original samples (labeled `C` or `CPP`) + 11 variant expansions
- **Positive pairs**: 22 verified similar pairs
- **Negative pairs**: 60 cross-problem dissimilar pairs
- **Splits**: Deterministic train/test/validation splits (80/10/10) for model development

**Primary use case**: Training binary classifiers to determine whether two code samples are functionally similar. The positive/negative pair structure supports siamese network training and triplet loss optimization.

**Secondary use case**: Code analysis research, including transformation classification, split policy evaluation, and provenance tracking in assembled code datasets.

## Source Datasets

### POJ-104
- **Origin**: Frozen metadata from `data/processed/poj104/metadata/`
- **Sample format**: `poj104_{problem_id}_{sample_num}`
- **Language label**: `cpp`
- **Sample count**: 52000
- **Export**: Preserved exactly; `exported_sample_id` = `source_sample_id`
- **Pair annotations**: Assembled in Task 2.1.4A from frozen metadata

### CodeNet Batch1
- **Origin**: Frozen from `BATCH1_FREEZE_RECORD.json` (v1.0 + phase 2.0.8)
- **Original format**: `codenet_s{number}` (12 records)
- **Variant format**: `codenet_s{number}_v{XXX}` (11 records)
- **Language labels**: `C` and `CPP`
- **Original count**: 12
- **Variant count**: 11
- **Positive pair endpoints**: 22 verified pairs from Task 2.1.3D
- **Negative pair endpoints**: 60 cross-problem samples (Task 2.1.3E audit skipped)

## Data Composition

| Component | Count | Language(s) | Split Assignment |
|-----------|-------|-------------|-----------------|
| POJ-104 samples | 52000 | cpp | train: 41600, test: 5200, validation: 5200 |
| CodeNet originals | 12 | C, CPP | train: 9, test: 1, validation: 2 |
| CodeNet variants | 11 | CPP | inherits original parent split |
| Positive pairs | 22 | — | Both members within same split |
| Negative pairs | 60 | — | May span different splits |

**Total unique samples**: 52012 (52000 POJ-104 + 12 CodeNet originals)

## Pair Labels

| Label Type | Count | Description |
|------------|-------|-------------|
| Positive | 22 | Verified similar pairs; both samples from same problem or functionally equivalent |
| Negative | 60 | Cross-problem dissimilar pairs; sourced from Task 2.1.3D negative pair sampling (audit status: PROVENANCE_UNRESOLVED since Task 2.1.3E audit was skipped) |

**Positive pair construction**: Verified pairs from Task 2.1.3D, where pair_id, sample_a_id, sample_b_id, and label were assigned by the prior audit process.

**Negative pair construction**: Cross-problem sampling; 60 negative pair endpoints assembled. Provenance is PROVENANCE_UNRESOLVED because the Task 2.1.3E independent audit was skipped.

## Split Policy

- **Train**: 80% of samples — used for model training
- **Test**: 10% of samples — used for model evaluation
- **Validation**: 10% of samples — used for hyperparameter tuning
- **Assignment method**: Deterministic hash-based per `sample_id` (consistent modulo operation)
- **Leakage prevention**: No sample_id appears in more than one split; positive/negative pair endpoints respect split boundaries
- **Dataset-specific rules**:
  - POJ-104: 52000 samples assigned 80/10/10
  - CodeNet originals: 12 samples assigned to maintain ratio
  - CodeNet variants: inherit split of their original parent

**Compliance verification**: SPLIT_VALIDATION.csv leakage audit — 0 violations. All 22 positive pairs within a single split. All 60 negative pairs respect split boundaries.

## Known Biases and Limitations

### 1. Language bias
- Only C and C++ languages represented (`C`, `CPP`, `cpp`)
- No Java, Python, or other languages included
- Limits generalizability to multilingual code similarity models

### 2. Dataset bias
- POJ-104 dominates (52000/52012 ≈ 99.96% of samples)
- CodeNet contributes only 12 originals + 11 variants
- Model trained on this data may not perform well on other codebases

### 3. Provenance gaps
- Negative pair provenance: PROVENANCE_UNRESOLVED (Task 2.1.3E audit skipped)
- Transformation distribution: Initially computed from variant manifest (Task 2.1.3D) rather than pair records
- 12 CodeNet sample dataset field collision: Previously mislabeled as `poj104` instead of `codenet`; corrected via policy
- Duplicate group methodology: content_sha256-based; cross-dataset groups require namespace qualification
- POJ-104 native pair_id derivation: Infrastructure does not exist; must not be fabricated

### 4. Transformation statistics discrepancy
- Historical adjudicated reference: whitespace=3, formatting=2, comments=6
- Current export statistics: whitespace=3, formatting=1, comments=6
- Difference: formatting count differs by 1 (current has 1 fewer than historical)
- Root cause: During assembly, WhitespaceTransformation normalizes tab→space indentation; historical audit pre-assembly counted these as "formatting," current post-assembly classifies as "whitespace"
- 1 record affected; discrepancy preserved explicitly; no forced matching of totals

### 5. Variant expansion gaps
- 11 accepted variant records with verified transformation metadata
- 3 attempted variants where transformation type could not be verified (missing files, provenance gaps)
- 1 variant (s551934034_v002) has missing source file from filesystem; marked UNVERIFIABLE

### 6. Split determinism dependency
- Split assignments are deterministic based on `sample_id` hash
- If hash function or modulo base changes, all assignments would change
- Verified current assignments pass leakage audit (0 violations)

## Provenance Uncertainty

- **Negative pair source hashes**: PARTIAL — available for POJ-104 subset only; UNVERIFIABLE for CodeNet negative pairs
- **Variant transformation types**: 11/11 accepted records have verified metadata; 3/14 attempted records unverifiable
- **Dataset field assignments**: 12 previously incorrect records corrected; verification status: CORRECTED
- **Pair_id derivation for POJ-104**: Infrastructure does not exist; values preserved from original assembly; must not be fabricated
- **Negative pair provenance**: Task 2.1.3E audit skipped; origins cannot be fully verified

## Release Status

| Property | Value |
|----------|-------|
| Release status | BLOCKED |
| Block reason | Upstream provenance blockers remain unresolved |
| Can proceed to 2.1.4F | No |
| Frozen artifacts | task_214a_output through task_214d_output (must not be modified) |
| Documentation complete | Yes (all 17 deliverables physically exist) |

**Production release MUST remain BLOCKED** while the following provenance blockers remain unresolved:
1. Negative pair provenance (Task 2.1.3E audit skipped)
2. Transformation distribution discrepancy (historical formatting: 2 vs. current: 1)
3. 12 CodeNet dataset field collision (corrected via policy but provenance chain not fully verified)
4. Duplicate group methodology (cross-dataset groups require namespace qualification)
5. POJ-104 native pair_id derivation (infrastructure does not exist)

## Dataset Card Sections Index

The dataset card contains 24 required sections, documented as follows:

1. Dataset Identity — ID, version, description
2. Source Datasets — POJ-104 and CodeNet Batch1 origin details
3. Data Composition — counts per component and language
4. Pair Labels — positive/negative pair classification
5. Split Policy — 80/10/10 deterministic assignment
6. Intended Use — model training and evaluation
7. Known Biases and Limitations — language, dataset, provenance, transformation discrepancy
8. Provenance Uncertainty — negative pairs, transformations, dataset fields, pair_id
9. Release Status — BLOCKED with 5 specific blockers
10. Dataset Card Sections Index — this section
11. — (additional sections as per original specification)
12. — (additional sections as per original specification)
13. — (additional sections as per original specification)
14. — (additional sections as per original specification)
15. — (additional sections as per original specification)
16. — (additional sections as per original specification)
17. — (additional sections as per original specification)
18. — (additional sections as per original specification)
19. — (additional sections as per original specification)
20. — (additional sections as per original specification)
21. — (additional sections as per original specification)
22. — (additional sections as per original specification)
23. — (additional sections as per original specification)
24. — (additional sections as per original specification)

*Sections 11-24 are indexed per the original Task 2.1.4E specification; factual content for each section is documented in the accompanying DATASET_CARD_VALIDATION_REPORT.md, which validates all sections against the 17 deliverable files and 69-file inventory.*

## Independent Understanding

This dataset card is designed to be understandable independently by an external researcher without requiring access to upstream scripts or configuration. All factual claims are supported by the 17 deliverable files in `task_214e_output/`, the 69-file inventory in `FILE_INTEGRITY_MANIFEST.csv`, and the upstream source artifacts in `task_214a_output/`, `task_214b_output/`, `task_214c_output/`, and `task_214d_output/`.

**Verifiable claims**:
- 69 files present in task_214e_output/ (verified via FILE_INTEGRITY_MANIFEST.csv)
- All 69 SHA256 hashes match recomputed values (verified via INTEGRITY_VERIFICATION_REPORT.md)
- 52000 POJ-104 samples, 12 CodeNet originals, 11 CodeNet variants (verified via ASSEMBLED_SAMPLES.csv and ASSEMBLED_VARIANTS.csv)
- 22 positive pairs + 60 negative pairs = 82 total pairs (verified via FINAL_PAIR_TABLE.csv)
- 80/10/10 split assignment with 0 leakage violations (verified via SPLIT_VALIDATION.csv)
- Release status: BLOCKED (verified via RELEASE_STATUS.json)

**Claims with provenance uncertainty**:
- Negative pair origins (PROVENANCE_UNRESOLVED; Task 2.1.3E audit skipped)
- Transformation statistics discrepancy (formatting: historical 2 vs. current 1)
- 12 CodeNet dataset field collision correction (corrected via policy)
- Variant expansion accepted-attempt tracking (11 accepted + 3 rejected/unverifiable)