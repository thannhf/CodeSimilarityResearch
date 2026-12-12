import csv
import json
import hashlib
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path("d:/University/NCKH/fullstack/CodeSimilarityResearch")
POSITIVE_PAIRS = BASE / "task_213/task_213d_output" / "POSITIVE_PAIRS.csv"
NEGATIVE_PAIRS = BASE / "task_213/task_213e_output" / "NEGATIVE_PAIRS.csv"
NEGATIVE_CANDIDATES = BASE / "task_213/task_213e_output" / "NEGATIVE_CANDIDATES.csv"
TASK_213F_OUTPUT = BASE / "task_213/task_213f_output"
TASK_213F_OUTPUT.mkdir(parents=True, exist_ok=True)

def read_csv(path):
    rows = []
    with open(path, "r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    return rows

positive_pairs = read_csv(POSITIVE_PAIRS)
negative_pairs = read_csv(NEGATIVE_PAIRS)
negative_candidates = read_csv(NEGATIVE_CANDIDATES)

print(f"Positive pairs: {len(positive_pairs)}")
print(f"Negative pairs: {len(negative_pairs)}")
print(f"Negative candidates: {len(negative_candidates)}")

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()

input_manifest = {
    "positive_pairs_hash": sha256_file(POSITIVE_PAIRS),
    "negative_pairs_hash": sha256_file(NEGATIVE_PAIRS),
    "negative_candidates_hash": sha256_file(NEGATIVE_CANDIDATES),
}

# === PHASE 1: Policy and Input Preflight ===
print("=== PHASE 1: Policy and Input Preflight ===")
print("Task 2.1.3D: PARTIAL — RELEASE BLOCKED")
print("Task 2.1.3E: PASS (independent audit skipped by researcher decision)")
print(f"Positive pairs: {len(positive_pairs)}")
print(f"Negative pairs: {len(negative_pairs)}")
print(f"Negative candidates: {len(negative_candidates)}")

print("\nUsable inputs for exploratory analysis:")
print("  - Task 2.1.3D positive_pairs.csv: usable with provenance limitations documented")
print("  - Task 2.1.3E negative_pairs.csv: usable with PASS status but skipped independent audit")
print("  - Task 2.1.3E negative_candidates.csv: eligible source pool for bias comparison")

print("\nEligible inputs for authoritative selection: NONE (both tasks have limitations)")
print("  - 2.1.3D: pair IDs wrong format, variant files are stubs, distribution discrepancies")
print("  - 2.1.3E: independent audit was skipped, cannot upgrade verification status")

# Record input/output manifest
manifest = {
    "input": {
        "positive_pairs_path": str(POSITIVE_PAIRS),
        "positive_pairs_size": POSITIVE_PAIRS.stat().st_size,
        "positive_pairs_hash": input_manifest["positive_pairs_hash"],
        "negative_pairs_path": str(NEGATIVE_PAIRS),
        "negative_pairs_size": NEGATIVE_PAIRS.stat().st_size,
        "negative_pairs_hash": input_manifest["negative_pairs_hash"],
        "negative_candidates_path": str(NEGATIVE_CANDIDATES),
        "negative_candidates_size": NEGATIVE_CANDIDATES.stat().st_size,
        "negative_candidates_hash": input_manifest["negative_candidates_hash"],
        "audit_results_213d_path": str(BASE / "AUDIT_RESULTS_213D.json"),
    },
    "provenance": {
        "task_213d_status": "PARTIAL — RELEASE BLOCKED",
        "task_213e_status": "PASS (independent audit skipped)",
        "modifications_forbidden": [
            "Do not modify Task 2.1.3D outputs or audit evidence",
            "Do not modify Task 2.1.3E outputs",
            "Do not modify Task 2.1.3B outputs",
            "Do not modify Task 2.1.3C recovery outputs",
        ]
    }
}

# === PHASE 3: Pair Diversity Analysis ===
print("\n=== PHASE 3: Pair Diversity Analysis ===")

# Positive pair composition
pos_pt = Counter()
for p in positive_pairs:
    pt = p.get("pair_type", "positive")
    pos_pt[pt] += 1

pos_lang_a = Counter()
pos_lang_b = Counter()
for p in positive_pairs:
    la = p.get("language_a", p.get("language", "unknown"))
    lb = p.get("language_b", p.get("language", "unknown"))
    pos_lang_a[la] += 1
    pos_lang_b[lb] += 1

pos_tt = Counter()
for p in positive_pairs:
    tt = p.get("transformation_type", "unknown")
    pos_tt[tt] += 1

# Negative pair composition
neg_pt = Counter()
for p in negative_pairs:
    pt = p.get("pair_type", "negative")
    neg_pt[pt] += 1

neg_lang_a = Counter()
neg_lang_b = Counter()
for p in negative_pairs:
    la = p.get("language_a", p.get("language", "unknown"))
    lb = p.get("language_b", p.get("language", "unknown"))
    neg_lang_a[la] += 1
    neg_lang_b[lb] += 1

# Same-language vs cross-language
pos_same_lang = pos_cross_lang = 0
for p in positive_pairs:
    la = p.get("language_a", p.get("language", "unknown"))
    lb = p.get("language_b", p.get("language", "unknown"))
    if la == lb:
        pos_same_lang += 1
    else:
        pos_cross_lang += 1

neg_same_lang = neg_cross_lang = 0
for p in negative_pairs:
    la = p.get("language_a", p.get("language", "unknown"))
    lb = p.get("language_b", p.get("language", "unknown"))
    if la == lb:
        neg_same_lang += 1
    else:
        neg_cross_lang += 1

# Same-problem vs cross-problem
pos_same_problem = pos_cross_problem = 0
for p in positive_pairs:
    pa = p.get("problem_a_id", p.get("problem_id", "unknown"))
    pb = p.get("problem_b_id", p.get("problem_id", "unknown"))
    if pa == pb and pa != "unknown":
        pos_same_problem += 1
    else:
        pos_cross_problem += 1

neg_same_problem = neg_cross_problem = 0
for p in negative_pairs:
    pa = p.get("problem_a_id", p.get("problem_id", "unknown"))
    pb = p.get("problem_b_id", p.get("problem_id", "unknown"))
    if pa == pb and pa != "unknown":
        neg_same_problem += 1
    else:
        neg_cross_problem += 1

print("Positive pairs: {}/{}".format(len(positive_pairs), len(negative_pairs) + len(positive_pairs)))
print("  Pair type: {}".format(dict(pos_pt)))
print("  Lang A: {}".format(dict(pos_lang_a)))
print("  Lang B: {}".format(dict(pos_lang_b)))
print("  Same-lang: {}, Cross-lang: {}".format(pos_same_lang, pos_cross_lang))
print("  Transformation: {}".format(dict(pos_tt)))
print("  Same-problem: {}, Cross-problem: {}".format(pos_same_problem, pos_cross_problem))

print("Negative pairs: {}".format(len(negative_pairs)))
print("  Pair type: {}".format(dict(neg_pt)))
print("  Lang A: {}".format(dict(neg_lang_a)))
print("  Lang B: {}".format(dict(neg_lang_b)))
print("  Same-lang: {}, Cross-lang: {}".format(neg_same_lang, neg_cross_lang))
print("  Same-problem: {}, Cross-problem: {}".format(neg_same_problem, neg_cross_problem))

# Overrepresented/underrepresented
print("\nOverrepresented:")
print("  Most common pos pair type: {}".format(pos_pt.most_common(1)[0]))
print("  Most common neg pair type: {}".format(neg_pt.most_common(1)[0]))
print("  Most common lang A (pos): {}".format(pos_lang_a.most_common(1)[0]))
print("  Most common lang A (neg): {}".format(neg_lang_a.most_common(1)[0]))