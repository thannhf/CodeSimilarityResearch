import os, hashlib

# Compare original and variant files for the three anomalies

# s551934034_v002 - original from pilot, variant from expansion batch1
original_551934034 = 'd:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_pilot/C/p00040/s551934034.c'
variant_551934034_v002 = 'd:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/variants/C/p00040/codenet_s551934034_v002.c'

with open(original_551934034, 'rb') as f:
    orig_content = f.read()
with open(variant_551934034_v002, 'rb') as f:
    var_content = f.read()

orig_text = orig_content.decode('utf-8')
var_text = var_content.decode('utf-8')

print(f"=== s551934034_v002 ===")
print(f"Original SHA: {hashlib.sha256(orig_content).hexdigest()}")
print(f"Variant SHA: {hashlib.sha256(var_content).hexdigest()}")
print(f"Original identical to variant: {orig_content == var_content}")
print(f"\nOriginal text:")
print(repr(orig_text))
print(f"\nVariant text:")
print(repr(var_text))

# Check differences
if orig_text != var_text:
    orig_lines = orig_text.split('\n')
    var_lines = var_text.split('\n')
    print(f"\nOriginal lines: {len(orig_lines)}, Variant lines: {len(var_lines)}")
    for i, (o, v) in enumerate(zip(orig_lines, var_lines)):
        if o != v:
            print(f"Line {i} differs:")
            print(f"  Orig: {repr(o)}")
            print(f"  Var:  {repr(v)}")