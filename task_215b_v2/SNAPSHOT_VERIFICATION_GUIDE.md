# Snapshot Verification Guide - research-snapshot-2026.12.05-v1

## Purpose

This guide provides verification procedures for the frozen research snapshot `research-snapshot-2026.12.05-v1`. Verification confirms that frozen artifacts match their sources and that the snapshot integrity is maintained.

## 1. File Inventory Verification

Verify that all included artifacts exist in the frozen destination:

```bash
python -c "
import csv, os
manifest_path = 'task_215b_v2/FROZEN_ARTIFACT_MANIFEST.csv'
with open(manifest_path, 'r') as f:
    reader = csv.DictReader(f)
    rows = list(reader)
missing = [row['frozen_relative_path'] for row in rows if not os.path.exists(row['frozen_relative_path'])]
if missing:
    print('MISSING:', missing)
else:
    print('OK: All frozen artifacts present.')
classifications = {}
for row in rows:
    classifications[row['inclusion_classification']] = classifications.get(row['inclusion_classification'], 0) + 1
print(f'Classifications: {classifications}')
print(f'Total: {len(rows)}')
"
```

## 2. SHA256 Hash Verification

```bash
python -c "
import csv, hashlib, os
with open('task_215b_v2/FROZEN_HASH_VERIFICATION.csv', 'r') as f:
    reader = csv.DictReader(f)
    ok = mismatches = total = 0
    for row in reader:
        total += 1
        frozen_path = row['frozen_relative_path']
        if os.path.exists(frozen_path):
            actual = hashlib.sha256(open(frozen_path,'rb').read()).hexdigest()
            if actual == row['source_sha256'] and row['hash_match'] == 'TRUE':
                ok += 1
            else:
                mismatches += 1
                print(f'MISMATCH: {row[\"artifact_id\"]}')
print(f'{ok}/{total} OK, {mismatches} mismatches')
if mismatches == 0: print('All hashes verified!')
"
```

## 3. Manifest Validation

```bash
python -c "
import csv, os
with open('task_215b_v2/FROZEN_ARTIFACT_MANIFEST.csv', 'r') as f:
    reader = csv.DictReader(f)
    missing = sum(1 for row in reader if not os.path.exists(row['frozen_relative_path']))
print(f'{total-missing}/{total} manifest entries have existing files')
"
```

## 4. JSON and CSV Parseability

```bash
python -c "
import json, csv
json_files = ['task_215b_v2/DATASET_FREEZE_RECORD.json','task_215b_v2/ENVIRONMENT_METADATA.json','task_215b_v2/CONFIGURATION_METADATA.json']
for f in json_files:
    try:
        json.load(open(f)); print(f'OK: {f}')
    except Exception as e: print(f'FAIL: {f} - {e}')
csv_files = ['task_215b_v2/FROZEN_ARTIFACT_MANIFEST.csv','task_215b_v2/FROZEN_HASH_VERIFICATION.csv']
for f in csv_files:
    rows = len(csv.DictReader(open(f))); print(f'OK: {f} ({rows} rows)')
"
```

## 5. Inventory Digest Verification

```bash
python -c "
import hashlib, json, csv
records = []
with open('task_215b_v2/FROZEN_ARTIFACT_MANIFEST.csv', 'r') as f:
    for row in csv.DictReader(f): records.append(row)
records.sort(key=lambda r: r['artifact_id'])
canonical = json.dumps(records, sort_keys=True, separators=(',', ':'))
digest = hashlib.sha256(canonical.encode('utf-8')).hexdigest()
with open('task_215b_v2/SNAPSHOT_INVENTORY_DIGEST.txt', 'r') as f:
    stored = f.read().strip()
print(f'Computed: {digest}')
print(f'Stored:   {stored}')
print('Verified!' if digest == stored else 'MISMATCH!')
"
```

## 6. Production Release Status

```bash
python -c "
import json
with open('task_215b_v2/DATASET_FREEZE_RECORD.json', 'r') as f:
    r = json.load(f)
print(f'Production release: {r[\"production_release_status\"]}')
print(f'Snapshot status: {r[\"snapshot_status\"]}')
print('BLOCKED' if r['production_release_status'] == 'BLOCKED' and r['snapshot_status'] == 'FROZEN' else 'ERROR')
"
```