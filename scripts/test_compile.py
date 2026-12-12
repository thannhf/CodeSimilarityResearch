import subprocess
import tempfile
from pathlib import Path

def compile_syntax(source_text, language):
    if language == "C":
        compiler = "gcc"
        standard = "c17"
        mode = "c"
        suffix = ".c"
    elif language == "CPP":
        compiler = "g++"
        standard = "c++17"
        mode = "c++"
        suffix = ".cpp"
    else:
        return {"status": "ERROR", "reason": "UNSUPPORTED_LANGUAGE"}
    
    try:
        with tempfile.TemporaryDirectory() as temp_dir:
            source_path = Path(temp_dir) / f"candidate{suffix}"
            source_path.write_text(source_text, encoding="utf-8", newline="")
            
            command = [compiler, f"-std={standard}", "-fsyntax-only", "-x", mode, str(source_path)]
            
            completed = subprocess.run(command, capture_output=True, text=True, timeout=10, check=False)
            
            if completed.returncode == 0:
                return {"status": "PASS", "compiler": compiler, "command": " ".join(command), "stdout": completed.stdout, "stderr": completed.stderr, "return_code": 0}
            else:
                return {"status": "FAIL", "compiler": compiler, "command": " ".join(command), "stdout": completed.stdout, "stderr": completed.stderr, "return_code": completed.returncode}
    except subprocess.TimeoutExpired:
        return {"status": "ERROR", "reason": "VALIDATION_TIMEOUT"}
    except OSError as exc:
        return {"status": "ERROR", "reason": f"COMPILER_EXECUTION_ERROR: {exc}"}

# Test compilation of originals
originals = {
    'codenet_s551934034': ('data/processed/codenet_pilot/C/p00040/s551934034.c', 'C'),
    'codenet_s736704340': ('data/processed/codenet_pilot/C/p00045/s736704340.c', 'C'),
    'codenet_s080797756': ('data/processed/codenet_pilot/C/p00312/s080797756.c', 'C'),
    'codenet_s351133600': ('data/processed/codenet_pilot/C/p02525/s351133600.c', 'C'),
    'codenet_s295472243': ('data/processed/codenet_pilot/C/p02619/s295472243.c', 'C'),
    'codenet_s771659151': ('data/processed/codenet_pilot/C/p03107/s771659151.c', 'C'),
    'codenet_s350804296': ('data/processed/codenet_pilot/CPP/p00899/s350804296.cpp', 'CPP'),
    'codenet_s438444104': ('data/processed/codenet_pilot/CPP/p01993/s438444104.cpp', 'CPP'),
    'codenet_s970192396': ('data/processed/codenet_pilot/CPP/p02448/s970192396.cpp', 'CPP'),
    'codenet_s966660853': ('data/processed/codenet_pilot/CPP/p02776/s966660853.cpp', 'CPP'),
    'codenet_s794904607': ('data/processed/codenet_pilot/CPP/p03103/s794904607.cpp', 'CPP'),
    'codenet_s757445145': ('data/processed/codenet_pilot/CPP/p03221/s757445145.cpp', 'CPP'),
}

for sid, (path_str, lang) in originals.items():
    source = Path(path_str).read_text(encoding='utf-8')
    result = compile_syntax(source, lang)
    print(f'{sid} ({lang}): original compile={result["status"]}', end="")
    if result["status"] == "FAIL":
        print(f', stderr={result.get("stderr", "")[:200]}')
    else:
        print()
