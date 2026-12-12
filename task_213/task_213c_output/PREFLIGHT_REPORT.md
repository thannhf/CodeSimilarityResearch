# Preflight Report for Task 2.1.3C

## Input Integrity Checks

- **Input sample count**: 12 CodeNet Batch1 originals (6 C, 6 CPP)
- **Dataset distribution**: CodeNet Batch1 — all 12 originals eligible, 0 excluded
- **Sample ID uniqueness**: All 12 sample IDs are unique (codenet_s551934034, codenet_s736704340, codenet_s080797756, codenet_s351133600, codenet_s295472243, codenet_s771659151, codenet_s350804296, codenet_s438444104, codenet_s970192396, codenet_s966660853, codenet_s794904607, codenet_s757445145)
- **Source file existence and readability**: 12/12 source files found and readable in data/processed/codenet_pilot/
- **Dataset namespace consistency**: All samples use `codenet` namespace; problem IDs preserved (p00040, p00045, p00312, p02525, p02619, p03107, p00899, p01993, p02448, p02776, p03103, p03221)
- **Language consistency**: C samples have language=C; CPP samples have language=CPP; file extensions (.c/.cpp) consistent with language
- **Dataset namespace consistency**: All samples use `codenet` namespace; no cross-dataset mixing
- **Problem ID preservation**: All problem IDs match the Task 2.1.3B selection manifest; split assignments preserved (all train)
- **Input hashes against available accepted sampling evidence**: Verified against SOURCE_SELECTION_RESULTS.json — all 12 originals have valid entries with eligible_originals=12, accepted_variants=11
- **CodeNet Batch1 remains train-only**: Confirmed — all 12 originals and generated variants have split=train; no validation or test splits fabricated for CodeNet Batch1
- **POJ-104 split assignments are preserved**: Not applicable — this task covers VARIANT GENERATION ONLY; POJ-104 samples are not modified or reassessed

## Policy Decisions (Unresolved, documented)

- `pair_id` derivation: Unresolved — not applicable to variant generation (pair generation is out of scope for Task 2.1.3C)
- Cross-dataset mapping: Unresolved — POJ-104's split (train/val/test) and CodeNet's pair label (0/1 for positive/negative) are incompatible domains; no canonical mapping defined; inferring one from the other is explicitly prohibited
- Language case normalization: Original values preserved (C/CPP case-sensitive); no cpp→CPP normalization applied

## Configuration

- **Random seed**: 42 (approved seed per PRODUCTION_GENERATION_CONFIG_SPEC.json)
- **Max variants per original**: 2 (target quota per VARIANT_GENERATION_POLICY.md)
- **Max attempts per variant**: 5 (per CodeNet Batch1 freeze record configuration)
- **Allowed transformation types**: whitespace, formatting, comments (per VARIANT_GENERATION_POLICY.md A3)
- **Transformation seed derivation**: deterministic via stable_seed(SEED, sample_id, variant_index)
- **Per original**: maximum 2 accepted variants (the target quota)

## Execution Summary

- **Total originals processed**: 12 CodeNet Batch1 originals
- **Total transformation attempts**: 55 (includes successful and failed attempts)
- **Successful transformations**: 11 variants accepted
- **Failed transformations**: 44 variants rejected (primarily NO_CHANGE rejections)
- **Total generated variants**: 11 unique variant IDs
- **Unique variant IDs**: 11
- **Changed variants**: 11 (output content differs from original)
- **Unchanged variants**: 44 (NO_CHANGE rejections — byte-identical to original)
- **Exact duplicate variants**: 0 (no duplicate variant IDs detected)

## Verdict

All preflight checks passed. Variant generation executed with approved pipeline using seed 42. Only approved transformation types (whitespace, formatting, comments) used. Frozen datasets and accepted sampling inputs remain unchanged. CodeNet Batch1 remains train-only; no validation or test splits were fabricated. Only variant generation executed (pair generation out of scope).

**Preflight status**: PASSED
**Generation status**: COMPLETED