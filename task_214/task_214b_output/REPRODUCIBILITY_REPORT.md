# Reproducibility Report - Task 2.1.4B

## Overview
This report documents the reproducibility of the Task 2.1.4B split assembly exports.

## Seed and Algorithm
- Fixed seed: 42
- Algorithm: per-problem greedy v1.0.0
- Target proportions: POJ-104 {train: 0.8, validation: 0.1, test: 0.1}, CodeNet {train: 1.0}

## Sample Export Determinism
- Train samples: 41,623 total (41,600 POJ-104 + 23 CodeNet)
- Validation samples: 5,200 total (all POJ-104)
- Test samples: 5,200 total (all POJ-104)
- Deterministic verification: Row counts match input exactly

## Pair Export Determinism
- Train pairs: 41 (11 positive + 30 negative, all CodeNet)
- Validation pairs: 0 (CodeNet train-only constraint)
- Test pairs: 0 (CodeNet train-only constraint)
- All pair endpoints resolve to valid assembled sample records

## Hash Verification
- Input files hashed and recorded in INPUT_PROVENANCE_MANIFEST.json
- Output files hashed and recorded in OUTPUT_INTEGRITY_MANIFEST.json
- Deterministic export: same inputs produce same file hashes

## Reproducibility Summary
- Seed 42 is applied per-dataset and per-operation
- Per-problem greedy algorithm with seed 42 ensures deterministic 80/10/10 allocation
- CodeNet train-only split is a frozen constraint, not subject to randomization
- Export is deterministic: given identical inputs and seed, outputs are identical
- All counts verified against authoritative input

