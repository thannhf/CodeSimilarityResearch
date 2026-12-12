import csv
import sys

filepath = sys.argv[1] if len(sys.argv) > 1 else 'd:\\University\\NCKH\\fullstack\\CodeSimilarityResearch\\data\\processed\\codenet_variant_expansion\\batch1\\pairs\\metadata\\positive_pairs.csv'
with open(filepath, 'r', encoding='utf-8') as f:
    reader = csv.reader(f)
    header = next(reader)
    print('Header:', header)
    for i, row in enumerate(reader):
        if i < 5:
            print(f'Row {i}: {row}')
        else:
            break