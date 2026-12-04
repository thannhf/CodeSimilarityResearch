import sys
import hashlib
from pathlib import Path

sys.path.insert(0, '.')

from src.transformations import (
    CommentsTransformation,
    FormattingTransformation,
    WhitespaceTransformation,
)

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

transformations = [
    WhitespaceTransformation(),
    FormattingTransformation(),
    CommentsTransformation(),
]

for sid, (path_str, lang) in originals.items():
    source = Path(path_str).read_text(encoding='utf-8')
    print(f'\n=== {sid} ({lang}) ===')
    print(f'  Source size: {len(source.encode("utf-8"))} bytes')
    print(f'  Source SHA-256: {hashlib.sha256(source.encode("utf-8")).hexdigest()}')
    
    for t in transformations:
        result = t.transform(source, seed=42)
        changed = result.changed
        transformed = result.transformed_text
        diff_size = len(transformed.encode("utf-8")) - len(source.encode("utf-8"))
        print(f'  {t.name}: changed={changed}, size_diff={diff_size}, sha256={hashlib.sha256(transformed.encode("utf-8")).hexdigest()[:16]}...')
        if changed:
            print(f'    Transformed preview: {repr(transformed[:200])}')
