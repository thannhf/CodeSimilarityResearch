import hashlib
import json
import os
import subprocess
import tempfile
import csv
from pathlib import Path
import shutil

from src.transformations.whitespace import WhitespaceTransformation

SEED = 42
MAX_VARIANTS_PER_ORIGINAL = 2
MAX_ATTEMPTS_PER_VARIANT = 5
OUTPUT_DIR = Path("task_213/task_213c_output")

CODENET_ORIGINALS = [
    {"sample_id": "codenet_s551934034", "problem_id": "p00040", "language": "C", "split": "train"},
    {"sample_id": "codenet_s736704340", "problem_id": "p00045", "language": "C", "split": "train"},
    {"sample_id": "codenet_s080797756", "problem_id": "p00312", "language": "C", "split": "train"},
    {"sample_id": "codenet_s351133600", "problem_id": "p02525", "language": "C", "split": "train"},
    {"sample_id": "codenet_s295472243", "problem_id": "p02619", "language": "C", "split": "train"},
    {"sample_id": "codenet_s771659151", "problem_id": "p03107", "language": "C", "split": "train"},
    {"sample_id": "codenet_s350804296", "problem_id": "p00899", "language": "CPP", "split": "train"},
    {"sample_id": "codenet_s438444104", "problem_id": "p01993", "language": "CPP", "split": "train"},
    {"sample_id": "codenet_s970192396", "problem_id": "p02448", "language": "CPP", "split": "train"},
    {"sample_id": "codenet_s966660853", "problem_id": "p02776", "language": "CPP", "split": "train"},
    {"sample_id": "codenet_s794904607", "problem_id": "p03103", "language": "CPP", "split": "train"},
    {"sample_id": "codenet_s757445145", "problem_id": "p03221", "language": "CPP", "split": "train"},
]

TRANSFORMATION_CLASSES = [
    WhitespaceTransformation(),
    FormattingTransformation(),
    CommentsTransformation(),
]
from src.transformations.formatting import FormattingTransformation
from src.transformations.comments import CommentsTransformation