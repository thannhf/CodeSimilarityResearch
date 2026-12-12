import csv, json, hashlib
from pathlib import Path

ROOT = Path('task_213/task_213c_recovery/regenerated_output')

def load_manifest(run_dir):
    with open(run_dir / 'VARIANT_MANIFEST.csv') as f:
        return list(csv.DictReader(f))

def load_attempts(run_dir):
    with open(run_dir / 'TRANSFORMATION_ATTEMPT_LOG.csv') as f:
        return list(csv.DictReader(f))

def load_distribution(run_dir):
    with open(run_dir / 'TRANSFORMATION_DISTRIBUTION.json') as f:
        return json.load(f)

def sha256_file(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

run1 = ROOT / 'run_1'
run2 = ROOT / 'run_2'

discrepancies = []

# Compare manifests
m1 = load_manifest(run1)
m2 = load_manifest(run2)

if len(m1) != len(m2):
    discrepancies.append(f"Manifest count: {len(m1)} vs {len(m2)}")

m1_by_id = {r['variant_id']: r for r in m1}
m2_by_id = {r['variant_id']: r for r in m2}

if set(m1_by_id.keys()) != set(m2_by_id.keys()):
    discrepancies.append(f"Manifest variant IDs differ: {set(m1_by_id.keys()) ^ set(m2_by_id.keys())}")

for vid in m1_by_id:
    if vid in m2_by_id:
        r1 = m1_by_id[vid]
        r2 = m2_by_id[vid]
        for key in ['original_sample_id', 'dataset', 'problem_id', 'language', 'split', 'transformation_name', 'seed', 'source_sha256', 'variant_sha256', 'relative_path', 'status']:
            if r1[key] != r2[key]:
                discrepancies.append(f"Manifest {vid}.{key}: {r1[key]} vs {r2[key]}")

# Compare attempt logs
a1 = load_attempts(run1)
a2 = load_attempts(run2)

if len(a1) != len(a2):
    discrepancies.append(f"Attempt count: {len(a1)} vs {len(a2)}")

a1_by_id = {r['attempt_id']: r for r in a1}
a2_by_id = {r['attempt_id']: r for r in a2}

if set(a1_by_id.keys()) != set(a2_by_id.keys()):
    discrepancies.append(f"Attempt IDs differ: {set(a1_by_id.keys()) ^ set(a2_by_id.keys())}")

for aid in a1_by_id:
    if aid in a2_by_id:
        r1 = a1_by_id[aid]
        r2 = a2_by_id[aid]
        for key in ['original_sample_id', 'variant_id', 'dataset', 'problem_id', 'language', 'split', 'transformation_type', 'seed', 'status', 'rejection_reason', 'output_path', 'output_sha256', 'source_sha256']:
            if r1[key] != r2[key]:
                discrepancies.append(f"Attempt {aid}.{key}: {r1[key]} vs {r2[key]}")

# Compare distributions
d1 = load_distribution(run1)
d2 = load_distribution(run2)
if d1 != d2:
    discrepancies.append(f"Distribution differs: {d1} vs {d2}")

# Compare variant files
for vid in m1_by_id:
    r1 = m1_by_id[vid]
    r2 = m2_by_id[vid]
    p1 = run1 / r1['relative_path']
    p2 = run2 / r2['relative_path']
    
    if not p1.exists():
        discrepancies.append(f"Run 1 variant file missing: {p1}")
        continue
    if not p2.exists():
        discrepancies.append(f"Run 2 variant file missing: {p2}")
        continue
    
    h1 = sha256_file(p1)
    h2 = sha256_file(p2)
    if h1 != h2:
        discrepancies.append(f"Variant file {vid} hash differs: {h1} vs {h2}")
    
    if p1.read_bytes() != p2.read_bytes():
        discrepancies.append(f"Variant file {vid} bytes differ")

# Compare integrity manifests
with open(run1 / 'OUTPUT_INTEGRITY_MANIFEST.json') as f:
    i1 = json.load(f)
with open(run2 / 'OUTPUT_INTEGRITY_MANIFEST.json') as f:
    i2 = json.load(f)

if i1['files'].keys() != i2['files'].keys():
    discrepancies.append(f"Integrity manifest file keys differ")
else:
    for key in i1['files']:
        if key in i2['files']:
            f1 = i1['files'][key]
            f2 = i2['files'][key]
            if f1['sha256'] != f2['sha256']:
                discrepancies.append(f"Integrity {key} hash differs: {f1['sha256']} vs {f2['sha256']}")
            if f1['size_bytes'] != f2['size_bytes']:
                discrepancies.append(f"Integrity {key} size differs: {f1['size_bytes']} vs {f2['size_bytes']}")

print(f"Discrepancies: {len(discrepancies)}")
if discrepancies:
    for d in discrepancies:
        print(f"  - {d}")
else:
    print("  RUNS MATCH - Fully reproducible!")

print(f"\nRun 1: {run1}")
print(f"Run 2: {run2}")
print(f"Manifest entries: {len(m1)}")
print(f"Attempts: {len(a1)}")
print(f"Accepted: {len([a for a in a1 if a['status'] == 'ACCEPTED'])}")