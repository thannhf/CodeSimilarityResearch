import csv
import pathlib

original_ids = {
    'codenet_s551934034', 'codenet_s736704340', 'codenet_s080797756',
    'codenet_s351133600', 'codenet_s295472243', 'codenet_s771659151',
    'codenet_s350804296', 'codenet_s438444104', 'codenet_s970192396',
    'codenet_s966660853', 'codenet_s794904607', 'codenet_s757445145',
}

# Load splits
splits_csv = pathlib.Path('data/processed/codenet_pilot/metadata/source_splits.csv')
split_map = {}
with splits_csv.open('r', encoding='utf-8-sig') as f:
    reader = csv.DictReader(f)
    for row in reader:
        split_map[row['sample_id']] = row['split']

print("=== Original Source Files ===")
for sid in sorted(original_ids):
    # Find source path from samples.csv
    samples_csv = pathlib.Path('data/processed/codenet_pilot/metadata/samples.csv')
    source_path = None
    problem_id = None
    language = None
    with samples_csv.open('r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row['sample_id'] == sid:
                source_path = row['source_path']
                problem_id = row['problem_id']
                language = row['language']
                break
    
    full_path = pathlib.Path(f'data/processed/codenet_pilot/{source_path}')
    content = full_path.read_text(encoding='utf-8')
    split = split_map.get(sid, 'UNKNOWN')
    
    print(f'\n{sid} | {problem_id} | {language} | {split} | {full_path}')
    print(f'  Size: {len(content.encode("utf-8"))} bytes')
    print(f'  Content: {repr(content[:300])}')
