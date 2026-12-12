# Reproduction Guide - research-snapshot-2026.12.05-v1

## Objective

This guide documents how to reproduce and verify the research snapshot `research-snapshot-2026.12.05-v1`.
This snapshot is **FROZEN** and **NOT** authorized for production release.
Production release status remains **BLOCKED** until provenance issues are independently resolved.

## Snapshot Identity

- **Version**: research-snapshot-2026.12.05-v1
- **Type**: research snapshot
- **Status**: FROZEN — PRODUCTION_RELEASE_BLOCKED
- **Created**: 2026-12-05T00:00:00Z
- **Repository**: CodeSimilarityResearch
- **Git Commit**: cda5e857234fb86851f944a68e198a61e1f2ae1e
- **Git Branch**: main

## 1. Required Repository and Source Data

### 1.1 Repository

- Repository: CodeSimilarityResearch
- Root: d:/University/NCKH/fullstack/CodeSimilarityResearch
- Git Commit: cda5e857234fb86851f944a68e198a61e1f2ae1e
- Git Branch: main
- Working tree status: clean (only snapshot artifacts added)

### 1.2 Source Data (Frozen Artifacts)

The following artifacts are included in the frozen snapshot and must not be modified:

- task_214e_output/ (task 2.1.4E final outputs - 69 files with verified integrity)
- All SHA256-verified files from the freeze process

### 1.3 Required Data Files (from task_214e_output)

- DATASET_MANIFEST.json
- FILE_INTEGRITY_MANIFEST.csv
- INTEGRITY_VERIFICATION_REPORT.md
- SOURCE_MAPPING.csv
- SOURCE_MAPPING_REPORT.md
- DATASET_CARD.md
- DATASET_METHODOLOGY.md
- PROCESSING_PIPELINE.md
- SPLIT_POLICY_SUMMARY.md
- REPRODUCTION_GUIDE.md (this file)
- REPRODUCIBILITY_METADATA.json
- KNOWN_LIMITATIONS.md
- RELEASE_STATUS.json
- DATASET_CARD_VALIDATION_REPORT.md
- MANIFEST_VALIDATION_REPORT.md
- STATISTICS_REPRODUCTION_AUDIT.md
- TASK_214E_FINAL_REPORT.md

## 2. Required Software Environment

### 2.1 Python

- Version: 3.12
- Executable: d:/University/NCKH/fullstack/CodeSimilarityResearch/.venv/Scripts/python.exe

### 2.2 Required Packages

- pandas (version 2.2.2, verified from .venv)
- jedi (version 0.19.1, verified from .venv)

### 2.3 Installation

```bash
cd d:/University/NCKH/fullstack/CodeSimilarityResearch
# Activate virtual environment
.\.venv\Scripts\activate
# Install requirements
pip install -r requirements.txt
```
# Reproduction Guide - research-snapshot-2026.12.05-v1

## Objective

This guide documents how to reproduce and verify the research snapshot `research-snapshot-2026.12.05-v1`.
This snapshot is **FROZEN** and **NOT** authorized for production release.
Production release status remains **BLOCKED** until provenance issues are independently resolved.

## Snapshot Identity

- **Version**: research-snapshot-2026.12.05-v1
- **Type**: research snapshot
- **Status**: FROZEN — PRODUCTION_RELEASE_BLOCKED
- **Created**: 2026-12-05T00:00:00Z
- **Repository**: CodeSimilarityResearch
- **Git Commit**: cda5e857234fb86851f944a68e198a61e1f2ae1e
- **Git Branch**: main