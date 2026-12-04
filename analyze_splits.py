import csv
from collections import defaultdict

with open('d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/poj104/metadata/source_splits.csv', 'r', encoding='utf-8-sig') as f:
    reader = csv.DictReader(f)
    problem_splits = defaultdict(Counter)
    split_problems = defaultdict(set)
    problem_counts = defaultdict(int)
    
    for row in reader:
        pid = row['problem_id']
        sp = row['split']
        problem_splits[pid][sp] += 1
        split_problems[sp].add(pid)
        problem_counts[pid] += 1

print(f'Total samples: {sum(problem_counts.values())}')
print(f'Unique problems: {len(problem_counts)}')
print(f'Split problems count: { {k: len(v) for k, v in split_problems.items()} }')
print(f'Per problem split distribution (first 5):')
for pid in sorted(problem_counts.keys())[:5]:
    print(f'  Problem {pid}: {dict(problem_splits[pid])}')
print(f'...')
for pid in sorted(problem_counts.keys())[-3:]:
    print(f'  Problem {pid}: {dict(problem_splits[pid])}')

# Calculate split sample counts
split_counts = {}
for sp in ['train', 'validation', 'test']:
    split_counts[sp] = sum(1 for row in reader if row['split'] == sp)

print(f'\\nSplit sample counts: {split_counts}')
print(f'train + validation + test = {split_counts[\"train\"] + split_counts[\"validation\"] + split_counts[\"test\"]}')
print(f'Total rows: 52000')