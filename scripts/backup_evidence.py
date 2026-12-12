import shutil
import os

src_dir = 'd:/University/NCKH/fullstack/CodeSimilarityResearch/task_213/task_213d_output'
dst_dir = 'd:/University/NCKH/fullstack/CodeSimilarityResearch/task_213/task_213d_evidence'

files = [
    'POSITIVE_PAIRS.csv',
    'OUTPUT_INTEGRITY_MANIFEST.json',
    'POSITIVE_PAIR_DISTRIBUTION.json'
]

for f in files:
    src = os.path.join(src_dir, f)
    dst = os.path.join(dst_dir, f + '.bak')
    if os.path.exists(src):
        shutil.copy(src, dst)
        print(f'Copied: {f}')
    else:
        print(f'Not found: {f}')

print('\\nBackup complete.')