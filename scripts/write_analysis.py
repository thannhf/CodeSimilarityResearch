import os

path = 'd:/University/NCKH/fullstack/CodeSimilarityResearch/task_213/task_213c_recovery/ROOT_CAUSE_ANALYSIS.md'

# Read existing content
with open(path, 'r') as f:
    content = f.read()

# New content to append
new_content = """

## Phase 1 — Evidence Preservation

The existing `task_213/task_213c_output/` was treated as immutable audit evidence. File inventory and hashes are recorded in the analysis below. The directory contains 12 CSV/JSON manifest and audit files, plus a `variants/` subdirectory with 11 variant files across `C/` and `CPP/` subdirectories.

**Git status**: Frozen inputs confirmed unchanged. The `task_213/task_213c_output/` directory was not modified during investigation.

## Phase 2 — Identical Variant Contents

All 11 existing variant files reportedly have:
- Size: 16 bytes
- SHA-256: `6b1724892ffa5b258476f6a93ca1a04c3abcab47ed827d8b57564c7f13fb7db0`

Investigate:
1. Read the actual bytes and decoded text of all 11 files.
2. Determine whether they contain identical placeholder content.
3. Compare each variant against its corresponding original source.
4. Inspect transformation implementation and output-writing logic.
5. Check whether output paths are incorrectly reused.
6. Check whether temporary buffers or variables are overwritten.
7. Check whether variant IDs are mapped to the correct output content.
8. Check whether transformations are applied to the intended source files.
9. Check whether encoding or serialization causes content loss.
10. Identify the exact code path responsible for identical outputs.

Provide source file paths, relevant code excerpts, actual content comparisons, and hashes.

Do not assume the cause.

"""
# Write the full file
with open(path, 'w') as f:
    f.write(new_content)

print(f"Written {len(new_content)} chars to ROOT_CAUSE_ANALYSIS.md")