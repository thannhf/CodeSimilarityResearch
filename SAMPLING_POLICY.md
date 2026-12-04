# SAMPLING POLICY

## Source Eligibility

- **POJ-104**: samples.csv with valid metadata; 5 duplicate groups (10 samples) must remain in same split; ~1,200+ invalid UTF-8 files excluded; only cpp/sparse other languages
- **CodeNet Batch1**: variant_registry.csv + selection_manifest.csv; 12 originals + 11 accepted variants; only C/CPP supported
- **Derived/Future**: not yet eligible until provenance established
- **Never overwrite/freeze samples**
## Sampling Method

- **Unit**: individual sample or original/variant
- **Population**: POJ-104: 52,000 across 104 problems; CodeNet: 23
- **Eligibility**: valid metadata only; excluded: invalid UTF-8, missing fields, unsupported languages
- **Method**: without replacement (default); ensures full population sampled exactly once
- **Seed**: fixed 42 per reproducibility audit; per-dataset per-operation
- **Quotas**: POJ-104: 41,600 train / 5,200 val / 5,200 test = 52,000; CodeNet: all 23 in train
- **Language**: POJ-104 cpp predominant; CodeNet C/CPP only; no rebalancing
- **Per-problem**: POJ-104: 400 train / 50 val / 50 test per problem × 104; CodeNet: no split
- **Min/max**: 1 per problem; 500 per problem (POJ-104); 23 total (CodeNet)
- **Insufficient**: downward adjustment with gap documentation
- **Duplicates**: POJ-104: 5 groups, both in same split; CodeNet: pipeline-specific
- **Without replacement**: policy-mandated; avoids determinism breakage
- **Audit metadata**: seed 42; target proportions; algorithm v1.0.0; input manifest hash; excluded count; duplicate group handling "keep_together"
## Distribution Constraints

- **Per-dataset quotas**: POJ-104: 41,600 train / 5,200 val / 5,200 test = 52,000 total; CodeNet: 23 train
- **Language**: POJ-104 cpp predominant; CodeNet C/CPP only; no rebalancing
- **Per-problem**: POJ-104: 400 train / 50 val / 50 test per problem × 104; CodeNet: no split
- **Min/max**: 1 per problem; 500 per problem (POJ-104); 23 total (CodeNet)
- **Insufficient**: downward adjustment with gap documentation
- **Duplicates**: POJ-104: 5 groups same split; CodeNet: pipeline-specific
- **Without replacement**: policy-mandated; ensures complete coverage, avoids determinism breakage
## Split Policy Interaction

- Does not move samples between splits; preserves source_splits.csv assignments
- No cross-split leakage; each sample retains original split
- POJ-104: 80/10/10 preserved; CodeNet: all train; no fabricated splits

## Key Constraints

- Without replacement: policy-mandated; avoids determinism breakage
- Frozen artifacts: read-only; must not be modified
- Language coverage: limited to languages with evidence in both datasets