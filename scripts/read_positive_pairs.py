import csv
with open('d:/University/NCKH/fullstack/CodeSimilarityResearch/task_213/task_213d_output/POSITIVE_PAIRS.csv') as f:
    reader = csv.DictReader(f)
    for row in reader:
        print(row)