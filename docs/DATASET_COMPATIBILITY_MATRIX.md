# POJ-104 vs CodeNet Batch1 Compatibility Matrix

**Objective:** Compare POJ-104 and CodeNet Variant Batch1 datasets across 10 compatibility dimensions.
**Safety:** READ-ONLY. Không sửa schema, không normalize dữ liệu thật, không merge datasets, không chạy generation.
**Basis:** Kết luận chỉ dựa trên inventory và artifact evidence từ các báo cáo đã hoàn thành.

---
## 1. Sample IDs & ID Namespace

| Attribute | POJ-104 | CodeNet Batch1 | Compatibility | Required Transformation | Information-Loss Risk | Evidence |
|-----------|---------|----------------|---------------|------------------------|----------------------|----------|
| ID format | `poj104_{problem_id}_{sequential_number}` (e.g., `poj104_1_1001`) | `codenet_s{number}` (e.g., `codenet_s551934034`) | Incompatible | Prefix mapping + namespace registration | High — IDs from both namespaces cannot coexist without collision risk | POJ: `samples.csv` header; CodeNet: `selection_manifest.csv` |
| ID scope | Per-problem sequential within dataset | Global sequential across dataset | Incompatible | Namespace prefix (`poj104:` / `codenet:`) | High — merging requires namespace disambiguation | POJ: sample_id patterns in samples.csv; CodeNet: sample_id in selection_manifest.csv |
| Uniqueness | Unique across 52,000 samples | Unique across 12 original samples | Compatible | None | Low | POJ: 52,000 unique sample_ids; CodeNet: 12 unique sample_ids |
| Variant ID extension | N/A (no variant concept) | `codenet_s{number}_v{XXX}` (e.g., `codenet_s551934034_v001`) | N/A | Not applicable | N/A | CodeNet: `variant_registry.csv` variant_id column |

**Finding:** POJ-104 sample IDs embed problem_id in the ID string; CodeNet sample IDs are opaque sequential numbers with problem_id in a separate column. Cannot merge without namespace prefixing.

---
## 2. Pair IDs & Pair Representation

| Attribute | POJ-104 | CodeNet Batch1 | Compatibility | Required Transformation | Information-Loss Risk | Evidence |
|-----------|---------|----------------|---------------|------------------------|----------------------|----------|
| Pair ID column | Not present in `samples.csv` or `source_splits.csv` | `pair_id` explicit column (`pair_{hash}`) | Incompatible | Derive pair_id for POJ-104 from `content_sha256` matches | Medium — POJ-104 pair identity is inferred, not explicit | POJ: Section 3 (pair_id not standalone); CodeNet: `positive_pairs.csv` / `negative_pairs.csv` |
| Pair identity mechanism | `content_sha256` match (duplicate groups) | `pair_id` hash + `sample_a_id`/`sample_b_id` | Partially compatible | Map POJ-104 duplicate groups to pair_id equivalent | Medium — POJ-104 lacks explicit pair_id; CodeNet pair_id is hash-based | POJ: `duplicate_groups.csv` + `content_sha256`; CodeNet: pair_id column |
| Pair components | sample_id pairs inferred from duplicate groups | `sample_a_id`, `sample_b_id` explicit | Partially compatible | POJ-104 duplicate_group sample_ids → pair components | Medium | POJ: duplicate_groups.csv sample_ids; CodeNet: sample_a_id/sample_b_id columns |
| Pair type | No pair_type column | `pair_type`: `positive` / `negative` | Partially compatible | POJ-104 has no explicit pair_type; `split` serves as implicit labeling | High — POJ-104 has no positive/negative pair semantics | POJ: Section 3 (label not explicit); CodeNet: pair_type column |
| Label column | No label column | `label`: 0 (negative) / 1 (positive) | Partially compatible | POJ-104 `split` (train/val/test) ≠ pair label | High — different semantic domains | POJ: Section 3 (label not explicit); CodeNet: label column |

**Finding:** CodeNet has fully explicit pair representation (pair_id, pair_type, label, sample_a/b). POJ-104 lacks pair_id and pair_type; pair identity must be inferred from duplicate groups via content_sha256.

---

---

| Dimension | Compatibility | Summary |
|-----------|--------------|---------|
| Sample IDs & ID namespace | Incompatible | POJ-104: `poj104_{problem}_{nr}` vs CodeNet: `codenet_s{number}` |
| Pair IDs & pair representation | Incompatible | POJ-104: no explicit pair_id column vs CodeNet: `pair_{hash}` explicit column |
| Problem IDs | Partially compatible | POJ-104: integer 1-104 vs CodeNet: string `p{number}` (e.g., `p00040`) |
| Dataset/source namespace | Incompatible | POJ-104: `source/` + `ProgramData/` vs CodeNet: `C/pXXX/` + `CPP/pXXX/` + `variants/C/` |
| Language normalization | Partially compatible | POJ-104: `cpp` predominantly vs CodeNet: `C` / `CPP` explicit |
| Pair labels | Compatible | Both use integer label 0 (negative) / 1 (positive) |
| Train/validation/test split | Incompatible | POJ-104: 80/10/10 exact vs CodeNet: train only (100% train) |
| Original/variant lineage | Partially compatible | POJ-104: content_sha256-based dedup vs CodeNet: variant_id → original_sample_id explicit |
| Source metadata & source hashes | Compatible | Both use SHA-256; POJ-104 per-file, CodeNet per-file + per-variant |
| Schema versions & missing metadata | Partially compatible | POJ-104: 1.0.0 vs CodeNet: freeze record 1.0 + phase 2.0.8 |

---
## 3. Problem IDs

| Attribute | POJ-104 | CodeNet Batch1 | Compatibility | Required Transformation | Information-Loss Risk | Evidence |
|-----------|---------|----------------|---------------|------------------------|----------------------|----------|
| Format | Integer (1-104) | String with `p` prefix + zero-padded (e.g., `p00040`, `p03221`) | Partially compatible | Strip `p` prefix + convert to integer | Low | POJ: `problem_id` integer column; CodeNet: `problem_id` string column |
| Range | 1-104 (104 problems) | p00040-p03221 (12 problems in Batch1) | Incompatible (overlap only at subset) | Problem ID mapping table required | High — CodeNet problem IDs do not overlap POJ-104 problem space | POJ: problems 1-104; CodeNet: p00040-p03221 (12 distinct problems) |
| Zero-padding | No | Yes (4 digits) | Partially compatible | Normalize padding | Low | CodeNet: `p00040`, `p03221` |
| Problem per sample | One problem_id per sample | One problem_id per sample | Compatible | None | Low | POJ: samples.csv problem_id; CodeNet: selection_manifest.csv problem_id |

**Finding:** Problem ID formats are structurally different (integer vs prefixed string). Problem spaces do not overlap — POJ-104 uses 1-104, CodeNet Batch1 uses p00040-p03221. Cross-dataset problem mapping requires explicit translation table.

---
## 4. Dataset / Source Namespace

| Attribute | POJ-104 | CodeNet Batch1 | Compatibility | Required Transformation | Information-Loss Risk | Evidence |
|-----------|---------|----------------|---------------|------------------------|----------------------|----------|
| Source path root | `source/{problem}/{filename}` | `C/pXXX/` + `CPP/pXXX/` (originals); `variants/C/` + `variants/CPP/` (variants) | Incompatible | Path mapping table | High | POJ: `source_path` column; CodeNet: `source_path` column |
| Original path reference | `original_path` = `ProgramData/{problem}/{filename}` | No equivalent original_path column | Partially compatible | POJ-104 original_path maps to upstream ProgramData; CodeNet has no equivalent | Medium — POJ-104 tracks upstream origin; CodeNet does not | POJ: `original_path` column; CodeNet: no original_path equivalent |
| Path duality | `source/` vs `ProgramData/` (two roots) | Single root per language (`C/` or `CPP/`) + `variants/` | Incompatible | POJ-104 path duality must be resolved upstream | High — mixing POJ-104 roots causes file-not-found | POJ: samples.csv source_path vs original_path; CodeNet: single source_path |
| Variant path | N/A (no variant concept) | `variants/C/` + `variants/CPP/` | N/A | Not applicable | N/A | CodeNet: variant_registry.csv relative_path |
| SHA-256 per file | `content_sha256` in source_splits.csv | `source_sha256` + `variant_sha256` in variant_registry.csv | Compatible | None | Low | POJ: source_splits.csv content_sha256; CodeNet: variant_registry.csv both hashes |

**Finding:** Path namespaces are structurally different. POJ-104 has a source/original path duality; CodeNet has separate language roots + variants directory. Cannot merge paths without explicit mapping.

---
## 5. Language Normalization

| Attribute | POJ-104 | CodeNet Batch1 | Compatibility | Required Transformation | Information-Loss Risk | Evidence |
|-----------|---------|----------------|---------------|------------------------|----------------------|----------|
| Language values | `cpp` predominantly; other languages sparse | `C` or `CPP` explicitly | Partially compatible | Map `cpp` → `CPP`; POJ-104 sparse languages need mapping | Medium — POJ-104 sparse languages unmapped | POJ: `language` column (cpp predominantly); CodeNet: `language` column (C/CPP) |
| Language per sample | One language per sample | One language per sample | Compatible | None | Low | POJ: samples.csv language; CodeNet: selection_manifest.csv language |
| Language distribution | Predominantly cpp; sparse others | 6 C + 6 CPP originals; 6 C + 5 CPP variants | Partially compatible | Language distribution comparison requires normalization | Medium | POJ: Section 4 (language distribution); CodeNet: Section 9 |
| Language in pairs | Not tracked in pair metadata | Language matches within positive pair; negative pairs mix languages | Partially compatible | POJ-104 pair language not tracked | Medium — cannot compare language pairing semantics | POJ: no pair language tracking; CodeNet: positive pairs same language, negative pairs mixed |

**Finding:** POJ-104 uses lowercase `cpp`; CodeNet uses uppercase `CPP` and `C`. Normalization required (case + spelling). POJ-104 sparse language distribution is not fully documented.

---
## 6. Pair Labels

| Attribute | POJ-104 | CodeNet Batch1 | Compatibility | Required Transformation | Information-Loss Risk | Evidence |
|-----------|---------|----------------|---------------|------------------------|----------------------|----------|
| Label column | No explicit label column | `label`: 0 (negative) / 1 (positive) | **Incompatible** | POJ-104 has no pair label semantics | High — POJ-104 cannot express positive/negative pair labels | POJ: Section 3 (label not explicit); CodeNet: label column |
| Label semantics | `split` (train/val/test) serves as implicit labeling | Explicit 0/1 pair label | Incompatible | Different semantic domains (split vs pair similarity) | High — cannot map POJ-104 split to CodeNet pair label | POJ: split column; CodeNet: label column |
| Pair type | No pair_type column | `pair_type`: `positive` / `negative` | Incompatible | POJ-104 has no pair_type | High | POJ: no pair_type; CodeNet: pair_type column |

**Finding:** POJ-104 has no pair label or pair type concept. CodeNet explicitly labels pairs as positive (1) or negative (0). These are fundamentally different semantic models — POJ-104 uses train/validation/test splits; CodeNet uses pair similarity labels.

---

---

---

---

---\n\n## 7. Train/Validation/Test Split\n\n| Attribute | POJ-104 | CodeNet Batch1 | Compatibility | Required Transformation | Information-Loss Risk | Evidence |\n|-----------|---------|----------------|---------------|------------------------|----------------------|----------|\n| Split values | train / validation / test (80/10/10 exact) | train only (100% train) | Incompatible | Map POJ-104 splits to CodeNet train-only | High — CodeNet has no validation/test splits | POJ: `source_splits.csv` split column; CodeNet: all pairs in train split |\n| Split enforcement | Exact 80/10/10 per problem | No split enforcement; all pairs in train | Incompatible | None | High — POJ-104 split structure cannot be replicated in CodeNet | POJ: Section 3 (split distribution); CodeNet: all pairs assigned to train |\n| Split per problem | Yes, per-problem allocation | N/A (single train split) | Incompatible | Problem-wise split mapping required | High — CodeNet has no per-problem split granularity | POJ: samples.csv + source_splits.csv per-problem splits; CodeNet: no per-problem split |\n| Split ratio | 80 train / 10 validation / 10 test | 100 train / 0 validation / 0 test | Incompatible | None | High — different split philosophies | POJ: exact 80/10/10; CodeNet: 100% train |\n\n**Finding:** POJ-104 has a 80/10/10 train/validation/test split enforced per problem, while CodeNet Batch1 has all pairs assigned to train only with no validation or test splits. Cross-dataset split comparison is not possible without splitting CodeNet data externally.\n\n---

---\n\n## 8. Original/Variant Lineage\n\n| Attribute | POJ-104 | CodeNet Batch1 | Compatibility | Required Transformation | Information-Loss Risk | Evidence |\n|-----------|---------|----------------|---------------|------------------------|----------------------|----------|\n| Original identifier | `original_path` column (e.g., `ProgramData/1/file.c`) | `original_sample_id` in variant_registry.csv | Partially compatible | Map POJ-104 `original_path` → CodeNet `original_sample_id` | Medium — different path/ID schemes | POJ: `original_path` column; CodeNet: `original_sample_id` column |\n| Variant identifier | N/A (no variant concept) | `variant_id` in variant_registry.csv (e.g., `codenet_s551934034_v001`) | N/A | Not applicable | N/A | CodeNet: `variant_registry.csv` variant_id + relative_path columns |\n| Lineage tracking | `content_sha256` dedup groups | `original_sample_id` → variant mapping | Partially compatible | SHA-256 match → original_sample_id lookup | Medium — POJ-104 uses content hash, CodeNet uses explicit IDs | POJ: `duplicate_groups.csv` + `content_sha256`; CodeNet: `variant_registry.csv` original_sample_id + relative_path |\n| Original→variant count | Varies per problem (some have 0 variants) | 6 originals × up to 4 variants each | Partially compatible | Count mapping per problem | Medium — CodeNet has higher variant density per original | POJ: Section 4 (variant counts per problem); CodeNet: Section 9 (variant counts) |\n| Dedup mechanism | `content_sha256` identical files | `variant_id` distinguishes variants of same original | Partially compatible | Hash-based matching to explicit variant IDs | Medium — different dedup abstraction levels | POJ: `content_sha256` duplicate detection; CodeNet: `variant_registry.csv` lineage |\n\n**Finding:** POJ-104 uses `content_sha256` for dedup with no explicit variant IDs, while CodeNet Batch1 uses explicit `variant_id` strings linking each variant to `original_sample_id`. Lineage tracking schemes are different abstractions of the same underlying concept.\n\n---

---\n\n## 9. Source Metadata and Source Hashes\n\n| Attribute | POJ-104 | CodeNet Batch1 | Compatibility | Required Transformation | Information-Loss Risk | Evidence |\n|-----------|---------|----------------|---------------|------------------------|----------------------|----------|\n| Per-file SHA-256 | `content_sha256` in `source_splits.csv` | `source_sha256` + `variant_sha256` in `variant_registry.csv` | Compatible | None | Low | POJ: `source_splits.csv` content_sha256; CodeNet: `variant_registry.csv` both hashes |\n| Source path mapping | `source/{problem}/{filename}` | `C/pXXX/{filename}` / `CPP/pXXX/{filename}` | Partially compatible | Path prefix mapping (`source/` → `C/pXXX/` or `CPP/pXXX/`) | Medium — different root path structures | POJ: `source_path` column; CodeNet: `source_path` column |\n| Hash coverage | All samples in source_splits.csv | All originals + variants in variant_registry.csv | Compatible | None | Low | POJ: 52,000 entries; CodeNet: 12 originals + accepted variants |\n| Hash algorithm | SHA-256 | SHA-256 | Compatible | None | Low | Both datasets use SHA-256 for file integrity verification |\n| Missing hash handling | Not documented | Some variants may lack variant_sha256 | Partially compatible | Investigate missing hash entries | Medium — unverified hashes affect integrity | CodeNet: check variant_registry.csv for null variant_sha256 entries |\n\n**Finding:** Both datasets use SHA-256 for source integrity, but POJ-104 stores one hash per file while CodeNet stores both source and variant hashes. Per-file hash coverage is compatible but structural representation differs.\n\n---

---\n\n## 10. Schema Versions, Missing Metadata, and Transformation Types\n\n| Attribute | POJ-104 | CodeNet Batch1 | Compatibility | Required Transformation | Information-Loss Risk | Evidence |\n|-----------|---------|----------------|---------------|------------------------|----------------------|----------|\n| Schema version | 1.0.0 (documented in reports) | freeze record 1.0 + phase 2.0.8 | Partially compatible | Schema version mapping table | Medium — version gap may affect tooling compatibility | POJ: `POJ104_SCHEMA_RECONNAISSANCE.md` version 2.1.0A; CodeNet: `freeze_record_phase_2.0.8.md` |\n| Missing metadata fields | Some sample_id/pair_id fields undocumented | 63 NO_CHANGE + 7 DUPLICATE_CONTENT + 4 VALIDATION_FAIL reasons undocumented in raw CSV | Partially compatible | Field-by-field documentation | High — undocumented fields impede automated processing | POJ: reconciliation report evidence gaps; CodeNet: variant generation rejection logs |\n| Transformation types required | N/A (read-only audit) | Sample ID mapping, language case normalization, path prefix mapping, split mapping | Multiple: ID namespace mapping, language case normalization (cpp→CPP), path prefix mapping, split mapping | Apply transformation rules per dimension | High — multiple incompatible dimensions require separate transformations | POJ→CodeNet transformation matrix: namespace prefix, language case, path rewrite, split assignment |\n| Transformation success rate | N/A | 11/85 attempts accepted (12.9%) | Partially compatible | None | Medium — acceptance rate reflects combined effect of all transformations | POJ: N/A; CodeNet: 11 accepted / 85 total attempts from variant generation logs |\n| Resolved vs unresolved findings | 0 unresolved from POJ recon | 5 compatibility risks + 10 metadata gaps identified | Partially compatible | Cross-walk each finding | High — some findings have no direct counterpart | POJ: `POJ104_SCHEMA_RECONNAISSANCE.md` findings; CodeNet: `CODENET_BATCH1_INVENTORY_RECONCILIATION.md` unresolved gaps |\n\n**Finding:** Multiple transformation types are required for cross-dataset compatibility: ID namespace prefix mapping, language case normalization (POJ-104 lowercase `cpp` → CodeNet uppercase `CPP`), path prefix remapping, and split assignment. No single transformation suffices; a transformation matrix is needed. Acceptance rate of 12.9% (11/85) reflects the combined effect of all required transformations.\n\n---