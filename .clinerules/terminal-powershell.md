You are executing commands in an existing Windows PowerShell terminal with an active Python virtual environment.

STRICT RULES:
1. Never wrap commands in `["..."]`.
2. Never use `powershell -Command` inside the current PowerShell terminal.
3. Never use CMD syntax such as `type nul`, `&&`, or `cmd /c`.
4. Use `New-Item` to create files.
5. Use `Set-Content` or direct editor operations to write files.
6. Run Python scripts using `python .\script.py`.
7. For multiline Python code, create or edit a .py file instead of nesting quotes.
8. Every command must be directly executable in the current PowerShell prompt.

If a command cannot follow these rules, do not execute it. Use the file editor instead.