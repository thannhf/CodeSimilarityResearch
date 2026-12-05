import os
p = 'd:/University/NCKH/fullstack/CodeSimilarityResearch/task_215b_output'
print('path:', p)
print('is_dir:', os.path.isdir(p))
print('is_file:', os.path.isfile(p))
if os.path.exists(p):
    print('listdir:', os.listdir(p))
else:
    print('NOT EXISTS')