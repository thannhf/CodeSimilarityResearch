# Selection Bias Report

## Sampling Method Bias

Positive pairs generated via original-variant pipeline (CodeNet Batch1).
Negative pairs generated via cross-problem sampling (CodeNet Batch1).

## Problem-Frequency Bias

Positive pairs per problem: {'p00040': 2, 'p00312': 1, 'p02525': 1, 'p01993': 1, 'p02619': 1, 'p03107': 1, 'p00899': 1, 'p02448': 1, 'p02776': 1, 'p03221': 1}\nNegative pairs per problem: {'p00312': 4, 'p02619': 5, 'p00899': 5, 'p02525': 1, 'p00040': 3, 'p00045': 2, 'p03221': 4, 'p03107': 3, 'p03103': 2, 'p02448': 1}\n\n## Language Bias

Positive pairs language distribution: {'C': 6, 'CPP': 5}\nNegative pairs language distribution: {'C': 18, 'CPP': 12}\n\n## Dataset Bias

All pairs are from CodeNet Batch1 (codenet dataset). No cross-dataset pairs.\n\n## Endpoint Reuse Bias

Positive pair unique endpoints: 21\nNegative pair unique endpoints: 22\n\n## Source Availability Bias

Selected endpoints in candidate pool: 22/23\n\n## Transformation-Type Bias

Positive pair transformation type distribution: {'whitespace': 4, 'comments': 6, 'formatting': 1}\n