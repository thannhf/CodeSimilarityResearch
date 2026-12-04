# PAIR 6 TRANSFORMATION TYPE DECISION

**Target:** `codenet_s295472243_v001`  
**Investigation:** Investigation 2 — Pair 6 transformation adjudication  
**Task:** 2.1.3D — Evidence Adjudication

## Decision

**Definitive transformation type: `formatting`**

The primary evidence from `CODENET_BATCH1_METADATA_INVENTORY.json` variant registry definitively establishes `formatting` as the correct transformation type for pair 6. The backup CSV correctly preserves this. The current CSV and recovery run_1 both record `whitespace`, which is a remediation error.

## Evidence Summary

| Evidence Source | Transformation Type | Verdict |
|-----------------|---------------------|---------|
| CODENET_BATCH1_METADATA_INVENTORY.json variant_registry | formatting | ✅ Authoritative primary evidence |
| Backup CSV (task_213d_output_backup/POSITIVE_PAIRS.csv.bak) | formatting | ✅ Preserves original |
| Current CSV (task_213d_output/POSITIVE_PAIRS.csv) | whitespace | ❌ Remediation error |
| Recovery run_1 (task_213d_recovery/positive_pair_run_01/POSITIVE_PAIRS.csv) | whitespace | ❌ Recovery pipeline error |

## Why Backup Says Formatting While Recovery Says Whitespace

- The **backup** POSITIVE_PAIRS.csv.bak was created before remediation and preserves the original batch1 metadata, which records `formatting` for pair 6 (`codenet_s295472243_v001`).
- The **recovery** run_1 regeneration pipeline applied `whitespace` as the transformation type, but this contradicts the primary batch1 evidence. The recovery pipeline appears to have misclassified the transformation type during regenerated output production.
- The root cause report (ROOT_CAUSE_REPORT.md) identifies this as a remediation error: "Pair 6 (s295472243_v001) had its transformation type changed from `formatting` to `whitespace` contrary to primary evidence."

## Authorities Consulted

1. `CODENET_BATCH1_METADATA_INVENTORY.json` — variant_registry row for `codenet_s295472243_v001`: `{"language": "C", "transformation": "formatting", ...}`
2. `task_213d_output_backup/POSITIVE_PAIRS.csv.bak` — row 7: `pair_codenet_s295472243_v001,...,C,train,formatting,...`
3. `task_213d_output/POSITIVE_PAIRS.csv` — row 7: `pair_codenet_s295472243_v001,...,C,train,whitespace,...`
4. `task_213d_recovery/positive_pair_run_01/POSITIVE_PAIRS.csv` — row 6: `pair_c97aad43d2abbaaecac41f6e4e9e8fc41a5dbeecc578ce0558f367f54b9153fa,...,C,train,whitespace,...`
5. `VARIANT_PROVENANCE_MATRIX.csv` — pair 6: `location_data_batch1_subdir: C/p02619, is_stub_data_batch1: False, content_type_data_batch1: genuine_source`
6. `POSITIVE_PAIR_LABEL_AUDIT.csv` — pair 6: `transform_approved: YES`
7. `POSITIVE_PAIR_LINEAGE_AUDIT.csv` — pair 6: `lineage_valid: YES`

## Final Determination

**`formatting`** is the correct transformation type for pair 6. `whitespace` is an erroneous value introduced during remediation. The primary evidence from the batch1 metadata inventory is definitive.

**If the primary evidence cannot establish one definitive value, report UNRESOLVED.** — In this case, primary evidence definitively establishes `formatting`.