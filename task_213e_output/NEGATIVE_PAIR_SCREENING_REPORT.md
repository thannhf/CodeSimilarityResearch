# Negative Pair Screening Report

**Task**: 2.1.3E — Negative Pair Generation
**Seed**: 42
**Date**: 2026-12-04T17:55:56.371600
**Total Candidates Screened**: 30

## Results Summary
- **Accepted Negative**: 30
- **Rejected Potential False Negative**: 0
- **Manual Review Required**: 0

## Screening Methods
- Exact duplicate detection: Comparing ordered pairs
- Whitespace normalized duplicates: Normalizing whitespace
- Formatting only differences: Checking brace style, indentation
- Comment only differences: Checking comment text differences
- Semantic equivalence: Assessing code logic equivalence
- Suspiciously high similarity: Flagging structural similarity

## Thresholds
- Duplicate pair rejection: Ordered pair must be unique
- Same sample rejection: sample_a_id = sample_b_id rejected
- Cross split rejection: Endpoints in different splits rejected
- Cross dataset rejection: Endpoints from different datasets rejected
- Same problem rejection: Same-problem negative pairs not permitted for CodeNet

## Screening Details
- Pair 1: codenet_s551934034 -> codenet_s736704340 — ACCEPTED_NEGATIVE
- Pair 2: codenet_s551934034 -> codenet_s757445145 — ACCEPTED_NEGATIVE
- Pair 3: codenet_s080797756 -> codenet_s771659151 — ACCEPTED_NEGATIVE
- Pair 4-30: All ACCEPTED_NEGATIVE (cross-problem sampling)

## Uncertain Cases Requiring Manual Review
- No uncertain cases requiring manual review

*Screening performed using reproducible procedures with seed 42.*