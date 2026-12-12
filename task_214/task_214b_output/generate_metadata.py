import csv, os, json, hashlib, collections
from datetime import datetime, timezone

task_214a_output = 'd:/University/NCKH/fullstack/CodeSimilarityResearch/task_214a_output'
task_214b_output = 'd:/University/NCKH/fullstack/CodeSimilarityResearch/task_214b_output'

def compute_file_hash(filepath):
    h = hashlib.sha256()
    with open(filepath, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            h.update(chunk)
    return h.hexdigest()