import hashlib
import os

def sha256_file(filepath):
    with open(filepath, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()

def read_text_file(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        return f.read().strip()

problem_ids = {
    's551934034_v001': 'p00040',
    's551934034_v002': 'p00040',
    's080797756_v001': 'p00312',
    's351133600_v001': 'p02525',
    's438444104_v001': 'p01993',
    's295472243_v001': 'p02619',
    's771659151_v001': 'p03107',
    's350804296_v001': 'p00899',
    's970192396_v001': 'p02448',
    's966660853_v001': 'p02776',
    's757445145_v001': 'p03221',
}

variants = [
    ('s551934034', 's551934034_v001'),
    ('s551934034', 's551934034_v002'),
    ('s080797756', 's080797756_v001'),
    ('s351133600', 's351133600_v001'),
    ('s438444104', 's438444104_v001'),
    ('s295472243', 's295472243_v001'),
    ('s771659151', 's771659151_v001'),
    ('s350804296', 's350804296_v001'),
    ('s970192396', 's970192396_v001'),
    ('s966660853', 's966660853_v001'),
    ('s757445145', 's757445145_v001'),
]

base_paths = {
    'task_213/task_213c_output': r'd:/University/NCKH/fullstack/CodeSimilarityResearch/task_213/task_213c_output/variants',
    'task_213c_recovery_run1': r'd:/University/NCKH/fullstack/CodeSimilarityResearch/task_213/task_213c_recovery/regenerated_output/run_1/variants',
    'task_213c_recovery_run2': r'd:/University/NCKH/fullstack/CodeSimilarityResearch/task_213/task_213c_recovery/regenerated_output/run_2/variants',
    'data_batch1': r'd:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/variants',
}

with open('task_213/task_213d_root_cause_reconciliation/VARIANT_PROVENANCE_MATRIX.csv', 'w') as f:
    f.write('pair_id,var_id,location,subdir,problem_id,file_exists,file_size,sha256_first16,is_stub,content_type,referenced_by_D213D\n')
    
    for idx, (orig, var) in enumerate(variants, 1):
        pid = problem_ids[var]
        location_data = {}
        
        for loc_name, loc_base in base_paths.items():
            found = False
            for subdir in ['C', 'CPP']:
                fname = var + '.c' if subdir == 'C' else var + '.cpp'
                filepath = os.path.join(loc_base, subdir, pid, fname)
                exists = os.path.exists(filepath)
                if exists:
                    sha = sha256_file(filepath)
                    size = os.path.getsize(filepath)
                    content = read_text_file(filepath)
                    is_stub = '// Variant file' in content
                    content_type = 'stub' if is_stub else 'genuine_source'
                    referenced = 'yes'
                    location_data[loc_name] = {'exists': True, 'size': size, 'sha': sha[:16], 'is_stub': is_stub, 'content_type': content_type, 'referenced': referenced}
                    found = True
                    break
            if not found:
                location_data[loc_name] = {'exists': False, 'size': 0, 'sha': 'N/A', 'is_stub': True, 'content_type': 'missing', 'referenced': 'no'}
        
        row_parts = [f'pair_codenet_{idx}', var]
        for loc_name in base_paths.keys():
            ld = location_data[loc_name]
            row_parts.extend([
                str(ld['exists']),
                str(ld['size']),
                ld['sha'],
                str(ld['is_stub']),
                ld['content_type'],
                ld['referenced']
            ])
        f.write(','.join(row_parts) + '\n')
        
        print(f"Pair {idx}: {var} - " + ', '.join([f"{k}: exists={ld['exists']}, size={ld['size']}, sha={ld['sha']}, stub={ld['is_stub']}" for k, ld in location_data.items()]))

print("\nVARIANT_PROVENANCE_MATRIX.csv written successfully")