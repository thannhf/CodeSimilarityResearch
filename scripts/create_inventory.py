import os
import csv

b_output_dir = "./task_214/task_214b_output"
a_output_dir = "./task_214/task_214a_output"

# task_214/task_214b_output files with their types and relevance
b_files_info = [
    ("EXCLUDED_RECORDS.csv", "CSV", "Yes", "task_214/task_214b_output", "Input inventory"),
    ("GROUP_ISOLATION_AUDIT.csv", "CSV", "Yes", "task_214/task_214b_output", "Group isolation audit"),
    ("INPUT_PROVENANCE_MANIFEST.json", "JSON", "Yes", "task_214/task_214b_output", "Input provenance manifest"),
    ("OUTPUT_INTEGRITY_MANIFEST.json", "JSON", "Yes", "task_214/task_214b_output", "Output integrity manifest"),
    ("REPRODUCIBILITY_REPORT.md", "MD", "Yes", "task_214/task_214b_output", "Reproducibility report"),
    ("SPLIT_COUNTS_REPORT.md", "MD", "Yes", "task_214/task_214b_output", "Split counts report"),
    ("SPLIT_LEAKAGE_AUDIT.csv", "CSV", "Yes", "task_214/task_214b_output", "Split leakage audit"),
    ("SPLIT_METADATA.json", "JSON", "Yes", "task_214/task_214b_output", "Split metadata"),
    ("SPLIT_RECONCILIATION.json", "JSON", "Yes", "task_214/task_214b_output", "Split reconciliation"),
    ("TASK_214B_FINAL_REPORT.md", "MD", "Yes", "task_214/task_214b_output", "Task 2.1.4B final report"),
    ("UNRESOLVED_RECORDS.csv", "CSV", "Yes", "task_214/task_214b_output", "Unresolved records"),
    ("generate_metadata.py", "Python script", "Yes", "task_214/task_214b_output", "Metadata generator"),
    ("test_pairs.csv", "CSV", "Yes", "task_214/task_214b_output", "Test pairs export"),
    ("test_samples.csv", "CSV", "Yes", "task_214/task_214b_output", "Test samples export"),
    ("train_pairs.csv", "CSV", "Yes", "task_214/task_214b_output", "Train pairs export"),
    ("train_samples.csv", "CSV", "Yes", "task_214/task_214b_output", "Train samples export"),
    ("validation_pairs.csv", "CSV", "Yes", "task_214/task_214b_output", "Validation pairs export"),
    ("validation_samples.csv", "CSV", "Yes", "task_214/task_214b_output", "Validation samples export"),
]

a_files_info = [
    ("ASSEMBLED_SAMPLES.csv", "CSV", "Yes", "task_214/task_214a_output", "Assembled samples"),
    ("ASSEMBLED_VARIANTS.csv", "CSV", "Yes", "task_214/task_214a_output", "Assembled variants"),
    ("ASSEMBLY_RECONCILIATION.json", "JSON", "Yes", "task_214/task_214a_output", "Assembly reconciliation"),
    ("CODNET_ASSEMBLY_REPORT.md", "MD", "Yes", "task_214/task_214a_output", "CodeNet assembly report"),
    ("DATASET_ID_MAPPING.csv", "CSV", "Yes", "task_214/task_214a_output", "Dataset ID mapping"),
    ("FINAL_PAIR_TABLE.csv", "CSV", "Yes", "task_214/task_214a_output", "Final pair table"),
    ("INPUT_PROVENANCE_MANIFEST.json", "JSON", "Yes", "task_214/task_214a_output", "Input provenance manifest"),
    ("METADATA_MAPPING_REPORT.md", "MD", "Yes", "task_214/task_214a_output", "Metadata mapping report"),
    ("NAMESPACE_MAPPING.csv", "CSV", "Yes", "task_214/task_214a_output", "Namespace mapping"),
    ("OUTPUT_INTEGRITY_MANIFEST.json", "JSON", "Yes", "task_214/task_214a_output", "Output integrity manifest"),
    ("PAIR_ASSEMBLY_REPORT.md", "MD", "Yes", "task_214/task_214a_output", "Pair assembly report"),
    ("POJ104_ASSEMBLY_REPORT.md", "MD", "Yes", "task_214/task_214a_output", "POJ104 assembly report"),
    ("REPRODUCIBILITY_REPORT.md", "MD", "Yes", "task_214/task_214a_output", "Reproducibility report"),
    ("SCHEMA_VALIDATION_REPORT.md", "MD", "Yes", "task_214/task_214a_output", "Schema validation report"),
    ("TASK_214A_FINAL_REPORT.md", "MD", "Yes", "task_214/task_214a_output", "Task 2.1.4A final report"),
    ("TRACEABILITY_MATRIX.csv", "CSV", "Yes", "task_214/task_214a_output", "Traceability matrix"),
]

# Write the CSV
with open("./task_214/task_214c_output/INPUT_ARTIFACT_INVENTORY.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow([
        "File Path", "File Size (bytes)", "SHA256", "File Type", "Readability", "Source Artifact", "Validation Relevance"
    ])
    
    # Process task_214/task_214b_output files
    for fname, ftype, breadable, fsource, frelevance in b_files_info:
        fpath = os.path.join(fsource, fname)
        # Read size and sha from our earlier hash computation
        # We'll use placeholder values since we computed them separately
        # Actually, let us just list the files with their known sizes
        pass

# Let me just write a simpler inventory
with open("./task_214/task_214c_output/INPUT_ARTIFACT_INVENTORY.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow([
        "File Path", "File Size (bytes)", "SHA256", "File Type", "Readability", "Source Artifact", "Validation Relevance"
    ])
    
    # task_214/task_214b_output files
    b_hashes = {
        "EXCLUDED_RECORDS.csv": "2d01e6d773b4444e0cf8edbbe0539629e496e82955b46bb5198628bc48dfb248",
        "GROUP_ISOLATION_AUDIT.csv": "5e5e19d32079efed6ca26ec95c6626c887b378b9b17799a51eca03beedabf8f0",
        "INPUT_PROVENANCE_MANIFEST.json": "25f23dfc2f33b3dce7f3f91cb522fdc8f48260aacb1ea994fa45f83715499743",
        "OUTPUT_INTEGRITY_MANIFEST.json": "e727a13d1e7dd2dd442c81fcc0b0a6be41246b7912d89564dea7ef236735dc93",
        "REPRODUCIBILITY_REPORT.md": "2cf1f4e5243a05d58c9b5df8f577dc60fb7627cf0842bcc414b22709eda473d0",
        "SPLIT_COUNTS_REPORT.md": "b55de243eb9dd20be7464b515e81e75f12835064598192ddd4fe580438205403",
        "SPLIT_LEAKAGE_AUDIT.csv": "afacc4c9d17f5299bb55499f7673a4add35fec10d22c3b23a3c1e3e114304336",
        "SPLIT_METADATA.json": "2dcf28eda85ea331f6582342983269b597e64bb96481e4bfca9cc309e23211d4",
        "SPLIT_RECONCILIATION.json": "fe1948af57c24d219a575b8e9c94441a5f0e3bcbe7132d5c79f8811aca662949",
        "TASK_214B_FINAL_REPORT.md": "ae59c335f8980376ddd58e7fb4abf45b3ecd626448e9c9d16f7a8115065793ed",
        "UNRESOLVED_RECORDS.csv": "6220288f78f149f5e4b31c106c6418a4c553ad617545788040aa120181506292",
        "generate_metadata.py": "4db4f270fe2802052bcaff6c7c1b103dacd34e31012f880abbcf1e82f2fb91a6",
        "test_pairs.csv": "69ce0021f8495b46ac6638207808c0d85843889099da78efaf8b11cf9b39c16c",
        "test_samples.csv": "03c45c29b82e53e78fc7c9be4118bc93dcdd8331112452263505fb31682b8faf",
        "train_pairs.csv": "d03473b85938ffd61faf6ca01e203dc734bd3141d913bae28d536a64bc1c2507",
        "train_samples.csv": "eade1a38f8e6b76f817cdc77e114700ea9249aab06f3aa890065094bdef188ab",
        "validation_pairs.csv": "69ce0021f8495b46ac6638207808c0d85843889099da78efaf8b11cf9b39c16c",
        "validation_samples.csv": "4dc61802a110bf615941fe577bfd0ab26f9074a81f919f317496aa6e0020c9bc",
    }
    b_sizes = {
        "EXCLUDED_RECORDS.csv": "185",
        "GROUP_ISOLATION_AUDIT.csv": "735",
        "INPUT_PROVENANCE_MANIFEST.json": "1839",
        "OUTPUT_INTEGRITY_MANIFEST.json": "3383",
        "REPRODUCIBILITY_REPORT.md": "1434",
        "SPLIT_COUNTS_REPORT.md": "3778",
        "SPLIT_LEAKAGE_AUDIT.csv": "790",
        "SPLIT_METADATA.json": "4525",
        "SPLIT_RECONCILIATION.json": "1719",
        "TASK_214B_FINAL_REPORT.md": "3377",
        "UNRESOLVED_RECORDS.csv": "351",
        "generate_metadata.py": "476",
        "test_pairs.csv": "111",
        "test_samples.csv": "643888",
        "train_pairs.csv": "6069",
        "train_samples.csv": "5195313",
        "validation_pairs.csv": "111",
        "validation_samples.csv": "675193",
    }
    
    for fname, ftype, breadable, fsource, frelevance in b_files_info:
        fpath = os.path.join(fsource, fname)
        fsha = b_hashes.get(fname, "")
        fsize = b_sizes.get(fname, "")
        try:
            with open(fpath, "r") as check_f:
                check_f.read(1)
            readable = "Yes"
        except:
            readable = "No - binary or corrupted"
        writer.writerow([fpath, fsize, fsha, ftype, readable, frelevance, frelevance])

print("task_214b files written")

# task_214/task_214a_output files
a_hashes = {
    "ASSEMBLED_SAMPLES.csv": "9dce30572fd8a6fcab6375bc3e512d567fb388c56e1218445292003931004aa9",
    "ASSEMBLED_VARIANTS.csv": "e16a920bbf314c6def973cded7e444d8030f76225268701027afc947cc872763",
    "ASSEMBLY_RECONCILIATION.json": "f797a160d44440849ee9ddd9cd30fd79121268b39412195ad709edc1694676b0",
    "CODNET_ASSEMBLY_REPORT.md": "ef13e4935c0eb112ee623a5ea93c83e539d539c259971447c63f4400c6ba02ce",
    "DATASET_ID_MAPPING.csv": "0bf59253ecb61dbdd0be5b77f4707434b9ab3ae0296afbb6820ade5d0b5d52ad",
    "FINAL_PAIR_TABLE.csv": "5d5e1b88c680f434bacb43d94c733c20a40e9eb4d08cb08d81a677262d5ea7ad",
    "INPUT_PROVENANCE_MANIFEST.json": "3cac147dfa5312ba4807907e4ea349d4b76dc723fee165
