#!/usr/bin/env python
"""
Task 2.1.3E — Negative Pair Generation Implementation (Part 1)
Preflight, data loading, and negative candidate generation
"""

import os
import json
import csv
import hashlib
import random
from collections import defaultdict
from datetime import datetime

# Configuration
OUTPUT_DIR = "d:/University/NCKH/fullstack/CodeSimilarityResearch/task_213/task_213e_output"
SEED = 42
DATASET_POJ104 = "poj104"
DATASET_CODENET = "codenet"

# Ensure output directory exists
os.makedirs(OUTPUT_DIR, exist_ok=True)

print("=== Task 2.1.3E — Negative Pair Generation ===")

# Load CodeNet Batch1 metadata
print("Loading CodeNet Batch1 metadata...")

# Read negative pairs (existing)
negative_pairs_existing = []
with open("data/processed/codenet_variant_expansion/batch1/pairs/metadata/negative_pairs.csv", "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in reader:
        negative_pairs_existing.append(row)

print(f"  Existing negative pairs: {len(negative_pairs_existing)}")

# Read positive pairs (existing)
positive_pairs_existing = []
with open("data/processed/codenet_variant_expansion/batch1/pairs/metadata/positive_pairs.csv", "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in reader:
        positive_pairs_existing.append(row)

print(f"  Existing positive pairs: {len(positive_pairs_existing)}")
