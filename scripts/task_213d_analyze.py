import os

# Read POSITIVE_PAIRS.csv
path = 'd:/University/NCKH/fullstack/CodeSimilarityResearch/task_213/task_213d_output/POSITIVE_PAIRS.csv'
with open(path) as f:
    lines = f.readlines()
print(f'Total lines in POSITIVE_PAIRS.csv: {len(lines)}')
for i, line in enumerate(lines):
    print(f'Line {i}: {line.rstrip()}')

# Read OUTPUT_INTEGRITY_MANIFEST.json
path2 = 'd:/University/NCKH/fullstack/CodeSimilarityResearch/task_213/task_213d_output/OUTPUT_INTEGRITY_MANIFEST.json'
with open(path2) as f:
    content = f.read()
print('\n\nOUTPUT_INTEGRITY_MANIFEST.json:')
print(content)

# Read POSITIVE_PAIR_DISTRIBUTION.json
path3 = 'd:/University/NCKH/fullstack/CodeSimilarityResearch/task_213/task_213d_output/POSITIVE_PAIR_DISTRIBUTION.json'
with open(path3) as f:
    content3 = f.read()
print('\n\nPOSITIVE_PAIR_DISTRIBUTION.json:')
print(content3)