import csv
import os

attempt_paths = [
    'd:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/reports/variant_attempts.csv',
    'd:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_corrective_pilot6/reports/variant_attempts.csv',
    'd:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_pilot6/reports/variant_attempts.csv',
]

target_ids = ['codenet_s551934034_v002', 'codenet_s295472243_v001', 'codenet_s757445145_v001']
target_set = set(target_ids)

for path in attempt_paths:
    print(f"\n=== Reading: {path} ===")
    with open(path) as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames
        print(f"Headers: {headers}")
        for row in reader:
            vid = row.get('variant_id', '')
            if vid in target_set:
                print(f"FOUND: {row}")
            if vid.startswith('codenet_s00'):
                # print first few for context
                pass