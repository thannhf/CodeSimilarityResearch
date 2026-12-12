# CODENET Batch1 Inventory Reconciliation

**Objective:** Reconcile frozen CodeNet Variant Batch1 artifact inventory against freeze record.
**Safety:** READ-ONLY. Không sửa frozen artifacts. Không chạy generation CLI. Không thay đổi freeze record.

---
## 1. Negative Pair Reconciliation

### 1.1 Count Comparison

| Source | Negative Pairs | Evidence |
|--------|---------------|----------|
| Freeze Record (`dataset_summary.negative_pairs`) | 30 | `BATCH1_FREEZE_RECORD.json` |
| `negative_pairs.csv` (actual frozen artifact) | 30 | File row count: 31 lines (1 header + 30 data) |
| Prior `CODENET_BATCH1_METADATA_INVENTORY.json` | 29 | Prior inventory had 29 negative pairs |

**Finding:** The prior inventory was missing exactly 1 negative pair.

### 1.2 Missing Negative Pair

| Field | Value |
|-------|-------|
| Pair ID | `pair_539e3ca0af0965175e1d07515bac5824c3af155d114a7060fc46cf96a161adc6` |
| sample_a_id | `codenet_s080797756` |
| sample_b_id | `codenet_s757445145` |
| label | 0 |
| pair_type | negative |
| split | train |
| source_a_id | `codenet_s080797756` |
| source_b_id | `codenet_s757445145` |
| problem_a_id | `p00312` |
| problem_b_id | `p03221` |
| generation_method | `cross_problem_sampling` |
| created_seed | 42 |
| Source artifact | `pairs/metadata/negative_pairs.csv` |
| SHA-256 (pair-level) | Not available — freeze record provides only file-level SHA-256 |
| SHA-256 (file-level) | `1a16f3af8667befe6a0a03265ce9d4303616fa614cb838e84b46e93f9e0659c2` |

**Evidence:** Line 31 of `negative_pairs.csv` (the final data row after header).

---
## 1.3 Integrity Verification

| Artifact | Freeze Record SHA-256 | Actual File SHA-256 | Match |
|----------|----------------------|---------------------|-------|
| `pairs/metadata/negative_pairs.csv` | `1a16f3af8667befe6a0a03265ce9d4303616fa614cb838e84b46e93f9e0659c2` | `1A16F3AF8667BEFE6A0A03265CE9D4303616FA614CB838E84B46E93F9E0659C2` | YES |
| `pairs/metadata/positive_pairs.csv` | `e218f023eddf576e5139a83f6bcaa0bd8990bef564b7371368820638f731ab69` | `E218F023EDDF576E5139A83F6BCAA0BD8990BEF564B7371368820638F731AB69` | YES |

---
## 2. Complete Pair Count Verification (41 pairs)

### 2.1 Positive Pairs (11)

All 11 positive pairs from `positive_pairs.csv` were correctly captured in the prior inventory:

| # | Pair ID | sample_a_id | sample_b_id | problem | Label |
|---|---------|-------------|-------------|---------|-------|
| 1 | pair_1d4a56b0... | codenet_s551934034 | codenet_s551934034_v001 | p00040 | 1 |
| 2 | pair_359a46e2... | codenet_s970192396 | codenet_s970192396_v001 | p02448 | 1 |
| 3 | pair_377c334e... | codenet_s080797756 | codenet_s080797756_v001 | p00312 | 1 |
| 4 | pair_6888e724... | codenet_s551934034 | codenet_s551934034_v002 | p00040 | 1 |
| 5 | pair_6e79c2b1... | codenet_s295472243 | codenet_s295472243_v001 | p02619 | 1 |
| 6 | pair_7bbbea37... | codenet_s966660853 | codenet_s966660853_v001 | p02776 | 1 |
| 7 | pair_b2680cc4... | codenet_s771659151 | codenet_s771659151_v001 | p03107 | 1 |
| 8 | pair_d81ca1e5... | codenet_s350804296 | codenet_s350804296_v001 | p00899 | 1 |
| 9 | pair_ef0594bb... | codenet_s351133600 | codenet_s351133600_v001 | p02525 | 1 |
| 10 | pair_f7407c3c... | codenet_s757445145 | codenet_s757445145_v001 | p03221 | 1 |
| 11 | pair_fb8a894c... | codenet_s438444104 | codenet_s438444104_v001 | p01993 | 1 |

**Count: 11 positive pairs** — matches freeze record and actual artifact file.

### 2.2 Negative Pairs (30)

All 30 negative pairs from `negative_pairs.csv` verified against actual artifact:

| # | Pair ID | sample_a_id | sample_b_id | problem_a | problem_b | Label |
|---|---------|-------------|-------------|-----------|-----------|-------|
| 1 | pair_ac24fd06... | codenet_s551934034 | codenet_s966660853 | p00040 | p02776 | 0 |
| 2 | pair_6cfc0e58... | codenet_s438444104 | codenet_s551934034 | p01993 | p00040 | 0 |
| 3 | pair_33e7a8ec... | codenet_s350804296 | codenet_s551934034 | p00899 | p00040 | 0 |
| 4 | pair_f26695a5... | codenet_s736704340 | codenet_s966660853 | p00045 | p02776 | 0 |
| 5 | pair_bae7a007... | codenet_s438444104 | codenet_s736704340 | p01993 | p00045 | 0 |
| 6 | pair_48d1a4ef... | codenet_s350804296 | codenet_s736704340 | p00899 | p00045 | 0 |
| 7 | pair_c1c5a056... | codenet_s080797756 | codenet_s966660853 | p00312 | p02776 | 0 |
| 8 | pair_faeace40... | codenet_s080797756 | codenet_s438444104 | p00312 | p01993 | 0 |
| 9 | pair_4b2946dc... | codenet_s080797756 | codenet_s350804296 | p00312 | p00899 | 0 |
| 10 | pair_0d824115... | codenet_s351133600 | codenet_s966660853 | p02525 | p02776 | 0 |
| 11 | pair_63b00dba... | codenet_s350804296 | codenet_s351133600 | p00899 | p02525 | 0 |
| 12 | pair_44bf4954... | codenet_s080797756 | codenet_s351133600 | p00312 | p02525 | 0 |
| 13 | pair_d48132e3... | codenet_s295472243 | codenet_s966660853 | p02619 | p02776 | 0 |
| 14 | pair_76ab88ef... | codenet_s295472243 | codenet_s350804296 | p02619 | p00899 | 0 |
| 15 | pair_0448a9e1... | codenet_s080797756 | codenet_s295472243 | p00312 | p02619 | 0 |
| 16 | pair_179cea91... | codenet_s295472243 | codenet_s771659151 | p02619 | p03107 | 0 |
| 17 | pair_b3f678eb... | codenet_s350804296 | codenet_s771659151 | p00899 | p03107 | 0 |
| 18 | pair_bbaca7f4... | codenet_s080797756 | codenet_s771659151 | p00312 | p03107 | 0 |
| 19 | pair_12fdb644... | codenet_s350804296 | codenet_s966660853 | p00899 | p02776 | 0 |
| 20 | pair_ac009298... | codenet_s350804296 | codenet_s438444104 | p00899 | p01993 | 0 |
| 21 | pair_2d902129... | codenet_s438444104 | codenet_s966660853 | p01993 | p02776 | 0 |
| 22 | pair_0368bcce... | codenet_s966660853 | codenet_s970192396 | p02776 | p02448 | 0 |
| 23 | pair_7a74877e... | codenet_s350804296 | codenet_s970192396 | p00899 | p02448 | 0 |
| 24 | pair_dd07cece... | codenet_s080797756 | codenet_s970192396 | p00312 | p02448 | 0 |
| 25 | pair_d1c246bb... | codenet_s295472243 | codenet_s794904607 | p02619 | p03103 | 0 |
| 26 | pair_8c0a5adb... | codenet_s350804296 | codenet_s794904607 | p00899 | p03103 | 0 |
| 27 | pair_d5c76326... | codenet_s080797756 | codenet_s794904607 | p00312 | p03103 | 0 |
| 28 | pair_cca6f91e... | codenet_s295472243 | codenet_s757445145 | p02619 | p03221 | 0 |
| 29 | pair_13a2740e... | codenet_s350804296 | codenet_s757445145 | p00899 | p03221 | 0 |
| 30 | **pair_539e3ca0...** | **codenet_s080797756** | **codenet_s757445145** | **p00312** | **p03221** | **0** |

**Count: 30 negative pairs** — matches freeze record and actual artifact file.
Pair #30 was **missing** from the prior inventory.

### 2.3 Total Pair Verification

| Metric | Freeze Record | Actual Artifacts | Match |
|--------|--------------|------------------|-------|
| Positive pairs | 11 | 11 | YES |
| Negative pairs | 30 | 30 | YES |
| Total pairs | 41 | 41 | YES |
| Unique pair IDs | 41 | 41 | YES |
| Unique canonical pairs | 41 | 41 | YES |

**All 41 pairs confirmed present in frozen artifacts.**

---
## 3. Full Reconciliation: 12 Originals, 11 Variants, 11 Positive, 30 Negative

| Entity | Count | Source | Evidence |
|--------|-------|--------|----------|
| Original samples | 12 | `selection_manifest.csv` | 12 data rows (6 C + 6 CPP) |
| Accepted variants | 11 | `variant_registry.csv` | 11 data rows |
| Positive pairs | 11 | `positive_pairs.csv` | 11 data rows, all label=1 |
| Negative pairs | 30 | `negative_pairs.csv` | 30 data rows, all label=0 |
| Total pairs | 41 | Sum | 11 + 30 = 41 |
| Variant target | 24 | Freeze Record config | 12 samples × 2 variants each |

**Lineage verification:**
- 12 original samples → each maps to entries in `selection_manifest.csv`
- 11 accepted variants → each maps to entries in `variant_registry.csv` with `original_sample_id`
- 11 positive pairs → each pairs an original sample with its accepted variant (sample_b_id ends in `_vXXX`)
- 30 negative pairs → cross-problem pairs between different original samples

---
## 4. Acceptance Rate Reconciliation: 12.9%

### 4.1 Numerator and Denominator

| Metric | Value | Source |
|--------|-------|--------|
| Numerator (variants accepted) | 11 | `variant_generation_report.json` → `variants_accepted` |
| Denominator (total attempts) | 85 | `variant_generation_report.json` → `attempts_total` |
| Acceptance rate | 11 / 85 = 0.1294117647... ≈ 12.9% | `variant_generation_report.json` → `acceptance_rate` |

### 4.2 Formula

```
acceptance_rate = variants_accepted / attempts_total
                = 11 / 85
                = 0.12941176470588237...
                ≈ 12.94%
```

**This is NOT** `variants_accepted / variants_target` (= 11/24 ≈ 45.8%).

### 4.3 Attempt Breakdown

From `variant_attempts.csv` (85 data rows):
- Accepted: 11
- Rejected NO_CHANGE: 63
- Rejected DUPLICATE_CONTENT: 7
- Rejected VALIDATION_FAIL: 4
- Total: 11 + 63 + 7 + 4 = 85

**12 samples × 2 target variants = 24 target variants, but only 11 accepted.**
- 1 sample (codenet_s551934034): COMPLETED (2/2 accepted)
- 9 samples: PARTIAL (1/2 accepted)
- 1 sample (codenet_s736704340): FAILED (0/2 accepted)

---
## 5. Reconciliation Summary

| Check | Result |
|-------|--------|
| Negative pairs in freeze record vs actual artifact | 30 = 30 ✓ |
| Positive pairs in freeze record vs actual artifact | 11 = 11 ✓ |
| Total pairs (41) matches freeze record | YES ✓ |
| SHA-256 file-level hashes match freeze record | YES ✓ |
| Prior inventory had 29 negative pairs (missing 1) | FIXED ✓ |
| Missing pair identified: pair_539e3ca0... | Documented above ✓ |
| Acceptance rate formula: 11/85 ≈ 12.9% | Explained ✓ |
| 12 originals, 11 variants, 11 positive, 30 negative reconciled | YES ✓ |

**No new pairs were added without evidence.** The missing pair `pair_539e3ca0af0965175e1d07515bac5824c3af155d114a7060fc46cf96a161adc6` was verified directly from `negative_pairs.csv`, which is a frozen artifact with a SHA-256 hash matching the freeze record.

**Safety: Read-only reconciliation completed.** No data modified, moved, or generated. No generation CLI executed. No freeze record or frozen artifact changes.

---