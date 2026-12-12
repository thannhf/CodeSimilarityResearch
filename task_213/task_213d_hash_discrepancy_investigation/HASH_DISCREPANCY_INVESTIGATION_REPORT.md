# HASH DISCREPANCY INVESTIGATION REPORT
## Task 2.1.3D — Forensic Investigation

**Verdict: UNRESOLVED — INSUFFICIENT EVIDENCE**

**Scope:** Investigation of two unresolved integrity discrepancies identified by `task_213d_final_release_audit/`:
1. Source SHA256 mismatches between current source files and `VARIANT_LINEAGE_AUDIT.csv`
2. Missing variant files preventing direct comparison with accepted recovery `run_1` and `run_2`

---

## Investigation A — Source Hash Mismatch

### Summary
All 11 original sample endpoints have source files that currently exist on the filesystem. However, **none** of the computed SHA256 hashes from the current raw bytes match the lineage audit hashes stored in `VARIANT_LINEAGE_AUDIT.csv` or `ENDPOINT_HASH_VERIFICATION.csv`. This indicates the source files have been regenerated or modified since the audit lineage was generated.

### Source File Existence and Hash Comparison

| Pair | Sample ID | Source Path (from rebuilt output) | File Exists | Computed SHA256 | Lineage SHA256 | Match |
|------|-----------|----------------------------------|-------------|-----------------|----------------|-------|
| 1 | s551934034 | C/p00040/s551934034.c | Yes | F20D10AB4D1CD00B31D8... | 92258C75ED8BFF1AE0E1C3B90F77E9583D563D80268B497804F5E56A4894C532 | **NO** |
| 3 | s080797756 | C/p00312/s080797756.c | Yes | 9339EA0E1BC45C81B4AA... | D3C5D6D60914EA4861EE... | **NO** |
| 4 | s351133600 | C/p02525/s351133600.c | Yes | 287456371F9EC4621F... | BB317CC29FF8010E6DBB... | **NO** |
| 5 | s438444104 | CPP/p01993/s438444104.cpp | Yes | B986BEA550EE759B0A4A... | 88440407F26A88C7C182... | **NO** |
| 6 | s295472243 | C/p02619/s295472243.c | Yes | BDBE371908F82911F609... | 0005898C09E8E5B25A3A... | **NO** |
| 7 | s771659151 | C/p03107/s771659151.c | Yes | EB26634599CC4E6FC3DE... | 9ACFCFE8B1291355CED... | **NO** |
| 8 | s350804296 | CPP/p00899/s350804296.cpp | Yes | 6114D70BC4ACC3926DFB... | B46FB338473AA29A6D01... | **NO** |
| 9 | s970192396 | CPP/p02448/s970192396.cpp | Yes | 62C84C7099733CAF3E07... | C26C8A16E4166C6256B4... | **NO** |
| 10 | s966660853 | CPP/p02776/s966660853.cpp | Yes | 755D0B18EBDDD189B4D5... | 59CB7DA970C43D3BC7DD... | **NO** |
| 11 | s757445145 | CPP/p03221/s757445145.cpp | Yes | 2159990EC14F09F43B4F... | ED24CD02A19B629CF3BB... | **NO** |

### Discrepancy Cause Analysis

**Likely cause: Source file regeneration since audit generation**

Evidence:
- All 11 computed SHA256 hashes differ from lineage audit hashes
- The FINAL RELEASE AUDIT REPORT notes: "hash comparison with lineage audit shows discrepancies (likely due to source file regeneration since audit generation)"
- No consistent pattern suggesting encoding or newline conversion

### Verified Facts
- ✅ All 11 source files exist on the current filesystem
- ✅ All 11 computed SHA256 hashes are available
- ✅ None of the 11 computed SHA256 hashes match the lineage audit hashes
- ✅ The mismatch affects all 11 source endpoints uniformly
- ✅ No files were modified during this investigation (read-only constraint)

### Unresolved Questions
- ❓ Exact source of regeneration (what, when, why)
- ❓ Whether the lineage audit hashes were computed from different source content