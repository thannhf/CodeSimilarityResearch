import hashlib
import json
import os

# Calculate SHA-256 hashes for the updated files
files_to_hash = [
    'd:/University/NCKH/fullstack/CodeSimilarityResearch/task_213/task_213d_output/POSITIVE_PAIRS.csv',
    'd:/University/NCKH/fullstack/CodeSimilarityResearch/task_213/task_213d_output/POSITIVE_PAIR_DISTRIBUTION.json',
]

hashes = {}
for filepath in files_to_hash:
    with open(filepath, 'rb') as f:
        content = f.read()
    sha256 = hashlib.sha256(content).hexdigest()
    basename = os.path.basename(filepath)
    hashes[basename] = sha256
    print(f'{basename}: {sha256}')

# Read the current OUTPUT_INTEGRITY_MANIFEST.json
with open('d:/University/NCKH/fullstack/CodeSimilarityResearch/task_213/task_213d_output/OUTPUT_INTEGRITY_MANIFEST.json', 'r') as f:
    manifest = json.load(f)

# Update the hashes
manifest['generated_files']['POSITIVE_PAIRS.csv'] = hashes['POSITIVE_PAIRS.csv']
manifest['generated_files']['POSITIVE_PAIR_DISTRIBUTION.json'] = hashes['POSITIVE_PAIR_DISTRIBUTION.json']

# Recalculate the OUTPUT_INTEGRITY_MANIFEST.json hash
# The report_hashes should match the generated_files hashes
manifest['report_hashes'] = dict(manifest['generated_files'])

# Calculate the overall manifest hash
manifest_json = json.dumps(manifest, indent=2)
manifest_sha256 = hashlib.sha256(manifest_json.encode('utf-8')).hexdigest()
print(f'\nOUTPUT_INTEGRITY_MANIFEST.json new hash: {manifest_sha256}')

# Update the manifest's own hash
manifest['generated_files']['OUTPUT_INTEGRITY_MANIFEST.json'] = manifest_sha256
manifest['report_hashes']['OUTPUT_INTEGRITY_MANIFEST.json'] = manifest_sha256

# Write the updated manifest
with open('d:/University/NCKH/fullstack/CodeSimilarityResearch/task_213/task_213d_output/OUTPUT_INTEGRITY_MANIFEST.json', 'w') as f:
    json.dump(manifest, f, indent=2)
    f.write('\n')

print('\nOUTPUT_INTEGRITY_MANIFEST.json updated successfully.')