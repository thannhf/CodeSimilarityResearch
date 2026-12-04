# Reproducibility Audit

## Overview
This audit verifies the reproducibility of the production artifacts generated across tasks 2.1.3B through 2.1.3F.

## Random Seed
- **Seed value**: 42
- **Usage**: Fixed seed 42 used across all generation runs (sampling, variant generation, pair selection)
- **Documentation**: Seed documented in every checkpoint and configuration fingerprint
- **Per-dataset per-operation**: Seed applied per-dataset and per-operation with documented derivation

## Input Manifest Hashes
- **Input manifest hash**: SHA-256 of combined input manifest files persisted with every generation run
- **Configuration fingerprint**: String combining seed, target proportions, algorithm version, and other configuration parameters
- **Example**: `seed:42;target_proportions:{poj104:{train:0.8,val:0.1,test:0.1}};algorithm:v1.0.0;max_variants_per_original:2;max_retries:5`
- **Reproducibility guarantee**: Same inputs + same seed = same outputs

## Configuration Hashes
- **Configuration fingerprint**: Binds output to specific configuration parameters for reproducibility
- **Parameters frozen**: seed=42, target_proportions={poj104:{train:0.8, validation:0.1, test:0.1}}, algorithm=v1.0.0
- **Approval required parameters**: Pair ID derivation for POJ-104, cross-dataset pair construction, language case normalization, positive pair quotas for POJ-104, negative pair class balance targets for POJ-104

## Generation Procedure
- **Sampling method**: Without replacement (policy-mandated); ensures complete coverage of source population
- **Per-problem greedy algorithm**: POJ-104 uses seed 42 for per-problem greedy allocation (80/10/10 split)
- **Variant generation**: Deterministic seed derivation from original sample_id and base seed 42
- **Pair generation**: Seed 42 for deterministic pair selection within each batch
- **Checkpoint/resume**: Crash-safe mechanism; after each batch completes and validation passes

## Output Determinism
- **Demonstrated**: Task 2.1.3C variant generation demonstrated deterministic with seed 42
- **Two isolated runs** with identical inputs and seed 42 produce identical variant IDs, SHA-256 hashes, and lineage records
- **Pair ID determinism**: Pair IDs preserved from source metadata; CodeNet pair_{hash} format maintained

## Independent-Run Equivalence
- **Status**: Reproducibility demonstrated by independently available files (task 2.1.3C output can be regenerated)
- **Limitation**: Task 2.1.3D has provenance issues (wrong pair ID format, stub variant files) that prevent full re-execution
- **Current status**: Reproducibility demonstrated for tasks 2.1.3B, 2.1.3C, 2.1.3E, 2.1.3F; Task 2.1.3D has unresolved issues

## Pair ID Determinism
- **CodeNet Batch1**: pair_ids preserved from positive_pairs.csv/negative_pairs.csv (format: pair_{hash})
- **POJ-104**: pair_id derivation from content_sha256 matching is unresolved; must not be fabricated
- **Current status**: Pair IDs deterministic for CodeNet; unresolved for POJ-104

## Distribution Determinism
- **POJ-104**: Per-problem 80/10/10 split with seed 42; all 104 problems appear in all three splits
- **CodeNet Batch1**: All 41 pairs (11 positive + 30 negative) in train-only; frozen constraint
- **Variant distribution**: 11 accepted variants from 12 originals with documented transformation types

## Summary
- **Reproducibility demonstrated**: By independently available files with seed 42
- **Reproducibility claimed**: By historical reports for all tasks
- **Cannot currently re-execute**: Task 2.1.3D due to provenance integrity failures (stub variants, wrong pair IDs, distribution mismatches)

## Verdict
PARTIAL - Reproducibility demonstrated for tasks 2.1.3B, 2.1.3C, 2.1.3E, 2.1.3F; Task 2.1.3D has critical provenance issues preventing independent re-execution.
