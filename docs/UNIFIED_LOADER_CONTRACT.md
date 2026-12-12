# Unified Loader Contract

## Contract identity

- **Name:** `unified_loader_contract`
- **Schema version:** `1.0.0`
- **Scope:** POJ-104 and CodeNet Batch1
- **Integration strategy:** **B — Unified schema, separate datasets**
- **Mode:** Deterministic and read-only

## 1. Loader interface

- Expose a read-only load operation that accepts a dataset identifier, dataset root, and explicit source metadata/configuration paths.
- Return a structured result containing `dataset_id`, unified samples, unified pairs, validation findings, and structured errors.
- Do not merge source datasets or write transformed records back to either source.

## 2. POJ-104 adapter

- Read `samples.csv`, `source_splits.csv`, and `duplicate_groups.csv` only from the caller-supplied POJ-104 root.
- Preserve each source `sample_id`, `problem_id`, `language`, `source_path`, `original_path`, `split`, `split_version`, `content_sha256`, and `duplicate_group_id` without rewriting source IDs.
- Use `content_sha256` only for its evidenced duplicate-detection purpose; it is not a pair label or native `pair_id`.
- Represent the absence of a native POJ-104 `pair_id`, label, `pair_type`, `variant_id`, or variant lineage explicitly; do not fabricate these values.
- Expose duplicate-group membership as source evidence. Any derived pair identity remains unresolved unless a separately approved derivation rule is supplied.

## 3. CodeNet Batch1 adapter

- Read `selection_manifest.csv`, `variant_registry.csv`, `positive_pairs.csv`, `negative_pairs.csv`, and the freeze record from the caller-supplied CodeNet Batch1 root.
- Preserve source sample IDs, pair IDs, pair endpoints, labels, pair types, source paths, source hashes, variant hashes, `original_sample_id` lineage, and transformation metadata.
- Preserve the recorded split value; CodeNet Batch1 is train-only.
- Reject or report any CodeNet validation/test assignment as a contract violation; never create validation/test assignments.

## 4. Unified sample output

- Emit `schema_version`, `dataset_id`, source `sample_id`, `problem_id`, `language`, `source_path`, `source_sha256` when evidenced, `content_sha256` when evidenced, `split`, `split_source`, and dataset-specific metadata.
- Preserve the original `sample_id` exactly and expose collision-safe `full_qualified_id` as `dataset_id:local_id`; do not replace the source ID.
- Keep POJ-104 `original_path` distinct from CodeNet `original_sample_id`; do not reinterpret a path as a sample identifier.
- Represent CodeNet `variant_id` and `original_sample_id` lineage only when present in the source registry; POJ-104 has no variant concept.

## 5. Unified pair output

- Emit `schema_version`, `dataset_id`, `pair_id`, `sample_a_id`, `sample_b_id`, `label`, `pair_type`, `split`, `split_source`, and preserved `pair_metadata`.
- Preserve CodeNet `pair_id`, endpoints, label `0`/`1`, `pair_type` positive/negative, and source split without inferring one field from another.
- For POJ-104, emit no pair record unless source duplicate-group evidence and an explicit pair derivation policy define its endpoints; any unsupported `pair_id` remains missing and is reported.
- Represent POJ-104 label and `pair_type` as not applicable/null; never derive either from split or duplicate membership.

## 6. Missing metadata semantics

- Distinguish `present`, `missing`, `invalid`, and `not_applicable` values in validation findings.
- Use null for absent optional metadata and retain a status/reason; do not replace missing values with fabricated identifiers, labels, hashes, lineage, or splits.
- Treat missing required identifiers, endpoints, source paths, or CodeNet pair labels as record errors; do not silently drop or repair them.
- Do not infer CodeNet validation/test splits or POJ-104 pair labels.

## 7. Validation requirements

- Validate required columns, schema version, unique sample IDs and pair IDs within each dataset, valid dataset namespace, and source-relative paths.
- Validate pair endpoints resolve to samples in the same dataset and preserve endpoint IDs exactly.
- Validate split values against source evidence; enforce CodeNet Batch1 train-only and preserve POJ-104 recorded train/validation/test values.
- Validate label and `pair_type` as separate domains; for CodeNet verify the recorded pair_type/label combination without inferring either missing field.
- Validate hash syntax and annotate each hash with its distinct purpose: `duplicate-detection`, `source-integrity`, `variant-integrity`, or `pair-integrity`.
- Validate CodeNet variant-to-original lineage against the registry; do not invent POJ-104 variant lineage.
- Report unresolved schema or evidence gaps rather than treating them as passed.

## 8. Structured errors

- Each error contains `code`, `severity`, `dataset_id`, `input_file`, `row_number` when available, `field` when available, `message`, and source `context` when safe.
- Use stable error codes for missing required metadata, invalid schema/version, duplicate identifiers, invalid paths, unresolved pair identity, invalid split, pair endpoint mismatch, hash-purpose mismatch, and lineage mismatch.
- Warnings must not be represented as successful validation; fatal record errors must be visible in the returned result.

## 9. Determinism and read-only behavior

- Identical source bytes, adapter configuration, and schema version produce the same semantic output and stable ordering.
- Do not use randomness, timestamps, generation, migration, normalization that changes source identifiers, or implicit fallback values.
- Open inputs for reading only; do not modify, create, delete, or rename source files or frozen artifacts.
- Keep POJ-104 and CodeNet Batch1 separate under Strategy B; mappings are explicit and evidence-backed.

## 10. Task 2.1.1D test requirements

- Test each adapter with representative valid records and verify exact preservation of source IDs, dataset namespace, problem IDs, language, paths, splits, hashes, and lineage.
- Test that POJ-104 label and `pair_type` remain null/not-applicable and are never inferred from split; test that unsupported native pair identity is reported.
- Test that CodeNet Batch1 records remain train-only and that validation/test source values are rejected without being synthesized.
- Test positive/negative labels separately from split values, endpoint integrity, duplicate IDs, missing required metadata, optional missing metadata, invalid hashes, and lineage mismatches.
- Test stable output and stable error codes across repeated loads of identical inputs.
- Snapshot input file hashes and directory contents before/after loading; verify the loader makes no filesystem modifications.
- Test Strategy B separation: no merged dataset output, no frozen-data writes, no generation CLI, and no inferred cross-dataset equivalence.

## Structured error fields and codes

**Required fields:** `code`, `severity`, `dataset_id`, `input_file`, `row_number`, `field`, `message`, `context`.

**Error codes:** `MISSING_REQUIRED_METADATA`, `INVALID_SCHEMA`, `UNSUPPORTED_SCHEMA_VERSION`, `DUPLICATE_IDENTIFIER`, `INVALID_SOURCE_PATH`, `UNRESOLVED_PAIR_IDENTITY`, `INVALID_SPLIT`, `PAIR_ENDPOINT_MISMATCH`, `HASH_PURPOSE_MISMATCH`, `LINEAGE_MISMATCH`.

**Severity values:** `warning`, `error`.

## Dataset-specific constraints

| Dataset | Split | Pair identity/labels | Lineage |
|---|---|---|---|
| POJ-104 | Preserve recorded 80/10/10 train/validation/test per problem. | No native pair ID, pair label, or pair type; report the missing/unresolved values. | Variant lineage is not applicable. |
| CodeNet Batch1 | Train only; validation/test are forbidden. | Preserve source pair IDs, labels `0`/`1`, and pair types `positive`/`negative`. | Preserve `variant_id` → `original_sample_id` from `variant_registry.csv`. |

## Hash purposes

- `duplicate-detection`: POJ-104 `content_sha256` duplicate groups.
- `source-integrity`: CodeNet `source_sha256`.
- `variant-integrity`: CodeNet `variant_sha256`.
- `pair-integrity`: CodeNet pair metadata/identity context.

These purposes are distinct. A shared SHA-256 algorithm does not establish semantic equivalence.
