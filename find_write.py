content = open('d:/University/NCKH/fullstack/CodeSimilarityResearch/src/data/pilot_runner_codenet6.py').read()
idx = content.find('def write')
# Find all occurrences of 'def write'
import re
matches = list(re.finditer(r'def write\w*', content))
for m in matches:
    print(f"Line {content[:m.start()].count(chr(10))+1}: {content[m.start():m.end()]}")
    print(content[m.start():m.end()+200])
    print("---")