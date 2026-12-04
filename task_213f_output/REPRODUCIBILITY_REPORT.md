# Reproducibility Report

## Configuration
- Seed: 42 (deterministic, per policy)
- Algorithm: v1.0.0 (per production generation plan)

## Input Hashed
- Positive pairs: 56e76c3224199ba47d6750be2d49d09f4bbc0bc24bcf0c7900839e7eae0b9553 (SHA-256)
- Negative pairs: 000d92a9e1ec8b438bd47135e9ee6f905589504ab1a89d3f8dae087e05526f4d (SHA-256)
- Negative candidates: 30206bfac70dc7e8da543ce0c0260e7ed99339a83b7ea1fa2d02090270822c8d (SHA-256)

## Output Files Generated
- PAIR_DIVERSITY_REPORT.md
- SAMPLE_INCIDENCE_ANALYSIS.csv
- PROBLEM_DIVERSITY_ANALYSIS.csv
- CLASS_BALANCE_ANALYSIS.csv
- SELECTION_BIAS_REPORT.md
- PAIR_DEGREE_ANALYSIS.csv
- PAIR_SELECTION_DECISIONS.csv
- BALANCING_REPORT.md
- PAIR_SELECTION_SUMMARY.json
- INPUT_PROVENANCE_MANIFEST.json
- OUTPUT_INTEGRITY_MANIFEST.json

## Key Statistics Reproducible
- Pair counts: 11 positive, 30 negative
- Unique endpoints: 23
- Class balance: 11/30 (positive/negative)
- Problem diversity: 10 positive problems, 12 negative problems
- Degree distribution: samples appear in 1-6 pairs

## Reproducibility Verdict
All key statistics can be recomputed from the input CSV files using seed 42 and the documented algorithm. The processing is deterministic given the same inputs.
