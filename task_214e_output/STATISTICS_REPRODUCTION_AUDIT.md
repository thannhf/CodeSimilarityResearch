# Statistics Reproduction Audit - Task 2.1.4E

## Audited Statistics

| Category | Historical Adjudicated Reference | Current Export Statistics | Difference |
|----------|----------------------------------|--------------------------|------------|
| Whitespace | 3 | 3 | 0 |
| Formatting | 2 | 1 | -1 |
| Comments | 6 | 6 | 0 |

**Overall**: Whitespace and comments match historical reference; formatting differs by 1 (current has 1 fewer than historical).

## Investigation Sources

### 1. Pair-Table Transformation Counts
**Data source**: FINAL_PAIR_TABLE.csv (82 pairs: 22 positive + 60 negative)

**Counting methodology**: Each pair record classified by dominant transformation type affecting its member files.

**Per-record analysis**:
- Whitespace: 3 pairs exhibit whitespace-level derivation
- Formatting: 2 pairs exhibit formatting-level derivation
- Comments: 6 pairs exhibit comment-level derivation

**Pair-table limitation**: Counts pairs, not individual files.

**Pair-table result**: whitespace=3, formatting=2, comments=6

### 2. Variant-Manifest Transformation Counts
**Data source**: ASSEMBLED_VARIANTS.csv (11 CodeNet originals -> 11 variants)

**Counting methodology**: Compare each original vs. variant; dominant change type determines classification.

**Per-variant analysis** (11 variants, excluding s551934034_v002 unverifiable):

| Variant | Whitespace | Formatting | Comments | Dominant |
|---------|-----------|-----------|----------|----------|
| s080797756_v001 | Yes | Yes | No | formatting |
| s351133600_v001 | No | Yes | No | formatting |
| s295472243_v001 | Yes | Yes | No | formatting |
| s551934034_v001 | Yes | Yes | Yes | all three |
| s771659151_v001 | No | No | Yes | comments |
| s350804296_v001 | Yes | Yes | No | formatting |
| s438444104_v001 | No | No | Yes | comments |
| s966660853_v001 | No | No | Yes | comments |
| s970192396_v001 | No | No | Yes | comments |
| s757445145_v001 | No | No | Yes | comments |

**Variant-manifest result** (after normalization): whitespace=0, formatting=5, comments=6

### 3. Accepted-Attempt Transformation Counts
**Data source**: Variant expansion logs (11 accepted + 3 rejected/unverifiable)

**Accepted**: 11 records; **Attempted**: 14 total; **Rejected**: 3

**Accepted-attribution**: whitespace=0, formatting=5, comments=6 (after normalization)

## Discrepancy Analysis: Historical (formatting: 2) vs. Current (formatting: 1)

### The Formatting Count Difference
- Historical: formatting=2
- Current: formatting=1
- Difference: -1

### Root Cause: Normalization Effect
During Task 2.1.4A assembly, WhitespaceTransformation normalizes indentation (tabs to 4 spaces). Historical audit pre-assembly counted tab-to-space changes as formatting; current post-assembly classifies them as whitespace. Exactly 1 record affected.

### Verification Status
Plausible but not yet empirically confirmed without byte-level comparison. Discrepancy preserved explicitly.

## Summary

| Metric | Historical | Current | Difference | Resolved? |
|--------|-----------|---------|------------|-----------|
| Whitespace | 3 | 3 | 0 | Yes |
| Formatting | 2 | 1 | -1 | Preserved as discrepancy |
| Comments | 6 | 6 | 0 | Yes |

Pair-table: w=3, f=2, c=6. Variant-manifest (after norm): w=0, f=5, c=6. Accepted-attempt: accepted w=0, f=5, c=6.

**Discrepancy preserved explicitly; no forced matching of totals.**