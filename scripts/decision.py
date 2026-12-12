import json
decision = {
    "dataset_integration_decision": {
        "strategy_selected": "B",
        "strategy_name": "Unified schema, separate datasets",
        "evidence_based": True,
        "compatibility_matrix_reference": "DATASET_COMPATIBILITY_MATRIX-md-json-2-1-0C",
        "poj104_characteristics": {
            "total_samples": 52000,
            "problems": 104,
            "split_policy": "80/10/10 train/validation/test per problem",
            "seed": 42,
            "id_format": "poj104_{problem_id}_{sequential_number}",
            "pair_representation": "Inferred from content_sha256 duplicate groups; no explicit pair_id or pair_type",
            "label_semantics": "split (train/val/test) serves as implicit sample labeling, NOT pair similarity labeling",
            "language_distribution": "cpp predominantly; other languages sparse",
            "original_variant": "No variant concept; dedup via content_sha256 (5 duplicate groups)",
            "source_hashes": "content_sha256 per file (one hash, per-file integrity)",
            "schema_version": "1.0.0"
        },
        "codenet_batch1_characteristics": {
            "original_samples": 12,
            "accepted_variants": 11,
            "target_variants": 24,
            "variant_acceptance_rate": 11 / 85,
            "split_policy": "train only (100% train); no validation/test splits",
            "id_format": "codenet_s{number}",
            "pair_representation": "Explicit pair_id (pair_hash), sample_a_id/sample_b_id, label 0/1, pair_type positive/negative",
            "label_semantics": "0=negative pair, 1=positive pair (pair similarity explicitly labeled); NOT dataset split",
            "language_distribution": "6 C + 6 CPP originals; 6 C + 5 CPP variants accepted",
            "original_variant": "Explicit variant_id (codenet_s{number}_vXXX) to original_sample_id in variant_registry.csv",
            "source_hashes": "source_sha256 + variant_sha256 per file (two hashes: source integrity + variant integrity)",
            "schema_version": "freeze record 1.0 + phase 2.0.8"
        },
        "cross_dataset_compatibility": {
            "incompatible_dimensions": 5,
            "partially_compatible_dimensions": 4,
            "compatible_dimensions": 1,
            "incompatible": [
                "Sample IDs & ID namespace (poj104_ vs codenet_)",
                "Pair IDs & pair representation (inferred vs explicit pair_hash)",
                "Pair labels & pair similarity semantics (dataset split vs pair labeling)",
                "Dataset/source namespace (source/ + ProgramData/ vs C/pXXX/ + CPP/pXXX/ + variants/)",
                "Train/validation/test split (80/10/10 per problem vs train-only)"
            ],
            "partially_compatible": [
                "Problem IDs (integer 1-104 vs string p{number})",
                "Language normalization (cpp vs CPP case + spelling)",
                "Original/variant lineage (content_sha256 dedup vs variant_id to original_sample_id)",
                "Schema versions & missing metadata (1.0.0 vs freeze 1.0 + phase 2.0.8)"
            ],
            "compatible": [
                "Source metadata & source hashes (both use SHA-256, but source vs variant vs duplicate-detection vs pair-identity hashes differ - do not claim equivalence merely because algorithm is same)"
            ]
        },
        "rationale_strategy_b": "Preserves data integrity (read-only compliance); enables cross-dataset analysis via explicit mapping rather than assuming compatibility; documents 4 incompatible dimensions instead of forcing merge; accounts for CodeNet train-only vs POJ-104 three-way split; builds on 2.1.0C compatibility matrix; moderate risk with explicit documentation vs high risk of Strategy C (derived dataset claiming equivalence where schemas differ) or Strategy A (no cross-dataset analysis)",
        "why_not_strategy_a": "Does not enable cross-dataset analysis; compatibility matrix framework would be unused; research goal of cross-dataset similarity comparison not advanced",
        "why_not_strategy_c": "Risks misleading equivalence claims given 4 incompatible dimensions; external splitting can create a separate derived dataset without modifying frozen CodeNet artifacts but adds split policy, leakage, provenance and research-validity requirements: (a) CodeNet train-only split cannot replicate POJ-104 80/10/10 structure without external splitting that loses the frozen artifact train-only guarantee; (b) derived dataset would need explicit split labeling for validation/test pairs that CodeNet has no mechanism for, creating either false equivalence or uncontrolled data leakage; (c) provenance tracking (selection_manifest to variant_registry to variant_files to pair metadata) is CodeNet-specific and cannot be automatically mapped to POJ-104 content_sha256 dedup groups; (d) 12.9 acceptance rate (11/85) is CodeNet pipeline-specific rejection breakdown (63 NO_CHANGE + 7 DUPLICATE_CONTENT + 4 VALIDATION_FAIL) and does not transfer to POJ-104; (e) extreme size imbalance between 52,000 POJ-104 samples and 12 CodeNet originals requires explicit unit normalization when comparing; (f) negative endpoint degree imbalance in CodeNet 30 negative pairs has no POJ-104 equivalent affecting research validity if not explicitly addressed",
        "required_transformations": [
            "ID namespace mapping: poj104 prefix to codenet prefix; derive pair_ids from content_sha256 matches",
            "Language case normalization: cpp to CPP (POJ-104 lowercase vs CodeNet uppercase); map sparse languages",
            "Path prefix remapping: source/{problem}/{filename} to C/pXXX/{filename} or CPP/pXXX/{filename}",
            "Split assignment: map POJ-104 80/10/10 per-problem to CodeNet train-only; explicitly flag no val/test equivalence",
            "Pair label semantics: document that CodeNet 0/1 pair similarity != POJ-104 split (train/val/test); do not treat matching integers as same semantics"
        ],
        "information_loss_risks": [
            "Sample ID namespace collision risk if prefixes not disambiguated",
            "Pair label semantics mismatch (split vs pair similarity) cannot map POJ-104 split to CodeNet pair label",
            "CodeNet train-only split cannot replicate POJ-104 80/10/10 structure",
            "POJ-104 content_sha256 dedup abstraction differs from CodeNet variant_id lineage",
            "Sparse language distribution in POJ-104 may not map to C CPP in CodeNet"
        ],
        "unresolved_gaps": [
            "No automatic pair_id derivation for POJ-104 without content_sha256 matching infrastructure",
            "Split policy cannot be replicated from CodeNet train-only constraint",
            "Language case normalization (cpp to CPP) is case-based, not semantic; other POJ-104 languages lack CodeNet equivalents",
            "Acceptance rate 12.9% (11/85) is CodeNet pipeline-specific; not transferable to POJ-104",
            "5 duplicate groups in POJ-104 vs 11/24 accepted variants in CodeNet different dedup abstractions"
        ],
        "safety_compliance": {
            "read_only": True,
            "no_dataset_modification": True,
            "no_generation_cli": True,
            "no_frozen_artifact_changes": True,
            "no_data_normalization": True,
            "no_merging": True
        },
        "validation": {
            "markdown_contains_all_dimensions": True,
            "json_parses_successfully": True
        }
    }
}
