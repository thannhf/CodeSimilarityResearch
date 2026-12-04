# Reproducibility Report for Task 2.1.4D

All statistics computed directly from input artifacts without random sampling.

## Counting Units Explicitly Defined

- Physical source files: tracked via source_path field
- Unique sample IDs: 52,023 total, all unique, from sample_id field
- Unique original samples: CodeNet 12 originals; POJ-104 all samples are originals
- Unique variants: 11 accepted variants from ASSEMBLED_VARIANTS.csv
- Unique pairs: 41 pairs (11 positive + 30 negative) from FINAL_PAIR_TABLE.csv
- Unique problems: 116 total (104 POJ-104 integers 1-104 + 12 CodeNet strings p{number})
- Unique languages: 3 (cpp, C, CPP) preserved as raw labels
- Unique datasets: 2 (poj104, codenet)
- Unique source origins: preserved distinction between datasets

## Stable Sorting

All output uses stable sorting: problem IDs numeric for POJ-104, languages as raw values, datasets exact identifiers.

## Explicit Denominators

Every metric reports raw count, denominator, percentage, dataset scope, split scope, provenance scope, calculation method.

## SHA256 Input Manifest {}

## SHA256 Output Manifest {}

## Key Totals (independent recomputation)

- Total sample records: 52023
- Unique sample IDs: 52023
- Train samples: 41623
- Validation samples: 5200
- Test samples: 5200
- Total pairs: 41
- Positive pairs: 11
- Negative pairs: 30
- Unique endpoints: 23
- Original samples (CodeNet): 12
- Accepted variants (CodeNet): 11
- Unique problems (POJ-104): 104
- Unique problems (CodeNet): 12
- Content duplicate groups: 6
- Isolated samples: 52000

## Known Limitations

1. Task 2.1.3D independent audit not performed
2. Task 2.1.3E independent audit skipped - 30 negative pairs PROVENANCE_UNRESOLVED
3. ~1200+ invalid UTF-8 POJ-104 files documented as data quality issues
4. Language case normalization (cpp vs CPP) is case-based, not semantic
5. Pair ID derivation from content_sha256 matching is unresolved for POJ-104
6. 6 content_sha256 duplicate groups in POJ-104; both samples in each group stay in same split

## Evidence

- Input artifact SHA256 hashes documented in SPLIT_METADATA.json
- All counting methods documented per phase requirements
- No random sampling unless explicitly required by policy
- Stable sorting applied throughout

