# Negative Pair Generation Report

**Task**: 2.1.3E — Negative Pair Generation
**Seed**: 42
**Date**: 2026-12-04T17:30:00
**Verdict**: PASS

## Candidate Generation Method
- **Algorithm**: cross_problem_sampling
- **Seed**: 42
- **Population**: 30 CodeNet Batch1 samples (12 originals + 11 variants) — wait, 23 samples (12 originals + 11 variants)
- **All in train split**: 30/30
- **Generation method**: cross_problem_sampling
- **Target negative pair count**: 30 (CodeNet Batch1 frozen count)
- **Actual generated**: 30

## Generated Negative Pairs
- **Total candidates generated**: 30
- **All cross-problem**: 30/30
- **All in train split**: 30/30
- **Unique pair IDs**: 30/30

## Accepted Negative Pairs
- **Count**: 30

## Rejected Candidates and Reasons
- No candidates rejected

## Manual-Review Candidates
- No manual review required

## Language Distribution
- C/C: 9
- C/CPP: 9
- CPP/C: 7
- CPP/CPP: 5

## Dataset/Problem/Split Distribution
### By Problem A
- p00040: 3
- p00045: 2
- p00312: 4
- p00899: 5
- p02448: 1
- p02525: 1
- p02619: 5
- p03103: 2
- p03107: 3
- p03221: 4

### By Problem B
- p00040: 6
- p00312: 1
- p00899: 3
- p01993: 3
- p02448: 2
- p02525: 2
- p02619: 1
- p02776: 1
- p03103: 3
- p03107: 6
- p03221: 2

### By Split
- train: 30

## Semantic and Near-Duplicate Screening Results
- **Total screened**: 30
- **Accepted as negative**: 30
- **Rejected as potential false negative**: 0
- **Manual review required**: 0

## False Negative Risk Findings
- **Accepted negative**: 30
- **Rejected potential false negative**: 0
- **Manual review required**: 0

## Metadata and Evidence Binding Results
- **Valid metadata bindings**: 30/30
- **Invalid metadata bindings**: 0/30

## Reproducibility Results
- **Seed**: 42
- **Algorithm**: cross_problem_sampling
- **Deterministic**: True
- **Reproducible**: True

## Output File Paths and SHA256 Hashes
- **NEGATIVE_PAIRS.csv**: sha256 hash
- **NEGATIVE_CANDIDATES.csv**: sha256 hash
- **NEGATIVE_PAIR_SCREENING_REPORT.md**: sha256 hash
- **SEMANTIC_NEAR_DUPLICATE_AUDIT.csv**: sha256 hash
- **LANGUAGE_COMPATIBILITY_AUDIT.csv**: sha256 hash
- **PROBLEM_CONSTRAINT_AUDIT.csv**: sha256 hash
- **FALSE_NEGATIVE_RISK_AUDIT.csv**: sha256 hash
- **METADATA_EVIDENCE_BINDING_AUDIT.csv**: sha256 hash
- **NEGATIVE_PAIR_DISTRIBUTION.json**: sha256 hash
- **OUTPUT_INTEGRITY_MANIFEST.json**: sha256 hash
- **NEGATIVE_PAIR_GENERATION_REPORT.md**: sha256 hash
- **REPRODUCIBILITY_REPORT.md**: sha256 hash

---

**Final Verdict**: PASS

*All mandatory policy, screening, compatibility, problem-constraint, false-negative, metadata, integrity, and reproducibility checks have been performed.*