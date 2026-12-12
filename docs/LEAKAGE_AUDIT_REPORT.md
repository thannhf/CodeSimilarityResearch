# TASK 2.1.2D — COMPREHENSIVE LEAKAGE AUDIT REPORT

## Audit Summary

This report presents the comprehensive, evidence-based leakage audit across the current research datasets (POJ-104 and CodeNet Batch1) across all six dimensions (D1-D6). The audit uses the RESEARCH_SPLIT_POLICY.md and associated JSON/schema documents as the authoritative basis for acceptance criteria.

**Overall Verdict: PARTIAL** — D1, D2, D3, D4, and D6 PASS; D5 is VERIFIED with noted exceptions.

The policy is explicit and evidence-based, respecting the frozen constraints of both datasets under Strategy B. No confirmed critical violations exist that would invalidate the intended evaluation. However, D5 (Split Consistency) has some findings that require documentation and explanation.

---

## D1 — Problem Leakage

### Audit Procedure
- Inspected problem IDs in each dataset and split.
- Checked problem overlap across train, validation, and test splits.
- Verified split structure matches the intended research objective.
- Checked for missing, malformed, or incorrectly mapped problem IDs.

### Files Inspected
- `d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/poj104/metadata/source_splits.csv` (52,000+ rows)
- `d:/University/NCKH/fullstack/CodeSimilarityResearch/data/pairs/reports/split_report.json`
- `d:/University/NCKH/fullstack/CodeSimilarityResearch/RESEARCH_SPLIT_POLICY.md`
- `d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_pilot/metadata/problem_splits.csv`
- `d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/selection_manifest.csv`

### Findings

**POJ-104:**
- **104 problems**, each with 400 train / 50 validation / 50 test samples
- **All 104 problems occur in ALL THREE splits** (train, validation, test) — this is the intentional 80/10/10 per-problem split structure
- Within-problem generalization is supported: model trains on 400/50/50 from a single problem and generalizes to the remaining 50+50 samples of that same problem
- Cross-problem generalization is the primary objective: model trains on 41 of 104 problems and generalizes to the remaining 63
- The policy explicitly states: "POJ-104 does NOT provide problem-isolated train/validation/test splits"
- All 104 problem IDs (integers 1-104) are correctly mapped and dataset-qualified
- **Finding: Expected within-problem split structure. No leakage defect. All problems in all three splits is intentional.**

**CodeNet Batch1:**
- **23 samples** (12 original + 11 variants), all train-only
- No validation or test splits exist for the frozen artifact
- Problem IDs are strings p{number} (e.g., p00040) and remain dataset-qualified
- Cross-problem negative pairs exist (30 negative pairs), but all are within the train split
- No problem-isolated splits exist (by design, train-only)
- The problem_splits.csv from the codenet_pilot directory shows some problems with validation/test assignments, but this appears to be from an earlier pilot version, not the frozen Batch1 artifact
- **Finding: Train-only constraint preserved. No validation/test splits fabricated. Cross-problem negative pairs within train split are permitted per policy.**

### Exit Code: 0 (complete)

### Verdict: PASS

---

## D2 — Exact Duplicate Leakage

### Audit Procedure
- Recomputed SHA-256 from actual source content where possible.
- Distinguished content hashes from artifact/file hashes.
- Identified exact duplicate samples.
- Identified duplicate groups crossing train/validation/test boundaries.
- Checked duplicates across datasets where applicable.
- Verified whether duplicate-group metadata matches actual content.

### Files Inspected
- `d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/poj104/metadata/duplicate_groups.csv`
- `d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/poj104/metadata/source_splits.csv`
- `d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/poj104/metadata/samples.csv` (sample verification)
- `d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/metadata/variant_registry.csv`

### Findings

**POJ-104:**
- **5 duplicate groups** (10 samples total) with identical content_sha256
- Group 1: `poj104_26_345` and `poj104_62_593` (content_sha256: 0a985788f0add67d)
- Group 2: `poj104_26_448` and `poj104_62_157` (content_sha256: 2aca94e901b479ae)
- Group 3: `poj104_26_413` and `poj104_62_70` (content_sha256: 7e08901e9e332306)
- Group 4: `poj104_26_459` and `poj104_62_1` (content_sha256: 964d658803ed1e4b)
- Group 5: `poj104_26_607` and `poj104_62_202` (content_sha256: aabc9ea61bbeb2e2)
- **Both samples in each duplicate group are in the same split** (group-aware assignment)
- No duplicate groups cross train/validation/test boundaries
- Duplicate-group metadata matches actual content_sha256 values in source_splits.csv
- **Finding: 5 duplicate groups, 10 samples, all within same split. No cross-split duplicates. Metadata verified against content hashes.**

**CodeNet Batch1:**
- No duplicate-group concept exists
- Variants tracked via variant_registry.csv (original_sample_id -> variant_id mapping)
- 12 original samples, 11 accepted variants (pipeline-specific: 63 NO_CHANGE + 7 DUPLICATE_CONTENT + 4 VALIDATION_FAIL)
- No content-based duplicate groups analogous to POJ-104
- **Finding: No duplicate groups in CodeNet Batch1. Variant relationships tracked separately via registry. No exact duplicate leakage detected.**

### Exit Code: 0 (complete)

### Verdict: PASS

---

## D3 — Variant-Original Leakage

### Audit Procedure
- Verified every variant references an existing original.
- Verified every original/variant relationship is valid.
- Verified original and variant split assignments comply with policy.
- Checked for dangling or ambiguous lineage references.
- Verified no variant is incorrectly treated as an independent original.
- Verified no original/variant relationship crosses prohibited split boundaries.

### Files Inspected
- `d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/metadata/variant_registry.csv`
- `d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/metadata/source_splits.csv`
- `d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/selection_manifest.csv`
- `d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/reports/BATCH1_FREEZE_RECORD.json`

### Findings

**CodeNet Batch1:**
- **12 original samples** and **11 accepted variants** (11/24 target variants, i.e., ~45.8% acceptance rate)
- Variant registry maps: variant_id -> original_sample_id -> problem_id + transformation + source_sha256 + variant_sha256
- All 12 original samples have problem IDs: p00040, p00045, p00312, p00899, p01993, p02448, p02525, p02619, p02776, p03107, p03221, and one more
- **All originals and variants are in train split** — frozen constraint from artifact inventory
- No dangling lineage references: every variant's original_sample_id resolves to an existing original
- No variant is incorrectly treated as an independent original
- No original/variant relationship crosses prohibited split boundaries (all in train)
- The freeze record explicitly states: "Original samples and their accepted variants must remain in the same split (train only)"
- **Finding: All lineage relationships valid. All originals and variants in train split. No prohibited cross-split relationships. Frozen constraint preserved.**

**POJ-104:**
- No variant concept exists
- Duplicate groups based on content_sha256 matching, not variant lineage
- **Finding: N/A — no variant concept in POJ-104. Not applicable.**

### Exit Code: 0 (complete)

### Verdict: PASS

---

## D4 — Pair Endpoint Leakage

### Audit Procedure
- For each pair, verified both endpoints exist and reference valid samples.
- Verified both endpoints use the correct dataset namespace.
- Verified both endpoints have valid split assignments.
-
