import csv, json, hashlib
from pathlib import Path

for run_name in ['run_1']:
    run_dir = Path(f'task_213/task_213c_recovery/regenerated_output/{run_name}')
    
    print(f"=== {run_name} ===")
    
    # Read manifest
    with open(run_dir / 'VARIANT_MANIFEST.csv') as f:
        manifest = list(csv.DictReader(f))
    print(f'Manifest entries: {len(manifest)}')
    for row in manifest:
        print(f'  {row["variant_id"]} | {row["original_sample_id"]} | {row["transformation_name"]} | {row["language"]} | sha256={row["variant_sha256"][:16]}...')
    
    # Read distribution
    with open(run_dir / 'TRANSFORMATION_DISTRIBUTION.json') as f:
        dist = json.load(f)
    print(f'\nDistribution: accepted={dist["accepted_count"]}, rejected={dist["rejected_count"]}, total={dist["total_attempts"]}')
    print(f'  Accepted by type: {dist["accepted_by_transformation_type"]}')
    
    # Check variant files
    print(f'\nVariant files:')
    for p in sorted(run_dir.rglob('*')):
        if p.is_file() and p.suffix in ['.c', '.cpp']:
            data = p.read_bytes()
            print(f'  {p} | {len(data)} bytes | sha256={hashlib.sha256(data).hexdigest()[:16]}...')
    
    # Check attempt log
    with open(run_dir / 'TRANSFORMATION_ATTEMPT_LOG.csv') as f:
        attempts = list(csv.DictReader(f))
    accepted_attempts = [a for a in attempts if a['status'] == 'ACCEPTED']
    rejected_attempts = [a for a in attempts if a['status'] == 'REJECTED']
    print(f'\nAttempts: {len(attempts)} total, {len(accepted_attempts)} accepted, {len(rejected_attempts)} rejected')
    
    # Show rejection reasons
    from collections import Counter
    reasons = Counter(a['rejection_reason'] for a in rejected_attempts)
    print(f'  Rejection reasons: {dict(reasons)}')
    
    print()
