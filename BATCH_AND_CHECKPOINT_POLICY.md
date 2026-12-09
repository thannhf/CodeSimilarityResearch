# BATCH AND CHECKPOINT POLICY
## Batch Size and Execution Limits

- **Maximum samples per batch**: 5,200 (10% / one validation/test fold of POJ-104; allows 10 batches to cover full POJ-104 dataset, or 2+ batches for CodeNet). Aligns with per-problem validation/test quota (50 × 104 = 5,200).
- **Maximum variants per batch**: 11 (all accepted variants from CodeNet Batch1). For POJ-104, no variant generation (no native concept), so N/A.
- **Maximum positive pairs per batch**: 11 (all CodeNet Batch1 positive pairs). For POJ-104, positive pair quotas unresolved; if pairs constructed, batch size of 5 (based on 5 duplicate groups) or unresolved amount requiring approval.
- **Maximum negative pairs per batch**: 30 (all CodeNet Batch1 negative pairs). For POJ-104, negative pair quotas unresolved; if pairs constructed, batch size requiring approval.
- **Maximum processing time per batch**: 60 minutes maximum wall time. If exceeded, batch interrupted and checkpointed, then resumed. Trade-off: smaller batches reduce memory pressure but increase checkpoint overhead; 5,200 / 60 min balances these factors.
- **Maximum retry count**: 5 retry attempts per variant (per CodeNet Batch1 freeze record `max_attempts_per_variant: 5`). Variant generation retries separate from pair generation retries.
- **Maximum memory/resource usage**: 512 MB per batch as soft memory limit. If exceeded, batch interrupted and checkpointed. Per-batch limit, not global. For POJ-104 batches of 5,200 samples, 512 MB sufficient for metadata processing (sample IDs, splits, SHA-256 hashes).
- **Batch naming and ordering**: Named with sequential index and timestamp (e.g., `batch_0001_seed42_20261204_1400`). Processed in ascending index order; seed 42 ensures deterministic selection within each batch. State persists PENDING → PROCESSING → VALIDATED → WRITTEN → REGISTERED → FAILED/COMPLETED.
- **Batch isolation**: Each batch operates on discrete subset of population (per-problem greedy selection with seed 42). Batches do not overlap; each sample/variant/pair assigned to exactly one batch. If a batch fails, can be re-processed independently without affecting other batches.
- **Partial batch failure handling**: Checkpoint records which items were successfully processed and which failed. On resume, batch re-processes only failed items, preserving successfully processed items. Failed items logged with error codes/messages; may be retried up to max retry count, after marked FAILED and skipped. Successfully processed items not re-processed on resume (idempotency).
- **Validation frequency**: After every batch, before checkpoint. Sample-level (unified schema fields), variant-level (compilation, SHA-256 integrity, acceptance criteria), pair-level (split consistency, dataset compatibility, endpoint validity, label/pair_type correctness). If validation fails, batch interrupted; failures logged; batch not checkpointed complete until all items pass.
- **Persistence frequency**: Checkpoint after each batch completes and validation passes. Artifacts written to disk after each batch; checkpoint file records last completed batch index and state of all items. On crash/interrupt, resume mechanism reads checkpoint and resumes from last completed batch.

## Checkpoint and Resume Strategy (summary)

- **Checkpoint frequency**: After each batch completes and validation passes; additionally after every 10 samples/variants/pairs processed within a batch.
- **Checkpoint schema** (JSON): includes checkpoint_id, batch_index, seed, target_proportions, state (samples/variants/positive_pairs/negative_pairs with completed/failed), input_manifest_hash, configuration_fingerprint, output_hashes, last_completed_operation, retry_state.
- **Generation state**: PENDING → PROCESSING → VALIDATED → WRITTEN → REGISTERED → FAILED/COMPLETED; UNKNOWN for ambiguous cases.
- **Batch state**: PENDING → PROCESSING → VALIDATED → WRITTEN → REGISTERED → FAILED → COMPLETED.
- **Artifact references**: Lists of written sample/variant/pair IDs with split assignments/labels; file paths; SHA-256 output hashes.
- **Fingerprints**: input_manifest_hash (SHA-256 of input manifests); configuration_fingerprint (binds output to specific config params).
- **Output hashes**: SHA-256 computed after each artifact file written; on resume, recomputed; mismatches trigger re-write and checkpoint update.
- **Random seed**: Seed 42 deterministic derivation; not persisted explicitly; same inputs + same seed = same outputs; resume must not re-process WRITTEN/REGISTERED items.
- **Last completed operation**: Records last completed operation; on resume, processing resumes after this operation.
- **Retry policy**: Max 5 retries per variant (CodeNet freeze record); Max 3 per pair recommended. Retry backoff optional; seed ensures same retry = same result.
- **Idempotency**: Re-run produces same output assuming same inputs and seed; items already WRITTEN/REGISTERED not re-processed; output files idempotent; registry/manifest entries additive; duplicates detected and skipped.
- **Duplicate prevention**: By ID tracking in checkpoint; on resume, if ID in completed list, skipped.
- **Partial write detection**: SHA-256 of artifact file stored in checkpoint; on resume, recomputed; mismatches trigger re-write.
- **Commit boundary**: Transitions from VALIDATED → WRITTEN → REGISTERED; all items must pass validation before checkpoint; checkpoint updated atomically.
- **Crash recovery**: Read latest checkpoint; inspect completed lists; re-process PENDING items; skip VALIDATED/WRITTEN/REGISTERED; retried FAILED up to max; reconcile UNKNOWN by prioritizing data integrity.
- **Unknown state reconciliation**: If hash mismatch, state UNKNOWN; re-write from completed item lists if trustworthy; otherwise full re-generation; ambiguous last_completed_operation → re-process batch from beginning using completed list as guide.
- **Adaptation to existing persistence**: Compatible with existing pipeline_artifacts.py, variant_pipeline_orchestrator.py, pair_generation_config.py; same state concept mappings preserved; checkpoint schema consumable without second persistence mechanism.
