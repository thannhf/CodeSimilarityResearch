import os
import hashlib

# The three variant paths from the variant registries
variant_paths = [
    # s551934034_v002 - from expansion batch1
    'd:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/variants/C/p00040/codenet_s551934034_v002.c',
    # s295472243_v001 - from expansion batch1
    'd:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/variants/C/p02619/codenet_s295472243_v001.c',
    # s757445145_v001 - from corrective_pilot6
    'd:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_corrective_pilot6/variants/CPP/p03221/codenet_s757445145_v001.cpp',
]

target_ids = ['s551934034_v002', 's295472243_v001', 's757445145_v001']

for path in variant_paths:
    if os.path.exists(path):
        with open(path, 'rb') as f:
            content = f.read()
        sha256 = hashlib.sha256(content).hexdigest()
        lines = content.decode('utf-8', errors='replace').split('\n')[:10]
        print(f"=== {os.path.basename(path)} ===")
        print(f"SHA-256: {sha256}")
        print(f"Content (first 10 lines):")
        for i, line in enumerate(lines):
            print(f"  {i}: {line}")
        print()
    else:
        print(f"=== {os.path.basename(path)} ===")
        print(f"FILE NOT FOUND: {path}")
        print()