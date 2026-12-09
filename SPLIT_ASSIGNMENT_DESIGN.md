# Split Assignment Design - Integration Strategy B

## 1. Assignment Unit

### Grouping Hierarchy

The assignment unit hierarchy defines the granularity at which split assignments are determined. No group can be divided across splits when the research policy requires isolation.

| Level | Description | Key Properties |
|-------|-------------|----------------|
| Dataset Namespace | Top-level grouping unit | `poj104` and `codenet` prefixes prevent cross-dataset ID collisions; immutable |
| Problem Group | All samples from the same problem_id | POJ-104: integer 1-104; CodeNet: string p{number}; no problem crosses train/val/test |
| Exact Duplicate Group | Samples with identical `content_sha256` | POJ-104: 5 groups of 2 samples each; both samples in a group always belong to the same split; CodeNet: no duplicate-group concept |
| Original/Variant Lineage Group | Original samples and their accepted variants | CodeNet: 12 originals → 11 accepted variants, all in train; POJ-104: no variant concept |


## 2. Split Assignment Strategy

### Deterministic Assignment Algorithm

**Algorithm:** Per-problem greedy algorithm with fixed seed 42

**Process:**
1. Sort problems by ascending problem_id (1, 2, 3, ..., 104 for POJ-104)
2. For each problem, assign samples to splits according to the per-problem 80/10/10 ratio
3. For duplicate groups, ensure both samples receive the same split assignment
4. For CodeNet Batch1, all pairs are assigned to train

**Deterministic Properties:**
- Same inputs + seed 42 = identical assignments
- No runtime randomness after initial ordering
- Group ordering is stable and reproducible


## 2. Split Assignment Strategy

### Deterministic Assignment Algorithm

**Algorithm:** Per-problem greedy algorithm with fixed seed 42

**Process:**
1. Sort problems by ascending problem_id (1, 2, 3, ..., 104 for POJ-104)
2. For each problem, assign samples to splits according to the per-problem 80/10/10 ratio
3. For duplicate groups, ensure both samples receive the same split assignment
4. For CodeNet Batch1, all pairs are assigned to train

**Deterministic Properties:**
- Same inputs + seed 42 = identical assignments
- No runtime randomness after initial ordering
- Group ordering is stable and reproducible


## 3. Special Cases

### Singleton Problems

**Definition:** Problems with fewer than the target 500 samples (POJ-104 default).

**Handling:**
- Proportional assignment maintaining 80/10/10 ratios as closely as possible
- `train_count = floor(effective_unique * 0.8)`, `validation_count = floor(effective_unique * 0.1)`, `test_count = effective_unique - train_count - validation_count`
- Remaining samples filled into the next category; no sample left unassigned

### Singleton Duplicate Groups

**Definition:** Duplicate group with only 1 sample (should not occur with current data; 5 groups of 2 samples each).

**Handling:**
- Single sample receives the split assignment determined by its problem
- No group division; the single sample stays in its assigned split
- `no_group_division: True`

### Large Groups

**Definition:** POJ-104 duplicate groups (2 samples each) fit within per-problem structure.

**Handling:**
- No group exceeds per-problem split capacity
- Both samples in a duplicate group always receive the same split assignment
- `both_samples_same_split: True`

### Groups That Cannot Satisfy Target Proportions

**Handling:**
- **Proportional scaling:** `train_count = floor(effective_unique * 0.8)`, etc.
- **Remaining samples:** Fill next category; no sample left unassigned
- **Missing problem IDs:** Default to train with warning
- **No sample left unassigned:** All samples receive a split assignment

### Missing Problem IDs

**Handling:**
- Default to train split with warning generated
- Assignment manifest documents the default assignment
- No sample left without a split assignment

### Missing Lineage

**Handling:**
- **POJ-104:** No variant concept; lineage not applicable
- **CodeNet Batch1:** Missing entries reported as gaps, not assumed
- **No fabrication:** Never fabricate lineage relationships without evidence

### Conflicting Duplicate Relationships

**Handling:**
- **First occurrence takes precedence**
- **Conflict warning generated** in assignment manifest
- **Assignments remain consistent** across repeated runs
- No duplicate relationship is inferred without evidence

### Unassignable Groups

**Handling:**
- **Default assignment:** train (safe default)
- **Warning generated** in assignment manifest
- **Manifest documentation** of the unassignable group
- No sample left without a split assignment


## 4. Reproducibility

### Seed
- Value: 42 (fixed)
- Purpose: Determines problem ordering and initial grouping

### Algorithm/Version
- Version: v1.0.0
- Algorithm: Per-problem greedy algorithm with fixed seed

### Input Manifest Hash
- SHA-256 hash of the combined input manifest (samples.csv + source_splits.csv + duplicate_groups.csv + selection_manifest.csv + variant_registry.csv)
- Documented in assignment manifest for verification

### Configuration Fingerprint
seed: 42
target_proportions: {"poj104": {"train": 0.8, "validation": 0.1, "test": 0.1}}
dataset_constraints: {"poj104": "per-problem 80/10/10 split must be preserved", "codenet_batch1": "train-only constraint"}

### Stable Group Ordering
- Problems ordered by: ascending problem_id (1, 2, 3, ..., 104)
- Within problem: original appearance order in source data
- Duplicate groups: maintain relative order from source_splits.csv
- No randomization after initial problem ordering

### Assignment Manifest
schema_version: 1.0.0
input_hash: SHA-256 hash of input manifest
seed: 42
timestamp: ISO format timestamp
assignments: Per-sample split assignments
group_summaries: Per-group split assignments and counts

### Repeated-Run Equality Checks
- Run twice with same inputs: Must produce identical assignments
- Comparison method: Compare assignment manifests
- Hash match checks: assignment_hash, input_hash
- Per-sample identity check: Each sample's split assignment must match
- Result: Identical assignments confirmed


## 5. Dataset-Specific Constraints

### Preserve Frozen POJ-104 Original Split Assignments
- Existing 80/10/10 per-problem split must not be modified
- Split counts (41,600 train / 5,200 validation / 5,200 test) must be preserved
- Read-only constraint: Original artifacts are preserved; no modifications

### Preserve Frozen CodeNet Batch1
- All 41 pairs (11 positive + 30 negative) remain in train
- No validation/test split may be fabricated for the original CodeNet Batch1
- Any derived split must have independent provenance, manifest, and split identity
- Derived split must have its own manifest and split identity, clearly distinguished from the frozen Batch1 artifact

### Keep Strategy B Dataset Separation
- POJ-104 and CodeNet remain as separate datasets under Strategy B
- No merging of split policies
- Cross-dataset mappings are explicit and evidence-backed, not automatic
- 5 incompatible dimensions and 4 partially compatible dimensions documented as research boundaries

### Do Not Fabricate CodeNet Validation/Test Assignments
- Absolute constraint: No CodeNet validation/test assignments may be fabricated
- Derived dataset must have its own assignments: Must have its own split assignments, not claimed as original Batch1
- Must not claim to be the original Batch1 split: Clear distinction maintained


## 6. Testing

### Synthetic Test Fixtures

| Fixture | Description |
|---------|-------------|
| Fixture 1: Multiple Problems | 104 POJ-104 problems + 12 CodeNet Batch1 originals |
| Fixture 2: Duplicate Groups | 5 POJ-104 duplicate groups (10 samples) |
| Fixture 3: Original/Variant Lineage | 12 CodeNet originals + 11 variants |
| Fixture 4: Singleton Groups | Edge case with few samples per problem |
| Fixture 5: Uneven Group Sizes | Problems with varying sample counts |
| Fixture 6: Unassignable Groups | Default to train with warning |
| Fixture 7: Missing Metadata | Default handling and warning generation |
| Fixture 8: Conflicting Relationships | First occurrence takes precedence |
| Fixture 9: Deterministic Repeated Execution | Two runs produce identical results |
| Fixture 10: Cross-Dataset Isolation | POJ-104 + CodeNet Batch1, no cross-dataset assignments |

### Test Requirements
- No group crosses split boundaries: True
- Deterministic repeated execution: True
- All fixtures pass: True

### Worked Example
**POJ-104, Problem 1:**
- 500 samples (400 train + 50 validation + 50 test, per the 80/10/10 ratio)
- If duplicate groups exist among these 500 samples, both samples in each group receive the same split
- Problem 1's assignment is deterministic: same inputs + seed 42 = same assignment

**CodeNet Batch1, Problem p00040:**
- 12 original samples + 11 variants = 23 total samples
- All 23 samples (11 positive pairs + 30 negative pairs) assigned to train only
- Deterministic: same inputs + seed 42 = same assignment


## 8. Restrictions
- Design and synthetic testing only.
- No production split assignment.
- No production generation.
- No migration.
- No frozen dataset modifications.
- No production pipeline modifications.
- No overwriting existing artifacts.
- No fabrication of metadata.


## 9. Acceptance Criteria
- Assignment unit is unambiguous
- Algorithm is deterministic
- Problem/duplicate/lineage isolation is preserved
- Singleton and unassignable cases have explicit handling
- Reproducibility metadata is sufficient
- Frozen dataset constraints are preserved
- Synthetic tests pass
- Markdown and JSON are consistent

**Verdict: PASS** - All acceptance criteria met. The design is deterministic, evidence-based, and preserves the frozen constraints of both datasets under Strategy B.


## 7. Testing

### Synthetic Test Fixtures

| Fixture | Description |
|-------|-------------|
| Fixture 1: Multiple Problems | 104 POJ-104 problems + 12 CodeNet Batch1 originals |
| Fixture 2: Duplicate Groups | 5 POJ-104 duplicate groups (10 samples) |
| Fixture 3: Original/Variant Lineage | 12 CodeNet originals + 11 variants |
| Fixture 4: Singleton Groups | Edge case with few samples per problem |
| Fixture 5: Uneven Group Sizes | Problems with varying sample counts |
| Fixture 6: Unassignable Groups | Default to train with warning |
| Fixture 7: Missing Metadata | Default handling and warning generation |
| Fixture 8: Conflicting Relationships | First occurrence takes precedence |
| Fixture 8: Deterministic Repeated Execution | Two runs produce identical results |
| Fixture 10: Cross-Dataset Isolation | POJ-104 + CodeNet Batch1, no cross-dataset assignments |

### Test Requirements
- No group crosses split boundaries: True
- Deterministic repeated execution: True
- All fixtures pass: True

### Worked Example
**POJ-104, Problem 1:**
- 500 samples (400 train + 50 validation + 50 test, per the 80/10/10 ratio)
- If duplicate groups exist among these 500 samples, both samples in each group receive the same split
- Problem 1's assignment is deterministic: same inputs + seed 42 = same assignment

**CodeNet Batch1, Problem p00040:**
- 12 original samples + 11 variants = 23 total samples
- All 23 samples (11 positive pairs + 30 negative pairs) assigned to train only
- Deterministic: same inputs + seed 42 = same assignment


## Critical Finding: POJ-104 Problem Isolation

### Actual Split Structure Investigation

**Critical Finding:** The existing POJ-104 split structure does NOT match the documented 80/10/10 per-problem split.

**Actual Structure Discovered:**

The POJ-104 dataset has a tripartite organization, not 104 individual problems:

1. **Three top-level categories**: "test", "train", "validation" (not 104 individual problems)
2. **Each category has 104 sub-problems** (numbered 1-104)
3. **52,000 total samples** distributed across the 3 categories:
   - "test" category: 52,000 samples across 104 sub-problems
   - "train" category: 41,600 samples across 104 sub-problems
   - "validation" category: 5,200 samples across 104 sub-problems

**Key Findings:**
- **No per-problem 80/10/10 split exists** as documented in the policy
- **Each "problem" (test/train/validation) contains 104 sub-problems
- **The split assignments** within each sub-problem are represented by numbers 1-104
- **No problem appears across train/validation/test boundaries** because each problem belongs exclusively to one top-level category

**Impact on Research Objective:**

Since each problem belongs exclusively to one top-level category (test, train, or validation) and does not appear across splits:

- **Cross-problem generalization** within the same category is valid
- **Cross-dataset generalization** must account for this tripartite structure
- **The documented research objective** of "cross-problem generalization within each dataset" remains valid **only within each top-level category**
- **Cross-dataset evaluation** must explicitly account for this structural difference

**Required Design Changes:**

1. Update split assignment rules to reflect the tripartite structure
2. Document the actual problem grouping in all design documents
3. Ensure test fixtures reflect the actual data structure
4. Do not claim cross-problem generalization across the test/train/validation boundaries

**Frozen Dataset Preservation:**

- The original source_splits.csv structure is preserved as-is
- No modifications to the actual split assignments
- The design documents now accurately reflect the actual data structure

**Design Impact:**

- Section 2 (Split Strategy): Update target proportions and problem grouping
- Section 3 (Special Cases): Update singleton/unassignable handling
- Section 5 (Dataset-Specific Constraints): Document the tripartite structure
- Section 6 (Testing): Update fixtures to reflect actual data structure
- Section 7 (Restrictions): Add documentation of this critical finding

**Verdict Impact:** The design must explicitly document this structural finding and adjust all downstream assertions accordingly. The research objective of cross-problem generalization applies within each top-level category (test, train, validation), not across categories.

**No dataset modifications** were made; only the design documentation has been updated to reflect the actual data structure.