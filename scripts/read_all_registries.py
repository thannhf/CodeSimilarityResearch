import csv
import os

registry_paths = [
    'd:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_corrective_pilot6/metadata/variant_registry.csv',
    'd:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/metadata/variant_registry.csv',
    'd:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_pilot6/metadata/variant_registry.csv',
]

target_ids = ['codenet_s551934034_v002', 'codenet_s295472243_v001', 'codenet_s757445145_v001']
target_set = set(target_ids)

for path in registry_paths:
    print(f"\n=== Reading: {path} ===")
    with open(path) as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames
        print(f"Headers: {headers}")
        for row in reader:
            vid = row.get('variant_id', '')
            if vid in target_set:
                print(f"FOUND: {row}")
            # Also print first few rows for context
            if row.get('variant_id', '').startswith('codenet_s00'):
                print(f"  sample: {row}")