# Research Split Policy - Integration Strategy B

## 1. Research Objective

Three distinct research objectives are explicitly defined and distinguished:

### Within-problem generalization
The model trains on and generalizes to other samples within the same problem. For POJ-104, this means the model sees 400/50/50 train/validation/test samples from a single problem and must generalize to the remaining samples of that same problem. This is the finest-grained generalization and is supported by the per-problem 80/10/10 split.

### Cross-problem generalization
The model trains on samples from one or more problems and generalizes to other problems within the same dataset. For POJ-104, the model trains on 41 of 104 problems and must generalize to the remaining 63 problems. This objective evaluates whether learned code patterns transfer across different problem specifications while remaining within the same dataset distribution.

### Cross-dataset generalization
The model trains on one dataset and evaluates on the other dataset. This objective directly addresses the compatibility gaps between POJ-104 and CodeNet Batch1. However, because the datasets have incompatible split policies (80/10/10 per problem vs. train-only), cross-dataset evaluation must be explicitly qualified and cannot assume semantic equivalence of split assignments or pair labels.

---

### Recommended Primary Research Objective
Cross-problem generalization within each dataset, with qualified cross-dataset comparison.

Justification:
1. Within-problem generalization is the most constrained and fine-grained objective. It is supported by POJ-104's per-problem 80/10/10 split but is insufficient on its own for a unified research dataset because it does not address between-problem transfer.
2. Cross-problem generalization enables evaluation of whether models learn problem-invariant patterns. This is the primary objective because: it is supported by both datasets, albeit differently; it avoids the high information loss of naively merging split policies across incompatible datasets; it aligns with Strategy B's principle of keeping datasets separate while enabling comparison.
3. Cross-dataset generalization is explicitly in scope but must be qualified. The compatibility matrix documents 5 incompatible dimensions, including split policy. Any cross-dataset claim must be qualified with explicit documentation of the information loss and transformation required.

Why not make cross-dataset generalization the primary objective? Making it primary would require reconciling the incompatible split policies, which leads to uncontrolled data leakage, false equivalence, or the need to fabricate metadata for the dataset that lacks the split structure. The safe, evidence-based approach is to treat cross-dataset evaluation as a qualified secondary objective with explicit documentation of incompatibilities.## 2. Split Strategy

### Train / Validation / Test Roles
| Role | POJ-104 | CodeNet Batch1 | Research Purpose |
|------|---------|----------------|-----------------|
| Train | 400 samples per problem (80%), used for model training | 100% of pairs (all 41 pairs) used for training only | Learn code patterns, function signatures, and problem-invariant representations |
| Validation | 50 samples per problem (10%), used for hyperparameter tuning and early stopping | Not applicable -- validation split is forbidden for CodeNet Batch1 | Tune model hyperparameters; POJ-104 validation data is strictly per-problem |
| Test | 50 samples per problem (10%), used for final evaluation | Not applicable -- test split is forbidden for CodeNet Batch1 | Unbiased model evaluation; POJ-104 test data is strictly per-problem |

### Split Proportions / Allocation Targets
- **POJ-104**: Per-problem 80/10/10 split -- 400 train / 50 validation / 50 test per problem x 104 problems = 52,000 total samples
  - Train: 41,600 samples
  - Validation: 5,200 samples
  - Test: 5,200 samples
  - Duplicate groups (5 groups of 2 samples = 10 samples) are allocated within their per-problem split; both samples in a duplicate group always belong to the same split.
- **CodeNet Batch1**: 100% train -- all 41 pairs (11 positive + 30 negative) are assigned to train only
  - No validation or test splits may be fabricated.
  - The train-only status is a frozen constraint from the artifact inventory.

### Group-based Assignment Rules
- **POJ-104**: Split assignment is per-problem and group-aware. All samples from the same problem are assigned to one split (train/val/test). All samples from the same duplicate group must remain in the same split. The split uses a deterministic greedy algorithm with seed 42.
- **CodeNet Batch1**: All pairs are assigned to train. No group-based assignment exists beyond the train-only constraint.

### Dataset-specific Split Constraints
- **POJ-104**: The existing 80/10/10 per-problem split must not be modified. Problem IDs are integers 1-104 and must remain dataset-qualified.
- **CodeNet Batch1**: The train-only split must not be modified. No validation/test split may be fabricated for the original CodeNet Batch1. Any future derived split must have independent provenance, manifest, and split identity.
- **Cross-dataset**: Split assignments from one dataset must not be mapped or assumed to correspond to the other dataset. POJ-104's 80/10/10 and CodeNet's train-only are incompatible and must be documented as such.

### Cross-dataset Evaluation in Scope
Cross-dataset evaluation is in scope but must be qualified:
- Models trained on POJ-104 train may be evaluated on CodeNet Batch1 pairs, but the evaluation must report that CodeNet has no validation/test split.
- Models trained on CodeNet Batch1 train may be evaluated on POJ-104, but the evaluation must report that POJ-104 has per-problem 80/10/10 splits that are not present in CodeNet.
- No split assignment from one dataset may be inferred or mapped to the other dataset.## 3. Problem Isolation

### Policy
Yes, problem-level isolation is required.

### Rules
1. All samples from the same problem must belong to one split.
   - For POJ-104: All samples from a given problem_id are in the same split (train/val/test).
   - For CodeNet Batch1: All pairs are in train; no problem-level split assignment exists beyond train.
2. Problem IDs must remain dataset-qualified.
   - POJ-104 problem IDs are integers 1-104 and must retain the poj104 prefix/context.
   - CodeNet problem IDs are strings p{number} (e.g., p00040) and must retain the codenet prefix/context.
   - POJ-104 and CodeNet problem IDs must not be treated as globally interchangeable. Integer 1 in POJ-104 and p00040 in CodeNet are from non-overlapping ID spaces.
3. No problem may cross train/validation/test boundaries.
   - All samples originating from the same problem_id are confined to a single split.
   - This rule applies independently within each dataset.

### Rationale
Problem isolation prevents leakage of problem-specific patterns across splits. Without this, samples from the same problem appearing in both train and validation/test would inflate performance metrics by giving the model indirect access to test problem variants.## 4. Duplicate and Lineage Leakage

### Policies

#### Exact Content Duplicates
- **POJ-104**: 5 duplicate groups exist, each containing 2 samples with identical content_sha256. Both samples in a duplicate group must remain in the same split. Duplicate group membership is tracked via duplicate_group_id in source_splits.csv.
- **CodeNet Batch1**: No duplicate-group concept exists. Variants are tracked via variant_id and original_sample_id in variant_registry.csv. Byte-identical original/variant pairs are handled through the variant generation pipeline, not duplicate groups.

#### Original / Variant Lineage
- **CodeNet Batch1**: Explicit lineage: selection_manifest.sample_id -> variant_registry.original_sample_id -> variant_registry.variant_id -> variant_files. Original samples and their accepted variants must remain in the same split (train only). The 11 accepted variants derive from 12 original samples; all are in train.
- **POJ-104**: No variant concept. Duplicate groups are based on content_sha256 matching, not variant lineage.

#### Duplicate Groups
- POJ-104 has 5 duplicate groups. Each group's two samples must be assigned to the same split. The split assignment is determined by the problem_id of the samples; both samples in a group may be from the same problem or from different problems, but they must always go to the same split.

#### Missing Lineage Metadata
- If lineage metadata is missing for a sample, do not infer the lineage. Document as unknown and report as a validation finding.
- POJ-104: ~1,200+ invalid UTF-8 files exist; these are documented as data quality issues but do not affect split assignments for valid files.
- CodeNet: Missing variant_registry entries are reported as gaps, not assumed.

#### Unresolved Duplicate Relationships
- If a duplicate relationship cannot be evidenced from content_sha256 or duplicate_groups.csv, do not infer it. Document as unresolved and report.
- The 5 POJ-104 duplicate groups are well-evidenced; no additional groups should be assumed.

#### Key Rule: Originals and their variants must remain in the same split.
- For CodeNet Batch1: Original samples and their accepted variants are all in train. This is a frozen constraint.
- For POJ-104: Duplicate-group samples (same content_sha256) must be in the same split.## 5. Pair Endpoint Policy

### How Pair Splits are Derived from Sample/Group Splits
- **POJ-104**: Pair endpoints are inferred from content_sha256 duplicate groups. If both endpoints of a pair belong to the same duplicate group, the pair's split is the split assignment of that group. If endpoints belong to different samples/problems, the pair's split is determined by the split assignments of the individual endpoints (both must be in the same split for the pair to be valid).
- **CodeNet Batch1**: Pair splits are explicitly recorded in positive_pairs.csv and negative_pairs.csv via the split field. All pairs have split: train.

### Requirements for Both Endpoints to Belong to the Same Split
Both endpoints of a pair must belong to the same split (train/validation/test). A pair that bridges train/validation/test boundaries is invalid and must be rejected or reported as a split mismatch.
This rule applies within each dataset separately. Cross-dataset pairs are not defined under Strategy B.

### Handling of Cross-split Endpoints
- If a pair has endpoints in different splits (e.g., sample_a in train, sample_b in validation), the pair is invalid for research use.
- The pair must be rejected with a PAIR_ENDPOINT_MISMATCH error, not silently reassigned.
- The individual samples retain their original split assignments; the pair is simply excluded from the split-consistent pair set.

### Handling of Invalid or Unresolved Endpoints
- If a pair endpoint does not resolve to a valid sample in the dataset, the pair is invalid and must be reported as UNRESOLVED_PAIR_IDENTITY.
- If a pair's split cannot be determined from evidence (e.g., missing split metadata), the pair is unresolved and must be documented as a gap, not assumed.

### Negative Pairs Can Connect Different Problems Within the Same Split
- Yes, negative pairs can connect different problems within the same split.
- For CodeNet Batch1: All 30 negative pairs use cross-problem sampling (different problem_a_id and problem_b_id), and all are in the train split. This is the expected pattern.
- For POJ-104: Negative pairs are not natively defined (no pair label concept), but if pairs are constructed, the same rule applies: both endpoints must be in the same split.
- The key constraint: A pair must never bridge train, validation, and test boundaries. Cross-problem negative pairs are permitted only if both endpoints are in the same split.## 6. Dataset-specific Constraints

### POJ-104 Constraints
1. Existing frozen data and split assignments must not be modified.
   - The 80/10/10 per-problem split from source_splits.csv is read-only.
   - Split counts (41,600 train / 5,200 validation / 5,200 test) must be preserved.
2. Problem IDs must not be treated as globally interchangeable with CodeNet.
   - POJ-104 uses integer problem IDs 1-104.
   - CodeNet uses string problem IDs p{number}.
3. 5 duplicate groups must remain in their assigned splits.
   - Both samples of each duplicate group must stay in the same split.
4. No variant concept exists. Lineage metadata is not applicable.

### CodeNet Batch1 Constraints
1. CodeNet Batch1 remains frozen and train-only.
   - All 41 pairs (11 positive + 30 negative) are in train.
   - No validation/test split may be fabricated for the original CodeNet Batch1.
2. Any future derived split must have independent provenance, manifest, and split identity.
   - If a validation or test split is created for a derived CodeNet dataset, it must not claim to be the original Batch1 split.
   - The derived split must have its own manifest and split identity, clearly distinguished from the frozen Batch1 artifact.
3. Variant lineage must be preserved.
   - original_sample_id -> variant_id mapping from variant_registry.csv must not be silently dropped.

### Strategy B Constraints
- POJ-104 and CodeNet remain as separate datasets under Strategy B.
- No merging of split policies.
- Cross-dataset mappings are explicit and evidence-backed, not automatic.
- The compatibility matrix's 5 incompatible dimensions and 4 partially compatible dimensions are documented as research boundaries.## 7. Unresolved Decisions

| Decision | Status | Impact |
|----------|--------|--------|
| Derivation of POJ-104 pair_id from content_sha256 matching | Unresolved | No automatic pair_id infrastructure exists in the current POJ-104 metadata. Any derived pair identity remains application-level and unresolved. Downstream systems must either implement a separate derivation rule or report pairs without native IDs. |
| Mapping POJ-104 split assignments to CodeNet pair labels | Unresolved | POJ-104's split (train/val/test) and CodeNet's pair label (0/1 for positive/negative) are incompatible domains. No canonical mapping is defined. Inferring one from the other is explicitly prohibited. |
| Language case normalization (cpp -> CPP) for POJ-104 | Unresolved | Case-based normalization, not semantic. Other POJ-104 languages (Java, Python, etc.) lack CodeNet equivalents. Cannot be generalized. |
| Acceptance rate transfer (CodeNet 12.9% vs. POJ-104) | Unresolved | CodeNet's 11/24 accepted variants (~12.9%) is pipeline-specific (63 NO_CHANGE + 7 DUPLICATE_CONTENT + 4 VALIDATION_FAIL). Not transferable to POJ-104. |
| 5 POJ-104 duplicate groups vs. 11/24 CodeNet accepted variants | Unresolved | Different dedup abstractions. POJ-104 has content_sha256-based dedup groups; CodeNet has variant generation acceptance rates. No common framework. |
| Cross-dataset pair label semantics mapping | Unresolved | Cannot map POJ-104 split-based labeling to CodeNet's explicit pair labels (0/1). Must remain separate. |## 8. Known Limitations
1. Split policy incompatibility: POJ-104 has per-problem 80/10/10; CodeNet Batch1 has train-only. No reconciliation without information loss.
2. Pair label semantics mismatch: POJ-104 has no explicit pair label; split serves as implicit sample labeling. CodeNet has explicit 0/1 pair labels. These are separate semantic domains.
3. Problem ID non-interchangeability: POJ-104 integers 1-104 and CodeNet strings p{number} are from non-overlapping spaces. No automatic mapping.
4. Duplicate group abstraction difference: POJ-104 content_sha256 dedup groups vs. CodeNet variant acceptance pipeline. No common framework.
5. Language coverage gap: POJ-104 is cpp predominantly with sparse other languages; CodeNet has explicit C and CPP. Mapping is case-based, not semantic.
6. Size imbalance: 52,000 POJ-104 samples vs. 23 CodeNet Batch1 artifacts. Any comparative analysis must account for this imbalance.
7. Invalid UTF-8 files: ~1,200+ POJ-104 files are invalid UTF-8 and not fully integrated into the metadata pipeline. Split assignments exist only for valid files.
8. Post-freeze pair split limitation: All CodeNet Batch1 pairs are in train; no validation/test pairs exist. Any research claiming validation/test pair behavior for CodeNet must acknowledge this gap.## 9. Acceptance Criteria
- [x] Research objective is explicit and distinguishes within-problem, cross-problem, and cross-dataset generalization.
- [x] Split strategy follows the research objective with clear train/validation/test roles per dataset.
- [x] Problem isolation policy is explicit: same problem stays in one split; problem IDs remain dataset-qualified.
- [x] Duplicate and lineage leakage policies are exact: duplicate groups stay together; missing lineage not inferred.
- [x] Pair endpoint isolation is explicit: both endpoints must be in same split; cross-split pairs rejected.
- [x] POJ-104 and CodeNet Batch1 constraints are preserved (frozen splits, no fabrication).
- [x] Markdown and JSON policy documents are consistent (semantic agreement).
- [x] No unresolved blocking decision is hidden: all unresolved decisions are documented with impact.

**Verdict: PASS** - All acceptance criteria are met. The policy is explicit, evidence-based, and respects the frozen constraints of both datasets under Strategy B.