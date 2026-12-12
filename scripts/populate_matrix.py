import json

file_path = r"d:\University\NCKH\fullstack\CodeSimilarityResearch\DATASET_COMPATIBILITY_MATRIX.json"

with open(file_path, "r", encoding="utf-8") as f:
    data = json.load(f)

dimensions = [
    {
        "dimension": "Sample IDs and ID namespace",
        "poj104_representation": "`poj104_{problem_id}_{sequential_number}` (e.g., `poj104_1_1001`)",
        "codenet_representation": "`codenet_s{number}` (e.g., `codenet_s551934034`)",
        "compatibility": "Incompatible",
        "required_transformation": "Prefix mapping + namespace registration",
        "information_loss_risk": "High — IDs from both namespaces cannot coexist without collision risk",
        "evidence": "POJ: samples.csv header; CodeNet: selection_manifest.csv"
    },
    {
        "dimension": "Pair IDs and pair representation",
        "poj104_representation": "Not present in samples.csv or source_splits.csv; pair identity inferred from content_sha256 duplicate groups",
        "codenet_representation": "`pair_id` explicit column (`pair_{hash}`) with sample_a_id/sample_b_id",
        "compatibility": "Incompatible",
        "required_transformation": "Derive pair_id for POJ-104 from content_sha256 matches",
        "information_loss_risk": "Medium — POJ-104 pair identity is inferred, not explicit",
        "evidence": "POJ: Section 3 (pair_id not standalone); CodeNet: positive_pairs.csv / negative_pairs.csv"
    },
    {
        "dimension": "Problem IDs",
        "poj104_representation": "Integer (1-104)",
        "codenet_representation": "String with `p` prefix + zero-padded (e.g., `p00040`, `p03221`)",
        "compatibility": "Partially compatible",
        "required_transformation": "Strip `p` prefix + convert to integer",
        "information_loss_risk": "Low",
        "evidence": "POJ: problem_id integer column; CodeNet: problem_id string column"
    },
    {
        "dimension": "Dataset/source namespace",
        "poj104_representation": "`source/` + `ProgramData/` (two roots)",
        "codenet_representation": "`C/pXXX/` + `CPP/pXXX/` (originals); `variants/C/` + `variants/CPP/` (variants)",
        "compatibility": "Incompatible",
        "required_transformation": "Path mapping table",
        "information_loss_risk": "High — mixing POJ-104 roots causes file-not-found",
        "evidence": "POJ: samples.csv source_path vs original_path; CodeNet: single source_path"
    },
    {
        "dimension": "Language normalization",
        "poj104_representation": "`cpp` predominantly; other languages sparse",
        "codenet_representation": "`C` or `CPP` explicitly",
        "compatibility": "Partially compatible",
        "required_transformation": "Map `cpp` → `CPP`; POJ-104 sparse languages need mapping",
        "information_loss_risk": "Medium — POJ-104 sparse languages unmapped",
        "evidence": "POJ: samples.csv language column (cpp predominantly); CodeNet: selection_manifest.csv language column (C/CPP)"
    },
    {
        "dimension": "Pair labels and label semantics",
        "poj104_representation": "No explicit label column; `split` (train/val/test) serves as implicit labeling",
        "codenet_representation": "`label`: 0 (negative) / 1 (positive) explicit pair label",
        "compatibility": "Compatible",
        "required_transformation": "Different semantic domains — cannot directly map POJ-104 split to CodeNet pair label",
        "information_loss_risk": "High — different semantic domains (split vs pair similarity)",
        "evidence": "POJ: Section 3 (label not explicit); CodeNet: label column"
    },
    {
        "dimension": "Train/validation/test split",
        "poj104_representation": "80/10/10 exact per problem",
        "codenet_representation": "train only (100% train); no validation/test splits",
        "compatibility": "Incompatible",
        "required_transformation": "Map POJ-104 splits to CodeNet train-only; external splitting required",
        "information_loss_risk": "High — CodeNet has no validation/test splits",
        "evidence": "POJ: source_splits.csv split column; CodeNet: all pairs assigned to train split"
    },
    {
        "dimension": "Original/variant lineage",
        "poj104_representation": "`content_sha256`-based dedup groups; no explicit variant IDs",
        "codenet_representation": "`variant_id` → `original_sample_id` explicit mapping in variant_registry.csv",
        "compatibility": "Partially compatible",
        "required_transformation": "SHA-256 match → original_sample_id lookup",
        "information_loss_risk": "Medium — different dedup abstraction levels",
        "evidence": "POJ: duplicate_groups.csv + content_sha256; CodeNet: variant_registry.csv original_sample_id + relative_path"
    },
    {
        "dimension": "Source metadata and source hashes",
        "poj104_representation": "`content_sha256` in source_splits.csv (per-file)",
        "codenet_representation": "`source_sha256` + `variant_sha256` in variant_registry.csv (per-file + per-variant)",
        "compatibility": "Compatible",
        "required_transformation": "None — both use SHA-256; structural representation differs",
        "information_loss_risk": "Low",
        "evidence": "POJ: source_splits.csv content_sha256; CodeNet: variant_registry.csv both hashes"
    },
    {
        "dimension": "Schema versions, missing metadata, and transformation types",
        "poj104_representation": "Version 1.0.0 (documented in POJ104_SCHEMA_RECONNAISSANCE.md)",
        "codenet_representation": "Freeze record 1.0 + phase 2.0.8 (CODENET_BATCH1_ARTIFACT_INVENTORY.md)",
        "compatibility": "Partially compatible",
        "required_transformation": "Schema version mapping table; field-by-field metadata documentation",
        "information_loss_risk": "Medium — version gap may affect tooling compatibility; undocumented fields impede automated processing",
        "evidence": "POJ: POJ104_SCHEMA_RECONNAISSANCE.md version 2.1.0A; CodeNet: freeze record 1.0 + phase 2.0.8"
    }
]

data["compatibility_matrix"]["dimensions"] = dimensions

with open(file_path, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2, ensure_ascii=False)

print("JSON updated successfully")
print(f"Number of dimensions: {len(data['compatibility_matrix']['dimensions'])}")
