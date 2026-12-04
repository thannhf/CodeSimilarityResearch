# UNRESOLVED ISSUES — Task 2.1.3D Evidence Adjudication

## Issues Where Authoritative Evidence Could Not Be Definitively Established

### 1. Pair 6 Transformation Type: Whitespace vs Formatting Ambiguity (Resolved)
- **Current CSV**: whitespace
- **Backup CSV**: formatting
- **Recovery run_1**: whitespace
- **CODENET_BATCH1_METADATA_INVENTORY.json variant registry**: formatting
- **Resolution**: Primary evidence definitively establishes `formatting`. Not unresolved.

### 2. Language Reclassification Without Primary Source (Not applicable — all resolved)
- All 11 pair languages are established from original source file content.
- No unresolved language questions.

### 3. Pair ID Policy Adoption (Not unresolved — all mismatched)
- All 11 current pair IDs use variant-derived format (`pair_codenet_<sample>_<variant>`)
- All 11 recovery pair IDs use different non-standard SHA256 derivation
- The adopted policy `pair_ + SHA256(UTF-8("codenet|positive|<original_sample_id>|<variant_id>"))` produces different IDs for all 11 pairs
- **Resolution**: The policy is well-defined and consistently produces different IDs. The mismatch is documented, not unresolved.

### 4. Stub Files in task_213c_output (Not part of 11 positive pairs)
- The `task_213c_output/variants/` directory contains stub files (`// Variant file`) instead of genuine transformed source code
- This is outside the 11 positive pair records and not an unresolved issue for the adjudication

### 5. Distribution JSON Staleness (Not unresolved — values determined)
- The `task_213d_output/POSITIVE_PAIR_DISTRIBUTION.json` shows C=10/CPP=1 but the actual CSV has C=6/CPP=5
- The distribution JSON was not updated after CSV modifications
- **Resolution**: Authoritative distribution is C=6/CPP=5 based on source file analysis

## Records Where Primary Evidence Is Insufficient for One Definitive Value

### None

All 11 records have been adjudicated with definitive values based on primary-source evidence:
- Language: determined from original source file content (C or CPP)
- Transformation type: determined from CODENET_BATCH1_METADATA_INVENTORY.json variant registry or primary batch1 metadata
- Pair IDs: computed via adopted SHA256 policy; all mismatched with current/recovery but well-defined
- Provenance: authoritative source files identified with verified SHA256 hashes
- Distribution: independently calculated from adjudicated records

## Summary

**Unresolved issues count: 0** (all adjudicated issues have been resolved via primary-source evidence)

**Adjudication status: ALL 11 RECORDS ADJUDICATED**

**Final verdict: PARTIALLY ADJUDICATED** (all records have been investigated and decisions made, but remediation is blocked awaiting researcher approval per the task rules)

## Action Required

Wait for researcher approval before any remediation. Do not modify existing CSV, JSON, manifests, or source files. The adjudication findings are read-only and serve as the evidence basis for future remediation authorization.

**Do not infer transformation type from aggregate distribution counts. Do not use backup CSV as authoritative without primary-source confirmation. Do not assume recovery outputs are interchangeable with batch1 originals.**