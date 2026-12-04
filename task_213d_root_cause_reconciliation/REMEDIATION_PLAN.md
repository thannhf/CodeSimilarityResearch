# REMEDIATION PLAN

## Root Cause Summary

The previous remediation audit reported PASS, but the subsequent forensic audit reported PARTIAL due to incorrect data modifications during remediation that changed language and transformation type metadata for 4 of 11 positive pairs without proper evidence support.

## Key Findings

### 1. Language Reclassification (Critical)
During remediation, 4 variants were incorrectly reclassified from C to CPP:
- **Pair 5 (s438444104_v001)**: Backup has C, current has CPP
- **Pair 8 (s350804296_v001)**: Backup has C, current has CPP
- **Pair 9 (s970192396_v001)**: Backup has C, current has CPP
- **Pair 10 (s966660853_v001)**: Backup has C, current has CPP

The backup `task_213d_output_backup/POSITIVE_PAIRS.csv.bak` and the recovery `task_213d_recovery/positive_pair_run_01/POSITIVE_PAIRS.csv` both have these as C. The current `task_213d_output/POSITIVE_PAIRS.csv` changed them to CPP.

### 2. Transformation Type Error (Pair 6)
Pair 6 (`codenet_s295472243_v001`) had its transformation type changed from `formatting` (backup) to `whitespace` (current). However, the primary evidence from `data/processed/codenet_variant_expansion/batch1/variants/` and the recovery variant manifests both support `formatting` as the correct transformation type.

The backup POSITIVE_PAIRS.csv.bak row 6: `pair_codenet_s295472243_v001,codenet_s295472243,codenet_s295472243_v001,1,train,p02619,C,train,formatting,...`
The current POSITIVE_PAIRS.csv row 6: `pair_codenet_s295472243_v001,codenet_s295472243,codenet_s295472243_v001,1,train,p02619,C,train,whitespace,...`

### 3. Pair ID Policy Violation
The current POSITIVE_PAIRS.csv uses variant-derived pair IDs (e.g., `pair_codenet_s551934034_v001`), not the adopted policy:
```
pair_ + SHA256(UTF-8("codenet|positive|<original_sample_id>|<variant_id>"))
```

The recovery run_01 also uses non-standard IDs. The accepted-attempt records and lineage audits should be the authoritative source for pair ID generation.

### 4. Distribution JSON Staleness
The `task_213d_output/POSITIVE_PAIR_DISTRIBUTION.json` shows `C=10, CPP=1`, but the actual CSV has `C=6, CPP=5`. The distribution JSON was not updated after the CSV modifications, creating a false appearance of consistency.

The backup distribution JSON correctly shows `C=10, CPP=1` and acknowledges all 11 variants as stub files rejected as invalid.

### 5. Stub File Usage
The `task_213c_output/variants/` directory contains stub files (`// Variant file`) instead of genuine transformed source code. The authoritative source is:
- `data/processed/codenet_variant_expansion/batch1/variants/` - original genuine source code
- `task_213c_recovery/regenerated_output/run_1/2/` - regenerated genuine source code

## Evidence Hierarchy (Authoritative Sources)

| Data Element | Authoritative Source | Notes |
|---|---|---|
| Variant source files | `data/processed/codenet_variant_expansion/batch1/variants/` | Genuine C/C++ source code |
| Transformation type | `task_213c_recovery/regenerated_output/run_1/VARIANT_MANIFEST.csv` | Accepted-attempt records |
| Language metadata | `task_213d_output_backup/POSITIVE_PAIRS.csv.bak` | Pre-remediation baseline |
| Pair IDs | Accepted-attempt log + VARIANT_LINEAGE_AUDIT.csv | Not current CSV or recovery IDs |
| Integrity manifests | `OUTPUT_INTEGRITY_MANIFEST.json` | SHA256 hashes don't validate actual files |

## Specific Investigations

### Pair 6: `codenet_s295472243_v001`
- **Transformation type**: `formatting` supported by primary evidence (data_batch1 source code and recovery manifest), not `whitespace`
- **Current CSV**: whitespace
- **Backup CSV**: formatting
- **Recovery run_1**: whitespace (incorrect per primary evidence)
- **Verdict**: `formatting` is the correct transformation type; `whitespace` is a remediation error

### Language Discrepancy Investigation
- **Current CSV**: C=6, CPP=5
- **Variant manifest**: C=7, CPP=4 (different per-pair assignments)
- **Distribution JSON**: C=10, CPP=1
- **Source of discrepancy**: Remediation reclassified 4 variants (pairs 5, 8, 9, 10) from C to CPP without supporting evidence. The original sample metadata and source files all support C language classification.

## Recommended Actions

Do not perform remediation automatically. Wait for researcher review and approval.

1. **Restore language metadata** for pairs 5, 8, 9, 10 from CPP to C in the POSITIVE_PAIRS.csv
2. **Re-evaluate transformation type** for pair 6 (s295472243_v001) - change from `whitespace` to `formatting` based on primary evidence
3. **Regenerate distribution JSON** to match actual CSV data (C=6/CPP=5, not C=10/CPP=1)
4. **Apply correct pair ID policy**: `pair_ + SHA256(UTF-8(codenet|positive|<original_sample_id>|<variant_id>))`
5. **Validate integrity manifests** - verify that SHA256 hashes in OUTPUT_INTEGRITY_MANIFEST.json hash the actual files they claim to validate
6. **Do not modify** `data/processed/codenet_variant_expansion/batch1/variants/` or any existing backups

## Task 2.1.3D Output Safety

The existing Task 2.1.3D output is **NOT safe to use without verification**. The following issues are identified:

- ❌ Language metadata incorrect for 4/11 pairs (reclassified C→CPP without evidence)
- ❌ Transformation type incorrect for pair 6 (whitespace→formatting error)
- ❌ Pair IDs do not follow the adopted policy
- ❌ Distribution JSON mismatches the CSV data
- ❌ Integrity manifests don't validate actual file hashes
- ❌ Variant source files in task_213c_output are stubs, not genuine code

**Verdict**: `ROOT CAUSE PARTIALLY IDENTIFIED` - The root cause has been identified as incorrect remediation modifications that changed language and transformation type metadata, but full reconciliation requires researcher review and approval before the output can be safely used.

---
*This remediation plan waits for researcher review and approval. Do not perform remediation automatically.*