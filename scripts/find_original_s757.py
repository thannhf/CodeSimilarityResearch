import os
import hashlib

target_hash = '2159990ec14f09f43b4f1d99118bb6f14251d6ff6ac004591a9935edf4960675'

search_roots = [
    'd:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_pilot',
    'd:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1',
]

for root in search_roots:
    print(f"Searching in: {root}")
    for dirpath, dirnames, filenames in os.walk(root):
        for f in filenames:
            full_path = os.path.join(dirpath, f)
            try:
                with open(full_path, 'rb') as fh:
                    content = fh.read()
                sha = hashlib.sha256(content).hexdigest()
                if sha == target_hash:
                    print(f"FOUND original: {full_path}")
                    print(f"  Size: {len(content)}")
            except:
                pass