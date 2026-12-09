#!/usr/bin/env python3
import csv
import sys

audit_path = '/d/University/NCKH/fullstack/CodeSimilarityResearch/task_213b_output/SAMPLE_ID_AUDIT.csv'

with open(audit_path, 'r', newline='') as f:
    reader = csv.reader(f)
    rows = list(reader)

print(f'Total rows: {len(rows)}')
print(f'Header: {rows[0]}')

fixed_count = 0
fixed_rows = []
for i, row in enumerate(rows):
    if i == 0:
        fixed_rows.append(row)
    elif len(row) > 1 and row[0].startswith('codenet_s') and row[1] == 'poj104':
        row[1] = 'codenet'
        fixed_count += 1
        fixed_rows.append(row)
    else:
        fixed_rows.append(row)

with open(audit_path, 'w', newline='') as f:
    writer = csv.writer(f)
    writer.writerows(fixed_rows)

print(f'Fixed {fixed_count} codenet sample dataset fields')

# Verify
with open(audit_path, 'r', newline='') as f:
    vreader = csv.reader(f)
    vrows = list(vreader)

codenet_correct = sum(1 for row in vrows[1:] if row[0].startswith('codenet_s') and row[1] == 'codenet')
codenet_wrong = sum(1 for row in vrows[1:] if row[0].startswith('codenet_s') and row[1] == 'poj104')
print(f'codenet samples with dataset=codenet: {codenet_correct}')
print(f'codenet samples with dataset=poj104: {codenet_wrong}')