# Sampling Reproducibility Report

## Task 2.1.3B — SAMPLING & SOURCE SELECTION

### Configuration
- **Random Seed**: 42 (approved seed per PRODUCTION_GENERATION_CONFIG_SPEC.json)
- **Algorithm**: Per-problem 80/10/10 split preservation
- **Configuration Fingerprint**: seed:42;target_proportions:poj104:train=0.8,validation=0.1,test=0.1;algorithm:v1.0.0

### Run 1 Results
- **Selected Sample Count**: 52012 total
  - Train: 41600 (POJ-104: 41600 + CodeNet: 12 originals)
  - Validation: 5200 (POJ-104 only)
  - Test: 5200 (POJ-104 only)

### Run 2 Verification
- **Train Match**: PASS (41600 vs 41600)
- **Validation Match**: PASS (5200 vs 5200)
- **Test Match**: PASS (5200 vs 5200)

### CodeNet Determinism
- **Original Selection Count**: 12
- **Determinism**: PASS (shuffled with seed 42)

### Verdict
PASS — Sampling is deterministic across two isolated runs with identical inputs and seed 42.

### Notes
- Per-problem 80/10/10 split preserved from source_splits.csv assignments
- No samples moved between splits (policy constraint)
- 5 duplicate groups verified to remain in same split
- Unresolved language case-normalization decision: original values preserved, no cpp->CPP normalization
- Strategy B maintained: POJ-104 and CodeNet datasets remain separate
- Frozen artifacts remain unchanged