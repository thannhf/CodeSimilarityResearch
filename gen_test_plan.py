#!/usr/bin/env python3
import json

plan = {
    "test_plan": "UNIFIED_SCHEMA_LOADER_TEST_PLAN",
    "schema_version": "1.0.0",
    "integration_strategy": "B",
    "datasets_covered": ["POJ-104", "CodeNet Batch1"],
    "test_categories": {},
    "total_test_cases": 0,
    "unresolved_contract_ambiguities": []
}

category_a = {
    "description": "Schema validation test cases",
    "tests": [
        {"name": "required_sample_fields_present", "description": "All required sample fields (sample_id, dataset_id, problem_id, language, source_path, split) must be present and correctly typed.", "fixture": "valid_poj104_sample.json", "expected": "pass"},
        {"name": "required_sample_fields_missing", "description": "Missing any required sample field should cause validation failure.", "fixture": "missing_required_sample_field.json", "expected": "fail"},
        {"name": "required_pair_fields_present", "description": "All required pair fields (pair_id, sample_a_id, sample_b_id, label, pair_type, split, dataset_id) must be present.", "fixture": "valid_poj104_pair.json", "expected": "pass"},
        {"name": "required_pair_fields_missing", "description": "Missing any required pair field should cause validation failure.", "fixture": "missing_required_pair_field.json", "expected": "fail"},
        {"name": "optional_fields_accepted", "description": "Optional fields (source_sha256, original_sample_id, variant_id, content_sha256, pair_metadata) may be present or absent without causing failure.", "fixture": "sample_with_optional_fields.json", "expected": "pass"},
        {"name": "null_unavailable_metadata", "description": "Null values for POJ-104-native fields (pair_label, pair_type, pair_id) are accepted as not_applicable.", "fixture": "poj104_null_pair_fields.json", "expected": "pass"},
        {"name": "invalid_field_types", "description": "Fields with wrong types (e.g., sample_id as integer, split as integer) should be rejected.", "fixture": "invalid_type_sample.json", "expected": "fail"},
        {"name": "unsupported_schema_version", "description": "Schema version other than 1.0.0 should be rejected as unsupported.", "fixture": "schema_version_2.0.0.json", "expected": "fail"}
    ]
}

category_b = {
    "description": "Dataset identity test cases",
    "tests": [
        {"name": "dataset_qualified_ids", "description": "Sample IDs must be qualified as {dataset_id}:{local_id} format.", "fixture": "qualified_sample_ids.json", "expected": "pass"},
        {"name": "original_id_preservation", "description": "Original sample IDs must be preserved exactly without rewriting.", "fixture": "preserved_original_ids.json", "expected": "pass"},
        {"name": "cross_dataset_collision_prevention", "description": "Dataset_id prefix prevents cross-dataset ID collisions.", "fixture": "separate_dataset_ids.json", "expected": "pass"},
        {"name": "duplicate_id_detection", "description": "Duplicate sample IDs within a dataset should be detected and reported.", "fixture": "duplicate_sample_ids.json", "expected": "fail"},
        {"name": "reversible_identity_mapping", "description": "Canonical_to_original and original_to_canonical mappings are reversible.", "fixture": "reversible_id_mapping.json", "expected": "pass"}
    ]
}

category_c = {
    "description": "Pair integrity test cases",
    "tests": [
        {"name": "valid_pair_endpoints", "description": "Valid pair endpoints (sample_a_id, sample_b_id) must reference existing samples in the same dataset.", "fixture": "valid_pair_endpoints.json", "expected": "pass"},
        {"name": "missing_pair_endpoints", "description": "Missing sample_a_id or sample_b_id should cause validation failure.", "fixture": "missing_pair_endpoint.json", "expected": "fail"},
        {"name": "duplicate_pair_ids", "description": "Duplicate pair IDs within a dataset should be detected.", "fixture": "duplicate_pair_ids.json", "expected": "fail"},
        {"name": "invalid_labels", "description": "Pair labels must be 0 or 1 for CodeNet; null for POJ-104. Other values are invalid.", "fixture": "invalid_pair_label.json", "expected": "fail"},
        {"name": "label_split_separation", "description": "Pair label must not be inferred from split; they are separate semantic domains.", "fixture": "label_not_inferred_from_split.json", "expected": "pass"},
        {"name": "poj104_pair_metadata_unavailable", "description": "POJ-104 pair_label and pair_type must remain null/not_applicable; never inferred from split or duplicate membership.", "fixture": "poj104_pair_metadata_null.json", "expected": "pass"}
    ]
}

category_d = {
    "description": "Dataset adapter test cases",
    "tests": [
        {"name": "poj104_native_metadata_preservation", "description": "POJ-104 native metadata (problem_id, language, source_path, original_path, split, content_sha256, duplicate_group_id) preserved exactly.", "fixture": "poj104_full_metadata.json", "expected": "pass"},
        {"name": "codenet_batch1_metadata_preservation", "description": "CodeNet Batch1 metadata (pair_id, labels, pair_types, source_sha256, variant_id, original_sample_id) preserved exactly.", "fixture": "codenet_full_metadata.json", "expected": "pass"},
        {"name": "language_mapping", "description": "Language mapping: POJ-104 'cpp' normalizes to 'CPP'; CodeNet 'C' and 'CPP' preserved. Unknown languages result in null.", "fixture": "language_mapping_fixtures.json", "expected": "pass"},
        {"name": "problem_id_preservation", "description": "POJ-104 problem_id as integer 1-104; CodeNet problem_id as string p{number} preserved exactly.", "fixture": "problem_id_preservation.json", "expected": "pass"},
        {"name": "missing_metadata_behavior", "description": "Missing optional metadata represented as null with status/reason; never fabricated.", "fixture": "missing_optional_metadata.json", "expected": "pass"}
    ]
}

category_e = {
    "description": "Lineage and hash test cases",
    "tests": [
        {"name": "original_variant_relationships", "description": "CodeNet variant lineage: variant_id -> original_sample_id preserved from variant_registry.csv.", "fixture": "variant_lineage_fixture.json", "expected": "pass"},
        {"name": "missing_lineage", "description": "Missing CodeNet lineage fields (original_sample_id, variant_id) should be reported as not_applicable or error depending on context.", "fixture": "missing_lineage_fixture.json", "expected": "fail"},
        {"name": "invalid_lineage_references", "description": "Invalid lineage references (e.g., original_sample_id not found in registry) should be rejected.", "fixture": "invalid_lineage_reference.json", "expected": "fail"},
        {"name": "hash_purpose_distinction", "description": "Hash purposes distinguished: duplicate-detection (POJ-104 content_sha256), source-integrity (CodeNet source_sha256), variant-integrity (CodeNet variant_sha256), pair-integrity (CodeNet pair metadata).", "fixture": "hash_purpose_fixtures.json", "expected": "pass"},
        {"name": "hash_mismatch_behavior", "description": "Hash mismatch detected and reported; record treated as invalid.", "fixture": "hash_mismatch_fixture.json", "expected": "fail"}
    ]
}

category_f = {
    "description": "Split semantics test cases",
    "tests": [
        {"name": "codenet_train_only", "description": "CodeNet Batch1 records remain train-only; validation/test assignments are rejected.", "fixture": "codenet_train_only.json", "expected": "fail"},
        {"name": "no_fabricated_assignments", "description": "No fabricated validation/test assignments for CodeNet; source split values preserved as-is.", "fixture": "no_fabricated_assignments.json", "expected": "pass"},
        {"name": "unassigned_split_behavior", "description": "Unassigned or missing split behavior defined per dataset constraint.", "fixture": "unassigned_split.json", "expected": "pass"},
        {"name": "split_never_pair_label", "description": "Split value must never be inferred as pair label; separate semantic domains.", "fixture": "split_not_pair_label.json", "expected": "pass"},
        {"n
