import csv
import hashlib
import json
import os

base = r'd:/University/NCKH/fullstack/CodeSimilarityResearch/task_213/task_213c_output'

# 1. Read TRANSFORMATION_ATTEMPT_LOG.csv
print("=== TRANSFORMATION_ATTEMPT_LOG.csv ===")
with open(os.path.join(base, 'TRANSFORMATION_ATTEMPT_LOG.csv'), 'r') as f:
    reader = csv.reader(f)
    header = next(reader)
    print(f"Header: {header}")
    for row in reader:
        print(row)

# 2. Check original source files
print("\n=== Original Source Files ===")
data_dir = r'd:/University/NCKH/fullstack/CodeSimilarityResearch/data'
if os.path.exists(data_dir):
    for root, dirs, files in os.walk(data_dir):
        for f in sorted(files):
            path = os.path.join(root, f)
            try:
                data = open(path, 'rb').read()
                print(f'{path}: size={len(data)}, sha256={hashlib.sha256(data).hexdigest()[:16]}...')
            except Exception as e:
                print(f'{path}: error={e}')
else:
    print(f"Data dir not found: {data_dir}")

# 3. Check Codenet Batch1 inventory
print("\n=== CODENET_BATCH1_ARTIFACT_INVENTORY ===")
inv_path = r'd:/University/NCKH/fullstack/CodeSimilarityResearch/CODENET_BATCH1_ARTIFACT_INVENTORY.md'
if os.path.exists(inv_path):
    with open(inv_path, 'r') as f:
        content = f.read()
        # Print first 3000 chars
        print(content[:3000])