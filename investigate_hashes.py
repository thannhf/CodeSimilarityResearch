import hashlib
import os

source_files = {
    "s551934034": r"d:\University\NCKH\fullstack\CodeSimilarityResearch\data\processed\codenet_pilot\C\p00040\s551934034.c",
    "s080797756": r"d:\University\NCKH\fullstack\CodeSimilarityResearch\data\processed\codenet_pilot\C\p00312\s080797756.c",
    "s351133600": r"d:\University\NCKH\fullstack\CodeSimilarityResearch\data\processed\codenet_pilot\C\p02525\s351133600.c",
    "s438444104": r"d:\University\NCKH\fullstack\CodeSimilarityResearch\data\processed\codenet_pilot\CPP\p01993\s438444104.cpp",
    "s295472243": r"d:\University\NCKH\fullstack\CodeSimilarityResearch\data\processed\codenet_pilot\C\p02619\s295472243.c",
    "s771659151": r"d:\University\NCKH\fullstack\CodeSimilarityResearch\data\processed\codenet_pilot\C\p03107\s771659151.c",
    "s350804296": r"d:\University\NCKH\fullstack\CodeSimilarityResearch\data\processed\codenet_pilot\CPP\p00899\s350804296.cpp",
    "s970192396": r"d:\University\NCKH\fullstack\CodeSimilarityResearch\data\processed\codenet_pilot\CPP\p02448\s970192396.cpp",
    "s966660853": r"d:\University\NCKH\fullstack\CodeSimilarityResearch\data\processed\codenet_pilot\CPP\p02776\s966660853.cpp",
    "s757445145": r"d:\University\NCKH\fullstack\CodeSimilarityResearch\data\processed\codenet_pilot\CPP\p03221\s757445145.cpp",
}

variant_files = {
    "s551934034_v001": r"d:\University\NCKH\fullstack\CodeSimilarityResearch\data\processed\codenet_pilot\C\p00040\codenet_s551934034_v001.c",
    "s551934034_v002": r"d:\University\NCKH\fullstack\CodeSimilarityResearch\data\processed\codenet_pilot\C\p00040\codenet_s551934034_v002.c",
    "s080797756_v001": r"d:\University\NCKH\fullstack\CodeSimilarityResearch\data\processed\codenet_pilot\C\p00312\codenet_s080797756_v001.c",
    "s351133600_v001": r"d:\University\NCKH\fullstack\CodeSimilarityResearch\data\processed\codenet_pilot\C\p02525\codenet_s351133600_v001.c",
    "s438444104_v001": r"d:\University\NCKH\fullstack\CodeSimilarityResearch\data\processed\codenet_pilot\CPP\p01993\codenet_s438444104_v001.cpp",
    "s295472243_v001": r"d:\University\NCKH\fullstack\CodeSimilarityResearch\data\processed\codenet_pilot\C\p02619\codenet_s295472243_v001.c",
    "s771659151_v001": r"d:\University\NCKH\fullstack\CodeSimilarityResearch\data\processed\codenet_pilot\C\p03107\codenet_s771659151_v001.c",
    "s350804296_v001": r"d:\University\NCKH\fullstack\CodeSimilarityResearch\data\processed\codenet_pilot\CPP\p00899\codenet_s350804296_v001.cpp",
    "s970192396_v001": r"d:\University\NCKH\fullstack\CodeSimilarityResearch\data\processed\codenet_pilot\CPP\p02448\codenet_s970192396_v001.cpp",
    "s966660853_v001": r"d:\University\NCKH\fullstack\CodeSimilarityResearch\data\processed\codenet_pilot\CPP\p02776\codenet_s966660853_v001.c",
    "s757445145_v001": r"d:\University\NCKH\fullstack\CodeSimilarityResearch\data\processed\codenet_pilot\CPP\p03221\codenet_s757445145_v001.cpp",
}

LINEAGE_SOURCE_HASHES = {
    "s551934034": "92258c75ed8bff1ae0e1c3b90f77e9583d563d80268b497804f5e56a4894c532",
    "s080797756": "d3c5d6d60914ea4861ee62b2b10915d91af6244da1ceb9a8cb590c06b45c12dc",
    "s351133600": "bb317cc29ff8010e6dbba5ea771a5456c5bf66b0ea7a08fce52f5f1dfe636320",
    "s438444104": "88440407f26a88c7c182e652b0b7528040aa57863cb1ba032f3a95fb09375a7d",
    "s295472243": "0005898c09e8e5b25a3a5a178e7b14951ef474af6052f013ef8777e8da8bc5b8",
    "s771659151": "9acfcfed8b1291355cede6fce73bf0e2e920d3904e17526f98380a4e4a98b468",
    "s350804296": "b46fb338473aa29a6d011c1874c554c56cade5591f12440c0320c306e8d8829f",
    "s970192396": "c26c8a16e4166c6256b491f691d4050ca2a25409ca87877ea5c8162abad9dd72",
    "s966660853": "59cb7da970c43d3bc7dd48d53f6ecce830b1a43b6c70506199bf004f96d4bfcd",
    "s757445145": "ed24cd02a19b629cf3bb7ff823060efdb28f3f1797d880eadaa47cfae1e33df3",
}

LINEAGE_VARIANT_HASHES = {
    "s551934034_v001": "92258c75ed8bff1ae0e1c3b90f77e9583d563d80268b497804f5e56a4894c532",
    "s551934034_v002": "b5fe778c1d3c157514a5f7e356f5519b6ca64598d67e503ae892c5e8635ec25e",
    "s080797756_v001": "d3c5d6d60914ea4861ee62b2b10915d91af6244da1ceb9a8cb590c06b45c12dc",
    "s351133600_v001": "bb317cc29ff8010e6dbba5ea771a5456c5bf66b0ea7a08fce52f5f1dfe636320",
    "s438444104_v001": "88440407f26a88c7c182e652b0b7528040aa57863cb1ba032f3a95fb09375a7d",
    "s295472243_v001": "0005898c09e8e5b25a3a5a178e7b14951ef474af6052f013ef8777e8da8bc5b8",
    "s771659151_v001": "9acfcfed8b1291355cede6fce73bf0e2e920d3904e17526f98380a4e4a98b468",
    "s350804296_v001": "b46fb338473aa29a6d011c1874c554c56cade5591f12440c0320c306e8d8829f",
    "s970192396_v001": "c26c8a16e4166c6256b491f691d4050ca2a25409ca87877ea5c8162abad9dd72",
    "s966660853_v001": "59cb7da970c43d3bc7dd48d53f6ecce830b1a43b6c70506199bf004f96d4bfcd",
    "s757445145_v001": "ed24cd02a19b629cf3bb7ff823060efdb28f3f1797d880eadaa47cfae1e33df3",
}