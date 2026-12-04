# EVIDENCE ADJUDICATION REPORT - Task 2.1.3D

## Overview
This report resolves all contradictions in the positive pairs metadata for the 11 original samples, based on primary-source evidence only. All decisions are read-only; no backup CSV, restored metadata, or aggregate distributions are used as authority without primary-source confirmation.

## Investigation 1 - Language Adjudication
### Authoritative Language per Sample
| Pair | Original Sample ID | Variant ID | Authoritative Language | Source |
|------|-------------------|------------|----------------------|--------|
| 1 | s551934034 | s551934034_v001 | C | #include<stdio.h>, gcd function with int params (C source) |
| 2 | s551934034 | s551934034_v002 | C | #include<stdio.h>, gcd function with int params (C source) |
| 3 | s080797756 | s080797756_v001 | C | #include<stdio.h>, simple math (C source) |
| 4 | s351133600 | s351133600_v001 | C | #include<stdio.h>, simple math (C source) |
| 5 | s438444104 | s438444104_v001 | CPP | #include<iostream>, using namespace std; (C++ source) |
| 6 | s295472243 | s295472243_v001 | C | C code with #include <stdio.h> (C source) |
| 7 | s771659151 | s771659151_v001 | C | #include <stdio.h> (C source) |
| 8 | s350804296 | s350804296_v001 | CPP | #include <iostream>, using namespace std; (C++ source) |
| 9 | s970192396 | s970192396_v001 | CPP | #include<iostream>, using namespace std; (C++ source) |
| 10 | s966660853 | s966660853_v001 | CPP | #include <bits/stdc++.h>, using namespace std; (C++ source) |
| 11 | s757445145 | s757445145_v001 | CPP | #include<algorithm>, using namespace std; (C++ source) |

### Language Distribution (11 records)
- C: 6 (pairs 1, 2, 3, 4, 6, 7)
- CPP: 5 (pairs 5, 8, 9, 10, 11)

### Contradiction Resolution
- Current CSV: C=6, CPP=5 matches authoritative source
- Backup CSV: C=10, CPP=1 - 4 variants (pairs 5, 8, 9, 10) were incorrectly reclassified from C to CPP during remediation without primary-source evidence
- Variant manifest (CODENET_BATCH1_METADATA_INVENTORY.json): C=6, CPP=5 matches authoritative source
- Decision: The current CSV language values are authoritative. The backup CSV must NOT be used as authority without primary-source confirmation.

## Investigation 2 - Pair 6 Transformation Type Adjudication
### Target: codenet_s295472243_v001
### Evidence Reviewed
| Source | Transformation Type | Notes |
|--------|---------------------|-------|
| CODENET_BATCH1_METADATA_INVENTORY.json variant_registry | formatting | Primary batch1 metadata; transformation: formatting for s295472243_v001 |
| Backup CSV (task_213d_output_backup/POSITIVE_PAIRS.csv.bak) | formatting | Preserves original batch1 transformation type |
| Current CSV (task_213d_output/POSITIVE_PAIRS.csv) | whitespace | Changed during remediation |
| Recovery run_1 (task_213d_recovery/positive_pair_run_01/POSITIVE_PAIRS.csv) | whitespace | Recovery pipeline output |

### Determination
Definitive transformation type: formatting
The primary evidence from CODENET_BATCH1_METADATA_INVENTORY.json variant registry explicitly records transformation: formatting for codenet_s295472243_v001. The backup CSV correctly preserves this. The current CSV and recovery run_1 both record whitespace, which is a remediation error.

### Why backup says formatting while recovery says whitespace
- The backup POSITIVE_PAIRS.csv.bak was created before remediation and preserves the original batch1 metadata, which records formatting for pair 6.
- The recovery run_1 regeneration pipeline applied whitespace as the transformation type, but this contradicts the primary batch1 evidence.
- The root cause report identifies this as a remediation error: Pair 6 (s295472243_v001) had its transformation type changed from formatting to whitespace contrary to primary evidence.

## Investigation 3 - Pair ID Adjudication
### Adopted Policy: pair_ + SHA256(UTF-8(codenet|positive|<original_sample_id>|<variant_id>))
### All 11 expected pair IDs do not match current or recovery IDs
All 11 pairs use variant-derived non-standard IDs; none adopt the adopted policy.

## Investigation 4 - Provenance Adjudication
All 11 variants have authoritative batch1 source files with verified SHA256 hashes and valid lineage.

## Investigation 5 - Distribution Adjudication
Language: C=6, CPP=5. Transformation: whitespace=3, formatting=2, comments=6. Dataset: train=11, validation=0, test=0.

## Final Verdict
ADJUDICATION BLOCKED - Wait for researcher approval before remediation.
