import subprocess
import os

base = "d:/University/NCKH/fullstack/CodeSimilarityResearch"
os.chdir(base)

result = subprocess.run(['git', 'log', '-1', '--format=%H'], capture_output=True, text=True)
print("Git commit:", result.stdout.strip())

result = subprocess.run(['git', 'branch', '--show-current'], capture_output=True, text=True)
print("Git branch:", result.stdout.strip())

result = subprocess.run(['git', 'status', '--short'], capture_output=True, text=True)
print("Git status:", result.stdout.strip())