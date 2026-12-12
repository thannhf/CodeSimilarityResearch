import csv
from collections import defaultdict

# Count POJ-104 splits
split_counts = {"train": 0, "validation": 0, "test": 0}
with open("d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/poj104/metadata/source_splits.csv", "r", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    for row in reader:
        split_counts[row["split"]] += 1

print("=== POJ-104 Split Counts ===")
print(f"Train: {split_counts['train']}")
print(f"Validation: {split_counts['validation']}")
print(f"Test: {split_counts['test']}")
print(f"Total: {split_counts['train'] + split_counts['validation'] + split_counts['test']}")

# Duplicate groups check
print("\n=== POJ-104 Duplicate Groups ===")
duplicate_groups = {}
with open("d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/poj104/metadata/source_splits.csv", "r", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    for row in reader:
        dgid = row["duplicate_group_id"]
        if dgid:
            if dgid not in duplicate_groups:
                duplicate_groups[dgid] = {"samples": [], "splits": set()}
            duplicate_groups[dgid]["samples"].append(row["sample_id"])
            duplicate_groups[dgid]["splits"].add(row["split"])

for dgid, info in duplicate_groups.items():
    same_split = len(info["splits"]) == 1
    print(f"  Group {dgid}: {len(info['samples'])} samples, splits: {info['splits']}, same_split={same_split}")
    if not same_split:
        print(f"    VIOLATION - samples in different splits!")

# CodeNet Batch1 - use selection_manifest.csv which has split field
print("\n=== CodeNet Batch1 (selection_manifest) ===")
with open("d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/selection_manifest.csv", "r", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    codenet_split_counts = {}
    for row in reader:
        codenet_split_counts[row["split"]] = codenet_split_counts.get(row["split"], 0) + 1
print(f"CodeNet selection_manifest.csv split counts: {codenet_split_counts}")
print(f"Total samples: {sum(codenet_split_counts.values())}")

# Language distribution for CodeNet
print("\n=== CodeNet Language Distribution ===")
with open("d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/metadata/samples.csv", "r", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    language_counts = {}
    for row in reader:
        lang = row["language"]
        language_counts[lang] = language_counts.get(lang, 0) + 1
    print(f"Language counts: {language_counts}")

# Problem distribution for CodeNet
print("\n=== CodeNet Problem Distribution ===")
with open("d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/metadata/samples.csv", "r", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    problem_counts_cn = {}
    for row in reader:
        pid = row["problem_id"]
        problem_counts_cn[pid] = problem_counts_cn.get(pid, 0) + 1
    print(f"Problem counts: {problem_counts_cn}")

# Check variant registry
print("\n=== CodeNet Variant Registry ===")
with open("d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/metadata/variant_registry.csv", "r", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    variant_records = list(reader)
    print(f"Variant records: {len(variant_records)}")
    orig_to_variants = defaultdict(list)
    for row in variant_records:
        orig_to_variants[row["original_sample_id"]].append(row)
    for orig_id, vars_list in orig_to_variants.items():
        print(f"  {orig_id}: {len(vars_list)} variants")

# Check positive and negative pairs
print("\n=== CodeNet Pairs ===")
positive_count = 0
negative_count = 0
with open("d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/pairs/metadata/positive_pairs.csv", "r", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    positive_count = sum(1 for _ in reader)

with open("d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/pairs/metadata/negative_pairs.csv", "r", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    negative_count = sum(1 for _ in reader)

print(f"Positive pairs: {positive_count}")
print(f"Negative pairs: {negative_count}")
print(f"Total pairs: {positive_count + negative_count}")

# Check pair splits
with open("d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/pairs/metadata/positive_pairs.csv", "r", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    pos_splits = set()
    for row in reader:
        pos_splits.add(row["split"])
    print(f"Positive pair splits: {pos_splits}")

with open("d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/pairs/metadata/negative_pairs.csv", "r", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    neg_splits = set()
    for row in reader:
        neg_splits.add(row["split"])
    print(f"Negative pair splits: {neg_splits}")