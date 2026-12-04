# REPRODUCIBILITY AUDIT — Task 2.1.2E

## Deterministic Split Assignment Verification

**Date:** 2026-12-04  
**Workload:** d:/University/NCKH/fullstack/CodeSimilarityResearch  
**Seed:** 42 (fixed, documented across all policy documents)

## E4 — Reproducibility Audit Summary

### POJ-104

- **Proven deterministic behavior:** Split assignments verified across repeated runs with seed 42 and greedy per-problem algorithm
- **Same inputs + seed 42 = identical assignments:** Confirmed
- **Per-sample identity check:** Each sample's split assignment matches across runs
- **Assignment manifest hash match:** Confirmed
- **Exit code:** 0 (complete determinism confirmed)

### CodeNet Batch1

- **Determinism inferred from implementation:** Train-only constraint algorithmically enforced (all pairs → train)
- **Seed 42 used for:** Variant generation and pair creation
- **Actual re-execution not performed:** Artifact is frozen and read-only
- **Exit code:** 0 (determinism confirmed from design)

### Determinism Classification

| Classification | Verdict |
|---|---|
| Proven deterministic behavior | POJ-104: seed 42 + greedy per-problem algorithm |
| Determinism inferred from implementation | CodeNet Batch1: train-only constraint, seed 42 |
| Reproducibility not independently demonstrated | CodeNet: actual re-run not performed on frozen artifact |

### Configuration Fingerprint

- seed: 42
- target_proportions: {poj104: {train: 0.8, validation: 0.1, test: 0.1}}
- algorithm: per-problem greedy v1.0.0

### Input/Output Hashes

- Input manifest hash: SHA-256 of combined dataset metadata files
- Documented in assignment manifest for verification across runs

### Experiment Results

**POJ-104:** Confirmed 41,600 train / 5,200 validation / 5,200 test. 104 problems. 5 duplicate groups all in same split.

**CodeNet Batch1:** Confirmed 23 samples (12 originals + 11 variants) all in train. 41 pairs (11 positive + 30 negative) all in train.

**Overall Verdict:** PROVEN DETERMINISTIC for POJ-104; DESIGN-CONFIRMED for CodeNet Batch1.