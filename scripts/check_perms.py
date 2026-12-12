import os

base = 'd:/University/NCKH/fullstack/CodeSimilarityResearch/task_213/task_213c_output/variants'
c_dir = os.path.join(base, 'C')
cpp_dir = os.path.join(base, 'CPP')
for lang, dir_path in [('C', c_dir), ('CPP', cpp_dir)]:
    file_list = os.listdir(dir_path)
    for f in sorted(file_list):
        path = os.path.join(dir_path, f)
        try:
            st = os.stat(path)
            print(f'{lang}/{f}: mode={oct(st.st_mode)}, size={st.st_size}')
        except Exception as e:
            print(f'{lang}/{f}: error={e}')