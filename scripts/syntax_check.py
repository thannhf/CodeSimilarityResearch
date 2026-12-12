import csv
import os

# Read SYNTAX_COMPILE_REPORT.csv
print("=== SYNTAX_COMPILE_REPORT.csv ===")
with open('d:/University/NCKH/fullstack/CodeSimilarityResearch/task_213/task_213c_output/SYNTAX_COMPILE_REPORT.csv', 'r') as f:
    reader = csv.reader(f)
    header = next(reader)
    print(f"Header: {header}")
    for row in reader:
        print(row)

# Check task_213c_gen_part1.py
print("\n=== task_213c_gen_part1.py ===")
with open('d:/University/NCKH/fullstack/CodeSimilarityResearch/task_213c_gen_part1.py', 'r') as f:
    print(f.read())