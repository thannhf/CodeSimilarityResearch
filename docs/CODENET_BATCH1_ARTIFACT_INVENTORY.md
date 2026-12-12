# CodeNet Batch1 Frozen Artifact Inventory

**Objective:** Audit read-only toàn bộ CodeNet Variant Batch1 frozen artifacts.
**Safety:** READ-ONLY. Không sửa, di chuyển hoặc tái tạo dữ liệu. Không chạy generation CLI. Không thay đổi frozen dataset. Không tự suy inferred metadata.

---

## 1. Freeze Record & Manifest

### BATCH1_FREEZE_RECORD.json
| Field | Value |
|-------|-------|
| `freeze_id` | `CODENET_VARIANT_BATCH1` |
| `record_version` | `1.0` |
| `phase` | `2.0.8` |
| `status` | `FROZEN` |
| `freeze_type` | `artifact_hash_snapshot` |
| `created_at` | `2026-11-28T23:39:39.460142+07:00` |
| `git_status_at_freeze` | dirty with 13 modified/untracked files |
| `master_seed` | `42` |
| `target_variants_per_sample` | `2` |
| `max_attempts_per_variant` | `5` |

**Dataset Summary:**
- **Original samples:** 12 (6 C, 6 CPP)
- **Variants:** 11 accepted (target was 24 = 12 × 2)
- **Positive pairs:** 11
- **Negative pairs:** 30
- **Total pairs:** 41
- **Unique pair IDs:** 41
- **Unique canonical pairs:** 41
- **Files before freeze record:** 19
- **Total bytes before freeze record:** 69,188

**Audit Verdict:** `CONDITIONAL_PASS`

**Audit Gates:** All gates from 2.0.7A through 2.0.7G.3 passed; 2.0.7G.4 PASS

**Limitations (from freeze record):**
- Pilot-scale dataset
- Similarity threshold 0.85 not calibrated with near-duplicate controls
- Independent byte-identical rerun not performed
- One original C source fails strict compile due to missing math.h declaration for floor
- **All pair records currently belong to train split**
- Negative endpoint degree imbalance
- Only three transformation types represented

**Post-freeze verification:** `PENDING`

**Integrity algorithm:** `SHA256`

**Artifacts listed in freeze record (20 entries):**
- `metadata/variant_registry.csv` (2972 bytes, sha256: 644899dc5b813dc04d8440a450daecf0ad508a6742854334c060adb7346e8b8a)
- `pairs/metadata/negative_pairs.csv` (6256 bytes, sha256: 1a16f3af8667befe6a0a03265ce9d4303616fa614cb838e84b46e93f9e0659c2)
- `pairs/metadata/positive_pairs.csv` (2645 bytes, sha256: e218f023eddf576e5139a83f6bcaa0bd8990bef564b7371368820638f731ab69)
- `pairs/reports/negative_pair_generation_report.json` (8262 bytes)
- `pairs/reports/positive_pair_generation_report.json` (2378 bytes)
- `reports/variant_attempts.csv` (24602 bytes, sha256: 1d94e0632bdec2b9dd8d0e5a5cd7b12553545314004a185f270073236f1efea4)
- `reports/variant_generation_report.json` (3704 bytes, sha256: 65d7f97489362323970088a568ee338f8a595ae1214616295f86362a229acef0)
- `selection_manifest.csv` (1095 bytes, sha256: 1b684fc6b5d2fa22bbfcf520c1aad282532d5f9130c699f2fad9124f038f527b)
- 11 variant source files in `variants/C/` and `variants/CPP/` with individual SHA-256 hashes

**Evidence:** `d:\University\NCKH\fullstack\CodeSimilarityResearch\data\processed\codenet_variant_expansion\batch1\reports\BATCH1_FREEZE_RECORD.json`

---
## 2. Variant Registry

### variant_registry.csv
| Field | Type | Description |
|-------|------|-------------|
| `variant_id` | string | Unique variant identifier |
| `original_sample_id` | string | Parent original sample |
| `problem_id` | string | Problem ID |
| `language` | string | Programming language (`C` or `CPP`) |
| `transformation` | string | Transformation type |
| `seed` | integer | Random seed used |
| `source_sha256` | string | SHA-256 hash of original source |
| `variant_sha256` | string | SHA-256 hash of variant file |
| `relative_path` | string | Path within artifact set |

**Row count:** 11 variants accepted (out of 24 target = 12 samples x 2)

**Evidence:** `metadata/variant_registry.csv`

**Key observations:**
- 6 C variants + 5 CPP variants
- Transformations: whitespace (4), formatting (3), comments (4)
- All `source_sha256` within each original sample group identical
- `variant_sha256` differs between variants of same original sample

---
## 3. Original/Variant Sample Metadata

### selection_manifest.csv
| Field | Type | Description |
|-------|------|-------------|
| `sample_id` | string | Sample ID (codenet_sXXX) |
| `problem_id` | string | Problem ID (p00040-p03221) |
| `language` | string | C or CPP |
| `source_path` | string | Relative path |
| `split` | string | Split assignment |
| `selection_seed` | integer | Always 42 |
| `batch` | string | Always batch1 |

**Row count:** 12 samples (6 C + 6 CPP)
**All split:** train
**All selection_seed:** 42
**All batch:** batch1

**12 original samples:**
1. codenet_s551934034, p00040, C, C/p00040/s551934034.c
2. codenet_s736704340, p00045, C, C/p00045/s736704340.c
3. codenet_s080797756, p00312, C, C/p00312/s080797756.c
4. codenet_s351133600, p02525, C, C/p02525/s351133600.c
5. codenet_s295472243, p02619, C, C/p02619/s295472243.c
6. codenet_s771659151, p03107, C, C/p03107/s771659151.c
7. codenet_s350804296, p00899, CPP, CPP/p00899/s350804296.cpp
8. codenet_s438444104, p01993, CPP, CPP/p01993/s438444104.cpp
9. codenet_s970192396, p02448, CPP, CPP/p02448/s970192396.cpp
10. codenet_s966660853, p02776, CPP, CPP/p02776/s966660853.cpp
11. codenet_s794904607, p03103, CPP, CPP/p03103/s794904607.cpp
12. codenet_s757445145, p03221, CPP, CPP/p03221/s757445145.cpp

**Evidence:** `selection_manifest.csv`

---
## 4. Positive Pairs

### positive_pairs.csv
| Field | Type | Description |
|-------|------|-------------|
| `pair_id` | string | Unique pair identifier |
| `sample_a_id` | string | First sample ID |
| `sample_b_id` | string | Second sample ID (variant form) |
| `label` | integer | 1 for positive pair |
| `pair_type` | string | `positive` |
| `split` | string | Split assignment |
| `source_a_id` | string | Original source ID for sample A |
| `source_b_id` | string | Original source ID for sample B |
| `problem_a_id` | string | Problem ID for sample A |
| `problem_b_id` | string | Problem ID for sample B |
| `generation_method` | string | Transformation method |
| `created_seed` | integer | Generation seed |

**Row count:** 11 positive pairs
**All label:** 1
**All pair_type:** positive
**All split:** train

**Evidence:** `pairs/metadata/positive_pairs.csv`

**Key finding:** All positive pairs connect each original sample to its accepted variant, preserving problem_id and language within pair.

---
## 5. Negative Pairs

### negative_pairs.csv
| Field | Type | Description |
|-------|------|-------------|
| `pair_id` | string | Unique pair identifier |
| `sample_a_id` | string | First sample ID |
| `sample_b_id` | string | Second sample ID |
| `label` | integer | 0 for negative pair |
| `pair_type` | string | `negative` |
| `split` | string | Split assignment |
| `source_a_id` | string | Original source ID for sample A |
| `source_b_id` | string | Original source ID for sample B |
| `problem_a_id` | string | Problem ID for sample A |
| `problem_b_id` | string | Problem ID for sample B |
| `generation_method` | string | Cross-problem sampling |
| `created_seed` | integer | Generation seed |

**Row count:** 30 negative pairs
**All label:** 0
**All pair_type:** negative
**All split:** train

**Evidence:** `pairs/metadata/negative_pairs.csv`

**Key finding:** All negative pairs use cross_problem_sampling; all created_seed=42; negative endpoint degree imbalance observed.

---
## 6. Variant Files Artifacts

**Total variant files:** 11
**C language:** 6 files in variants/C/
**CPP language:** 5 files in variants/CPP/
**Each file:** Individual SHA-256 hash and size recorded in freeze record

**Evidence:** `BATCH1_FREEZE_RECORD.json` artifact list

**Variant artifact files:**
| Path | Size (bytes) | SHA-256 |
|------|-------------|---------|
| variants/C/p00040/codenet_s551934034_v001.c | 588 | 92258c75ed8bff1ae0e1c3b90f77e9583d563d80268b497804f5e56a4894c532 |
| variants/C/p00040/codenet_s551934034_v002.c | 576 | b5fe778c1d3c157514a5f7e356f5519b6ca64598d67e503ae892c5e8635ec25e |
| variants/C/p00312/codenet_s080797756_v001.c | 151 | d3c5d6d60914ea4861ee62b2b10915d91af6244da1ceb9a8cb590c06b45c12dc |
| variants/C/p02525/codenet_s351133600_v001.c | 423 | bb317cc29ff8010e6dbba5ea771a5456c5bf66b0ea7a08fce52f5f1dfe636320 |
| variants/C/p02619/codenet_s295472243_v001.c | 597 | 0005898c09e8e5b25a3a5a178e7b14951ef474af6052f013ef8777e8da8bc5b8 |
| variants/C/p03107/codenet_s771659151_v001.c | 1397 | 9acfcfed8b1291355cede6fce73bf0e2e920d3904e17526f98380a4e4a98b468 |
| variants/CPP/p00899/codenet_s350804296_v001.cpp | 2090 | b46fb338473aa29a6d011c1874c554c56cade5591f12440c0320c306e8d8829f |
| variants/CPP/p01993/codenet_s438444104_v001.cpp | 4081 | 88440407f26a88c7c182e652b0b7528040aa57863cb1ba032f3a95fb09375a7d |
| variants/CPP/p02448/codenet_s970192396_v001.cpp | 1355 | c26c8a16e4166c6256b491f691d4050ca2a25409ca87877ea5c8162abad9dd72 |
| variants/CPP/p02776/codenet_s966660853_v001.cpp | 3436 | 59cb7da970c43d3bc7dd48d53f6ecce830b1a43b6c70506199bf004f96d4bfcd |
| variants/CPP/p03221/codenet_s757445145_v001.cpp | 2580 | ed24cd02a19b629cf3bb7ff823060efdb28f3f1797d880eadaa47cfae1e33df3 |

**Integrity:** All SHA-256 hashes match between freeze record artifact list and variant_registry.csv variant_sha256 column.

---
## 7. Split & Pair Analysis

**Split distribution:**
- train: 41 pairs (11 positive + 30 negative)
- validation: 0
- test: 0

**All pairs in train:** Confirmed (limitation noted in freeze record)

**Variant acceptance rate:** 11/24 targets accepted (~12.9%)

**Rejection breakdown:**
- NO_CHANGE: 63
- DUPLICATE_CONTENT: 7
- VALIDATION_FAIL: 4

**Sample statuses:**
- codenet_s551934034: COMPLETED (2/2 accepted)
- codenet_s080797756: PARTIAL (1/2 accepted)
- codenet_s295472243: PARTIAL (1/2 accepted)
- codenet_s350804296: PARTIAL (1/2 accepted)
- codenet_s351133600: PARTIAL (1/2 accepted)
- codenet_s438444104: PARTIAL (1/2 accepted)
- codenet_s736704340: FAILED (0/2 accepted)
- codenet_s757445145: PARTIAL (1/2 accepted)
- codenet_s771659151: PARTIAL (1/2 accepted)
- codenet_s966660853: PARTIAL (1/2 accepted)
- codenet_s970192396: PARTIAL (1/2 accepted)

---
## 8. ID Lineage

**sample_id format:** codenet_s{number}
**variant_id format:** codenet_s{number}_v{XXX}
**problem_id format:** p{number}
**pair_id format:** pair_{hash}

**Lineage chain:**
selection_manifest.sample_id → variant_registry.original_sample_id → variant_registry.variant_id → variant_files (relative_path + SHA-256) → positive_pairs (sample_a_id/sample_b_id) or negative_pairs (sample_a_id/sample_b_id)

**original_sample_id:** Base sample ID from selection manifest; maps to variant_registry.original_sample_id
**source_id:** Derived from relative_path and problem_id; SHA-256 stored in variant_registry source_sha256/variant_sha256

**Unique IDs:** 41 unique pair IDs (11 positive + 30 negative); all sample IDs are distinct original variants

---
## 9. Language Distribution

**Original samples:** 6 C + 6 CPP = 12 total
**Accepted variants:** 6 C + 5 CPP = 11 total
**One CPP sample (s736704340, p00045):** 0/2 variants accepted

**Positive pairs:** Original sample + its variant; language matches within pair
**Negative pairs:** 30 cross-problem combinations including C-C, C-CPP, CPP-CPP

**Variant files:** 6 C files + 5 CPP files

---
## 10. Transformation Types

**Types observed:** whitespace, formatting, comments
**Counts:** whitespace=4, formatting=3, comments=4

**Per-sample transformation summary:**
- codenet_s080797756: whitespace (v001 accepted), comments (rejected NO_CHANGE)
- codenet_s295472243: comments (v001 accepted), formatting (rejected DUPLICATE_CONTENT)
- codenet_s350804296: whitespace (v001 accepted), formatting/comments (rejected)
- codenet_s351133600: formatting (v001 accepted)
- codenet_s438444104: comments (v001 accepted)
- codenet_s551934034: whitespace (v001 accepted), comments (v002 accepted)
- codenet_s736704340: 0/2 accepted - all rejected
- codenet_s757445145: comments (v001 accepted)
- codenet_s771659151: comments (v001 accepted)
- codenet_s966660853: comments (v001 accepted)
- codenet_s970192396: comments (v001 accepted)

---
## 11. Metadata Gaps & Anomalies

**Identified issues:**
1. All 41 pairs assigned to train split only - no validation or test pairs
2. Negative endpoint degree imbalance - some samples appear in many more negative pairs
3. Only 11/24 variants accepted (acceptance rate ~12.9%)
4. 63 NO_CHANGE rejections suggest transformation pipeline produces mostly no-change outputs
5. 7 DUPLICATE_CONTENT rejections indicate generated variants byte-identical to original
6. 4 VALIDATION_FAIL rejections (syntax errors)
7. One C source fails strict compile due to missing math.h declaration for floor
8. One original C sample (s736704340, p00045) has 0/2 variants accepted - FAILED status
9. No split information beyond 'train' in pair metadata
10. Negative pairs use cross-problem sampling but no explicit negative sampling strategy documented

**Freeze record audit limitations:**
- Pilot-scale dataset
- Similarity threshold 0.85 not calibrated with near-duplicate controls
- Independent byte-identical rerun not performed
- Only three transformation types represented

---
**Compatibility Risks:**
- Downstream systems expecting train/val/test split distribution will not find validation/test pairs
- External pipelines expecting pair_id must use the pair_{hash} format from pair metadata
- Models treating each sample_id as independent may overcount equivalent code
- SHA-256 integrity verification required for artifact hash snapshot validation
- Variant acceptance rate ~12.9% indicates high rejection rate in generation pipeline

---
*Safety: Read-only audit completed. No data was modified, moved, or generated.*