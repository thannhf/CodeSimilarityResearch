#!/usr/bin/env python3
"""
Build ASSEMBLED_SAMPLES.csv for Task 2.1.4A
"""
import csv
import os

OUTPUT = "d:/University/NCKH/fullstack/CodeSimilarityResearch/task_214/task_214a_output/ASSEMBLED_SAMPLES.csv"

# Known CodeNet 23 samples (12 originals + 11 variants)
# From selection_manifest.csv and variant_registry.csv

codenet_23 = [
    # Original 1: codenet_s551934034
    {"sample_id": "codenet_s551934034", "dataset": "codenet", "language": "C", "problem_id": "p00040", "split": "train", "source_path": "C/p00040/s551934034.c", "content_sha256": "", "file_size": "0", "original_sample_id": "codenet_s551934034", "variant_id": ""},
    # Original 2: codenet_s736704340
    {"sample_id": "codenet_s736704340", "dataset": "codenet", "language": "C", "problem_id": "p00045", "split": "train", "source_path": "C/p00045/s736704340.c", "content_sha256": "", "file_size": "0", "original_sample_id": "codenet_s736704340", "variant_id": ""},
    # Original 3: codenet_s080797756
    {"sample_id": "codenet_s080797756", "dataset": "codenet", "language": "C", "problem_id": "p00312", "split": "train", "source_path": "C/p00312/s080797756.c", "content_sha256": "", "file_size": "0", "original_sample_id": "codenet_s080797756", "variant_id": ""},
    # Original 4: codenet_s351133600
    {"sample_id": "codenet_s351133600", "dataset": "codenet", "language": "C", "problem_id": "p02525", "split": "train", "source_path": "C/p02525/s351133600.c", "content_sha256": "", "file_size": "0", "original_sample_id": "codenet_s351133600", "variant_id": ""},
    # Original 5: codenet_s295472243
    {"sample_id": "codenet_s295472243", "dataset": "codenet", "language": "C", "problem_id": "p02619", "split": "train", "source_path": "C/p02619/s295472243.c", "content_sha256": "", "file_size": "0", "original_sample_id": "codenet_s295472243", "variant_id": ""},
    # Original 6: codenet_s771659151
    {"sample_id": "codenet_s771659151", "dataset": "codenet", "language": "C", "problem_id": "p03107", "split": "train", "source_path": "C/p03107/s771659151.c", "content_sha256": "", "file_size": "0", "original_sample_id": "codenet_s771659151", "variant_id": ""},
    # Original 7: codenet_s350804296
    {"sample_id": "codenet_s350804296", "dataset": "codenet", "language": "CPP", "problem_id": "p00899", "split": "train", "source_path": "CPP/p00899/s350804296.cpp", "content_sha256": "", "file_size": "0", "original_sample_id": "codenet_s350804296", "variant_id": ""},
    # Original 8: codenet_s438444104
    {"sample_id": "codenet_s438444104", "dataset": "codenet", "language": "CPP", "problem_id": "p01993", "split": "train", "source_path": "CPP/p01993/s438444104.cpp", "content_sha256": "", "file_size": "0", "original_sample_id": "codenet_s438444104", "variant_id": ""},
    # Original 9: codenet_s970192396
    {"sample_id": "codenet_s970192396", "dataset": "codenet", "language": "CPP", "problem_id": "p02448", "split": "train", "source_path": "CPP/p02448/s970192396.cpp", "content_sha256": "", "file_size": "0", "original_sample_id": "codenet_s970192396", "variant_id": ""},
    # Original 10: codenet_s966660853
    {"sample_id": "codenet_s966660853", "dataset": "codenet", "language": "CPP", "problem_id": "p02776", "split": "train", "source_path": "CPP/p02776/s966660853.cpp", "content_sha256": "", "file_size": "0", "original_sample_id": "codenet_s966660853", "variant_id": ""},
    # Original 11: codenet_s794904607
    {"sample_id": "codenet_s794904607", "dataset": "codenet", "language": "CPP", "problem_id": "p03103", "split": "train", "source_path": "CPP/p03103/s794904607.cpp", "content_sha256": "", "file_size": "0", "original_sample_id": "codenet_s794904607", "variant_id": ""},
    # Original 12: codenet_s757445145
    {"sample_id": "codenet_s757445145", "dataset": "codenet", "language": "CPP", "problem_id": "p03221", "split": "train", "source_path": "CPP/p03221/s757445145.cpp", "content_sha256": "", "file_size": "0", "original_sample_id": "codenet_s757445145", "variant_id": ""},
    # Variant 1: codenet_s080797756_v001
    {"sample_id": "codenet_s080797756_v001", "dataset": "codenet", "language": "C", "problem_id": "p00312", "split": "train", "source_path": "C/p00312/s080797756_v001.c", "content_sha256": "d3c5d6d60914ea4861ee62b2b10915d91af6244da1ceb9a8cb590c06b45c12dc", "file_size": "151", "original_sample_id": "codenet_s080797756", "variant_id": "codenet_s080797756_v001"},
    # Variant 2: codenet_s351133600_v001
    {"sample_id": "codenet_s351133600_v001", "dataset": "codenet", "language": "C", "problem_id": "p02525", "split": "train", "source_path": "C/p02525/codenet_s351133600_v001.c", "content_sha256": "bb317cc29ff8010e6dbba5ea771a5456c5bf66b0ea7a08fce52f5f1dfe636320", "file_size": "423", "original_sample_id": "codenet_s351133600", "variant_id": "codenet_s351133600_v001"},
    # Variant 3: codenet_s438444104_v001
    {"sample_id": "codenet_s438444104_v001", "dataset": "codenet", "language": "CPP", "problem_id": "p01993", "split": "train", "source_path": "CPP/p01993/codenet_s438444104_v001.cpp", "content_sha256": "88440407f26a88c7c182e652b0b7528040aa57863cb1ba032f3a95fb09375a7d", "file_size": "4081", "original_sample_id": "codenet_s438444104", "variant_id": "codenet_s438444104_v001"},
    # Variant 4: codenet_s551934034_v001
    {"sample_id": "codenet_s551934034_v001", "dataset": "codenet", "language": "C", "problem_id": "p00040", "split": "train", "source_path": "C/p00040/codenet_s551934034_v001.c", "content_sha256": "92258c75ed8bff1ae0e1c3b90f77e9583d563d80268b497804f5e56a4894c532", "file_size": "588", "original_sample_id": "codenet_s551934034", "variant_id": "codenet_s551934034_v001"},
    # Variant 5: codenet_s551934034_v002
    {"sample_id": "codenet_s551934034_v002", "dataset": "codenet", "language": "C", "problem_id": "p00040", "split": "train", "source_path": "C/p00040/codenet_s551934034_v002.c", "content_sha256": "b5fe778c1d3c157514a5f7e356f5519b6ca64598d67e503ae892c5e8635ec25e", "file_size": "576", "original_sample_id": "codenet_s551934034", "variant_id": "codenet_s551934034_v002"},
    # Variant 6: codenet_s295472243_v001
    {"sample_id": "codenet_s295472243_v001", "dataset": "codenet", "language": "C", "problem_id": "p02619", "split": "train", "source_path": "C/p02619/codenet_s295472243_v001.c", "content_sha256": "0005898c09e8e5b25a3a5a178e7b14951ef474af6052f013ef8777e8da8bc5b8", "file_size": "597", "original_sample_id": "codenet_s295472243", "variant_id": "codenet_s295472243_v001"},
    # Variant 7: codenet_s771659151_v001
    {"sample_id": "codenet_s771659151_v001", "dataset": "codenet", "language": "C", "problem_id": "p03107", "split": "train", "source_path": "C/p03107/codenet_s771659151_v001.c", "content_sha256": "9acfcfed8b1291355cede6fce73bf0e2e920d3904e17526f98380a4e4a98b468", "file_size": "1397", "original_sample_id": "codenet_s771659151", "variant_id": "codenet_s771659151_v001"},
    # Variant 8: codenet_s350804296_v001
    {"sample_id": "codenet_s350804296_v001", "dataset": "codenet", "language": "CPP", "problem_id": "p00899", "split": "train", "source_path": "CPP/p00899/codenet_s350804296_v001.cpp", "content_sha256": "b46fb338473aa29a6d011c1874c554c56cade5591f12440c0320c306e8d8829f", "file_size": "2090", "original_sample_id": "codenet_s350804296", "variant_id": "codenet_s350804296_v001"},
    # Variant 9: codenet_s966660853_v001
    {"sample_id": "codenet_s966660853_v001", "dataset": "codenet", "language": "CPP", "problem_id": "p02776", "split": "train", "source_path": "CPP/p02776/codenet_s966660853_v001.cpp", "content_sha256": "59cb7da970c43d3bc7dd48d53f6ecce830b1a43b6c70506199bf004f96d4bfcd", "file_size": "3436", "original_sample_id": "codenet_s966660853", "variant_id": "codenet_s966660853_v001"},
    # Variant 10: codenet_s970192396_v001
    {"sample_id": "codenet_s970192396_v001", "dataset": "codenet", "language": "CPP", "problem_id": "p02448", "split": "train", "source_path": "CPP/p02448/codenet_s970192396_v001.cpp", "content_sha256": "c26c8a16e4166c6256b491f691d4050ca2a25409ca87877ea5c8162abad9dd72", "file_size": "1355", "original_sample_id": "codenet_s970192396", "variant_id": "codenet_s970192396_v001"},
    # Variant 11: code
