import os, hashlib

# Compare original and variant files for s757445145_v001

# Original from pilot
original_757445145 = 'd:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_pilot/C++/p03221/s757445145.cpp'

# Need to find the variant file - let me check the corrective_pilot6 variants directory
variant_possible_paths = [
    'd:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_corrective_pilot6/variants/CPP/p03221/codenet_s757445145_v001.cpp',
]

# Also check expansion batch1
variant_expansion_paths = [
    'd:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/variants/CPP/p03221/codenet_s757445145_v001.cpp',
]

for vp in variant_possible_paths + variant_expansion_paths:
    if os.path.exists(vp):
        print(f"Found variant at: {vp}")
        with open(original_757445145, 'rb') as f:
            orig_content = f.read()
        with open(vp, 'rb') as f:
            var_content = f.read()
        
        orig_text = orig_content.decode('utf-8')
        var_text = var_content.decode('utf-8')
        
        print(f"=== s757445145_v001 ===")
        print(f"Original SHA: {hashlib.sha256(orig_content).hexdigest()}")
        print(f"Variant SHA: {hashlib.sha256(var_content).hexdigest()}")
        print(f"Original identical to variant: {orig_content == var_content}")
        print(f"\nOriginal size: {len(orig_text)}, Variant size: {len(var_text)}")
        print(f"\nOriginal text (first 500 chars):")
        print(repr(orig_text[:500]))
        print(f"\nVariant text (first 500 chars):")
        print(repr(var_text[:500]))
        
        if orig_text != var_text:
            orig_lines = orig_text.split('\n')
            var_lines = var_text.split('\n')
            print(f"\nOriginal lines: {len(orig_lines)}, Variant lines: {len(var_lines)}")
            for i, (o, v) in enumerate(zip(orig_lines, var_lines)):
                if o != v:
                    print(f"Line {i} differs:")
                    print(f"  Orig: {repr(o)[:100]}")
                    print(f"  Var:  {repr(v)[:100]}")
        break
    else:
        print(f"Not found: {vp}")

# Also try to find any variant file for this original
if not os.path.exists(original_757445145):
    print(f"Original not found at: {original_757445145}")