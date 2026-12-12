import csv
with open('d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_pilot/extraction_manifest.csv') as f:
    reader = csv.DictReader(f)
    for row in reader:
        vid = row.get('sample_id', '')
        if vid.startswith('codenet_s551934034') or vid.startswith('codenet_s295472243') or vid.startswith('codenet_s757445145'):
            print(row)