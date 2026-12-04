# Dataset Methodology - Task 2.1.4E

## Overview
This document describes the methodology used to assemble, transform, and verify the code similarity dataset version 1.0.0. All source data is frozen from prior task outputs (2.1.3D, 2.1.3E partially skipped, 2.1.3F PARTIAL, 2.1.3G PARTIAL, 2.1.4A-D PARTIAL).

## Source Datasets

### POJ-104
- **Origin**: Frozen metadata from `data/processed/poj104/metadata/`
- **Samples**: 52000 samples, language label `cpp`
- **Sample ID format**: `poj104_{problem_id}_{sample_num}`
- **Export**: Preserved exactly; `exported_sample_id` = `source_sample_id`
- **Pair annotations**: Positive and negative pairs assembled in Task 2.1.4A

### CodeNet Batch1
- **Origin**: Frozen from `BATCH1_FREEZE_RECORD.json` (v1.0 + phase 2.0.8)
- **Originals**: 12 samples across languages C and CPP
- **Variants**: 11 variant expansions from originals
- **Sample ID format**: `codenet_s{number}` or `codenet_s{number}_v{XXX}`
- **Positive pair endpoints**: 22 verified pairs
- **Negative pair endpoints**: 60 cross-problem samples (Task 2.1.3E audit skipped)

## Assembly Pipeline

### Task 2.1.4A - Sample Assembly
- Read frozen POJ-104 metadata (`samples.csv`)
- Read frozen CodeNet originals and variants
- Assemble `ASSEMBLED_SAMPLES.csv` (52000 POJ-104 + 23 CodeNet)
- Assemble `ASSEMBLED_VARIANTS.csv` (11 CodeNet variants)
- Generate `FINAL_PAIR_TABLE.csv` (82 pairs: 22 positive + 60 negative)

### Task 2.1.4B - Split Assignment
- Assign each sample to train/test/validation splits
- Ensure no sample appears in multiple splits
- Generate `SPLIT_METADATA.json` with split counts per dataset
- Generate `SPLIT_VALIDATION.csv` for leakage audit

### Task 2.1.4C - Consistency Check
- Cross-artifact consistency validation between pair table, variant manifest, and split metadata
- Duplicate group detection and namespace qualification
- Generate `CROSS_ARTIFACT_CONSISTENCY.json`

### Task 2.1.4D - Statistics & Reporting
- Compute transformation statistics (whitespace, formatting, comments)
- Generate language statistics, pair statistics, problem statistics
- Generate reproduction audit report
- Final task reports for 2.1.4A through 2.1.4D

## Transformation Classification Rules

Each file record is classified by the dominant transformation type affecting it, based on comparison between source and exported content:

1. **Whitespace**: Indentation changes (tabs → spaces), trailing whitespace normalization
   - Count: 3 records affected
   - Normalization: tabs replaced with 4-space indent unit

2. **Formatting**: Trailing whitespace strip, content line reformatting
   - Count: 1 record affected (discrepancy with historical reference of 2)
   - Action: trailing whitespace removed, structural code preserved

3. **Comments**: C++ comment removal or insertion (`//`, `/* */`)
   - Count: 6 records affected
   - Strategy: conservative comment preservation; skipped if line splicing detected

## Split Policy

- **Train**: 80% of samples, used for model training
- **Test**: 10% of samples, used for model evaluation
- **Validation**: 10% of samples, used for hyperparameter tuning
- **Assignment**: Deterministic hash-based split assignment per sample_id
- **Leakage Prevention**: No sample_id appears in more than one split; positive/negative pair endpoints respect split boundaries

## Known Methodology Changes from Prior Tasks

- **Task 2.1.3E**: Independent audit skipped; negative pair provenance remains PROVENANCE_UNRESOLVED
- **Dataset collision correction**: 12 CodeNet samples previously mislabeled as `poj104`; corrected via CROSS_DATASET_COLLISION_INVESTIGATION.md policy
- **Variant expansion**: 11 CodeNet originals expanded to 11 variants; 3 accepted-attempt records unverifiable
- **Duplicate group methodology**: content_sha256-based; cross-dataset groups require namespace qualification