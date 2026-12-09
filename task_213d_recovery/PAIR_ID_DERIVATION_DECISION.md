# Pair ID Derivation Decision Record

## Task 2.1.3D — Positive Pair Generation & Validation

### Adopted Pair ID Derivation Policy

```
canonical_key = "codenet|positive|<original_sample_id>|<variant_id>"
pair_id = "pair_" + SHA256(UTF-8(canonical_key)).hexdigest()
```

### Rules

- Use the exact original sample ID and variant ID from the accepted variant manifest.
- Preserve endpoint direction: original is always endpoint A; variant is always endpoint B.
- Use the full lowercase 64-character SHA-256 hexadecimal digest.
- Prefix the digest with `pair_`.
- Do not use UUIDs, random values, timestamps, row numbers, or sequential counters.
- Do not normalize, lowercase, trim, or otherwise modify endpoint IDs before constructing the canonical key.
- The same original-variant relationship must always produce the same pair ID.
- Different relationships must produce different pair IDs.
- Detect and fail on any pair ID collision.
- Document the exact encoding, delimiter, field order, prefix, and hash algorithm.

### Encoding Specification

- **Canonical key format**: `codenet|positive|<original_sample_id>|<variant_id>`
  - Fields are delimited by the pipe character `|`
  - `<original_sample_id>` is the exact original sample ID from the manifest (e.g., `codenet_s551934034`)
  - `<variant_id>` is the exact variant ID from the manifest (e.g., `codenet_s551934034_v001`)
  - No normalization, lowercasing, trimming, or other modification of endpoint IDs
  
- **Hash algorithm**: SHA-256
- **Input encoding**: UTF-8
- **Digest**: Full lowercase 64-character hexadecimal
- **Prefix**: `pair_`
- **Result**: `pair_` + 64-character hex digest

### Example

For original_id=`codenet_s551934034` and variant_id=`codenet_s551934034_v001`:

```
canonical_key = "codenet|positive|codenet_s551934034|codenet_s551934034_v001"
pair_id = "pair_" + SHA256 UTF-8(canonical_key).hexdigest()
```

The pair_id is deterministically derived and will always be the same for the same original-variant relationship.

### Collision Detection

- All generated pair IDs are checked for uniqueness.
- If any pair ID collision is detected, the generation process stops and reports the exact issue.
- No two different original-variant relationships should produce the same pair ID.

### Adoption

This policy is adopted as the Task 2.1.3D decision and will not be silently changed later.