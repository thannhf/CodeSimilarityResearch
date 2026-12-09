# CodeNet Batch1 Frozen Artifact Inventory

**Objective:** Audit read-only toÃ n bá»™ CodeNet Variant Batch1 frozen artifacts.
**Safety:** READ-ONLY. KhÃ´ng sá»­a, di chuyá»ƒn hoáº·c tÃ¡i táº¡o dá»¯ liá»‡u. KhÃ´ng cháº¡y generation CLI. KhÃ´ng thay Ä‘á»•i frozen dataset. KhÃ´ng tá»± suy inferred metadata.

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
- **Variants:** 11 accepted (target was 24 = 12 Ã— 2)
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

