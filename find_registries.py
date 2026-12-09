import os
import glob

base = 'd:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed'
for root, dirs, files in os.walk(base):
    for f in files:
        if 'variant' in f.lower() and f.endswith('.csv'):
            full_path = os.path.join(root, f)
            print(full_path)