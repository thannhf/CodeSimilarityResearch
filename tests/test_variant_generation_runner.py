
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from src.data.variant_generation_runner import (
    VariantGenerationRunner,
)


def make_sample(
    sample_id="sample001",
    problem_id="1",
    split="train",
):
    return SimpleNamespace(
        sample_id=sample_id,
        problem_id=problem_id,
        split=split,
        source_text="int main() { return 0; }",
        source_path="source/1/1001.txt",
    )


def make_result(written=2, registered=2, failed_count=None, results=None):
    if failed_count is None:
        failed_count = max(written - registered, 0)
    return SimpleNamespace(
        written_count=written,
        registered_count=registered,
        failed_count=failed_count,
        persistence_results=results or [],
    )


def test_runner_initialization():
    orchestrator = Mock()

    runner = VariantGenerationRunner(
        orchestrator=orchestrator,
        master_seed=42,
    )

    assert runner.master_seed == 42
    assert runner.orchestrator is orchestrator


def test_runner_rejects_non_integer_seed():
    with pytest.raises(ValueError, match="integer"):
        VariantGenerationRunner(
            orchestrator=Mock(),
            master_seed="42",
        )


def test_derive_sample_seed_is_deterministic():
    runner = VariantGenerationRunner(
        orchestrator=Mock(),
        master_seed=42,
    )

    seed_a = runner.derive_sample_seed("sample001")
    seed_b = runner.derive_sample_seed("sample001")

    assert seed_a == seed_b
    assert 0 <= seed_a <= 0xFFFFFFFF


def test_different_samples_have_different_derived_seeds():
    runner = VariantGenerationRunner(
        orchestrator=Mock(),
        master_seed=42,
    )

    assert runner.derive_sample_seed("sample001") != (
        runner.derive_sample_seed("sample002")
    )


def test_different_master_seeds_produce_different_seeds():
    runner_a = VariantGenerationRunner(
        orchestrator=Mock(),
        master_seed=42,
    )
    runner_b = VariantGenerationRunner(
        orchestrator=Mock(),
        master_seed=43,
    )

    assert runner_a.derive_sample_seed("sample001") != (
        runner_b.derive_sample_seed("sample001")
    )


def test_run_empty_samples():
    runner = VariantGenerationRunner(
        orchestrator=Mock(),
        master_seed=42,
    )

    result = runner.run([])

    assert result.samples_processed == 0
    assert result.samples_succeeded == 0
    assert result.samples_failed == 0
    assert result.samples_partial == 0
    assert result.success_rate == 0.0
    assert result.status == "SUCCESS"


def test_run_single_sample_success():
    orchestrator = Mock()
    orchestrator.process_sample.return_value = make_result(
        written=2,
        registered=2,
    )

    runner = VariantGenerationRunner(
        orchestrator=orchestrator,
        master_seed=42,
    )

    sample = make_sample()
    result = runner.run([sample])

    assert result.samples_processed == 1
    assert result.samples_succeeded == 1
    assert result.samples_failed == 0
    assert result.samples_partial == 0
    assert result.variants_written == 2
    assert result.variants_registered == 2
    assert result.success_rate == 1.0
    assert result.status == "SUCCESS"

    orchestrator.process_sample.assert_called_once_with(
        sample_id=sample.sample_id,
        problem_id=sample.problem_id,
        split=sample.split,
        original_source=sample.source_text,
        original_source_path=sample.source_path,
        seed=runner.derive_sample_seed(sample.sample_id),
    )


def test_runner_isolates_sample_failure():
    orchestrator = Mock()
    orchestrator.process_sample.side_effect = [
        RuntimeError("sample failure"),
        make_result(written=1, registered=1),
    ]

    runner = VariantGenerationRunner(
        orchestrator=orchestrator,
        master_seed=42,
    )

    result = runner.run(
        [
            make_sample("sample001"),
            make_sample("sample002"),
        ]
    )

    assert result.samples_processed == 2
    assert result.samples_succeeded == 1
    assert result.samples_failed == 1
    assert result.variants_written == 1
    assert result.variants_registered == 1
    assert result.status == "PARTIAL"
    assert result.success_rate == 0.5

    assert len(result.errors) == 1
    assert result.errors[0].sample_id == "sample001"
    assert result.errors[0].error_type == "RuntimeError"
    assert result.errors[0].message == "sample failure"


def test_runner_all_samples_failed():
    orchestrator = Mock()
    orchestrator.process_sample.side_effect = RuntimeError(
        "failure"
    )

    runner = VariantGenerationRunner(
        orchestrator=orchestrator,
        master_seed=42,
    )

    result = runner.run(
        [
            make_sample("sample001"),
            make_sample("sample002"),
        ]
    )

    assert result.samples_processed == 2
    assert result.samples_succeeded == 0
    assert result.samples_failed == 2
    assert result.status == "FAILED"
    assert result.success_rate == 0.0
    assert len(result.errors) == 2


def test_runner_preserves_partial_variant_persistence():
    failure_details = SimpleNamespace(
        error_type="OSError",
        stage=SimpleNamespace(value="registry"),
        transaction_id="txn-1",
        artifact_path="variants/1/sample001_v002.txt",
        message="Registry write failed",
        cause=None,
    )
    failed_variant = SimpleNamespace(
        variant_id="sample001_v002",
        success=False,
        error="OSError: Registry write failed",
        error_details=failure_details,
    )
    successful_variant = SimpleNamespace(
        variant_id="sample001_v001",
        success=True,
        error=None,
        error_details=None,
    )
    orchestrator = Mock()
    orchestrator.process_sample.return_value = make_result(
        written=2,
        registered=1,
        failed_count=1,
        results=[successful_variant, failed_variant],
    )

    runner = VariantGenerationRunner(
        orchestrator=orchestrator,
        master_seed=42,
    )

    result = runner.run([make_sample()])

    assert result.samples_succeeded == 0
    assert result.samples_partial == 1
    assert result.samples_failed == 0
    assert result.variants_written == 2
    assert result.variants_registered == 1
    assert result.status == "PARTIAL"
    assert result.errors[0].persistence_failures == (failed_variant,)
    assert result.errors[0].error_type == "OSError"
    assert "sample001_v002" in result.errors[0].message
    assert len(result.persistence_failures) == 1
    assert result.persistence_failures[0].sample_id == "sample001"
    assert result.persistence_failures[0].persistence_result is failed_variant


def test_runner_counts_total_variant_failures_as_failed_sample():
    failed_results = [
        SimpleNamespace(
            variant_id=f"sample001_v00{index}",
            success=False,
            error=f"write failed {index}",
            error_details=None,
        )
        for index in (1, 2)
    ]
    orchestrator = Mock()
    orchestrator.process_sample.return_value = make_result(
        written=1,
        registered=0,
        failed_count=2,
        results=failed_results,
    )

    result = VariantGenerationRunner(orchestrator=orchestrator).run(
        [make_sample()]
    )

    assert result.samples_succeeded == 0
    assert result.samples_partial == 0
    assert result.samples_failed == 1
    assert result.variants_written == 1
    assert result.variants_registered == 0
    assert result.status == "FAILED"
    assert result.errors[0].persistence_failures == tuple(failed_results)


def test_runner_counts_unknown_persistence_as_failure():
    unknown_details = SimpleNamespace(
        error_type="RuntimeError",
        stage=SimpleNamespace(value="reconciliation"),
        transaction_id="txn-unknown",
        artifact_path="variants/1/sample001_v001.txt",
        message="Artifact outcome is unknown.",
        cause=None,
    )
    unknown_variant = SimpleNamespace(
        variant_id="sample001_v001",
        success=False,
        error="RuntimeError: Artifact outcome is unknown.",
        error_details=unknown_details,
        state="UNKNOWN",
        written=True,
        registered=True,
    )
    orchestrator = Mock()
    orchestrator.process_sample.return_value = make_result(
        written=1,
        registered=1,
        failed_count=1,
        results=[unknown_variant],
    )

    result = VariantGenerationRunner(orchestrator=orchestrator).run(
        [make_sample()]
    )

    assert result.samples_succeeded == 0
    assert result.samples_partial == 0
    assert result.samples_failed == 1
    assert result.variants_written == 1
    assert result.variants_registered == 1
    assert result.status == "FAILED"
    assert result.errors[0].persistence_failures[0].state == "UNKNOWN"
    assert result.persistence_failures[0].persistence_result is unknown_variant


def test_runner_treats_unexpected_exception_as_failed_sample():
    orchestrator = Mock()
    orchestrator.process_sample.side_effect = RuntimeError(
        "unexpected orchestration failure"
    )

    result = VariantGenerationRunner(orchestrator=orchestrator).run(
        [make_sample()]
    )

    assert result.samples_processed == 1
    assert result.samples_succeeded == 0
    assert result.samples_failed == 1
    assert result.samples_partial == 0
    assert result.success_rate == 0.0
    assert result.status == "FAILED"
    assert result.errors[0].error_type == "RuntimeError"
    assert result.errors[0].message == "unexpected orchestration failure"
