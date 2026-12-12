# Task artifact layout

Generated task artifacts are grouped at the repository root by task number:

- `task_213/` contains the Task 2.1.3 outputs, recovery runs, and audit evidence.
- `task_214/` contains the Task 2.1.4 outputs.
- `task_215/` contains the Task 2.1.5 outputs.

The original directory names and contents are preserved inside each group. Scripts
and current documentation use the new paths. Existing generated reports and
integrity manifests are kept unchanged so their recorded evidence and hashes are
not altered; paths recorded inside them may reflect the layout at generation time.
