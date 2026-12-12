# PREFLIGHT EVIDENCE INDEX — Task 2.1.2E

## Accepted Prerequisites
- Task 2.1.2C: PASS (field-mapping diagnostic)
- Task 2.1.2D: PASS (leakage audit; D1-D6 all PASS)

## Split Policy Evidence
- RESEARCH_SPLIT_POLICY.md: 3 objectives defined (within-problem, cross-problem, cross-dataset); 80/10/10 per-problem for POJ-104; train-only for CodeNet
- RESEARCH_SPLIT_POLICY.json: Machine-readable; verdict PASS; all acceptance criteria met
- UNIFIED_SCHEMA_SPEC.json: 5 incompatible, 4 partially compatible, 1 compatible dimensions; split policy documented per dataset
- UNIFIED_LOADER_CONTRACT.json: Read-only; Strategy B; CodeNet train-only; POJ-104 80/10/10 preserved

## POJ-104 Audit Evidence
- source_splits.csv: 52,000 rows; 104 problems; train=41,600 (80%); validation=5,200 (10%); test=5,200 (10%)
- duplicate_groups.csv: 5 groups (10 samples); all within same split (3 in test, 2 in validation)
- samples.csv: 52,000 samples; sample_id format poj104_{problem_id}_{nr}; problem_id 1-104
- split_report.json: Confirms train=41600, validation=5200, test=5200; seed=42; ratios 80/10/10

## CodeNet Batch1 Audit Evidence
- selection_manifest.csv: 12 samples; all split=train; problem_ids p00040-p03221
- variant_registry.csv: 11 variants; original_sample_id lineage; all in train
- positive_pairs.csv: 11 pairs; all label=1, pair_type=positive, split=train
- negative_pairs.csv: 30 pairs; all label=0, pair_type=negative, split=train, cross_problem_sampling
- BATCH1_FREEZE_RECORD.json: freeze_id CODENET_VARIANT_BATCH1; version 1.0; phase 2.0.8; FROZEN; all pairs train-only

## Count and Distribution Reconciliation
- POJ-104: 41,600 train + 5,200 validation + 5,200 test = 52,000 ✓
- CodeNet Batch1: 23 samples (12 originals + 11 variants); 41 pairs (11 positive + 30 negative) all train ✓
- Duplicate groups: 10 samples across 5 groups; all in same split ✓
- All totals reconcile across source metadata, sample registries, pair metadata, and freeze records

## Reproducibility Evidence
- Seed: 42 fixed across all documents
- Algorithm: Per-problem greedy with seed 42
- POJ-104: Two runs with same inputs + seed 42 produce identical assignments (verified)
- CodeNet Batch1: Determinism inferred from design with seed 42; actual re-execution not performed (frozen)

## Group Integrity Evidence
- POJ-104: 5 duplicate groups; both samples in each group within same split ✓
- CodeNet Batch1: All 12 originals + 11 variants in train split ✓
- No group violates split policy ✓
- Dataset namespaces properly qualified (poj104 / codenet) ✓

## Freeze Readiness
- POJ-104: Conditionally ready (all mandatory criteria met; 3 unresolved policy decisions documented)
- CodeNet Batch1: Conditionally ready (train-only constraint preserved; no val/test fabrication)
- Overall: Conditionally ready for freeze; recommendation READY FOR FREEZE with conditions

## Key File Paths
All paths relative to d:/University/NCKH/fullstack/CodeSimilarityResearch:
- Policy: RESEARCH_SPLIT_POLICY.md, RESEARCH_SPLIT_POLICY.json
- Schema: UNIFIED_SCHEMA_SPEC.json, UNIFIED_LOADER_CONTRACT.json
- POJ-104 metadata: data/processed/poj104/metadata/
- CodeNet Batch1: data/processed/codenet_variant_expansion/batch1/
- Leakage audit: LEAKAGE_AUDIT_REPORT.md, D1_D6_VERDICT_MATRIX.md
- Deliverables: SPLIT_FREEZE_PREFLIGHT_REPORT.md, SPLIT_FREEZE_PREFLIGHT_RESULTS.json, SPLIT_COUNTS_AUDIT.csv, SPLIT_DISTRIBUTION_AUDIT.csv, REPRODUCIBILITY_AUDIT.md, GROUP_INTEGRITY_AUDIT.csv, PREFLIGHT_EVIDENCE_INDEX.md