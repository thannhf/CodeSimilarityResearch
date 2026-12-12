import os
import json

base = "d:/University/NCKH/fullstack/CodeSimilarityResearch"

# List task_214/task_214e_output
p = os.path.join(base, "task_214/task_214e_output")
print("task_214/task_214e_output contents:")
if os.path.exists(p):
    for f in sorted(os.listdir(p)):
        print(f"  {f}")
else:
    print("  [DIRECTORY NOT FOUND]")

# List task_215/task_215a_output
p2 = os.path.join(base, "task_215/task_215a_output")
print("\ntask_215/task_215a_output contents:")
if os.path.exists(p2):
    for f in sorted(os.listdir(p2)):
        print(f"  {f}")
else:
    print("  [DIRECTORY NOT FOUND]")

# Check for research-snapshot files
print("\nSnapshot version checks:")
for root, dirs, files in os.walk(base):
    for f in files:
        if "snapshot" in f.lower() or "frozen" in f.lower():
            print(f"  Found: {os.path.join(root, f)}")

# Check git commit
print("\nGit info:")
os.chdir(base)
os.system("git log -1 --format=%H 2>/dev/null || echo 'No git info'")
os.system("git branch --show-current 2>/dev/null || echo 'No git branch'")
os.system("git status --short 2>/dev/null || echo 'No git status'")