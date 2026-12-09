import csv
with open('d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_corrective_pilot6/metadata/variant_registry.csv') as f:
    reader = csv.DictReader(f)
    for row in reader:
        print(row)