# PRODUCTION GENERATION TRACEABILITY

## Requirement-to-Policy Mapping

| Requirement | Policy Document | Section | Status |
|---|---|---|---|
| A1: Sample source selection | SAMPLING_POLICY.md | A1 — Sample Source Selection | Complete |
| A2: Sampling policy | SAMPLING_POLICY.md | A2 — Sampling Policy | Complete |
| A3: Variant generation policy | VARIANT_GENERATION_POLICY.md | A3 — Variant Generation Policy | Complete |
| A4: Positive pair generation policy | PAIR_GENERATION_POLICY.md | A4 — Positive Pair Generation Policy | Complete |
| A5: Negative pair generation policy | PAIR_GENERATION_POLICY.md | A5 — Negative Pair Generation Policy | Complete |
| A6: Batch size and execution limits | BATCH_AND_CHECKPOINT_POLICY.md | A6 — Batch Size and Execution Limits | Complete |
| A7: Checkpoint and resume strategy | BATCH_AND_CHECKPOINT_POLICY.md | A7 — Checkpoint and Resume Strategy | Complete |

## Policy-to-Configuration Mapping

| Configuration Parameter | Related Policy | Description |
|---|---|---|
| seed | SAMPLING_POLICY.md, RESEARCH_SPLIT_POLICY.json | Fixed seed 42 for deterministic generation |
| target_proportions | SAMPLING_POLICY.md, RESEARCH_SPLIT_POLICY.json | Per-dataset split proportions (80/10/10 for POJ-104) |
| max_variants_per_original | VARIANT_GENERATION_POLICY.md | Maximum accepted variants per original sample (CodeNet: 2 target) |
| max_retries | VARIANT_GENERATION_POLICY.md, BATCH_AND_CHECKPOINT_POLICY.md | Maximum retry attempts per item (5 for variants per CodeNet freeze record) |
| max_samples_per_batch | BATCH_AND_CHECKPOINT_POLICY.md | Maximum samples per batch (5,200 = 10% of POJ-104) |
| max_variants_per_batch | BATCH_AND_CHECKPOINT_POLICY.md | Maximum variants per batch (11 = all CodeNet accepted variants) |
| max_positive_pairs_per_batch | PAIR_GENERATION_POLICY.md | Maximum positive pairs per batch (11 = all CodeNet positive pairs) |
| max_negative_pairs_per_batch | PAIR_GENERATION_POLICY.md | Maximum negative pairs per batch (30 = all CodeNet negative pairs) |
| max_processing_time_per_batch | BATCH_AND_CHECKPOINT_POLICY.md | Maximum wall time per batch (60 minutes) |
| memory_limit_per_batch_mb | BATCH_AND_CHECKPOINT_POLICY.md | Soft memory limit per batch (512 MB) |
| configuration_fingerprint | All documents | Binds output to specific configuration parameters for reproducibility |
| output_hashes | BATCH_AND_CHECKPOINT_POLICY.md | SHA-256 hashes of artifact files for crash detection |

## Configuration-to-Implementation Mapping

| Implementation Component | Config Parameter | Mapped Policy |
|---|---|---|
| Sampler | seed, target_proportions | SAMPLING_POLICY.md A2 — deterministic, reproducible sampling |
| Variant Generator | max_variants_per_original, max_retries, seed | VARIANT_GENERATION_POLICY.md A3 — acceptance/retry criteria |
| Pair Generator | max_positive_pairs_per_batch, max_negative_pairs_per_batch, seed | PAIR_GENERATION_POLICY.md A4/A5 — pair generation rules |
| Batch Manager | max_samples_per_batch, max_processing_time_per_batch, memory_limit_per_batch_mb | BATCH_AND_CHECKPOINT_POLICY.md A6 — batch limits and execution limits |
| Checkpoint Manager | checkpoint_interval, configuration_fingerprint, output_hashes | BATCH_AND_CHECKPOINT_POLICY.md A7 — crash-safe checkpoint and resume |
| Config Validator | all parameters | Cross-document consistency validation |

## Unresolved Decisions

| Decision | Status | Impact on Documents |
|---|---|---|
| Pair ID derivation for POJ-104 | Unresolved | Affects PAIR_GENERATION_POLICY.md pair ID strategy; must report as unresolved/not_applicable |
| Cross-dataset pair construction | Unresolved | Prohibited under Strategy B; affects PAIR_GENERATION_POLICY.md positive/negative pair rules |
| Language case normalization (cpp -> CPP) | Unresolved | Affects SAMPLING_POLICY.md language quotas and VARIANT_GENERATION_POLICY.md language support |
| Positive pair quotas for POJ-104 | Unresolved | Affects PAIR_GENERATION_POLICY.md quotas; depends on research objective |
| Negative pair class balance targets for POJ-104 | Unresolved | Affects PAIR_GENERATION_POLICY.md class balance; depends on research objective |

## Required Future Tests

| Test Area | Test Description | Related Policy |
|---|---|---|
| Sampling determinism | Verify repeated runs with seed 42 produce identical sample selections | SAMPLING_POLICY.md A2 |
| Variant acceptance | Verify acceptance criteria (NO_CHANGE, DUPLICATE_CONTENT, VALIDATION_FAIL) | VARIANT_GENERATION_POLICY.md A3 |
| Positive pair rules | Verify positive pair construction rules, endpoint validity, split consistency | PAIR_GENERATION_POLICY.md A4 |
| Negative pair rules | Verify negative pair construction rules, endpoint validity, split consistency | PAIR_GENERATION_POLICY.md A5 |
| Batch limits | Verify batch size limits and processing time thresholds | BATCH_AND_CHECKPOINT_POLICY.md A6 |
| Checkpoint/resume | Verify crash-safe recovery: no duplicate samples/variants/pairs after resume | BATCH_AND_CHECKPOINT_POLICY.md A7 |
| Split consistency | Verify no cross-split pair endpoints; all pair endpoints in same split | RESEARCH_SPLIT_POLICY.md, PAIR_GENERATION_POLICY.md |
| Unresolved decisions | Document all 3 unresolved decisions and their impact on generation | RESEARCH_SPLIT_POLICY.md Section 7 |