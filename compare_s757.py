import os, hashlib

original_757445145 = 'd:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_pilot/CPP/p03221/s757445145.cpp'
variant_757445145_v001 = 'd:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/variants/CPP/p03221/codenet_s757445145_v001.cpp'

with open(original_757445145, 'rb') as f:
    orig_content = f.read()
with open(variant_757445145_v001, 'rb') as f:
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
            o_show = o[:100] if len(o) > 100 else o
            v_show = v[:100] if len(v) > 100 else v
            print(f"  Orig: {repr(o_show)}")
            print(f"  Var:  {repr(v_show)}")