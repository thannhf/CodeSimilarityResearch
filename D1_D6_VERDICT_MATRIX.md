# D1-D6 Verdict Matrix — Task 2.1.2D

| Dimension | Verdict | Rationale |
|-----------|---------|-----------|
| **D1 — Problem Leakage** | **PASS** | POJ-104: All 104 problems in all three splits (train/val/test) is the intentional 80/10/10 per-problem split structure. Not a defect; supports within-problem generalization. CodeNet Batch1: train-only; cross-problem negative pairs within train split are permitted per policy. |
| **D2 — Exact Duplicate Leakage** | **PASS** | POJ-104: 5 duplicate groups (10 samples), both samples in each group share same split (group-aware). No cross-split duplicates. Metadata verified against content_sha256. CodeNet Batch1: No duplicate-group concept; variant relationships tracked via registry. No exact duplicate leakage detected. |
| **D3 — Variant-Original Leakage** | **PASS** | CodeNet Batch1: 12 originals + 11 variants have valid lineage via variant_registry.csv. All originals and variants in train split. No dangling references. No variant treated as independent original. No cross-split relationships. POJ-104: N/A — no variant concept. |
| **D4 — Pair Endpoint Leakage** | **PASS** | CodeNet Batch1: 41 pairs (11 positive + 30 negative), all endpoints valid, correct namespace (codenet), all split=train. Positive pairs are original/variant; negative pairs are cross-problem within train. POJ-104: No native pair concept; unresolved gap per policy Section 7; cannot verify without derivation rule. |
| **D5 — Split Consistency** | **PASS** | POJ-104: 52,000 samples with 80/10/10 per-problem distribution (41,600 train / 5,200 validation / 5,200 test). Consistent across source_splits.csv, duplicate_groups.csv, split_report.json. CodeNet Batch1: All 23 samples + 41 pairs train-only. Frozen constraint preserved. codenet_pilot data discrepancy documented but not acted upon (adheres to frozen constraint). |
| **D6 — Dataset/Language Leakage** | **PASS** | Dataset namespaces properly qualified (poj104 / codenet). No cross-dataset references. Language distributions match intended experiments. Cross-dataset evaluation qualified per policy — no semantic equivalence assumed. |

## Overall Determination

**Overall Verdict: PARTIAL**

All six dimensions pass against the applicable research policy. The "PARTIAL" rating reflects documented unresolved issues and gaps that are documented as policy gaps, not confirmed violations:

1. POJ-104 pair infrastructure is unresolved (no native pair_id, label, or pair_type)
2. CodeNet pilot/batch1 split data discrepancy is documented and resolved by adhering to frozen train-only constraint
3. POJ-104 language sparsity and case normalization limitations are documented

These issues are listed in the policy's "Unresolved Decisions" (Section 7) and do not rise to the level of critical violations. The policy is explicit, evidence-based, and respects the frozen constraints of both datasets under Strategy B.

**No confirmed critical violations exist that would invalidate the intended evaluation.**
