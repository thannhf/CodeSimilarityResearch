# Phase 2.0.3 — CodeNet Acquisition Checkpoint & Remediation Plan

**Project:** CodeSimilarityResearch  
**Checkpoint:** Phase 2.0.3  
**Status:** Acquisition / Extraction / Independent Audit completed; source reconnaissance partially reviewed; remediation pending  
**Decision:** Close the acquisition checkpoint. Do not open Phase 2.0.4 yet.

---

## 1. Scope and Status

| Workstream | Status |
|---|---|
| 2.0.1 — Dataset reconnaissance | Completed |
| 2.0.2 — Dataset specification | Completed |
| 2.0.3 — CodeNet acquisition | Completed |
| Metadata extraction | Completed |
| Pilot selection | Completed |
| Source extraction | Completed |
| Content/readability audit | Pass |
| Independent post-extraction audit | Pass |
| Source reuse reconnaissance | Partial review completed |
| Remediation plan | Consolidated; implementation pending |
| 2.0.4 — Data Quality & Integrity | Not opened |

Acquisition artifacts do not need to be recreated. Preserve the existing archive, pilot, metadata, manifest, and dirty/untracked state.

---

## 2. Dataset Checkpoint — Confirmed Metrics

### Dataset composition

| Language | Selected files | Source bytes |
|---|---:|---:|
| C | 4,334 | 3,135,791 |
| CPP | 4,849 | 9,474,558 |
| **Total** | **9,183** | **12,610,349** |

- Selected pilot: 9,183 source files.
- Problems with both C and CPP Accepted submissions: 4,018.
- Total pilot source bytes: 12,610,349 (~12.61 MB).

### Selection policy

- 100 problems/language for pilot.
- Eligibility: at least 21 Accepted submissions per problem.
- Per-problem cap: 50.
- Deterministic seed: `42`.
- Ranking key: `"$seed|$lang|$problem"`.
- No split files were created at the pilot acquisition step.

### Split feasibility

| Language | Train problems | Validation | Test |
|---|---:|---:|---:|
| C | 3,446 (79.51%) | 453 (10.45%) | 435 (10.04%) |
| CPP | 3,850 (79.40%) | 499 (10.29%) | 500 (10.31%) |

Split feasibility was checked; actual problem-level isolation has not been verified.

### Audit outcome

- Content/readability audit: PASS — 9,183/9,183.
- Independent audit: PASS.
- Unique sample IDs: 9,183.
- Unique paths: 9,183.
- Missing files: 0.
- Extra files: 0.

Manifest:

`data\processed\codenet_pilot\extraction_manifest.csv`

Archive:

- Path: `data\raw\codenet\Project_CodeNet.tar.gz`
- Size: 8.34 GB.
- SHA256: `7E96620307F874269A62CC0225F2A5A13D2DE2B3C368CF61319C87EC276620FB`
- Official checksum: not found.

---

## 3. Reuse Map — POJ104 → CodeNet

Reuse core infrastructure, but do not transplant the POJ104 pipeline unchanged.

| Component | Decision | Conditions for reuse |
|---|---|---|
| `variant_source_loader` | Reuse | Metadata adapter, language-aware behavior, split policy |
| `duplicate_detector` | Reuse | Exact-hash audit; consider dataset/source namespace |
| `path_safety` | Reuse | Preserve containment and resolved-path checks |
| `persistence_temp` | Reuse | Preserve owned temporary files and exclusive creation |
| `safe_persistence` | Reuse | Preserve atomic commit and integrity checks |
| `variant_generation_runner` | Reuse | Stable seed and per-sample isolation |
| `variant_pipeline_orchestrator` | Reuse | Dataset-specific validation and failure reporting |
| `variant_output_writer` | Reuse with adaptation | Dataset/language namespace, path and extension |
| `variant_registry` | Reuse with adaptation | Namespace or schema additions for dataset/language |
| `variant_registry_integrity` | Reuse | Add CodeNet-specific path and metadata checks |
| `variant_generation_run_summary` | Reuse | Dataset/language reporting |
| `variant_generation_cli` | Do not reuse unchanged | CodeNet-specific CLI, config and language profile |
| `source_splitter` | Do not reuse unchanged policy | Problem isolation must be enforced as a constraint |
| `metadata_generator` | Do not reuse unchanged | POJ104-specific metadata extraction |

### Architecture principle

**Reuse infrastructure → adapt dataset boundary → enforce CodeNet-specific policy.**

Avoid forking the entire framework merely because the dataset differs. Adapt only the boundary, config, namespace, language profile, and split policy as needed.

---

## 4. Findings Ledger

Findings below are based on the source/test review in the checkpoint. They are not runtime-reproduced failures.

### P0 — Blockers before CodeNet pipeline can be trusted

#### B0. Problem-level split isolation not proven

The existing `source_splitter` partitions duplicate groups and singleton samples with a greedy mechanism. It does not guarantee that every sample with the same `problem_id` remains in the same split.

**Remediation**
- Group by `problem_id` before assigning splits.
- Handle exact duplicates that cross problem boundaries.
- Define and enforce duplicate-group leakage policy.

**Acceptance criteria**
- Each `problem_id` belongs to exactly one split.
- Duplicate constraints are independently validated and reported.

#### B1. Pair semantic screening evidence not fully bound to endpoints

`PairSemanticValidator` does not validate enough evidence fields to prove the similarity evidence corresponds to the exact pair being validated. Some evidence lookup paths may rely on pair ID/fallback.

**Remediation**
- Bind evidence to canonical endpoints.
- Validate screening method/version, score, threshold, and screening outcome.

**Acceptance criteria**
- Missing, stale, malformed, or endpoint-mismatched evidence fails closed.

#### B2. Dataset/language isolation across pair pipeline not demonstrated

Pair components use `PairRecord`, but the reviewed contracts do not establish dataset namespace, language, and source compatibility at every stage.

**Remediation**
- Add compatibility gates before positive/negative generation, sampling, assembly, selection, validation, and export.

**Acceptance criteria**
- No cross-language or cross-dataset pairs outside explicitly allowed policy.
- Violations produce actionable diagnostics.

### P1 — Reliability and correctness

| ID | Finding | Remediation |
|---|---|---|
| R1 | `PairAssembler` label coercion | Reject bool, float, and string values rather than coercing them into valid labels |
| R2 | Pair IDs lack dataset namespace | Normalize pair ID contract to include dataset/source namespace |
| R3 | Negative generator depends on metadata | Validate problem, lineage, and duplicate-group metadata before generation |
| R4 | Negative sampler does not filter language | Add language-compatible pools and validation |
| R5 | Selectors may receive duplicate IDs | Reject duplicate IDs before deterministic tie-breaking |
| R6 | Split metadata inconsistencies | Ensure `pair.split` matches the partition group containing the pair |
| R7 | Unknown `PairType` handling | Fail fast instead of silently omitting records from counts |
| R8 | Cross-validator exception propagation | Isolate validator failures and emit structured diagnostics |
| R9 | Partial/malformed duplicate-group metadata | Fail closed when required metadata is incomplete |
| R10 | Registry namespace | Prevent variant ID collisions when datasets/languages share storage |

### P2 — Quality improvements

- Improve selector diversity metrics; greedy selection is not guaranteed to be globally optimal.
- Distinguish endpoint-incidence balance from unique-problem balance.
- Token Jaccard screener uses unique-token sets, ignoring token frequency; tokenizer is not a full C++ lexer/preprocessor.
- Detect duplicate originals when loader builds lookup maps.
- Tighten config/model validation, especially bool-as-int and invalid split values.
- Emit diagnostics when missing optional metadata reduces integrity checks.
- Remove duplicated tests during remediation, not ahead of blockers.

---

## 5. Remediation Plan

### R0 — Split isolation and leakage policy (Blocking)

- Design CodeNet problem-level partitioning.
- Handle exact duplicates across problems/splits.
- Run split integrity audit.
- Lock problem, duplicate, lineage, and split policies.

**Exit criteria:** Problem isolation and duplicate leakage report PASS.

### R1 — Dataset/language contract (Blocking)

- Define CodeNet sample contract.
- Normalize language and source namespace.
- Separate C and CPP processing or implement explicit compatibility policy.
- Adapt config and registry for dataset compatibility.

**Exit criteria:** Schema and cross-stage dataset/language gates PASS.

### R2 — Pair integrity and semantic evidence (High)

- Fix semantic evidence endpoint binding.
- Enforce strict pair label/type/schema.
- Fail closed on negative-pair metadata.
- Improve cross-validator failure handling.

**Exit criteria:** No known bypass in pair schema, integrity, and semantic validation gates.

### R3 — Variant generation adaptation (High)

- CodeNet loader/config/CLI.
- C and CPP generation profiles.
- Registry and output namespaces.
- Compile validation integration.

**Exit criteria:** Controlled pilot generation with reproducible manifest.

### R4 — Pair selection and final dataset (High)

- Candidate partition → quota → selectors → assembler.
- Validate selected-pair/report consistency.
- Final dataset validator/exporter gates.

**Exit criteria:** Final selection and dataset audit PASS; no silent record drops.

### R5 — Reproducibility and regression (Final gate)

- Deterministic rerun.
- Record source hashes, config hash, seeds, and toolchain/version.
- Regression tests and audit artifacts.

**Exit criteria:** Pilot can be reproduced and manifests compared.

---

## 6. Blocker Register

| Blocker | Severity | Status |
|---|---|---|
| Problem-level isolation | Critical | Not verified |
| Duplicate leakage policy | Critical | Policy not locked |
| Dataset/language isolation | Critical | End-to-end not demonstrated |
| Semantic evidence binding | Critical | Source-review finding |
| Negative-pair validity | High | Metadata and gates need tightening |
| Compile-audit integration | High | End-to-end not verified |
| Final dataset audit | High | Runtime not verified |
| Deterministic end-to-end reproduction | High | Not performed |

---

## 7. Preservation Requirements

- POJ104 baseline: **FROZEN**.
- CodeNet archive and acquisition artifacts: **preserve**.
- Existing manifests: **preserve**.
- Existing dirty/untracked state: **preserve**.
- 9,183-file pilot: **preserve**.
- No tests executed as part of this source-review checkpoint.
- No source files modified.
- No additional dataset created.
- Phase 2.0.4 is not opened.

---

## 8. Checkpoint Decision

> **Phase 2.0.3 acquisition checkpoint closed.** Acquisition, extraction, and independent audit are completed according to the checkpoint evidence. Source reconnaissance findings are consolidated to the extent reviewed. CodeNet pipeline remediation remains pending. Phase 2.0.4 remains unopened.

### Important review-scope limitation

The Word document previously supplied (reported as 31 pages) is not available for independent re-opening in the current file context. This checkpoint is therefore based on the source/test material reviewed in the conversation and retained checkpoint summaries. Compile-audit and final-dataset components do not have sufficient detailed findings here to claim their source reviews are complete.

**Recommended next action:** Implement remediation by blocker, with explicit acceptance criteria. Do not continue file-by-file review merely to increase the review count.