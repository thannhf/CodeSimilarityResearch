import hashlib
import os

# SHA-256 of empty bytes
print(f"SHA-256 of empty content: {hashlib.sha256(b'').hexdigest()}")
print(f"Expected: 6b1724892ffa5b258476f6a93ca1a04c3abcab47ed827d8b57564c7f13fb7db0")
print(f"Match: {hashlib.sha256(b'').hexdigest() == '6b1724892ffa5b258476f6a93ca1a04c3abcab47ed827d8b57564c7f13fb7db0'}")

# Check actual variant files
base = 'd:/University/NCKH/fullstack/CodeSimilarityResearch/task_213/task_213c_output/variants'
c_dir = os.path.join(base, 'C')
cpp_dir = os.path.join(base, 'CPP')
for lang, dir_path in [('C', c_dir), ('CPP', cpp_dir)]:
    file_list = os.listdir(dir_path)
    for f in sorted(file_list):
        path = os.path.join(dir_path, f)
        try:
            data = open(path, 'rb').read()
            print(f'{lang}/{f}: size={len(data)}, sha256={hashlib.sha256(data).hexdigest()}')
        except Exception as e:
            print(f'{lang}/{f}: error={e}')