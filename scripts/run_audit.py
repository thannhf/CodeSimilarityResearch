import csv, os, hashlib, json
from collections import Counter, defaultdict

BASE = "/d/University/NCKH/fullstack/CodeSimilarityResearch"
OUTPUT = os.path.join(BASE, "task_215/task_215a_output")

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()

os.makedirs(OUTPUT, exist_ok=True)

inventory = []

# A.1 POJ-104 source files
source_dir = os.path.join(BASE, "data", "processed", "poj104", "source")
if os.path.isdir(source_dir):
    for prob_dir in sorted(os.listdir(source_dir)):
        prob_path = os.path.join(source_dir, prob_dir)
        if os.path.isdir(prob_path):
            for fname in sorted(os.listdir(prob_path)):
                fpath = os.path.join(prob_path, fname)
                if os.path.isfile(fpath):
                    inventory.append({
                        "category": "poj104_source",
                        "relative_path": f"data/processed/poj104/source/{prob_dir}/{fname}",
                        "file_type": "source_file",
                        "size_bytes": os.path.getsize(fpath),
                        "task_owner": "2.1.3D/2.1.4A"
                    })

# A.2 POJ-104 samples.csv
samples_file = os.path.join(BASE, "data", "processed", "poj104", "metadata", "samples.csv")
if os.path.exists(samples_file):
    inventory.append({
        "category": "poj104_samples",
        "relative_path": "data/processed/poj104/metadata/samples.csv",
        "file_type": "csv",
        "size_bytes": os.path.getsize(samples_file),
        "task_owner": "2.1.4A"
    })

# A.3 POJ-104 source_splits.csv
splits_file = os.path.join(BASE, "data", "processed", "poj104", "metadata", "source_splits.csv")
if os.path.exists(splits_file):
    inventory.append({
        "category": "poj104_splits",
        "relative_path": "data/processed/poj104/metadata/source_splits.csv",
        "file_type": "csv",
        "size_bytes": os.path.getsize(splits_file),
        "task_owner": "2.1.4B"
    })

# A.4 POJ-104 metadata files
metadata_dir = os.path.join(BASE, "data", "processed", "poj104", "metadata")
if os.path.isdir(metadata_dir):
    for fname in sorted(os.listdir(metadata_dir)):
        fpath = os.path.join(metadata_dir, fname)
        if os.path.isfile(fpath) and fname not in ["samples.csv", "source_splits.csv"]:
            inventory.append({
                "category": "poj104_metadata",
                "relative_path": f"data/processed/poj104/metadata/{fname}",
                "file_type": "json",
                "size_bytes": os.path.getsize(fpath),
                "task_owner": "2.1.4A"
            })

# Write ARTIFACT_INVENTORY.csv
with open(os.path.join(OUTPUT, "ARTIFACT_INVENTORY.csv"), "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=["category", "relative_path", "file_type", "size_bytes", "task_owner"])
    writer.writeheader()
    for row in inventory:
        writer.writerow(row)

print(f"ARTIFACT_INVENTORY.csv: {len(inventory)} entries")
cats = Counter(r["category"] for r in inventory)
for c, n in sorted(cats.items()):
    print(f"  {c}: {n}")
