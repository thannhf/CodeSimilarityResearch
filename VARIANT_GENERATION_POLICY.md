# VARIANT GENERATION POLICY

## Eligible Original Samples

- **POJ-104**: No variant concept exists. Duplicate groups based on content_sha256 are the closest analogue, but these are existing duplicate samples, not "generated variants."
- **CodeNet Batch1**: 12 original samples from selection_manifest.csv are eligible as originals for variant generation. Only C and CPP languages are supported. This is a frozen constraint from the artifact inventory.

## Supported Programming Languages

- **POJ-104**: cpp predominantly; other languages (Java, Python, etc.) are sparse and not supported for variant generation (no CodeNet equivalent).
- **CodeNet Batch1**: C and CPP only. This is a frozen constraint from the artifact inventory.

## Allowed Transformation Categories

Based on CodeNet Batch1 evidence:

- `whitespace`: Whitespace-only changes (e.g., re-indentation, spacing adjustments). 4 variants observed.
- `formatting`: Formatting changes (e.g., brace style, line wrapping). 3 variants observed.
- `comments`: Comment addition/removal/comment. 4 variants observed.

These are the only transformation types with evidence in the existing Batch1 artifact.

## Disallowed Transformations

- Any transformation that changes semantic meaning (e.g., replacing algorithm logic, changing control flow).
- Any transformation that introduces compilation errors (beyond the documented 4 VALIDATION_FAIL rejections).
- Any transformation that changes the language (e.g., cpp → Java) — not supported because Java has no CodeNet equivalent.
- `NO_CHANGE` transformations (63 rejections in Batch1) are disallowed as valid variants because they produce byte-identical output to the original.

## Semantic-Preservation Requirements

- Variants must compile successfully (where applicable).
- Variants must not change the functional behavior of the code (semantic preservation is assumed but not guaranteed by syntactic transformations alone — per the unified schema spec: "Do not assume that syntactic similarity alone proves semantic equivalence").
- The existing Batch1 rejection breakdown (63 NO_CHANGE, 7 DUPLICATE_CONTENT, 4 VALIDATION_FAIL) documents the failure modes; variants causing VALIDATION_FAIL are rejected.

## Compilation Requirements Where Applicable

- For C/CPP sources, successful compilation is a prerequisite for variant acceptance.
- The Batch1 evidence shows one C source (s736704340, p00045) fails strict compile due to missing math.h declaration for floor. Such originals have 0/2 variants accepted.

## Validation Requirements

- Generated variants are validated against the variant generation pipeline (compilation, syntax check, SHA-256 integrity).
- Variants that fail validation are rejected and counted in the rejection breakdown (NO_CHANGE, DUPLICATE_CONTENT, VALIDATION_FAIL categories).
- Accepted variants must have a valid variant_id, original_sample_id, transformation type, seed, source_sha256, and variant_sha256.

## Maximum Variants Per Original

- **CodeNet Batch1**: Target of 2 variants per original sample (12 originals × 2 = 24 target), but only 11 accepted. The acceptance rate is ~12.9% (11/85 total attempts, where 85 = 12×2 + extra attempts from retries).
- **Per original**: maximum 2 accepted variants (the target quota).

## Variant Acceptance Criteria

- Compilation succeeds (no syntax errors, no missing declarations).
- Variant content is not byte-identical to the original (rejects as DUPLICATE_CONTENT).
- Variant passes syntax/SEMANTIC validation (rejects as VALIDATION_FAIL if it fails).
- Transformation category is one of the allowed types (whitespace, formatting, comments).
- Variants maintain explicit relationship with their original sample via original_sample_id.

## Variant Rejection Criteria

- `NO_CHANGE`: Generated variant is byte-identical to the original (63 rejections in Batch1).
- `DUPLICATE_CONTENT`: Variant content matches another variant or the original (7 rejections in Batch1).
- `VALIDATION_FAIL`: Generated variant has syntax errors or compilation failures (4 rejections in Batch1).
- Unsupported transformation type.
- Variant introduces compilation errors beyond the original's capabilities.

## Retry Limits

- Maximum 5 attempts per variant (as per freeze record configuration: `max_attempts_per_variant: 5`).
- After 5 failed attempts, the original is marked as "FAILED" for variant generation and no further retries are performed.

## Random Seed Strategy

- Each variant generation attempt uses a deterministic seed derived from the original sample_id and a base seed (42).
- The seed is documented in the variant registry (variant_registry.csv `seed` field).
- Different transformation types use different seed derivation, but all are deterministic given the original sample_id and base seed.

## Variant Lineage Metadata (Persisted with Each Variant)

- `variant_id`: explicit CodeNet variant identifier (e.g., `codenet_s080797756_v001`).
- `original_sample_id`: link to the original sample (e.g., `codenet_s080797756`).
- `problem_id`: problem identifier from the original (e.g., `p00312`).
- `language`: programming language (C or CPP).
- `transformation`: category of transformation (whitespace, formatting, comments).
- `seed`: random seed used for this generation attempt.
- `source_sha256`: SHA-256 of the original source file.
- `variant_sha256`: SHA-256 of the generated variant file.
- `relative_path`: path where the variant file is stored (relative to dataset root).
- `status`: ACCEPTED or REJECTED, with rejection reason if applicable.
- `acceptance_rate`: computed as accepted_variants / target_variants per dataset.
