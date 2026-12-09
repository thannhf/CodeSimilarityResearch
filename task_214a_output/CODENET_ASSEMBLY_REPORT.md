# CodeNet Assembly Report - Task 2.1.4A

## Assembly Overview

This report documents the CodeNet Batch1 dataset assembly according to the production policy and the approved integration decision (Strategy B).

## Source Data

- **Frozen artifacts**: CodeNet Variant Batch1 freeze record 1.0, phase 2.0.8
- **Freeze ID**: `CODENET_VARIANT_BATCH1`
- **Record version**: 1.0
- **Phase**: 2.0.8
- **Status**: FROZEN

## Key Statistics

| Metric | Value |
|---|---|
| Original samples | 12 |
| Accepted variants | 11 (target: 24 = 12 × 2) |
| Positive pairs | 11 |
| Negative pairs | 30 |
| Total pairs | 41 |
| Unique pair IDs | 41 |
| Unique canonical pairs | 41 |
| Split policy | train-only (100% train) |
| Master seed | 42 |

## Original Samples

12 original samples from `selection_manifest.csv`, all in train split:

| sample_id | problem_id | language | source_path | split |
|---|---|---|---|---|
| codenet_s551934034 | p00040 | C | C/p00040/s551934034.c | train |
| codenet_s736704340 | p00045 | C | C/p00045/s736704340.c | train |
| codenet_s080797756 | p00312 | C | C/p00312/s080797756.c | train |
| codenet_s351133600 | p02525 | C | C/p02525/s351133600.c | train |
| codenet_s295472243 | p02619 | C | C/p02619/s295472243.c | train |
| codenet_s771659151 | p03107 | C | C/p03107/s771659151.c | train |
| codenet_s350804296 | p00899 | CPP | CPP/p00899/s350804296.cpp | train |
| codenet_s438444104 | p01993 | CPP | CPP/p01993/s438444104.cpp | train |
| codenet_s970192396 | p02448 | CPP | CPP/p02448/s970192396.cpp | train |
| codenet_s966660853 | p02776 | CPP | CPP/p02776/s966660853.cpp | train |
| codenet_s794904607 | p03103 | CPP | CPP/p03103/s794904607.cpp | train |
| codenet_s757445145 | p03221 | CPP | CPP/p03221/s757445145.cpp | train |

**Language distribution**: 6 C + 6 CPP = 12 total

## Accepted Variants

11 accepted variants from `variant_registry.csv`, all in train split:

| variant_id | original_sample_id | problem_id | language | transformation | source_sha256 | variant_sha256 |
|---|---|---|---|---|---|---|
| codenet_s080797756_v001 | codenet_s080797756 | p00312 | C | whitespace | d3c5d6d60914ea4861ee62b2b10915d91af6244da1ceb9a8cb590c06b45c12dc | 0005898c09e8e5b25a3a5a178e7b14951ef474af6052f013ef8777e8da8bc5b8 |
| codenet_s351133600_v001 | codenet_s351133600 | p02525 | C | formatting | 287456371f9ec4621f06d07316cd092ce8d9c2fddaadde9239675a03700e1acb | bb317cc29ff8010e6dbba5ea771a5456c5bf66b0ea7a08fce52f5f1dfe636320 |
| codenet_s438444104_v001 | codenet_s438444104 | p01993 | CPP | comments | b986bea550ee759b0a4ac60534d8470b1cc8943471f4e92a550151ac21d54aef | 88440407f26a88c7c182e652b0b7528040aa57863cb1ba032f3a95fb09375a7d |
| codenet_s551934034_v001 | codenet_s551934034 | p00040 | C | whitespace | f20d10ab4d1cd00b31d822e22653ea41cb08d32e3d10ffb832fab21db1914e25 | 92258c75ed8bff1ae0e1c3b90f77e9583d563d80268b497804f5e56a4894c532 |
| codenet_s551934034_v002 | codenet_s551934034 | p00040 | C | comments | f20d10ab4d1cd00b31d822e22653ea41cb08d32e3d10ffb832fab21db1914e25 | b5fe778c1d3c157514a5f7e356f5519b6ca64598d67e503ae892c5e8635ec25e |
| codenet_s295472243_v001 | codenet_s295472243 | p02619 | C | formatting | bdbe371908f82911f609f08dd212d872ad43342b4d9ce9817e78018f0541012a | 0005898c09e8e5b25a3a5a178e7b14951ef474af6052f013ef8777e8da8bc5b8 |
| codenet_s771659151_v001 | codenet_s771659151 | p03107 | C | comments | eb26634599cc4e6fc3dec813099600d12069f242f0ec6e532b1c01bd26cbc58b | 9acfcfed8b1291355cede6fce73bf0e2e920d3904e17526f98380a4e4a98b468 |
| codenet_s350804296_v001 | codenet_s350804296 | p00899 | CPP | whitespace | 6114d70bc4acc3926dfb5ee76ebf3c4a07db285c15242660160b3b353285505d | b46fb338473aa29a6d011c1874c554c56cade5591f12440c0320c306e8d8829f |
| codenet_s966660853_v001 | codenet_s966660853 | p02776 | CPP | comments | 755d0b18ebddd189b4d57633215cf65277a273d1f0a3aa2da7bdf9ce326e89d8 | 59cb7da970c43d3bc7dd48d53f6ecce830b1a43b6c70506199bf004f96d4bfcd |
| codenet_s970192396_v001 | codenet_s970192396 | p02448 | CPP | comments | 62c84c7099733caf3e0799b46755a7a84ba4e8f5659e9efbb112ab65043ccf23 | c26c8a16e4166c6256b491f691d4050ca2a25409ca87877ea5c8162abad9dd72 |
| codenet_s757445145_v001 | codenet_s757445145 | p03221 | CPP | comments | 2159990ec14f09f43b4f1d99118bb6f14251d6ff6ac004591a9935edf4960675 | ed24cd02a19b629cf3bb7ff823060efdb28f3f1797d880eadaa47cfae1e33df3 |

**Variant acceptance rate**: 11/24 targets accepted (~12.9%)

**Rejection breakdown** (from Task 2.1.3C):
- NO_CHANGE: 63 rejections (variant byte-identical to original)
- DUPLICATE_CONTENT: 7 rejections (variant content matches another variant or original)
- VALIDATION_FAIL: 4 rejections (syntax errors in generated variant)

**Per-sample variant status**:
- codenet_s551934034: COMPLETED (2/2 accepted)
- codenet_s080797756: PARTIAL (1/2 accepted)
- codenet_s295472243: PARTIAL (1/2 accepted)
- codenet_s350804296: PARTIAL (1/2 accepted)
- codenet_s351133600: PARTIAL (1/2 accepted)
- codenet_s438444104: PARTIAL (1/2 accepted)
- codenet_s771659151: PARTIAL (1/2 accepted)
- codenet_s966660853: PARTIAL (1/2 accepted)
- codenet_s970192396: PARTIAL (1/2 accepted)
- codenet_s757445145: PARTIAL (1/2 accepted)
- codenet_s736704340: FAILED (0/2 accepted) - one C source fails strict compile due to missing math.h declaration for floor

## Positive Pairs

11 positive pairs, each pairing an original sample with its accepted variant, all in train split:

| pair_id | sample_a_id | sample_b_id | label | pair_type | split | generation_method |
|---|---|---|---|---|---|---|
| pair_1d4a... | codenet_s551934034 | codenet_s551934034_v001 | 1 | positive | train | original-variant |
| pair_359a... | codenet_s970192396 | codenet_s970192396_v001 | 1 | positive | train | original-variant |
| pair_377c... | codenet_s080797756 | codenet_s080797756_v001 | 1 | positive | train | original-variant |
| pair_6888... | codenet_s551934034 | codenet_s551934034_v002 | 1 | positive | train | original-variant |
| pair_6e79... | codenet_s295472243 | codenet_s295472243_v001 | 1 | positive | train | original-variant |
| pair_7bbb... | codenet_s966660853 | codenet_s966660853_v001 | 1 | positive | train | original-variant |
| pair_b268... | codenet_s771659151 | codenet_s771659151_v001 | 1 | positive | train | original-variant |
| pair_d81c... | codenet_s350804296 | codenet_s350804296_v001 | 1 | positive | train | original-variant |
| pair_ef05... | codenet_s351133600 | codenet_s351133600_v001 | 1 | positive | train | original-variant |
| pair_f740... | codenet_s757445145 | codenet_s757445145_v001 | 1 | positive | train | original-variant |
| pair_fb8a... | codenet_s438444104 | codenet_s438444104_v001 | 1 | positive | train | original-variant |

**All positive pairs have**: label=1, pair_type=positive, split=train

## Negative Pairs

30 negative pairs, all cross-problem, all in train split. Generated using cross-problem sampling with seed 42:

**Key findings from Task 2.1.3E**:
- All 30 negative pairs use `cross_problem_sampling` generation method
- All created_seed=42
- Negative endpoint degree imbalance observed (some samples appear in many more negative pairs)
- Language distribution: C/C: 9, C/CPP: 9, CPP/C: 7, CPP/CPP: 5
- All pairs in train split only; no validation or test pairs fabricated
- No same-sample pairs (where sample_a_id = sample_b_id)

**Problem distribution** (by problem_a_id):
- p00040: 3 pairs
- p00045: 2 pairs
- p00312: 4 pairs
- p00899: 5 pairs
- p02448: 1 pair
- p02525: 1 pair
- p02619: 5 pairs
- p03103: 2 pairs
- p03107: 3 pairs
- p03221: 4 pairs

**By language pair**: C/C: 9, C/CPP: 9, CPP/C: 7, CPP/CPP: 5

**No validation/test pairs**: All 30 negative pairs assigned to train only; no fabrication of validation/test pairs.

## Variant Lineage

**Lineage chain**: `selection_manifest.sample_id → variant_registry.original_sample_id → variant_registry.variant_id → variant_files (relative_path + SHA-256) → positive_pairs (sample_a_id/sample_b_id)`

**Original sample → variant mappings** (from variant_registry.csv):

| original_sample_id | accepted_variants | status |
|---|---|---|
| codenet_s551
