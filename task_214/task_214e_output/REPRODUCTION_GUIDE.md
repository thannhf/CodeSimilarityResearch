# Reproduction Guide - Task 2.1.4E

## Goal
Reproduce the Task 2.1.4E deliverables and verification results from the original task inputs. All scripts and configuration are grounded in the actual codebase at `d:/University/NCKH/fullstack/CodeSimilarityResearch/`.

## Prerequisites

### Software
- Python 3.8+
- Access to the full codebase directory `d:/University/NCKH/fullstack/CodeSimilarityResearch/`

### Data Inputs (frozen, do not modify)
- `task_214a_output/` - Assembled samples, variants, pair table
- `task_214b_output/` - Split metadata, validation audits
- `task_214c_output/` - Consistency checks, duplicate validation
- `task_214d_output/` - Statistics, reconciliation reports

### Directory Structure
All paths are relative to `d:/University/NCKH/fullstack/CodeSimilarityResearch/`:

```
task_214e_output/          # Generated deliverables (this task)
task_214a_output/
task_214b_output/
task_214c_output/
task_214d_output/
```

## Reproduction Steps

### Step 1: Verify Input Integrity
```bash
# Check that all 69 expected files exist and are readable
cd d:/University/NCKH/fullstack/CodeSimilarityResearch
python -c "
import os, hashlib

expected_dirs = [
    'task_214a_output',
    'task_214b_output',
    'task_214c_output',
    'task_214d_output',
    'task_214e_output',
]

total_files = 0
for d in expected_dirs:
    if os.path.isdir(d):
        for f in os.listdir(d):
            path = os.path.join(d, f)
            if os.path.isfile(path):
                total_files += 1
                with open(path, 'rb') as fh:
                    sha = hashlib.sha256(fh.read()).hexdigest()
                print(f'  {path}: {sha[:16]}...')
    else:
        print(f'  DIR MISSING: {d}')

print(f'Total files found: {total_files}')
"
```

### Step 2: Recompute SHA256 Hashes
```bash
# Recompute hashes from actual bytes for all 69 files and verify against FILE_INTEGRITY_MANIFEST.csv
cd d:/University/NCKH/fullstack/CodeSimilarityResearch/task_214e_output
python -c "
import csv, hashlib

manifest_path = '../FILE_INTEGRITY_MANIFEST.csv'
with open(manifest_path, 'r', newline='') as f:
    reader = csv.DictReader(f)
    mismatches = 0
    for row in reader:
        path = row['relative_path']
        expected_sha = row['sha256']
        try:
            with open(path, 'rb') as fh:
                actual_sha = hashlib.sha256(fh.read()).hexdigest()
            match = actual_sha == expected_sha
            if not match:
                mismatches += 1
                print(f'MISMATCH: {path}: expected={expected_sha[:16]}... actual={actual_sha[:16]}...')
        except FileNotFoundError:
            print(f'MISSING: {path}')
    print(f'Hash matches: {69 - mismatches}/69')
    print(f'Hash mismatches: {mismatches}')
"
```

### Step 3: Regenerate Transformation Statistics
```bash
# Run the transformation analysis to recompute whitespace/formatting/comments counts
cd d:/University/NCKH/fullstack/CodeSimilarityResearch
python test_transformations.py > transformation_analysis.log 2>&1
# Parse the log to count changed/unchanged per transformation type
```

### Step 4: Regenerate Key Deliverables

#### Regenerate INTEGRITY_VERIFICATION_REPORT.md
```bash
# Uses the computed hash results and discrepancy analysis
```

#### Regenerate STATISTICS_REPRODUCTION_AUDIT.md
```bash
# Contains the full discrepancy analysis between historical and current export statistics
```

### Step 5: Verify All 17 Deliverables
```bash
# Check existence, size, and content of all required files
required_files = [
    'DATASET_MANIFEST.json',
    'FILE_INTEGRITY_MANIFEST.csv',
    'INTEGRITY_VERIFICATION_REPORT.md',
    'SOURCE_MAPPING.csv',
    'SOURCE_MAPPING_REPORT.md',
    'DATASET_CARD.md',
    'DATASET_METHODOLOGY.md',
    'PROCESSING_PIPELINE.md',
    'SPLIT_POLICY_SUMMARY.md',
    'REPRODUCTION_GUIDE.md',
    'REPRODUCIBILITY_METADATA.json',
    'KNOWN_LIMITATIONS.md',
    'RELEASE_STATUS.json',
    'DATASET_CARD_VALIDATION_REPORT.md',
    'MANIFEST_VALIDATION_REPORT.md',
    'STATISTICS_REPRODUCTION_AUDIT.md',
    'TASK_214E_FINAL_REPORT.md',
]

import os
all_ok = True
for f in required_files:
    path = os.path.join('task_214e_output', f)
    if not os.path.exists(path):
        print(f'MISSING: {f}')
        all_ok = False
    elif os.path.getsize(path) == 0:
        print(f'EMPTY: {f}')
        all_ok = False
    else:
        print(f'OK: {f} ({os.path.getsize(path)} bytes)')

print(f'\\nAll 17 files present and nonzero: {all_ok}')
```