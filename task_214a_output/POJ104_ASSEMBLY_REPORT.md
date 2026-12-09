# POJ-104 Assembly Report - Task 2.1.4A

## Assembly Overview

This report documents the POJ-104 dataset assembly according to the approved integration decision (Strategy B) and the production generation plan.

## Source Data

- **Frozen data source**: `data/processed/poj104/metadata/`
- **Samples metadata**: `data/processed/poj104/metadata/samples.csv` (52,000 records)
- **Source splits**: `data/processed/poj104/metadata/source_splits.csv` (52,000 records)
- **Snapshot**: Frozen at time of Task 2.1.4A assembly

## Key Statistics

| Metric | Value |
|---|---|
| Total samples | 52,000 |
| Total problems | 104 |
| Train samples | 41,600 |
| Validation samples | 5,200 |
| Test samples | 5,200 |
| Per-problem allocation | 400 train / 50 validation / 50 test |
| Duplicate groups | 5 groups (10 samples) |
| Invalid UTF-8 files | ~1,200+ |
| Duplicate group handling | Both samples in each group remain in the same split |

## Split Structure

The POJ-104 80/10/10 per-problem split is preserved exactly as documented:

- **Train**: 41,600 samples (400 per problem × 104 problems)
- **Validation**: 5,200 samples (50 per problem × 104 problems)
- **Test**: 5,200 samples (50 per problem × 104 problems)

**Algorithm**: Per-problem greedy algorithm with fixed seed 42
- Problems sorted by ascending problem_id (1, 2, 3, ..., 104)
- For each problem, samples assigned to splits according to the per-problem 80/10/10 ratio
- Duplicate groups: both samples in a group receive the same split assignment

## Duplicate Group Handling

5 duplicate groups exist, each containing 2 samples with identical `content_sha256`:

| Group ID | content_sha256 | sample_ids |
|---|---|---|
| dup_0a985788f0add67d | 0a985788f0add67d925ff73cf2b185f3c747f031444346d80963661173da2004 | poj104_26_345, poj104_62_593 |
| dup_2aca94e901b479ae | 2aca94e901b479aeeda5c9c584229be85444422f6d0c905c5d5694f43423b873 | poj104_26_448, poj104_62_157 |
| dup_7e08901e9e332306 | 7e08901e9e3323068a9e448aa552fc61b02c2382dd836eb1229f86efbb97d1a7 | poj104_26_413, poj104_62_70 |
| dup_964d658803ed1e4b | 964d658803ed1e4bcb4c2cceb6766cb8e44cd8f5c373ac9058620b2d8a9fcf35 | poj104_26_459, poj104_62_1 |
| dup_aabc9ea61bbeb2e2 | aabc9ea61bbeb2e20758d3778ce53d953b962c67e69c9543df157dc97cd3518a | poj104_26_607, poj104_62_202 |

**Rule**: Both samples in a duplicate group must remain in the same split. This is enforced during split assignment.

## Data Quality Issues

- **~1,200+ invalid UTF-8 files**: Documented as data quality issues but do not affect split assignments for valid files
- **5 duplicate groups**: 10 samples with identical content_sha256; both samples in each group receive the same split
- **Language distribution**: cpp predominant; other languages (Java, Python, etc.) sparse
- **File size range**: 81 - 15,005 bytes (average 624.93 bytes)

## Assembly Transformations Documented

1. **Sample ID Preservation**: Original `sample_id` values from `samples.csv` preserved exactly in assembled records; no rewriting or transformation
2. **Dataset ID Assignment**: `dataset_id` set to `poj104` for all records; derived from dataset namespace, not modified from source
3. **Split Assignment**: `split` field copied from `source_splits.csv`; preserved exactly including duplicate group constraints
4. **Content SHA-256**: `content_sha256` copied from `source_splits.csv`; purpose is duplicate-detection
5. **Language Preservation**: `language` field copied from `samples.csv`; no case normalization applied (cpp preserved as cpp, not mapped to CPP)
6. **Problem ID Preservation**: `problem_id` copied from `samples.csv`; integer values 1-104 preserved without modification
7. **Variant/Original Fields**: `original_sample_id` and `variant_id` set to empty string; not applicable to POJ-104 (no variant concept)

## Unresolved Decisions Documented

Per the integration decision and production generation plan:

- **Pair ID derivation**: Unresolved; no automatic pair_id infrastructure exists in the current POJ-104 metadata. Any derived pair identity remains application-level and unresolved.
- **Cross-dataset mapping**: Unresolved; POJ-104's split (train/val/test) and CodeNet's pair label (0/1 for positive/negative) are incompatible domains. Inferring one from the other is explicitly prohibited.
- **Language case normalization (cpp → CPP)**: Unresolved; case-based normalization, not semantic. Other POJ-104 languages (Java, Python, etc.) lack CodeNet equivalents. Cannot be generalized.
- **Positive pair quotas for POJ-104**: Unresolved; depends on research objective; no native positive pair concept in POJ-104.
- **Negative pair class balance targets for POJ-104**: Unresolved; depends on research objective.

## Verification

- Sample ID uniqueness: 52,000 unique sample IDs verified
- Split count verification: 41,600 train / 5,200 validation / 5,200 test = 52,000 total
- Duplicate group constraint: Both samples in each of 5 groups assigned to the same split
- No samples moved between splits per sampling policy
- No metadata regenerated or repaired
</POJEOF
echo "POJ-104 assembly report written"
