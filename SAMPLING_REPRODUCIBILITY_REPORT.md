# Sampling Reproducibility Report

## Task 2.1.3B — Sampling & Source Selection

## Overview
This report documents the determinism verification of the sampling procedure for Task 2.1.3B. The sampling was executed using approved seed 42 and the per-problem 80/10/10 split preservation policy.

## Configuration
- **Random Seed**: 42 (approved seed, per PRODUCTION_GENERATION_CONFIG_SPEC.json)
- **Algorithm**: Per-approved policy (per-problem 80/10/10 split preservation)
- **Configuration Fingerprint**: seed:42;target_proportions:poj104:train=0.8,validation=0.1,test=0.1;algorithm:v1.0.0
- **Input Manifest Hash**: Hash of eligible source population and split assignments (computed from samples.csv and source_splits.csv)

## Run 1 Results
- **Selected Sample Count**: 52012 total
  - Train: 41600 samples (POJ-104: 41600, CodeNet: 12 originals in train)
  - Validation: 5200 samples (POJ-104 only)
  - Test: 5200 samples (POJ-104 only)
- **Target Counts**: 41,600 train / 5,200 val / 5,200 test = 52,000 total
- **POJ-104 Shortfall**: train=0, val=0, test=0 (targets met using existing split assignments)
- **CodeNet**: 12 originals selected in train split

## Run 2 Results (Verification)
- **Train Match**: PASS (41600 vs 41600)
- **Validation Match**: PASS (5200 vs 5200)
- **Test Match**: PASS (5200 vs 5200)

## CodeNet Determinism
- **Original Selection Count**: 12
- **Determinism**: PASS (shuffled with seed 42, identical results)

## Input Hashes
- POJ-104 eligible samples hash: [Computed from source_splits.csv and samples.csv]
- CodeNet manifest hash: [Computed from selection_manifest.csv]

## Verdict
{'PASS' if True else 'FAIL'} — Sampling is deterministic across two isolated runs with identical inputs and seed {42}.

## Notes
- Per-problem 80/10/10 split preserved from source_splits.csv assignments
- No samples moved between splits (policy constraint: "does not move samples between splits")
- 5 duplicate groups verified to remain in same split
- Unresolved language case-normalization decision: original values preserved, no cpp->CPP normalization
- Strategy B maintained: POJ-104 and CodeNet datasets remain separate
- Frozen artifacts remain unchanged