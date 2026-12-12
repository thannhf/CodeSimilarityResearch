import csv
with open('d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_corrective_pilot6/metadata/variant_registry.csv') as f:
    reader = csv.DictReader(f)
    count = 0
    target_ids = ['codenet_s551934034_v002', 'codenet_s295472243_v001', 'codenet_s757445145_v001']
    target_set = set(target_ids)
    rows = []
    for row in reader:
        count += 1
        rows.append(row)
    print(f'Total variants: {count}')
    for row in rows:
        vid = row.get('variant_id', '')
        if vid in target_set:
            print(f'FOUND: {row}')