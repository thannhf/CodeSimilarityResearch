import csv
import json

# Check pair ID uniqueness
with open('d:/University/NCKH/fullstack/CodeSimilarityResearch/task_213/task_213d_output/POSITIVE_PAIRS.csv') as f:
    reader = csv.DictReader(f)
    rows = list(reader)
    pair_ids = [row['pair_id'] for row in rows]
    print(f'Total pairs: {len(rows)}')
    print(f'Unique pair IDs: {len(set(pair_ids))}')
    print(f'All pair IDs unique: {len(set(pair_ids)) == len(pair_ids)}')

# Check that all 11 pairs reference accepted variants
accepted_variants = [
    'codenet_s551934034_v001', 'codenet_s551934034_v002',
    'codenet_s080797756_v001', 'codenet_s351133600_v001',
    'codenet_s438444104_v001', 'codenet_s295472243_v001',
    'codenet_s771659151_v001', 'codenet_s350804296_v001',
    'codenet_s970192396_v001', 'codenet_s966660853_v001',
    'codenet_s757445145_v001'
]
pair_variants = [row['sample_b_id'] for row in rows]
print(f'\nAccepted variants count: {len(accepted_variants)}')
print(f'Pair variants: {pair_variants}')
print(f'All variants accepted: {all(v in accepted_variants for v in pair_variants)}')
print(f'All 11 variants covered: {len(set(pair_variants)) == 11}')

# Check transformation type correctness
print('\n=== Transformation Type Checks ===')
for row in rows:
    vid = row['sample_b_id']
    tt = row['transformation_type']
    if vid == 'codenet_s551934034_v002':
        print(f'  {vid}: {tt} - {\"OK\" if tt == \"comments\" else \"WRONG\"}')\n    elif vid == 'codenet_s295472243_v001':
        print(f'  {vid}: {tt} - {\"OK\" if tt == \"formatting\" else \"DIFFERENT\"}')\n    elif vid == 'codenet_s757445145_v001':
        print(f'  {vid}: {tt} - {\"OK\" if tt == \"comments\" else \"WRONG\"}')