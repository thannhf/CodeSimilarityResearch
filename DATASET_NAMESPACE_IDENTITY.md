# Dataset Namespace & Identity Design

## Objective
Design a deterministic, collision-safe identity and namespace contract for POJ-104 and CodeNet Batch1, based on the approved unified schema from Task 2.1.1A.

## 1. Dataset Namespace
### 1.1 Canonical Dataset Identifiers
- **POJ-104**: `poj104`
- **CodeNet Batch1**: `codenet`

### 1.2 Namespace Preservation
- Original dataset identifiers are preserved unchanged:
  - POJ-104 samples retain their original `poj104_{problem}_{nr}` format
  - CodeNet Batch1 samples retain their original `codenet_s{number}` format
- Namespace prefixes are added for cross-dataset collision prevention, not to replace original identifiers

### 1.3 Namespace Ambiguity Prevention
- Full qualification format: `{dataset_id}:{local_id}`
- Example: `poj104_1_1001` vs `codenet_s551934034`
- The dataset prefix is explicitly part of the identity, not a transformation

## 2. Sample Identity
### 2.1 Canonical Sample ID Construction
| Component | POJ-104 | CodeNet Batch1 | Notes |
|-----------|---------|----------------|-------|
| `dataset_id` | `poj104` | `codenet` | Fixed per dataset |
| `local_id` | `poj104_{problem_id}_{sequential_number}` | `codenet_s{number}` | Preserved from original datasets |
| `full_qualified_id` | `poj104:poj104_1_1001` | `codenet:codenet_s551934034` | For cross-dataset systems |

### 2.2 Original Sample ID Preservation
- POJ-104 sample IDs are preserved exactly as they appear in `samples.csv`
- CodeNet Batch1 sample IDs are preserved exactly as they appear in `selection_manifest.csv`
- No normalization that silently changes source identity
- The `dataset_id` field provides collision prevention without modifying original IDs

### 2.3 Collision Prevention
- IDs from different datasets cannot collide because of the `dataset_id` prefix
- Within the same dataset, original ID uniqueness is preserved
- No two samples share the same `full_qualified_id` across datasets

## 3. Problem Identity
### 3.1 Canonical Problem Identity Representation
| Aspect | POJ-104 | CodeNet Batch1 | Notes |
|--------|---------|----------------|-------|
| `problem_id` format | Integer 1-104 | String with `p` prefix (e.g., `p00040`) | Preserved as-is from each dataset |
| `problem_name` | Not part of core schema | Not part of core schema | Both datasets have problem metadata outside core schema |
| `problem_mapping` | POJ-104 uses integer IDs 1-104 | CodeNet uses string IDs p00040-p03221 | **No automatic mapping** - documented as unresolved

### 3.2 Reversible Problem Mapping
| Direction | POJ-104 → CodeNet | CodeNet → POJ-104 | Notes |
|-----------|-------------------|-------------------|-------|
| `integer → string` | Not defined (POJ-104 range 1-104 doesn't map to CodeNet's p00040-p03221) | Not defined | **Unresolved** - problem spaces don't overlap |
| `string → integer` | Not defined | Not defined | **Unresolved** - different ID systems |

### 3.3 Problem Identity Preservation
- POJ-104 problem IDs (1-104) are preserved exactly as integers
- CodeNet Batch1 problem IDs (p00040-p03221) are preserved exactly as strings
- No assumption that identical problem names imply identical problems
- No automatic problem mapping defined (unresolved gap)

## 4. Variant Lineage
### 4.1 Variant Sample Reference
| Field | POJ-104 | CodeNet Batch1 | Notes |
|-------|---------|----------------|-------|
| `variant_id` | *Not applicable* | `codenet_s{number}_v{XXX}` | POJ-104 has no variant concept |
| `original_sample_id` | *Not applicable* | `variant_registry.original_sample_id` | POJ-104 has no variant concept |
| `transformation_provenance` | N/A | From `variant_registry.csv` `transformation` field | Preserved from CodeNet records |
| `source_dataset` | N/A | `codenet` | Preserved in variant metadata |

### 4.2 Lineage Preservation
- POJ-104: No variant concept exists; original/variant lineage is not applicable
- CodeNet Batch1: Explicit lineage from `selection_manifest.sample_id` → `variant_registry.original_sample_id` → `variant_registry.variant_id` → `variant_files`
- No fabricated lineage for POJ-104 samples
- Variant provenance explicitly documented only for CodeNet Batch1

## 5. Pair Identity
### 5.1 Pair ID Construction
| Dataset | pair_id Format | Notes |
|---------|--------------|-------|
| POJ-104 | `poj104:dup_{content_sha256_hash}` | Derived from `content_sha256` duplicate groups; no native pair_id exists |
| CodeNet Batch1 | `pair_{hash}` from `pair_id` column | Preserved from `positive_pairs.csv` / `negative_pairs.csv` |

### 5.2 Pair Endpoint Reference
| Field | POJ-104 | CodeNet Batch1 | Notes |
|-------|---------|----------------|-------|
| `sample_a_id` | Inferred from `content_sha256` duplicate groups | From `positive_pairs.csv` / `negative_pairs.csv` | Preserved as-is |
| `sample_b_id` | Inferred from `content_sha256` duplicate groups (same group) | From `positive_pairs.csv` / `negative_pairs.csv` | Preserved as-is |

### 5.3 Pair Label Separation from Split
- Pair labels (`label`: 0/1) are **separate** from dataset splits (`split`: train/val/test)
- POJ-104 has no pair label; `split` serves as implicit sample labeling
- CodeNet has explicit `label` 0/1 for pair similarity
- **Never infer pair labels from dataset splits**

## 6. Reversibility and Collision Handling
### 6.1 Canonical-to-Original Lookup
| Direction | Method | Notes |
|-----------|--------|-------|
| `full_qualified_id` → original | Strip `dataset_id:` prefix | `poj104:poj104_1_1001` → `poj104_1_1001` |
| `full_qualified_id` → original | Strip `dataset_id:` prefix | `codenet:codenet_s551934034` → `codenet_s551934034` |

### 6.2 Original-to-Canonical Lookup
| Dataset | Method | Notes |
|---------|--------|-------|
| POJ-104 | Prepend `poj104:` | For cross-dataset systems |
| CodeNet Batch1 | Prepend `codenet:` | For cross-dataset systems |

### 6.3 Collision Handling
| Scenario | Behavior | Notes |
|-----------|----------|-------|
| Duplicate IDs within same dataset | Preserve original uniqueness | No collision within dataset |
| IDs from different datasets | Always distinct via `dataset_id` prefix | `poj104:...` vs `codenet:...` |
| Malformed ID format | Reject and log | Do not silently correct |
| Ambiguous mappings | Do not map | Explicitly refuse |

## 7. Audit Requirements
### 7.1 Sample ID Uniqueness
- Verify no duplicate `sample_id` within each dataset
- Verify `full_qualified_id` uniqueness across datasets

### 7.2 Pair ID Uniqueness
- Verify no duplicate `pair_id` within each dataset
- Verify `pair_id` uniqueness across datasets via `dataset_id` prefix

### 7.3 Pair Endpoint Validity
- Verify `sample_a_id` and `sample_b_id` reference valid sample IDs
- Verify `dataset_id` consistency between pair endpoints and their samples

### 7.3 Dataset Namespace Consistency
- Verify all samples have `dataset_id` field set to either `poj104` or `codenet`
- Verify no sample has both `poj104` and `codenet` prefixes

### 7.3 Original/Variant Lineage Integrity
- For CodeNet: verify `variant_id` → `original_sample_id` mapping is consistent
- For POJ-104: document that no variant concept exists

### 7.4 Problem Mapping Reversibility
- Document that POJ-104 → CodeNet problem mapping is **not defined**
- Document that CodeNet → POJ-104 problem mapping is **not defined**
- No assumed mapping between different problem ID systems

### 7.5 Cross-Dataset Collision Prevention
- Verify `dataset_id` prefix is present on all `sample_id` values
- Verify no two samples from different datasets share the same local ID
- Verify `dataset_id` is consistent across all metadata fields

## 7. Constraints and Unresolved Issues
### 7.1 Design Constraints
- No data modification or migration
- No ID rewriting or renaming of original records
- Design is documentation-only for audit purposes
- Based on evidence from tasks 2.1.0A-2.1.1A

### 7.2 Unresolved Issues and Assumptions
1. **POJ-104 pair_id derivation**: No native pair_id exists; derivation from `content_sha256` requires application-level logic. No canonical pair_id format defined for POJ-104.

2. **POJ-104 pair label gap**: No pai
