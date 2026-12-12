import csv
import hashlib
import json
import os

base = r'd:/University/NCKH/fullstack/CodeSimilarityResearch/task_213/task_213c_output'

# 1. Read VARIANT_MANIFEST.csv
print("=== VARIANT_MANIFEST.csv ===")
with open(os.path.join(base, 'VARIANT_MANIFEST.csv'), 'r') as f:
    reader = csv.reader(f)
    header = next(reader)
    print(f"Header: {header}")
    for row in reader:
        print(row)

# 2. Read VARIANT_LINEAGE_AUDIT.csv
print("\n=== VARIANT_LINEAGE_AUDIT.csv ===")
with open(os.path.join(base, 'VARIANT_LINEAGE_AUDIT.csv'), 'r') as f:
    reader = csv.reader(f)
    header = next(reader)
    print(f"Header: {header}")
    for row in reader:
        print(row)

# 3. Read UNCHANGED_VARIANT_AUDIT.csv
print("\n=== UNCHANGED_VARIANT_AUDIT.csv ===")
with open(os.path.join(base, 'UNCHANGED_VARIANT_AUDIT.csv'), 'r') as f:
    reader = csv.reader(f)
    header = next(reader)
    print(f"Header: {header}")
    for row in reader:
        print(row)

# 4. Read DUPLICATE_VARIANT_AUDIT.csv
print("\n=== DUPLICATE_VARIANT_AUDIT.csv ===")
with open(os.path.join(base, 'DUPLICATE_VARIANT_AUDIT.csv'), 'r') as f:
    reader = csv.reader(f)
    header = next(reader)
    print(f"Header: {header}")
    for row in reader:
        print(row)

# 5. Read OUTPUT_INTEGRITY_MANIFEST.json
print("\n=== OUTPUT_INTEGRITY_MANIFEST.json ===")
with open(os.path.join(base, 'OUTPUT_INTEGRITY_MANIFEST.json'), 'r') as f:
    data = json.load(f)
    print(json.dumps(data, indent=2))

# 6. Read TRANSFORMATION_ATTEMPT_LOG.csv
print("\n=== TRANSFORMATION_ATTEMPT_LOG.csv ===")
with open(os.path.join(base, 'TRANSFORMATION_ATTEMPT_LOG.csv'), 'r') as f:
    reader = csv.reader(f)
    header = next(reader)
    print(f"Header: {header}")
    for row in reader:
        print(row)

# 7. Read TRANSFORMATION_DISTRIBUTION.json
print("\n=== TRANSFORMATION_DISTRIBUTION.json ===")
with open(os.path.join(base, 'TRANSFORMATION_DISTRIBUTION.json'), 'r') as f:
    data = json.load(f)
    print(json.dumps(data, indent=2))

# 8. Check VARIANT_GENERATION_CONFIG.json
print("\n=== VARIANT_GENERATION_CONFIG.json ===")
with open(os.path.join(base, 'VARIANT_GENERATION_CONFIG.json'), 'r') as f:
    data = json.load(f)
    print(json.dumps(data, indent=2))

# 9. Read PREFLIGHT_REPORT.md
print("\n=== PREFLIGHT_REPORT.md ===")
with open(os.path.join(base, 'PREFLIGHT_REPORT.md'), 'r') as f:
    print(f.read())