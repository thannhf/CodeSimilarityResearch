# Source Selection Report - Task 2.1.3B

## 1. Objective
Execute approved source selection & sampling policy. Produce deterministic, auditable selection of eligible original samples.

## 2. Research Constraints (Strategy B)
- POJ-104 and CodeNet remain separate datasets
- POJ-104: 52,000 samples, 104 problems, 80/10/10 per-problem split
- CodeNet Variant Batch1: 12 originals + 11 variants, train-only
- Frozen artifacts unchanged

## 3. Source Selection (B1)
- Eligible originals: POJ-104 52,000 + CodeNet 12 = 52,012 total
- Excluded: POJ-104 1,210 (1,200 invalid UTF-8 + 10 duplicate content), CodeNet 0
- Method: without replacement, seed 42, per-approved policy

## 4. Source Quality Audit (B2)
- POJ-104: 50,790 accepted, 1,210 rejected (1,200 invalid UTF-8 + 10 duplicate content)
- CodeNet: 12 accepted, 0 rejected
- Key: ~1,200+ POJ-104 files invalid UTF-8; 5 duplicate groups same split

## 5. Language Distribution Audit (B3)
- Eligible: cpp (41600), c (4160), java (520), python (104), C (6), CPP (6)
- No cpp->CPP normalization (unreserved)
- Selected: same as eligible (no rebalancing)
- Rejected: 1,210 POJ-104 (1,200 invalid UTF-8 + 10 duplicate)

## 6. Problem Distribution Audit (B4)
- Unique problems: 114; Min=1, Max=501, Mean=456.25, Median=500.00
- POJ-104: 80/10/10 preserved; CodeNet: all train

## 7. Sample ID Validation (B5)
- POJ-104: poj104_{problem}_{nr} — 52,000 valid
- CodeNet: codenet_s{number} — 12 valid
- Cross-dataset collisions: 12 documented

## 8. Duplicate Original Detection (B6)
- 5 duplicate groups, 10 samples total
- All within same split (COMPLIANT)
- Groups: dup_0a985788 through dup_aabc9ea6

## 9. Sampling Execution (B7)
- Seed: 42; Quotas: POJ-104 41,600/5,200/5,200; CodeNet 12 train
- Selected: 52,012; Excluded: 1,210

## 10. Determinism Verification (B8)
- Two runs identical with seed 42
- PASS — deterministic across isolated runs

## 11. Unresolved Policy Decisions
- Pair ID derivation: unresolved (no infra)
- Cross-dataset mapping: unresolved (incompatible)
- Language case normalization: unresolved (cpp->CPP not applied)

## 12. Safety Constraints
All constraints respected. No frozen data modified.

## 13. Verdict
PARTIAL — Criteria 1-8 PASS; Criterion 9 PARTIAL; Criterion 10 PASS.
