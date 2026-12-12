import csv, json
from pathlib import Path

for run_name in ['run_1', 'run_2']:
    run_dir = Path(f'task_213/task_213c_recovery/regenerated_output/{run_name}')
    print(f'=== {run_name} ===')
    
    # Manifest
    with open(run_dir / 'VARIANT_MANIFEST.csv') as f:
        manifest = list(csv.DictReader(f))
    print(f'Manifest entries: {len(manifest)}')
    for row in manifest:
        print(f'  {row["variant_id"]} | rel_path={row["relative_path"]} | status={row["status"]}')
        # Check file exists
        p = run_dir / row['relative_path']
        if p.exists():
            data = p.read_bytes()
            print(f'    File exists: {len(data)} bytes')
        else:
            print(f'    File MISSING')
    
    # Attempt log
    with open(run_dir / 'TRANSFORMATION_ATTEMPT_LOG.csv') as f:
        attempts = list(csv.DictReader(f))
    accepted = [a for a in attempts if a['status'] == 'ACCEPTED']
    print(f'Attempts: {len(attempts)} total, {len(accepted)} accepted')
    if accepted:
        for a in accepted:
            print(f'  accepted {a["variant_id"]} output_path={a["output_path"]}')
    
    print()