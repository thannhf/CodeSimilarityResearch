# Processing Pipeline - Task 2.1.4E

## Pipeline Stages

### Stage 1: Input Inventory (Task 2.1.3D)
- **Input**: `INPUT_ARTIFACT_INVENTORY.csv` from CodeNet expansion, `samples.csv` from POJ-104 freeze
- **Action**: Read all artifact registries, variant sources, and sample metadata
- **Output**: `task_214a_output/INPUT_PROVENANCE_MANIFEST.json`, `task_214c_output/INPUT_ARTIFACT_INVENTORY.csv`
- **Status**: COMPLETE

### Stage 2: Sample Assembly (Task 2.1.4A)
- **Input**: `ASSEMBLED_SAMPLES.csv`, `ASSEMBLED_VARIANTS.csv`, `FINAL_PAIR_TABLE.csv`
- **Action**:
  - Assemble POJ-104 samples (52000 records) from frozen metadata
  - Assemble CodeNet originals (12 records) from batch1 freeze
  - Assemble CodeNet variants (11 records) from expansion batch1
  - Generate positive pair table (22 endpoints from Task 2.1.3D verified pairs)
  - Generate negative pair table (60 endpoints from cross-problem sampling)
- **Output**: `task_214a_output/ASSEMBLED_SAMPLES.csv`, `task_214a_output/ASSEMBLED_VARIANTS.csv`, `task_214a_output/FINAL_PAIR_TABLE.csv`
- **Status**: COMPLETE

### Stage 3: Split Assignment (Task 2.1.4B)
- **Input**: `ASSEMBLED_SAMPLES.csv`, `FINAL_PAIR_TABLE.csv`
- **Action**:
  - Compute deterministic split assignment per sample_id (hash-based)
  - Assign 80% train, 10% test, 10% validation
  - Validate no split leakage across positive/negative pair endpoints
  - Generate `SPLIT_METADATA.json`, `SPLIT_VALIDATION.csv`, `SPLIT_COUNTS_REPORT.md`
- **Output**: `task_214b_output/SPLIT_METADATA.json`, `task_214b_output/SPLIT_VALIDATION.csv`, `task_214b_output/SPLIT_COUNTS_REPORT.md`
- **Status**: COMPLETE

### Stage 4: Consistency Validation (Task 2.1.4C)
- **Input**: All prior stage outputs
- **Action**:
  - Cross-artifact consistency check between pair table, variant manifest, and split metadata
  - Duplicate group detection (content_sha256-based, requiring namespace qualification for cross-dataset groups)
  - Dataset collision investigation (12 samples previously mislabeled as `poj104` instead of `codenet`)
  - Generate `CROSS_ARTIFACT_CONSISTENCY.json`, `DUPLICATE_VALIDATION.csv`
- **Output**: `task_214c_output/CROSS_ARTIFACT_CONSISTENCY.json`, `task_214c_output/DUPLICATE_VALIDATION.csv`
- **Status**: COMPLETE

### Stage 5: Statistics Computation (Task 2.1.4D)
- **Input**: All prior stage outputs
- **Action**:
  - Compute transformation statistics (whitespace, formatting, comments) per language group
  - Generate language statistics (`LANGUAGE_STATISTICS.csv`)
  - Generate pair statistics (`PAIR_STATISTICS.json`)
  - Generate problem statistics (`PROBLEM_STATISTICS.csv`)
  - Generate duplicate statistics (`DUPLICATE_STATISTICS.json`)
  - Generate quality metrics (`QUALITY_METRICS.json`)
  - Generate statistics reconciliation (`STATISTICS_RECONCILIATION.json`)
- **Output**: `task_214d_output/` (all statistics files)
- **Status**: COMPLETE

### Stage 6: 2.1.4E Deliverable Generation
- **Input**: All prior stage outputs + transformation discrepancy data
- **Action**:
  - Generate 13 missing deliverables (see FILE_INTEGRITY_MANIFEST.csv for full list)
  - Recompute SHA256 hashes from actual file bytes (69 files, all matches)
  - Document transformation statistics discrepancy (historical vs. current)
  - Generate INTEGRITY_VERIFICATION_REPORT.md with full discrepancy analysis
  - Generate all remaining documentation deliverables
- **Output**: `task_214e_output/` (all 17 required files)
- **Status**: IN PROGRESS

## Pipeline Verification

Each stage output is verified against:
- SHA256 hash consistency (all 69 files; 69/69 matches)
- CSV header and record readability
- JSON parseability
- Cross-referencing with upstream source files
- Split policy compliance (no leakage, deterministic assignments)