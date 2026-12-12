import os
for root, dirs, files in os.walk('d:/University/NCKH/fullstack/CodeSimilarityResearch/src'):
    for f in sorted(files):
        path = os.path.join(root, f)
        print(path)