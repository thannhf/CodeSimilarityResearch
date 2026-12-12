# Production Generation Plan

## 1. Objective

Design a comprehensive, implementation-ready production data generation plan for the Code Similarity Research project.

The plan defines:

1. Sample source selection.
2. Sampling policy.
3. Variant generation policy.
4. Positive pair generation policy.
5. Negative pair generation policy.
6. Batch size and execution limits.
7. Checkpoint and resume strategy.

This task is strictly a planning and specification task.

Do NOT execute production generation.

### 2.1 Accepted research constraints

**POJ-104:**

- 52,000 samples.
- 104 problems.
- 80/10/10 within-problem split.
- 41,600 train / 5,200 validation / 5,200 test.
### 2.2 Unresolved policy decisions

Three unresolved policy decisions from Task 2.1.2E:

| Decision | Status | Impact |
|---|---|---|
| Pair ID derivation | Unresolved | No automatic pair_id infrastructure exists in the current POJ-104 metadata. Any derived pair identity remains application-level and unresolved. Downstream systems must either implement a separate derivation rule or report pairs without native IDs. |
| Cross-dataset mapping | Unresolved | POJ-104's split (train/val/test) and CodeNet's pair label (0/1 for positive/negative) are incompatible domains. No canonical mapping is defined. Inferring one from the other is explicitly prohibited. |
## 3. Scope of Work

### A1 — Sample Source Selection

**Eligible Sources:**

| Dataset | Source Directory/File | Version/Snapshot | Languages | Problem IDs | Sample IDs | Existing Splits | Eligibility | Exclusion | Integrity | Frozen Status | Reuse |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **POJ-104** | `data/processed/poj104/metadata/samples.csv` | Snapshot at freeze | cpp (predominant), sparse Java, Python | integers 1-104 | `poj104_{problem}_{nr}` | 80/10/10 per-problem (train/val/test), group-aware stratified greedy, seed 42 | Original source samples eligible for reuse. 5 duplicate groups must remain in same split. | Invalid UTF-8 files (~1,200+), missing metadata, unsupported languages | content_sha256 for duplicate-detection; source integrity verified against samples.csv | Frozen — read-only | Original samples: YES. Frozen samples: YES (do not overwrite). |
| **CodeNet Batch1** | `metadata/variant_registry.csv`, `selection_manifest.csv`, `positive_pairs.csv`, `negative_pairs.csv` | Freeze record 1.0, phase 2.0.8 | C, CPP | strings p{number} (p00040-p03221) | `codenet_s{number}` (originals), `codenet_s{number}_v{XXX}` (variants) | All train-only (100%), frozen constraint | Original samples and accepted variants eligible for reuse. Variant lineage preserved via variant_registry.csv. | Missing variant_registry entries, unsupported languages (only C/CPP), compilation failures | source_sha256 (source integrity), variant_sha256 (variant integrity) | Frozen — train-only, read-only | Originals: YES. Variants: YES (accepted variants only). New variants: NO (not without approved pipeline). |
| **Derived / Future** | N/A | N/A | N/A | N/A | N/A | N/A | Not yet eligible until provenance is established | N/A | N/A | N/A | NO |

**Handling rules:**

- **Duplicate samples**: For POJ-104, 5 content_sha256-based duplicate groups (10 samples). Both samples in each group must remain in the same split. For CodeNet, no duplicate-group concept; variant acceptance is pipeline-specific.
- **Invalid source files**: ~1,200+ POJ-104 files are invalid UTF-8. These are documented as data quality issues but do not affect split assignments for valid files. Such files must be skipped and reported.
- **Missing metadata**: If lineage metadata is missing for a sample, do not infer the lineage. Document as unknown and report as a validation finding.
- **Unsupported languages**: Only languages with evidence in both datasets (currently cpp/C for POJ-104 and C/CPP for CodeNet) may be carried forward. Other languages are excluded and documented.
- **Never overwrite or regenerate existing frozen samples.**
| Language case normalization | Unresolved | Case-based normalization, not semantic. Other POJ-104 languages (Java, Python, etc.) lack CodeNet equivalents. Cannot be generalized. |

These decisions are marked as requiring researcher approval before any implementation that depends on them.
- Supports within-problem evaluation.
- Does not support problem-isolated evaluation under the current split assignment.
- Existing frozen artifacts must remain unchanged.

**CodeNet Variant Batch1:**

- 12 originals.
- 11 variants.
- 11 positive pairs.
- 30 negative pairs.
- 41 total pairs.
- Train-only.
- Existing Batch1 artifacts must remain unchanged.

Do not assume that CodeNet Batch1 provides validation or test data.
Do NOT modify existing datasets, frozen artifacts, registries, manifests, or source metadata.

## A2 — Sampling Policy (continued)

**Deterministic and reproducible sampling policy:**

- **Sampling unit**: Individual sample (POJ-104) or original sample / variant (CodeNet Batch1).
- **Sampling population**: 
  - POJ-104: 52,000 samples across 104 problems.
  - CodeNet Batch1: 12 original samples + 11 accepted variants.
- **Sampling eligibility**: 
  - Only samples with valid metadata (sample_id, problem_id, language, source_path, split) are eligible.
  - Samples with invalid UTF-8 content or missing required fields are excluded and documented.
  - Duplicate-group samples (POJ-104) are elastically eligible: both members of a group are eligible, but must be assigned to the same split.
- **Sampling method**: 
  - **Without replacement**: Each sample is selected at most once per generation run. This is the default and ensures deterministic coverage.
  - **Justification**: Without replacement guarantees that the full population is sampled exactly once, which is required for complete split coverage (80/10/10 for POJ-104, train-only for CodeNet).
- **Random seed strategy**: 
  - Fixed seed 42, as established in the existing research split policy and reproducibility audit. Seed is applied per-dataset and per-operation, with the seed value documented in every checkpoint.
  - Seed 42 is used for the per-problem greedy algorithm (POJ-104) and for variant generation and pair selection (CodeNet Batch1).
- **Per-dataset sampling quotas**:
  - POJ-104: 41,600 train / 5,200 validation / 5,200 test = 52,000 total.
  - CodeNet Batch1: All 23 samples (12 originals + 11 variants) in train only.
- **Per-language quotas**: 
  - POJ-104: cpp predominant; other languages (Java, Python, etc.) sparse. Language distribution must match the source dataset distribution; no rebalancing is applied.
  - CodeNet Batch1: 6 C originals + 6 CPP originals; 6 C variants + 5 CPP variants.
- **Per-problem quotas**:
  - POJ-104: Per-problem 400 train / 50 validation / 50 test, across 104 problems. All 104 problems appear in all three splits.
  - CodeNet Batch1: No per-problem split; all in train.
- **Minimum and maximum samples per group**:
  - Minimum: 1 sample per problem (guaranteed by per-problem allocation).
  - Maximum: 500 samples per problem (400 train + 50 validation + 50 test) for POJ-104; 23 total for CodeNet Batch1.
- **Handling of insufficient source populations**:
  - If a problem has fewer than 500 samples, the per-problem allocation is adjusted downward proportionally, and the remaining quota is documented as a gap.
  - If a language has fewer samples than the quota, the quota is filled with available samples and the shortfall is documented.
- **Handling of duplicate or near-duplicate samples**: 
  - POJ-104: 5 duplicate groups (10 samples with identical content_sha256). Both samples in a group are treated as a unit for split assignment (both go to the same split). Duplicate detection is based on content_sha256 matching.
  - CodeNet: No duplicate-group concept; near-duplicate detection uses SHA-256 comparison but is not enforced as a grouping mechanism.
- **Sampling without replacement or with replacement, with justification**: 
  - Without replacement is the default and policy-mandated approach. It ensures complete coverage of the source population and avoids artificial inflation of sample counts.
  - With replacement would violate the fixed split quotas and break determinism.
- **Sampling audit metadata** (persisted with every generation run):
  - seed: 42
  - target_proportions: {poj104: {train: 0.8, validation: 0.1, test: 0.1}}
  - algorithm: per-problem greedy v1.0.0
  - input_manifest_hash: SHA-256 of combined input manifest files
  - sampled_population_size: actual count of eligible samples
  - excluded_count: count of samples excluded (invalid UTF-8, missing metadata, unsupported languages)
  - duplicate_group_handling: "keep_together" policy

**How the policy avoids unintended distribution bias:**

- Per-problem greedy algorithm with seed 42 ensures that each problem's 80/10/10 allocation is deterministic and reproducible.
- Sample ordering within a problem follows the original appearance order in samples.csv, preserving the intended data distribution.
- Split assignments are group-aware: duplicate groups always stay together in the same split.
- No cross-split leakage: a sample's split is determined once and never changed.
- Language distribution is preserved from the source; no rebalancing or filtering beyond eligibility rules.
- The fixed seed and documented algorithm ensure that repeated runs produce identical results.

**Interaction with existing split policy:**

- The sampling policy **does not move samples between splits**. Sample splits are read from source_splits.csv and preserved as-is.
- The policy **does not introduce cross-split leakage**. Each sample retains its original split assignment from the source metadata.
- For POJ-104, the 80/10/10 per-problem split is preserved exactly; no samples are reassigned.
- For CodeNet Batch1, all samples are in train; no validation/test splits are fabricated.
## A3 — Variant Generation Policy

**Policy for generating source-code variants:**

- **Eligible original samples**: 
  - POJ-104: No variant concept exists. Duplicate groups based on content_sha256 are the closest analogue, but these are not "generated variants"—they are existing duplicate samples.
  - CodeNet Batch1: 12 original samples from selection_manifest.csv are eligible as originals for variant generation. Only C and CPP languages are supported.
- **Supported programming languages**: 
  - POJ-104: cpp predominantly; other languages (Java, Python, etc.) are sparse and not supported for variant generation (no CodeNet equivalent).
  - CodeNet Batch1: C and CPP only. This is a frozen constraint from the artifact inventory.
- **Allowed transformation categories** (based on CodeNet Batch1 evidence):
  - `whitespace`: Whitespace-only changes (e.g., re-indentation, spacing adjustments). 4 variants observed.
  - `formatting`: Formatting changes (e.g., brace style, line wrapping). 3 variants observed.
  - `comments`: Comment addition/removal/comment. 4 variants observed.
  - These are the only transformation types with evidence in the existing Batch1 artifact.
- **Disallowed transformations**:
  - Any transformation that changes semantic meaning (e.g., replacing algorithm logic, changing control flow).
  - Any transformation that introduces compilation errors (beyond the documented 4 VALIDATION_FAIL rejections).
  - Any transformation that changes the language (e.g., cpp → Java) — not supported because Java has no CodeNet equivalent.
  - `NO_CHANGE` transformations (63 rejections in Batch1) are disallowed as valid variants because they produce byte-identical output to the original.
- **Semantic-preservation requirements**:
  - Variants must compile successfully (where applicable).
  - Variants must not change the functional behavior of the code (semantic preservation is assumed but not guaranteed by syntactic transformations alone — per the unified schema spec: "Do not assume that syntactic similarity alone proves semantic equivalence").
  - The existing Batch1 rejection breakdown (63 NO_CHANGE, 7 DUPLICATE_CONTENT, 4 VALIDATION_FAIL) documents the failure modes; variants causing VALIDATION_FAIL are rejected.
- **Compilation requirements where applicable**:
  - For C/CPP sources, successful compilation is a prerequisite for variant acceptance.
  - The Batch1 evidence shows one C source (s736704340, p00045) fails strict compile due to missing math.h declaration for floor. Such originals have 0/2 variants accepted.
- **Validation requirements**:
  - Generated variants are validated against the variant generation pipeline (compilation, syntax check, SHA-256 integrity).
  - Variants that fail validation are rejected and counted in the rejection breakdown (NO_CHANGE, DUPLICATE_CONTENT, VALIDATION_FAIL categories).
  - Accepted variants must have a valid variant_id, original_sample_id, transformation type, seed, source_sha256, and variant_sha256.
- **Maximum variants per original**: 
  - CodeNet Batch1: Target of 2 variants per original sample (12 originals × 2 = 24 target), but only 11 accepted. The acceptance rate is ~12.9% (11/85 total attempts, where 85 = 12×2 + extra attempts from retries).
  - Per original: maximum 2 accepted variants (the target quota).
- **Variant acceptance criteria**:
  - Compilation succeeds (no syntax errors, no missing declarations).
  - Variant content is not byte-identical to the original (rejects as DUPLICATE_CONTENT).
  - Variant passes syntax/SEMANTIC validation (rejects as VALIDATION_FAIL if it fails).
  - Transformation category is one of the allowed types (whitespace, formatting, comments).
  - Variants maintain explicit relationship with their original sample via original_sample_id.
- **Variant rejection criteria**:
  - `NO_CHANGE`: Generated variant is byte-identical to the original (63 rejections in Batch1).
  - `DUPLICATE_CONTENT`: Variant content matches another variant or the original (7 rejections in Batch1).
  - `VALIDATION_FAIL`: Generated variant has syntax errors or compilation failures (4 rejections in Batch1).
  - Unsupported transformation type.
  - Variant introduces compilation errors beyond the original's capabilities.
- **Retry limits**: 
  - Maximum 5 attempts per variant (as per freeze record configuration: `max_attempts_per_variant: 5`).
  - After 5 failed attempts, the original is marked as "FAILED" for variant generation and no further retries are performed.
- **Random seed strategy**: 
  - Each variant generation attempt uses a deterministic seed derived from the original sample_id and a base seed (42).
  - The seed is documented in the variant registry (variant_registry.csv `seed` field).
  - Different transformation types use different seed derivation, but all are deterministic given the original sample_id and base seed.
- **Variant lineage metadata** (persisted with each variant):
  - `variant_id`: explicit CodeNet variant identifier (e.g., `codenet_s080797756_v001`).
  - `original_sample_id`: link to the original sample (e.g., `codenet_s080797756`).
  - `problem_id`: problem identifier from the original (e.g., `p00312`).
  - `language`: programming language (C or CPP).
  - `transformation`: category of transformation (whitespace, formatting, comments).
  - `seed`: random seed used for this generation attempt.
  - `source_sha256`: SHA-256 of the original source file.
  - `variant_sha256`: SHA-256 of the generated variant file.
  - `relative_path`: path where the variant file is stored (relative to dataset root).
  - `status`: ACCEPTED or REJECTED, with rejection reason if applicable.
  - `acceptance_rate`: computed as accepted_variants / target_variants per dataset.
## A4 — Positive Pair Generation Policy

**How positive pairs are generated:**

- **Definition of a positive pair**: A pair of code samples that are semantically similar or explicitly labeled as similar. In the CodeNet Batch1 context, a positive pair has `pair_type: positive` and `label: 1`. In the POJ-104 context, positive pairs are not natively defined (no pair label concept), but if constructed, they represent within-problem or cross-problem similar-code relationships.
- **Eligible original-original combinations**:
  - **CodeNet Batch1**: Original-to-original pairs where both samples are from the selection_manifest.csv. Positive pairs are original-variant pairs (11 pairs, each pairing an original with its accepted variant). Cross-original pairs are negative unless explicitly labeled positive.
  - **POJ-104**: Original-original pairs can be constructed from duplicate groups (same content_sha256) or from the same problem but different samples. These are not natively labeled as positive/negative; the split assignment may serve as implicit similarity signal, but this is explicitly prohibited from being treated as a pair label.
- **Eligible original-variant combinations**:
  - **CodeNet Batch1**: 11 positive pairs, each pairing an original sample with its accepted variant (original_sample_id → variant_id from variant_registry.csv). These are the only native positive pairs.
  - **POJ-104**: No original-variant concept exists. If positive pairs are constructed from duplicate groups, both endpoints share identical content_sha256.
- **Eligible variant-variant combinations**:
  - **CodeNet Batch1**: Variant-to-variant pairs from the same original. If two variants of the same original are compared, and both are accepted, the pair may be labeled positive if the intent is to represent "accepted variants of the same original are similar." The existing Batch1 data does not include variant-variant positive pairs; positive pairs are exclusively original-variant.
  - **POJ-104**: No variant concept; this does not apply.
- **Pair construction rules**:
  - Positive pairs must have `pair_type: positive` and `label: 1` (CodeNet) or be explicitly documented as positive without a numeric label (POJ-104, where label is null).
  - Both endpoints must be in the same split (train/validation/test). For CodeNet Batch1, all pairs are in train. For POJ-104, endpoints must both be in the same split (train/val/test per their source assignments).
  - Pair endpoints must use the correct dataset namespace (poj104: or codenet: prefix).
  - Dataset compatibility: Positive pairs are only constructed within the same dataset (cross-dataset positive pairs are not defined under Strategy B).
  - Language compatibility: Both endpoints must have compatible languages. For CodeNet, both C or both CPP. For POJ-104, language matching is based on source metadata.
  - Split consistency: Both endpoints must have the same split assignment, or if splits differ, the pair is rejected as PAIR_ENDPOINT_MISMATCH.
- **Pair uniqueness constraints**:
  - Each positive pair must have a unique pair_id. For CodeNet Batch1, pair_ids are in the format `pair_{hash}` (e.g., `pair_1d4a56b02788959bf8a6b1e1d6b3515d128d1968158dafe06acf33e08a3b8e71`). These are preserved from the source metadata.
  - For POJ-104, pair_id derivation from content_sha256 matching is unresolved and must not be invented by the loader. If positive pairs are constructed, pair_ids are application-level and must be documented as such.
  - No duplicate pairs: The same (sample_a_id, sample_b_id) combination must not appear more than once in the positive pair set.
  - Order constraint: (sample_a_id, sample_b_id) is ordered; swapping endpoints produces a different pair_id but may represent the same similarity relationship. For CodeNet Batch1, the existing positive pairs have a defined order (sample_a_id is the original, sample_b_id is the variant).
- **Endpoint validity**:
  - Both sample_a_id and sample_b_id must resolve to valid samples in the dataset.
  - Both endpoints must have valid split assignments.
  - Both endpoints must be from the same dataset (poj104 or codenet, not mixed).
- **Pair label representation**:
  - CodeNet Batch1: `label: 1` for positive pairs, `label: 0` for negative pairs. Label is explicit and separate from split.
  - POJ-104: `label: null` / `no_explicit_pair_label`. Label is not applicable and must not be inferred from split.
  - The unified schema spec explicitly states: "Pair labels and dataset splits are separate semantic domains." Label must not be inferred from split.
- **Split consistency**:
  - For CodeNet Batch1: All positive pairs have `split: train`. No validation or test positive pairs may be fabricated.
  - For POJ-104: Positive pair endpoints must both belong to the same split. If endpoints are in different splits, the pair is rejected as PAIR_ENDPOINT_MISMATCH.
  - Cross-dataset: Positive pairs are not defined across datasets under Strategy B.
- **Positive pair quotas**:
  - CodeNet Batch1: 11 positive pairs (original-variant pairs, one per accepted variant). This is a frozen count from the artifact inventory.
  - POJ-104: No native positive pair concept. If positive pairs are constructed for research purposes, the quota is determined by the research objective and must be documented. A reasonable quota might be based on duplicate groups (5 groups) or same-problem pairs, but this is unresolved and requires approval.
- **Maximum positive pairs per sample**:
  - CodeNet Batch1: Each original sample may appear in multiple positive pairs (e.g., codenet_s551934034 appears in pair_1d4a... and pair_6888... as sample_a_id, and in pair_6e79... as sample_b_id). The maximum per sample is not strictly bounded by the existing data but should be documented per generation run.
  - POJ-104: Undefined until policy approval.
- **Duplicate pair detection**:
  - Detected by comparing (sample_a_id, sample_b_id) ordered pairs. If the same ordered pair appears more than once, it is a duplicate and must be rejected.
  - Also detected by comparing pair_ids (CodeNet Batch1). Duplicate pair_ids are rejected.
  - The existing Batch1 data has 41 unique pair_ids for 41 positive+negative pairs, confirming no duplicates.
- **Pair provenance and lineage metadata** (persisted with each positive pair):
  - `pair_id`: unique pair identifier.
  - `sample_a_id`: first endpoint.
  - `sample_b_id`: second endpoint.
  - `label`: `1` for positive, `null` for POJ-104.
  - `pair_type`: `positive` for positive pairs.
  - `split`: split assignment of the endpoints (train for CodeNet, per-problem for POJ-104).
  - `split_source`: provenance of the split assignment (source_splits.csv for POJ-104, freeze_record for CodeNet).
  - `dataset_id`: dataset namespace (poj104 or codenet).
  - `source_a_id`: original source reference (for CodeNet, the sample_id of sample_a; for POJ-104, the sample_id).
  - `source_b_id`: original source reference (for CodeNet, the sample_id of sample_b; for POJ-104, the sample_id).
  - `problem_a_id`: problem ID of sample_a.
  - `problem_b_id`: problem ID of sample_b.
  - `generation_method`: how the pair was generated (e.g., "original-variant", "duplicate-group", "cross-problem-sampling").
  - `created_seed`: random seed used for pair generation (seed 42 for CodeNet).
  - `variant_relationship`: if the pair is original-variant, the variant_id of sample_b (for CodeNet).
- **How positive pairs represent the intended code similarity task**:
  - Positive pairs explicitly represent "this code is similar to that code" — either through explicit labeling (CodeNet label: 1) or through shared provenance (same original, accepted variant; or same content_sha256 duplicate group).
  - They are the primary signal for learning code similarity models within the cross-problem generalization objective.
  - The pair endpoints are drawn from the same split, ensuring that the model trains on similar-code relationships that are consistent with the split structure.
  - For CodeNet Batch1, the 11 positive pairs (original-variant) represent the pipeline-generated accepted variants, which are semantically preserved transformations of the original.
  - For POJ-104, if positive pairs are constructed, they must not label split assignments as pair similarity — the split and label domains must remain separate.

## A5 — Negative Pair Generation Policy
## A5 — Negative Pair Generation Policy (first half)

**Definition of a negative pair**: A pair of code samples that are explicitly labeled as dissimilar or constructed from distinct problem/origin contexts. In CodeNet Batch1, a negative pair has `pair_type: negative` and `label: 0`. In POJ-104, negative pairs are not natively defined, but if constructed, they represent code samples not from the same duplicate group nor same problem-within-split relationship.

**Eligible endpoint populations**:
- **CodeNet Batch1**: All cross-problem sampling. The 30 negative pairs use different problem_a_id and problem_b_id for each pair, all in the train split. Both endpoints from the 23 samples (12 originals + 11 variants) in train split.
- **POJ-104**: Negative pairs from samples in same split but different problems. Cross-split pairs invalid.

**Same-problem and cross-problem rules**:
- Same-problem negative pairs: Not permitted for CodeNet; for POJ-104, explicitly not recommended since same-problem samples are grouped together for within-problem evaluation.
- Cross-problem negative pairs: Permitted. CodeNet: all 30 negative pairs are cross-problem within train. POJ-104: cross-problem permitted if both endpoints in same split.

**Dataset compatibility**: Negative pairs only within same dataset. Cross-dataset pairs not defined under Strategy B.

**Language compatibility**: CodeNet: not a strict criterion; cross-language pairs permitted. POJ-104: not a strict criterion.

**Split consistency**: CodeNet: all negative pairs have split train. POJ-104: both endpoints must be in same split. Never bridge train/val/test boundaries.

**Hard-negative and random-negative strategies**:
- Hard-negative: endpoints semantically similar/content-overlapping. Not explicitly marked in Batch1; could be constructed from duplicate groups or accepted original-variant pairs.
- Random-negative: sampled randomly from eligible population, both endpoints in same split, from different problems.

**Negative pair uniqueness**: Unique pair_id; no duplicate ordered (sample_a_id, sample_b_id) pairs. CodeNet: 30 unique pair_ids confirmed.

**Endpoint reuse limits**: Sample may appear in multiple negative pairs. No strict per-sample limit for CodeNet (30 pairs total). POJ-104: undefined until policy approval.

**Class balance targets**: CodeNet: 11 positive / 30 negative = ~27% positive, ~73% negative (intentional). POJ-104: undefined until policy approval.
## A5 — Negative Pair Generation Policy (second half)

**Rejection and retry conditions**:
- **Same-sample pairs**: Pair where sample_a_id = sample_b_id is rejected.
- **Accidental positive pairs labeled as negative**: Prevented by construction: negative pairs are cross-problem (different problem IDs). Label represents "not from the same problem pair," not "semantically dissimilar." Critical distinction: label is about provenance, not semantic content.
- **Duplicate pairs**: If (sample_a_id, sample_b_id) ordered pair already exists, rejected as DUPLICATE_PAIR.
- **Cross-split endpoints**: Endpoints in different splits rejected as PAIR_ENDPOINT_MISMATCH.
- **Invalid dataset namespace**: Endpoints from different datasets (poj104 mixed with codenet) rejected as CROSS_DATASET_PAIR_NOT_ALLOWED.
- **Cross-dataset pair construction**: Explicitly prohibited under Strategy B. Negative pairs must not mix POJ-104 and CodeNet endpoints.

**Pair provenance metadata** (persisted with each negative pair):
- `pair_id`: unique pair identifier.
- `sample_a_id`: first endpoint.
- `sample_b_id`: second endpoint.
- `label`: `0` for negative pairs.
- `pair_type`: `negative` for negative pairs.
- `split`: split assignment of the endpoints (train for CodeNet, per-problem for POJ-104).
- `split_source`: provenance of the split assignment.
- `dataset_id`: dataset namespace.
- `source_a_id`: original source reference.
- `source_b_id`: original source reference.
- `problem_a_id`: problem ID of sample_a.
- `problem_b_id`: problem ID of sample_b.
- `generation_method`: e.g., "cross_problem_sampling", "duplicate_group_sampling".
- `created_seed`: random seed used (seed 42 for CodeNet).
- `language_a`, `language_b`: programming languages of each endpoint.

**Preventing listed failure modes**:
- **Same-sample pairs**: Policy rejects any pair where sample_a_id = sample_b_id.
- **Accidental positive pairs labeled as negative**: Negative pairs are cross-problem; label represents "different problem," not semantic dissimilarity.
- **Duplicate pairs**: Detected by comparing ordered pairs and pair_ids. Rejected if duplicate.
- **Cross-split endpoint leakage**: Both endpoints must be in same split. Rejected as PAIR_ENDPOINT_MISMATCH if splits differ.
- **Invalid dataset namespace combinations**: Cross-dataset pairs not constructed under Strategy B. Rejected if encountered.
- **Unsupported cross-dataset pair construction**: Explicitly prohibited. POJ-104 and CodeNet are separate datasets; pair endpoints must not cross dataset boundaries.
## A6 — Batch Size and Execution Limits (first half)

**Safe production execution limits:**

- **Maximum samples per batch**: 
  - Evidence-based: POJ-104 has 52,000 samples. Batch size of 5,200 (10% / one validation/test fold) is reasonable for memory and processing efficiency.
  - Selected: **5,200** samples per batch (equivalent to one split fold: 10% of POJ-104, or all of CodeNet Batch1's 23 samples scaled). This allows 10 batches to cover the full POJ-104 dataset, or 2+ batches for CodeNet.
  - Justification: 5,200 aligns with the per-problem validation/test quota (50 samples × 104 problems = 5,200). Processing one fold at a time is memory-efficient and enables per-problem grouping.

- **Maximum variants per batch**: 
  - CodeNet Batch1 has 11 accepted variants. A batch of all 11 is reasonable.
  - Selected: **11** variants per batch (all accepted variants from CodeNet Batch1). For POJ-104, no variant generation is performed (no native concept), so the limit is N/A.

- **Maximum positive pairs per batch**: 
  - CodeNet Batch1 has 11 positive pairs. A batch of all 11 is reasonable.
  - Selected: **11** positive pairs per batch (all CodeNet Batch1 positive pairs). For POJ-104, positive pair quotas are unresolved; if pairs are constructed, a batch size of 5 (based on 5 duplicate groups) or an unresolved amount requiring approval.

- **Maximum negative pairs per batch**: 
  - CodeNet Batch1 has 30 negative pairs. Processing all 30 at once is feasible.
  - Selected: **30** negative pairs per batch (all CodeNet Batch1 negative pairs). For POJ-104, negative pair quotas are unresolved; if pairs are constructed, a batch size requiring approval.

- **Maximum processing time per batch**: 
  - Evidence-based: Existing pipeline runs complete within minutes for the Batch1 scale. For POJ-104 scale, processing 5,200 samples should complete within 30-60 minutes on standard hardware.
  - Selected: **60 minutes** maximum wall time per batch. If a batch exceeds 60 minutes, it is interrupted and checkpointed, then resumed.
  - Trade-off: Smaller batches reduce memory pressure and simplify resume, but increase overhead from checkpoint/resume cycles. 5,200 samples / 60 min balances these factors.
## A6 — Batch Size and Execution Limits (second half)

- **Maximum retry count**: 
  - Evidence-based: CodeNet Batch1 freeze record specifies `max_attempts_per_variant: 5`. This is the maximum number of attempts per variant generation.
  - Selected: **5** retry attempts per variant. After 5 failures, the variant is marked as REJECTED and no further retries are performed.
  - Variant generation retries are separate from pair generation retries.

- **Maximum memory/resource usage where measurable**: 
  - Evidence-based: The existing pipeline processes CodeNet Batch1 (23 samples, 41 pairs) without memory issues. POJ-104 (52,000 samples) requires careful memory management.
  - Selected: **512 MB** per batch as a soft memory limit. If memory usage exceeds 512 MB, the batch is interrupted and checkpointed. This is a per-batch limit, not a global limit.
  - For POJ-104 batches of 5,200 samples, 512 MB is sufficient for metadata processing (sample IDs, splits, SHA-256 hashes). Source file content processing may require more, but the generation pipeline operates on metadata-first principles.

- **Batch naming and ordering**: 
  - Batches are named with a sequential index and timestamp: `batch_0001_seed42_20261204_1400`, `batch_0002_seed42_20261204_1430`, etc.
  - Ordering is deterministic: batches are processed in ascending index order, with seed 42 ensuring deterministic sample/variant/pair selection within each batch.
  - Batch state persists (PENDING → PROCESSING → VALIDATED → WRITTEN → REGISTERED → FAILED or COMPLETED).

- **Batch isolation**: 
  - Each batch operates on a discrete subset of the population, determined by the sampling policy (e.g., per-problem greedy selection with seed 42).
  - Batches do not overlap: each sample/variant/pair is assigned to exactly one batch.
  - If a batch fails, it can be re-processed independently without affecting other batches, thanks to the checkpoint/resume mechanism.

- **Partial batch failure handling**: 
  - If a batch partially fails (some samples/variants/pairs processed, some failed), the checkpoint records which items were successfully processed and which failed.
  - On resume, the batch re-processes only the failed items, preserving the successfully processed items.
  - Failed items are logged with error codes and messages; they may be retried up to the maximum retry count, after which they are marked as FAILED and skipped.
  - Successfully processed items are not re-processed on resume (idempotency).

- **Validation frequency**: 
  - Validation is performed at the end of each batch processing cycle, before checkpoint.
  - Sample-level validation: each sample's fields are checked against the unified schema (required fields present, valid types, valid split values, valid language).
  - Variant-level validation: each variant's compilation status, SHA-256 integrity, and acceptance criteria are checked.
  - Pair-level validation: each pair's endpoints are validated for split consistency, dataset compatibility, endpoint validity, and label/pair_type correctness.
  - Validation frequency: after every batch. If validation fails, the batch is interrupted and the failures are logged; the batch is not checkpointed as complete until all items pass validation.

- **Persistence frequency**: 
  - Checkpoint (persist state) after each batch completes and validation passes.
  - Artifacts (samples, variants, pairs) are written to disk after each batch. The checkpoint file records the last completed batch index and the state of all items.
  - On crash or interrupt, the resume mechanism reads the checkpoint and resumes from the last completed batch.

**Explanation of trade-offs behind selected limits**:

- **5,200 samples per batch**: Chosen to align with the POJ-104 per-problem validation/test quota (50 × 104 = 5,200). This makes it easy to process one split fold at a time, ensures memory usage is bounded, and allows 10 batches to cover the full dataset. A larger batch (e.g., 52,000) would require too much memory; a smaller batch (e.g., 520) would create too many overhead cycles.
- **11 variants per batch**: Matches the CodeNet Batch1 accepted variant count. This is the natural unit of variant generation.
- **11 positive pairs per batch**: Matches the CodeNet Batch1 positive pair count.
- **30 negative pairs per batch**: Matches the CodeNet Batch1 negative pair count. Processing all 30 at once is efficient and avoids splitting the negative pair set across too many batches.
- **60 minutes max processing time**: Based on existing pipeline performance for the Batch1 scale. Scaled to POJ-104, 5,200 samples should complete within this window. This is a soft limit; batches may exceed it but will be checkpointed and resumed.
- **5 retry attempts for variants**: Matches the CodeNet Batch1 freeze record configuration. This limits infinite retry loops while allowing for transient failures (e.g., compilation timeouts).
- **512 MB per batch**: A soft memory limit that is sufficient for metadata processing on standard hardware. If source file content is processed, additional memory may be needed, but the generation pipeline prioritizes metadata-first processing.

## A7 — Checkpoint and Resume Strategy
## A7 — Checkpoint and Resume Strategy (first quarter)

**Crash-safe checkpoint and resume mechanism:**

- **Checkpoint frequency**: 
  - After each batch completes and validation passes.
  - Additionally, a checkpoint is written after every 10 samples/variants/pairs processed within a batch, to reduce recovery scope in case of crash.
  - Minimum: one checkpoint per batch.

- **Checkpoint schema** (persisted as a JSON file, e.g., `checkpoint_batch_0001.json`):
  ```json
  {
    "checkpoint_id": "batch_0001_seed42_20261204_1400",
    "batch_index": 1,
    "seed": 42,
    "target_proportions": {"poj104": {"train": 0.8, "validation": 0.1, "test": 0.1}},
    "state": {
      "samples": {
        "last_index": 5200,
        "completed": [{"sample_id": "poj104_1_1", "split": "train"}, ...],
        "failed": [{"sample_id": "poj104_1_273", "error": "INVALID_METADATA", "retry_count": 2}, ...]
      },
      "variants": {
        "last_index": 11,
        "completed": [{"variant_id": "codenet_s080797756_v001", "status": "ACCEPTED"}, ...],
        "failed": [{"variant_id": "...", "error": "VALIDATION_FAIL", "retry_count": 3}, ...]
      },
      "positive_pairs": {
        "last_index": 11,
        "completed": [{"pair_id": "pair_1d4a...", "status": "VALID"}, ...],
        "failed": [{"pair_id": "...", "error": "PAIR_ENDPOINT_MISMATCH", "retry_count": 1}, ...]
      },
      "negative_pairs": {
        "last_index": 30,
        "completed": [{"pair_id": "pair_ac24...", "status": "VALID"}, ...],
        "failed": [{"pair_id": "...", "error": "DUPLICATE_PAIR", "retry_count": 2}, ...]
      }
    },
    "input_manifest_hash": "sha256...",
    "configuration_fingerprint": "seed:42;target_proportions:...;algorithm:v1.0.0",
    "output_hashes": {
      "samples": "sha256 of written samples output",
      "variants": "sha256 of written variants output",
      "positive_pairs": "sha256 of written positive pairs output",
      "negative_pairs": "sha256 of written negative pairs output"
    },
    "last_completed_operation": "positive_pairs_batch_11_validation",
    "retry_state": {
      "variant_retries": {"codenet_s736704340": 3},
      "pair_retries": {"pair_6cfc0e583fd62d38011cbe3eb87bb898d95b4b406335db62cc897680c4aad2d9": 2}
    }
  }
  ```
## A7 — Checkpoint and Resume Strategy (second quarter)

- **Generation state** (per-sample, per-variant, per-pair):
  - **PENDING**: Item has not been processed yet.
  - **PROCESSING**: Item is currently being processed (in-memory only, not yet checkpointed).
  - **VALIDATED**: Item has passed all validation checks.
  - **WRITTEN**: Item has been persisted to disk.
  - **REGISTERED**: Item has been registered in the manifest/registry and is visible to downstream consumers.
  - **FAILED**: Item could not be processed after maximum retries; persisted with error metadata.
  - **UNKNOWN**: Item state is ambiguous (e.g., checkpoint was interrupted mid-write). See "Unknown state reconciliation" below.

- **Batch state** (persisted in checkpoint):
  - PENDING: Batch has not been started.
  - PROCESSING: Batch is currently being processed.
  - VALIDATED: Batch has passed validation.
  - WRITTEN: Batch artifacts have been written to disk.
  - REGISTERED: Batch has been registered in the manifest; downstream consumers can see it.
  - FAILED: Batch processing failed; some items may have been written before the failure.
  - COMPLETED: Batch fully processed, validated, written, and registered.

- **Sample processing state**: Same state machine as generation state, applied to each sample: PENDING → PROCESSING → VALIDATED → WRITTEN → REGISTERED → FAILED/COMPLETED.

- **Variant processing state**: Same state machine, applied to each variant.

- **Pair generation state**: Same state machine, applied to each positive/negative pair.

- **Persisted artifact references** (what is saved in the checkpoint):
  - List of sample_ids that have been WRITTEN to disk, with their split assignments.
  - List of variant_ids that have been WRITTEN, with their acceptance status and original_sample_id links.
  - List of pair_ids (positive and negative) that have been WRITTEN, with their split assignments and labels.
  - File paths for each artifact type (e.g., `samples_output.json`, `variants_output.json`, `positive_pairs_output.json`, `negative_pairs_output.json`).
  - SHA-256 output hashes for each artifact file, enabling crash detection via hash mismatch.
## A7 — Checkpoint and Resume Strategy (third quarter)

- **Input and configuration fingerprints**:
  - `input_manifest_hash`: SHA-256 of the combined input manifest files (samples.csv, source_splits.csv, variant_registry.csv, positive_pairs.csv, negative_pairs.csv, selection_manifest.csv). This fingerprint ensures that the same inputs produce the same outputs (reproducibility).
  - `configuration_fingerprint`: String combining seed, target proportions, algorithm version, and other configuration parameters. Example: `"seed:42;target_proportions:{poj104:{train:0.8,val:0.1,test:0.1}};algorithm:v1.0.0;max_variants_per_original:2;max_retries:5"`. Any change to configuration requires a new fingerprint and a fresh generation run.

- **Output hashes**: 
  - After each artifact file is written, its SHA-256 hash is computed and stored in the checkpoint.
  - On resume, the checkpoint hash is recomputed from the written file. If the hash mismatches, the file is re-written and the checkpoint is updated. This detects partial writes or corruption.

- **Random seed and RNG state handling**: 
  - Seed 42 is the top-level seed. It is used to derive per-problem, per-sample, per-variant, and per-pair seeds deterministically.
  - The RNG state is not persisted explicitly; instead, the seed and a deterministic derivation function ensure that repeated runs with the same inputs produce the same results.
  - If a batch is resumed, the seed 42 is re-applied, and the same selection is made (because the sampling method is deterministic given the seed and the remaining unprocessed items).
  - **Critical**: The resume mechanism must not re-process items that are already in WRITTEN or REGISTERED state. The checkpoint tracks which items have been completed, and only incomplete items are re-processed with the seed.

- **Last completed operation**: 
  - The checkpoint records the last completed operation (e.g., "positive_pairs_batch_11_validation", "variants_batch_11_WRITE", "samples_batch_5200_REGISTERED").
  - On resume, processing resumes after the last completed operation. The item that was last completed is not re-processed.

- **Retry and recovery policy**: 
  - **Per-item retry limit**: Maximum 5 retries per variant, as per the CodeNet Batch1 freeze record. For pairs, a maximum of 3 retries is recommended (adjustable per policy).
  - **Retry backoff**: Optional exponential backoff between retries, but not required for deterministic policy. The seed ensures that the same retry attempt produces the same result.
  - **Recovery after crash**: On restart, the checkpoint is read. Items in PENDING state are re-processed. Items in VALIDATED/WRITTEN/REGISTERED state are skipped (not re-processed). Items in FAILED state are retried up to the max retry count, after which they are left as FAILED.
  - **Partial write detection**: Output hash comparison (see "Output hashes" above). If a partial write is detected, the file is truncated to the last known good position and re-written. The checkpoint is updated accordingly.
## A7 — Checkpoint and Resume Strategy (fourth quarter)

- **Idempotency requirements**: 
  - A re-run of a completed batch must produce the same output as the original run, assuming the same inputs and seed.
  - Items already WRITTEN/REGISTERED are not re-processed. The checkpoint ensures that the second run skips completed items.
  - Output files are written in a way that is idempotent: if the file already exists with the correct hash, it is not overwritten. If the hash mismatches, the file is re-written.
  - Registry/manifest entries are additive: new entries are appended, and the checkpoint tracks which items are already registered. Duplicates are detected and skipped.

- **Duplicate prevention**: 
  - **Samples**: Each sample_id is unique. The checkpoint tracks which sample_ids have been processed. Duplicates are detected by sample_id and rejected.
  - **Variants**: Each variant_id is unique (format: `codenet_s{number}_v{XXX}`). The checkpoint tracks variant_ids. Duplicates are detected by variant_id and rejected.
  - **Pairs**: Each pair_id is unique (format: `pair_{hash}` for CodeNet, application-level for POJ-104). The checkpoint tracks pair_ids. Duplicates are detected by pair_id and by (sample_a_id, sample_b_id) ordered pair.
  - On resume, the checkpoint ensures that no item is processed twice. If an item's ID already appears in the "completed" list of the checkpoint, it is skipped.

- **Partial write detection**: 
  - After writing an artifact file (samples.json, variants.json, positive_pairs.json, negative_pairs.json), compute SHA-256 of the file and store it in the checkpoint.
  - On resume, recompute the hash. If it mismatches the checkpointed hash, the file is partially written or corrupted.
  - Recovery: Truncate the file to the last known good position (determined by a marker or by re-reading the checkpoint's "last_completed_operation"). Re-write from that point.
  - If no marker exists, re-write the entire file from scratch using the checkpoint's completed item lists as the source of truth.

- **Commit boundary**: 
  - A commit boundary is the point at which a batch's state transitions from VALIDATED to WRITTEN to REGISTERED. All items in the batch must pass validation before the commit boundary is crossed.
  - The checkpoint is updated atomically at the commit boundary: either all items are committed, or none are.
  - In practice, the checkpoint is written after the WRITTEN stage. If a crash occurs before the checkpoint is written, the resume mechanism re-processes items that were not checkpointed, ensuring no data loss or duplication.

- **Crash recovery**: 
  1. On startup, the system reads the latest checkpoint file.
  2. The checkpoint's `state.samples.completed`, `state.variants.completed`, `state.positive_pairs.completed`, and `state.negative_pairs.completed` lists are inspected.
  3. Items in PENDING state are re-processed from step 1 of the pipeline.
  4. Items in VALIDATED state but not WRITTEN are re-validated and then written.
  5. Items in WRITTEN state but not REGISTERED are registered (manifest updated) and skipped for writing.
  6. Items in FAILED state are retried up to the max retry count.
  7. Items in UNKNOWN state (see below) are reconciled as described below.

- **Unknown state reconciliation**: 
  - If the checkpoint's output hash mismatches the actual file hash, the state is UNKNOWN.
  - Resolution: Re-write the artifact file from the checkpoint's completed item lists. If the checkpoint's completed lists are trustworthy (i.e., the items listed are genuinely complete), the file is re-written and the checkpoint is updated. If the completed lists are not trustworthy (e.g., the crash occurred during metadata construction), a full re-generation from the source inputs is performed.
  - If the checkpoint's `last_completed_operation` is ambiguous (e.g., "positive_pairs_batch_11_validation" but some items in batch 11 are not validated), the resume mechanism processes batch 11 items from the beginning, using the checkpoint's completed list as a guide for which items to skip. Items already in the completed list are skipped; the rest are processed.
  - The UNKNOWN state is always resolved by prioritizing data integrity over speed: if there is any doubt about whether an item was correctly processed, it is re-processed.

- **Explicit state transitions** (adapted from existing persistence implementations):
  - PENDING → PROCESSING: Item begins processing.
  - PROCESSING → VALIDATED: Item passes all validation checks.
  - VALIDATED → WRITTEN: Item is persisted to disk.
  - WRITTEN → REGISTERED: Item is registered in the manifest/registry.
  - REGISTERED → COMPLETED: Batch is fully processed and all items are registered.
  - Any state → FAILED: Item could not be processed after retries.
  - Any state → UNKNOWN: State is ambiguous; requires reconciliation.
  - UNKNOWN → (re-processed or re-generated): After reconciliation, the item is either re-processed or the run is marked as requiring researcher intervention.

- **Adaptation to existing persistence implementations**: 
  - The existing `pipeline_artifacts.py`, `variant_pipeline_orchestrator.py`, and `pair_generation_config.py` implementations have similar state concepts. The above state machine is designed to be compatible: existing PROCESSED → WRITTEN mappings are preserved as WRITTEN → REGISTERED, and existing PENDING → PROCESSING mappings are preserved.
  - The checkpoint schema is designed to be consumed by the existing pipeline infrastructure without requiring a second persistence mechanism. If the existing implementation uses different state names, a mapping layer is applied at the checkpoint I/O boundary.