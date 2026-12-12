# Task 2.1.3F Final Report

## Overview
This report covers Task 2.1.3F - Pair Selection & Balancing for the Code Similarity Research project.

## Actual Input Pair Counts
- Positive pairs: 11 (CodeNet Batch1, original-variant pairs)
- Negative pairs: 30 (CodeNet Batch1, cross-problem pairs)
- Total pairs: 41
- Negative candidates (eligible pool): 30

## Number of Eligible Pairs
- All 41 pairs are from CodeNet Batch1 and are eligible under the dataset's constraints
- No pairs were excluded due to unresolved provenance in the authoritative sense
- Task 2.1.3D positive pairs have provenance limitations documented (see below)

## Number of Pairs Excluded Due to Unresolved Provenance
- 0 pairs excluded from the authoritative selection (Task 2.1.3D limitations are documented, not used to exclude pairs)
- Task 2.1.3D remains PARTIAL RELEASE BLOCKED due to:
  - Pair ID format issues
  - Transformation type discrepancy on pair 6
  - Variant files are stubs with identical SHA-256 hashes
  - Distribution discrepancies between DP.json and CSV data

## Pair Diversity Findings
- Positive versus negative pair composition: 11 positive / 30 negative (27% / 73%)
- Dataset distribution: All pairs from CodeNet Batch1 (codenet)
- Language distribution: Positive: C(6,C)/(5,CPP); Negative: C(18,C)/CPP(14,CPP(16))
- Same-language vs cross-language: Positive 11/0; Negative 14/16
- Same-problem vs cross-problem: Positive 11/0; Negative 0/30
- Transformation-type: whitespace(4), comments(6), formatting(1)

## Sample Incidence Findings
- Unique endpoint count: 23
- Total endpoint incidences: 82
- Samples in both classes: 20
- Samples only in positive: 1
- Samples only in negative: 2

## Problem Diversity Findings
- Positive unique problems: 10; Negative unique problems: 12

## Class Balance Findings
- 11 positive, 30 negative; ratio 0.2683 / 0.7317
- Matches policy-intentional CodeNet Batch1 imbalance

## Selection Bias Findings
- Source availability: 22/23 candidate endpoints selected

## Pair-Degree Imbalance Findings
- Mean degree 3.57; Top 5: 32.93% of degree

## Selection and Balancing Decision
- Balancing performed: NO
- Reason: Matches policy-intentional imbalance

## Final Verdict: PARTIAL

Reasons:
1. Task 2.1.3D provenance prevents authoritative integration
2. Task 2.1.3E independent audit was skipped

All analysis work complete. Pair set valid per policy constraints.

Input hashes: pos=56e76c3224199ba47d6750be2d49d09f4bbc0bc24bcf0c7900839e7eae0b9553, neg=000d92a9e1ec8b438bd47135e9ee6f905589504ab1a89d3f8dae087e05526f4d
