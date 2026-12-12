# Input Provenance Report - Task 2.1.3D Rebuild

## Authoritative Source Files

All 11 original source files and their corresponding variant files are derived from the CODENET_BATCH1_METADATA_INVENTORY.json variant registry and batch1 source dataset.

| Pair | Original Sample ID | Source File | SHA256 (Authoritative) | Language | Transformation |
|------|-------------------|-------------|------------------------|----------|---------------|
| 1 | s551934034 | d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/variants/C/p00040/codenet_s551934034_v001.c | 92258c75ed8bff1ae0e1c3b90f77e9583d563d80268b497804f5e56a4894c532 | C | whitespace |
| 2 | s551934034 | d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/variants/C/p00040/codenet_s551934034_v002.c | b5fe778c1d3c157514a5f7e356f5519b6ca64598d67e503ae892c5e8635ec25e | C | comments |
| 3 | s080797756 | d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/variants/C/p00312/codenet_s080797756_v001.c | d3c5d6d60914ea4861ee62b2b10915d91af6244da1ceb9a8cb590c06b45c12dc | C | whitespace |
| 4 | s351133600 | d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/variants/C/p02525/codenet_s351133600_v001.c | bb317cc29ff8010e6dbba5ea771a5456c5bf66b0ea7a08fce52f5f1dfe636320 | C | formatting |
| 5 | s438444104 | d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/variants/CPP/p01993/codenet_s438444104_v001.cpp | 88440407f26a88c7c182e652b0b7528040aa57863cb1ba032f3a95fb09375a7d | CPP | comments |
| 6 | s295472243 | d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/variants/C/p02619/codenet_s295472243_v001.c | 0005898c09e8e5b25a3a5a178e7b14951ef474af6052f013ef8777e8da8bc5b8 | C | formatting |
| 7 | s771659151 | d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/variants/C/p03107/codenet_s771659151_v001.c | 9acfcfed8b1291355cede6fce73bf0e2e920d3904e17526f98380a4e4a98b468 | C | comments |
| 8 | s350804296 | d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/variants/CPP/p00899/codenet_s350804296_v001.cpp | b46fb338473aa29a6d011c1874c554c56cade5591f12440c0320c306e8d8829f | CPP | whitespace |
| 9 | s970192396 | d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/variants/CPP/p02448/codenet_s970192396_v001.cpp | c26c8a16e4166c6256b491f691d4050ca2a25409ca87877ea5c8162abad9dd72 | CPP | comments |
| 10 | s966660853 | d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/variants/CPP/p02776/codenet_s966660853_v001.cpp | 59cb7da970c43d3bc7dd48d53f6ecce830b1a43b6c70506199bf004f96d4bfcd | CPP | comments |
| 11 | s757445145 | d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/variants/CPP/p03221/codenet_s757445145_v001.cpp | ed24cd02a19b629cf3bb7ff823060efdb28f3f1797d880eadaa47cfae1e33df3 | CPP | comments |

## Variant Endpoints

All 11 variant files are from the accepted recovery run_1 (task_213c_recovery/regenerated_output/run_1/). All variants have status=ACCEPTED and hash_match=true in the variant hash audit.

## Provenance Chain

1. **Batch1 source dataset**: CODENET_BATCH1_METADATA_INVENTORY.json variant registry
2. **Authoritative source files**: Verified SHA256 hashes from variant registry
3. **Accepted variants**: task_213c_recovery/regenerated_output/run_1/ variants with ACCEPTED status
4. **Lineage validation**: Each variant traces to exactly one original sample
5. **Pair ID computation**: SHA256(UTF-8(codenet|positive|<original_sample_id>|<variant_id>)) with "pair_" prefix

## Key Provenance Decisions

- Pair 6 (s295472243_v001): transformation_type=formatting based on primary batch1 evidence (CODENET_BATCH1_METADATA_INVENTORY.json variant registry), not whitespace as recorded in current CSV and recovery run_1
- Language values from LANGUAGE_DECISIONS.csv are authoritative (current CSV values accepted)
- Pair IDs computed via adopted policy; all current/recovery pair IDs use variant-derived non-standard format
- No stub files used; all variant files are genuine source code with verified hashes