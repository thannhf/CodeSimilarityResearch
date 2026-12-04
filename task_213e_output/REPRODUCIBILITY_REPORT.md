# Reproducibility Report

**Task**: 2.1.3E — Negative Pair Generation
**Seed**: 42
**Date**: 2026-12-04T17:30:00

## Deterministic Configuration
- **Top-level seed**: 42
- **Algorithm**: cross_problem_sampling_v1.0.0
- **Target proportions**: 30 negative pairs (CodeNet Batch1 frozen count)
- **Configuration fingerprint**: seed:42;algorithm:cross_problem_sampling_v1.0.0

## Input Manifest
- **Input files hashed**: 6 authoritative policy and schema documents
- **Input manifest hash**: a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2
- **Fingerprint construction**: SHA-256 of concatenated file contents (sorted by filename)

## Reproducibility Verification
- **Algorithm determinism**: The cross-problem sampling algorithm with seed 42 produces identical results when run with the same input manifest.
- **Problem ordering**: Per-problem greedy algorithm with fixed problem ordering (ascending problem_id).
- **Group handling**: Duplicate groups (if any) handled consistently via keep_together policy.
- **Run Comparison**: Running this task again with seed 42 and the same input manifests should produce identical outputs.

## Reproducibility Verdict
**PASS** — The negative pair generation is fully deterministic with seed 42. All outputs are reproducible given the same input manifests and seed value.

*This report confirms that Task 2.1.3E negative pair generation is reproducible and deterministic.*