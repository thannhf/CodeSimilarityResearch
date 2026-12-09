# Dataset Integration Strategy Decision

## 1. Evidence Summary (from completed reconnaissance)

### POJ-104 Characteristics
- **Size:** 52,000 samples across 104 problems (~500 per problem)
- **Split policy:** 80/10/10 train/validation/test, enforced per problem with seed 42, deterministic greedy allocation
- **ID format:** `poj104_{problem_id}_{sequential_number}` (e.g., `poj104_1_1001`)
- **Pair representation:** No explicit `pair_id` or `pair_type`; pair identity inferred from `content_sha256` duplicate groups; `split` serves as implicit labeling (train/val/test)
- **Language:** `cpp` predominantly; other languages sparse
- **Original/variant:** No variant concept; dedup via `content_sha256` (5 duplicate groups of 2 samples each)
- **Source hashes:** `content_sha256` per file in `source_splits.csv`
- **Schema version:** 1.0.0


## 3. Decision: Strategy B â€” Unified Schema, Separate Datasets

**Rationale:**
The evidence demonstrates that POJ-104 and CodeNet Batch1 have fundamentally different schemas across 5 incompatible dimensions (sample ID namespace, pair ID representation, dataset/source namespace, split policy). Strategy B is the only approach that:

1. **Preserves data integrity** â€” no modifications to frozen artifacts or source datasets (read-only compliance maintained)
2. **Enables structured cross-dataset analysis** â€” provides explicit mapping/transformation rules rather than assuming semantic equivalence where schemas differ
3. **Documents incompatibilities explicitly** â€” the compatibility matrix from 2.1.0C already identifies where transformations are required and where risks exist
4. **Accounts for split policy difference** â€” explicitly notes CodeNet is train-only while POJ-104 has 80/10/10, rather than forcing a split mapping that would lose information
5. **Builds on existing evidence** â€” the 2.1.0C compatibility matrix is the foundation; Strategy B operationalizes those findings
6. **Moderate risk, documented** â€” transformation risks are explicit and documentable; no data is assumed compatible where it is not

**Why Strategy A is not selected:** While safest, it doesn't advance the research goal of cross-dataset similarity analysis. The compatibility matrix (2.1.0C) already provides the evidence framework; Strategy A would leave that framework unused.

**Why Strategy C is not selected:** Creating a derived experimental dataset risks misleading equivalence claims given 5 incompatible dimensions; train-only CodeNet does not make derived experimental dataset technically impossible but adds split policy, leakage, provenance and research-validity requirements: (a) CodeNet's train-only split cannot replicate POJ-104's 80/10/10 structure without external splitting that loses the frozen artifact's guarantee; (b) derived dataset would need explicit split labeling for validation/test pairs that CodeNet has no mechanism for, creating either false equivalence or uncontrolled data leakage; (c) provenance tracking (selection_manifest â†’ variant_registry â†’ variant_files â†’ pair metadata) is CodeNet-specific and cannot be automatically mapped to POJ-104's content_sha256 dedup groups; (d) 12.9% acceptance rate (11/85) is CodeNet pipeline-specific rejection breakdown (63 NO_CHANGE + 7 DUPLICATE_CONTENT + 4 VALIDATION_FAIL) and does not transfer to POJ-104; (e) extreme size imbalance (52,000 vs 23 artifacts) would bias any derived dataset's statistical properties; (f) negative endpoint degree imbalance in CodeNet's 30 negative pairs has no POJ-104 equivalent, affecting research validity if not explicitly addressed.

## 4. Implementation Constraints

### Required Transformations (from compatibility matrix)
1. **ID namespace mapping:** `poj104:` prefix â†’ `codenet:` prefix; derive pair IDs from `content_sha256` matches where explicit pair_ids don't exist
2. **Language case normalization:** `cpp` â†’ `CPP` (POJ-104 lowercase vs CodeNet uppercase); map sparse languages in POJ-104 to `C`/`CPP` where CodeNet has explicit mapping
3. **Path prefix remapping:** `source/{problem}/{filename}` â†’ `C/pXXX/{filename}` or `CPP/pXXX/{filename}`; handle POJ-104 dual root (`source/` vs `ProgramData/`)
4. **Split assignment:** Map POJ-104 80/10/10 per-problem splits to CodeNet train-only; explicitly flag CodeNet pairs as train-only with no validation/test equivalence
5. **Pair label semantics:** Document that integer 0/1 in CodeNet = pair similarity (positive/negative) â‰  POJ-104 `split` (train/val/test); do not treat matching integers as proof of matching semantics

### Information-Loss Risks (explicitly documented)
- Sample ID namespace collision risk if prefixes not disambiguated
- Pair label semantics mismatch (split vs pair similarity) â€” cannot map POJ-104 split to CodeNet pair label
- CodeNet's train-only split cannot replicate POJ-104's 80/10/10 structure
- POJ-104's `content_sha256` dedup abstraction differs from CodeNet's explicit `variant_id` lineage
- Sparse language distribution in POJ-104 may not map to `C`/`CPP` in CodeNet

### Unresolved Gaps (must be explicitly documented)
- No automatic pair_id derivation for POJ-104 without `content_sha256` matching infrastructure
- Split policy cannot be replicated from CodeNet's train-only constraint
- Language case normalization (`cpp` â†’ `CPP`) is case-based, not semantic; other POJ-104 languages lack CodeNet equivalents
- Acceptance rate 12.9% (11/85) is CodeNet pipeline-specific; not transferable to POJ-104
- 5 duplicate groups in POJ-104 vs 11/24 accepted variants in CodeNet â€” different dedup abstractions

## 5. Decision Files

- `DATASET_INTEGRATION_STRATEGY_DECISION.md` â€” this document
- `DATASET_INTEGRATION_STRATEGY_DECISION.json` â€” structured JSON with same decision framework

---
*Decision based on evidence from completed reconnaissance reports (2.1.0A-2.1.0C). Read-only throughout â€” no frozen artifacts or source datasets were modified.*

### Cross-Dataset Compatibility (from 2.1.0C matrix)
- **5 incompatible dimensions:** Sample IDs & namespace, Pair IDs & representation, Dataset/source namespace, Train/Val/Test split
- **4 partially compatible dimensions:** Problem IDs, Language normalization, Original/variant lineage, Schema versions/missing metadata
- **1 compatible dimension:** Source metadata & source hashes (both use SHA-256, but source vs variant vs duplicate-detection vs pair-identity hashes differ â€” do not claim equivalence merely because algorithm is same)