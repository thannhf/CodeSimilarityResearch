# Metadata Mapping Report - Task 2.1.4A

## Overview
This report documents the metadata mapping from source datasets (POJ-104 and CodeNet Batch1) to the unified schema as implemented in Task 2.1.4A.

## Mapped Fields

### Core Sample Fields

| Unified Field | POJ-104 Source | CodeNet Source | Notes |
|---|---|---|---|
| `sample_id` | `sample_id` from samples.csv | `sample_id` from selection_manifest.csv | Preserved exactly; no transformation |
| `dataset` | `poj104` (derived) | `codenet` (derived) | Derived from dataset namespace; not stored in source metadata |
| `language` | `language` from samples.csv | `language` from selection_manifest.csv | Preserved exactly; POJ-104: cpp predominantly; CodeNet: C or CPP |
| `problem_id` | `problem_id` from samples.csv | `problem_id` from selection_manifest.csv | Preserved exactly; POJ-104: integer 1-104; CodeNet: string p{number} |
| `split` | `split` from source_splits.csv | `split` from selection_manifest.csv | Preserved exactly; POJ-104: 80/10/10 per problem; CodeNet: train-only |
| `source_path` | `source_path` from samples.csv | `source_path` from selection_manifest.csv | Preserved exactly; relative path within dataset |
| `content_sha256` | `content_sha256` from source_splits.csv | (not in selection_manifest; from variant_registry for variants) | SHA-256 for duplicate detection (POJ-104) / source integrity (CodeNet) |
| `file_size` | `file_size_bytes` from samples.csv | (derived from variant files) | File size in bytes; POJ-104 from source metadata; CodeNet variants from actual files |

### CodeNet-Specific Fields

| Unified Field | CodeNet Source | Notes |
|---|---|---|
| `original_sample_id` | `original_sample_id` from variant_registry.csv | Links a variant to its original sample; not applicable to original samples (preserved as self-reference) |
| `variant_id` | `variant_id` from variant_registry.csv | Explicit CodeNet variant identifier (e.g., `codenet_s080797756_v001`); not applicable to POJ-104 |

### POJ-104-Specific Considerations

- `original_sample_id`: Set to empty string; POJ-104 has no variant lineage concept
- `variant_id`: Set to empty string; POJ-104 has no native variant concept
- `content_sha256`: Used for duplicate-group detection (5 groups of 2 samples with identical content_sha256)
- Duplicate groups: 5 groups documented; both samples in a group receive the same split assignment

### CodeNet-Specific Considerations

- `original_sample_id`: Mapped from `variant_registry.original_sample_id`; establishes lineage: `selection_manifest.sample_id → variant_registry.original_sample_id → variant_registry.variant_id`
- `variant_id`: Mapped from `variant_registry.variant_id`; explicit variant identifier preserved without modification
- `content_sha256`: Source integrity hash from `variant_registry.source_sha256`; different purpose annotation from POJ-104 `content_sha256` (duplicate-detection vs. source-integrity)

## Unmapped / Not Applicable Fields

The following unified schema fields are either not applicable or set to null/empty for one or both datasets:

- `pair_id`: No native pair_id in POJ-104; CodeNet pair_ids preserved from source metadata but not mapped to sample records
- `pair_label`: Not applicable at sample level; used only in pair table
- `pair_type`: Not applicable at sample level; used only in pair table
- `sample_id_a`, `sample_id_b`: Pair endpoint fields; used only in pair table
- `label`: Pair label; used only in pair table
- `pair_type`: Pair type (positive/negative); used only in pair table
- `sampling_method`: Not applicable; sampling method documented in assembly policy
- `seed`: Random seed (42) used for sampling; documented in reproducibility report
- `seed`: Not stored per-sample; documented at assembly level

## Mapping Principles

1. **Preservation Rule**: Original sample IDs are preserved exactly; no rewriting or transformation of IDs
2. **Namespace Qualification**: Dataset identity qualified via `dataset_id` field, not by modifying sample IDs
3. **Null/Empty for N/A**: Fields not applicable to a dataset are set to empty string, not null (except where schema allows)
4. **No Fabrication**: No hashes or metadata are fabricated; missing values documented as empty
5. **Language Labels**: Not normalized case-wise (cpp → CPP) unless explicitly authorized; preserved from source

## Documentation of Renamed Fields

No fields were renamed during the mapping process. All source field names map directly to unified schema field names with the same name. The only exceptions are dataset-level derivations (e.g., `dataset` field derived from the dataset namespace).

## Documentation of Normalized Values

- `language`: POJ-104 preserves source value (cpp, java, python, etc.); CodeNet preserves C or CPP
- `split`: POJ-104 preserves per-problem 80/10/10 assignment; CodeNet preserves train-only
- `dataset`: Derived from dataset namespace; not present in source metadata

## Missing, Unknown, and Not-Applicable Values

- **Missing**: If a source field is absent, the unified field is set to empty string
- **Unknown**: Not explicitly used; absence documented as empty string
- **Not-Applicable**: Fields like `original_sample_id`, `variant_id` for POJ-104 are set to empty string

## Schema Compatibility Summary

| Field | POJ-104 Compatibility | CodeNet Compatibility | Notes |
|---|---|---|---|
| `sample_id` | Full | Full | Preserved exactly |
| `dataset` | Partial | Partial | Derived, not from source |
| `language` | Full | Full | Preserved exactly |
| `problem_id` | Full | Full | Different representations (int vs string) |
| `split` | Full | Full | Different constraints (80/10/10 vs train-only) |
| `source_path` | Full | Full | Preserved exactly |
| `content_sha256` | Full (duplicate-detection) | Full (source-integrity) | Different purposes per hash purpose distinctions |
| `file_size` | Full | Partial | POJ-104 from metadata; CodeNet from variant files |
| `original_sample_id` | Empty (N/A) | Full (lineage) | Not applicable to POJ-104 |
| `variant_id` | Empty (N/A) | Full (explicit) | Not applicable to POJ-104 |

