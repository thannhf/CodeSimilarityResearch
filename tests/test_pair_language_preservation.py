import csv
import hashlib
from types import SimpleNamespace

from src.data.canonical_metadata import CANONICAL_SCHEMA_VERSION
from src.data.dataset_language_contract_validator import (
    DatasetLanguageContractValidator,
)
from src.data.final_dataset_exporter import FinalDatasetExporter
from src.data.final_dataset_validator import FinalDatasetValidator
from src.data.negative_pair_generator import NegativePairGenerator
from src.data.pair_candidate_partitioner import PairCandidatePartitioner
from src.data.pair_final_selector import PairFinalSelector
from src.data.pair_label_quota_planner import PairLabelQuota
from src.data.positive_pair_generator import PositivePairGenerator
from src.safety.safe_persistence import CollisionMode


def canonical_sample(
    sample_id,
    problem_id,
    source_id,
    language,
    source_text,
):
    return {
        "sample_id": sample_id,
        "problem_id": problem_id,
        "source_id": source_id,
        "original_sample_id": None,
        "language": language,
        "split": "train",
        "source_path": f"sources/{problem_id}/{sample_id}.cpp",
        "status": "success",
        "sha256": hashlib.sha256(source_text.encode("utf-8")).hexdigest(),
        "schema_version": CANONICAL_SCHEMA_VERSION,
        "source_text": source_text,
    }


def test_language_survives_generation_selection_validation_and_export(
    tmp_path,
):
    positive_original = SimpleNamespace(
        **canonical_sample(
            "c_original",
            "1",
            "c_lineage",
            "C",
            "int main(void) {}",
        )
    )
    positive_variant = SimpleNamespace(
        variant_id="c_variant",
        original_sample_id="c_original",
        problem_id="1",
        split="train",
        language="C",
        validation_status="PASS",
        transformation_type="whitespace",
        generation_seed=42,
    )
    positive_result = PositivePairGenerator().generate(
        [positive_original],
        [positive_variant],
    )

    negative_anchor = canonical_sample(
        "cpp_anchor",
        "2",
        "cpp_lineage_a",
        "CPP",
        "int main() { return 0; }",
    )
    negative_candidate = canonical_sample(
        "cpp_candidate",
        "3",
        "cpp_lineage_b",
        "CPP",
        "int main() { return 1; }",
    )
    negative_result = NegativePairGenerator(
        lambda _anchor, _candidate: True
    ).generate(
        negative_anchor,
        [negative_candidate],
        duplicate_groups={
            "cpp_anchor": None,
            "cpp_candidate": None,
        },
        seed=7,
    )
    generated_pairs = (
        *positive_result.pairs,
        *negative_result.pairs,
    )
    assert {pair.language for pair in generated_pairs} == {"C", "CPP"}

    partition = PairCandidatePartitioner().partition(generated_pairs)
    selected_pairs = PairFinalSelector().select(
        partition.train_pairs,
        PairLabelQuota(
            split="train",
            candidate_positive_count=1,
            candidate_negative_count=1,
            target_positive_count=1,
            target_negative_count=1,
        ),
    )
    assert {pair.language for pair in selected_pairs} == {"C", "CPP"}

    positive_original_metadata = {
        key: value
        for key, value in vars(positive_original).items()
        if key != "source_text"
    }
    positive_variant_metadata = {
        "sample_id": "c_variant",
        "problem_id": "1",
        "source_id": "c_lineage",
        "original_sample_id": "c_original",
        "language": "C",
        "split": "train",
        "source_path": "sources/1/c_variant.cpp",
        "status": "success",
        "sha256": hashlib.sha256(b"variant source").hexdigest(),
        "schema_version": CANONICAL_SCHEMA_VERSION,
    }
    report = FinalDatasetValidator().validate(
        selected_pairs,
        canonical_metadata=(
            positive_original_metadata,
            positive_variant_metadata,
            negative_anchor,
            negative_candidate,
        ),
    )
    assert report.status.value == "PASS"

    destination = tmp_path / "pairs.csv"
    FinalDatasetExporter.export_csv(
        selected_pairs,
        report,
        destination=destination,
        authorized_root=tmp_path,
        collision_mode=CollisionMode.FAIL_IF_EXISTS,
        config_fingerprint=report.config_fingerprint,
    )
    with destination.open("r", encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))

    language_by_pair_id = {
        row["pair_id"]: row["language"]
        for row in rows
    }
    assert language_by_pair_id == {
        pair.pair_id: pair.language
        for pair in selected_pairs
    }


def test_language_contract_rejects_mixed_endpoint_pair():
    pair = {
        "pair_id": "pair_1",
        "sample_a_id": "c_sample",
        "sample_b_id": "cpp_sample",
        "language": "C",
    }
    samples = {
        "c_sample": {"language": "C"},
        "cpp_sample": {"language": "CPP"},
    }

    result = DatasetLanguageContractValidator().validate_pair(pair, samples)

    assert "CONTRACT_CROSS_LANGUAGE_PAIR" in {
        issue.rule_id for issue in result.issues
    }
