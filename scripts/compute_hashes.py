import hashlib
import os

output_dir = os.path.join(os.getcwd(), "task_214/task_214b_output")
files = sorted(os.listdir(output_dir))

print("SHA256 Hashes for task_214/task_214b_output/")
print("=" * 80)
for f in files:
    filepath = os.path.join(output_dir, f)
    with open(filepath, "rb") as fh:
        h = hashlib.sha256(fh.read()).hexdigest()
    size = os.path.getsize(filepath)
    print(f"{h}  {size}  {f}")

print()
print("Also computing for task_214/task_214a_output/")
print("=" * 80)
aoutput_dir = os.path.join(os.getcwd(), "task_214/task_214a_output")
afiles = sorted(os.listdir(aoutput_dir))
for f in afiles:
    filepath = os.path.join(aoutput_dir, f)
    with open(filepath, "rb") as fh:
        h = hashlib.sha256(fh.read()).hexdigest()
    size = os.path.getsize(filepath)
    print(f"{h}  {size}  {f}")
