import os
import hashlib

# The three variant paths and their original sample IDs
variants = [
    # s551934034_v002 - from expansion batch1
    {
        'variant_path': 'd:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/variants/C/p00040/codenet_s551934034_v002.c',
        'original_sha256': 'f20d10ab4d1cd00b31d822e22653ea41cb08d32e3d10ffb832fab21db1914e25',
        'variant_sha256': 'b5fe778c1d3c157514a5f7e356f5519b6ca64598d67e503ae892c5e8635ec25e',
        'original_sample_id': 'codenet_s551934034',
        'variant_id': 'codenet_s551934034_v002',
        'problem_id': 'p00040',
    },
    # s295472243_v001 - from expansion batch1
    {
        'variant_path': 'd:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/variants/C/p02619/codenet_s295472243_v001.c',
        'original_sha256': 'bdbe371908f82911f609f08dd212d872ad43342b4d9ce9817e78018f0541012a',
        'variant_sha256': '0005898c09e8e5b25a3a5a178e7b14951ef474af6052f013ef8777e8da8bc5b8',
        'original_sample_id': 'codenet_s295472243',
        'variant_id': 'codenet_s295472243_v001',
        'problem_id': 'p02619',
    },
    # s757445145_v001 - from corrective_pilot6 (need to find)
    {
        'variant_path': None,
        'original_sha256': '2159990ec14f09f43b4f1d99118bb6f14251d6ff6ac004591a9935edf4960675',
        'variant_sha256': 'ed24cd02a19b629cf3bb7ff823060efdb28f3f1797d880eadaa47cfae1e33df3',
        'original_sample_id': 'codenet_s757445145',
        'variant_id': 'codenet_s757445145_v001',
        'problem_id': 'p03221',
    },
]

for v in variants:
    print(f"=== {v['variant_id']} ===")
    print(f"  Original SHA-256: {v['original_sha256']}")
    print(f"  Variant SHA-256:  {v['variant_sha256']}")
    print(f"  Match: {v['original_sha256'] == v['variant_sha256']}")
    
    if v['variant_path'] and os.path.exists(v['variant_path']):
        with open(v['variant_path'], 'rb') as f:
            variant_content = f.read()
        variant_sha = hashlib.sha256(variant_content).hexdigest()
        print(f"  File SHA-256: {variant_sha}")
        
        # Read content and check for transformation type
        text = variant_content.decode('utf-8', errors='replace')
        
        # Check for comments (// or /* */
        has_single_line_comments = '//' in text
        has_block_comments = '/*' in text and '*/' in text
        
        # Check for whitespace differences (extra spaces, tabs, etc.)
        # Simple heuristic: check if the file has significant whitespace changes
        
        # Check for formatting changes (structural code changes)
        
        print(f"  Has // comments: {has_single_line_comments}")
        print(f"  Has /* */ blocks: {has_block_comments}")
        
        # Count lines, etc.
        lines = text.split('\n')
        print(f"  Total lines: {len(lines)}")
        
        # Check if variant is byte-identical to original by comparing with original
        # We'll need the original file path
        
    print()