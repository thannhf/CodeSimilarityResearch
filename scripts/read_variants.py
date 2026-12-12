import os
import hashlib

base = 'd:/University/NCKH/fullstack/CodeSimilarityResearch/task_213/task_213c_output/variants'
c_dir = os.path.join(base, 'C')
cpp_dir = os.path.join(base, 'CPP')
for lang, dir_path in [('C', c_dir), ('CPP', cpp_dir)]:
    file_list = os.listdir(dir_path)
    for f in sorted(file_list):
        path = os.path.join(dir_path, f)
        # Try different approaches to read the file
        try:
            data = open(path, 'rb').read()
        except PermissionError:
            print(f'{lang}/{f}: PermissionError reading {path}')
            continue
        except Exception as e:
            print(f'{lang}/{f}: error={e}')
            continue
        print(f'{lang}/{f}: size={len(data)}, sha256={hashlib.sha256(data).hexdigest()}')
        # Print first 32 bytes in hex
        print(f'  first 32 bytes: {data[:32].hex()}')
        # Try to decode as text
        try:
            text = data.decode('utf-8')
            print(f'  text: {repr(text)}')
        except:
            try:
                text = data.decode('ascii', errors='replace')
                print(f'  text(ascii): {repr(text)}')
            except:
                print(f'  cannot decode')
        print()