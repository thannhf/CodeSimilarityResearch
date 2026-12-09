import hashlib
import json
import os
from pathlib import Path
from unittest.mock import Mock

from src.data.variant_pipeline_orchestrator import (
    VariantPipelineOrchestrator,
    VariantPersistenceResult,
    VariantPersistenceStage,
    VariantPersistenceState,
    VariantReconciliationError,
)
from src.data.variant_registry import (
    DuplicateVariantError,
    VariantRegistryHashError,
)


def test_persistence_result_success():
    result = VariantPersistenceResult(
        variant_id="sample_v001",
        written=True,
        registered=True,
    )

    assert result.success is True


def test_persistence_result_written_but_not_registered():
    result = VariantPersistenceResult(
        variant_id="sample_v001",
        written=True,
        registered=False,
        error="Registry error",
    )

    assert result.success is False
    assert result.written is True
    assert result.registered is False


def test_persistence_result_failed_write():
    result = VariantPersistenceResult(
        variant_id="sample_v001",
        written=False,
        registered=False,
        error="Write error",
    )

    assert result.success is False
    assert result.written is False
    assert result.state is VariantPersistenceState.FAILED


def test_orchestrator_calls_generator_and_report():
    generator = Mock()
    generation_result = Mock()
    generation_result.accepted_variants = []
    generator.generate.return_value = generation_result

    writer = Mock()
    registry = Mock()
    report = Mock()

    orchestrator = VariantPipelineOrchestrator(
        generator=generator,
        writer=writer,
        registry=registry,
        report=report,
        validator_version="v1",
    )

    result = orchestrator.process_sample(
        sample_id="sample001",
        problem_id="100",
        split="train",
        original_source="print(1);",
        original_source_path=Path("originals/sample001.cpp"),
        seed=42,
    )

    generator.generate.assert_called_once_with(
        original_sample_id="sample001",
        original_source="print(1);",
        seed=42,
    )

    report.add_result.assert_called_once_with(
        generation_result,
        split="train",
    )

    assert result.generation_result is generation_result
    assert result.persistence_results == []
    writer.write_variant.assert_not_called()
    registry.register.assert_not_called()


def test_orchestrator_rejects_empty_validator_version():
    try:
        VariantPipelineOrchestrator(
            generator=Mock(),
            writer=Mock(),
            registry=Mock(),
            report=Mock(),
            validator_version="",
        )
    except ValueError as exc:
        assert "validator_version" in str(exc)
    else:
        raise AssertionError("Expected ValueError")
def test_persisted_registry_record_preserves_validator_version(tmp_path):
    from src.transformations.variant_generator import GeneratedVariant

    generated_path = tmp_path / "variant.cpp"
    generated_path.write_text("int main() { return 0; }", encoding="utf-8")

    generator = Mock()
    variant = GeneratedVariant(
        variant_id="sample001_v001",
        original_sample_id="sample001",
        variant_index=1,
        transformation_type="whitespace",
        generation_seed=42,
        source_text="int main(){return 0;}",
        transformed_text="int main() { return 0; }",
    )

    generation_result = Mock()
    generation_result.accepted_variants = [variant]
    generator.generate.return_value = generation_result

    writer = Mock()
    writer.write_variant.return_value = generated_path
    writer.variants_root = tmp_path
    writer.build_path.return_value = generated_path

    registry = Mock()
    registry.compute_sha256.return_value = hashlib.sha256(
        generated_path.read_bytes()
    ).hexdigest()
    registry.read_all.return_value = []
    registry.utc_now_iso.return_value = "2026-01-01T00:00:00Z"

    report = Mock()

    orchestrator = VariantPipelineOrchestrator(
        generator=generator,
        writer=writer,
        registry=registry,
        report=report,
        validator_version="V1+V2+V3_BASELINE_AWARE",
    )

    result = orchestrator.process_sample(
        sample_id="sample001",
        problem_id="100",
        split="train",
        original_source="int main(){return 0;}",
        original_source_path=tmp_path / "original.cpp",
        seed=42,
    )

    assert result.persistence_results[0].success is True

    record = registry.register.call_args.args[0]
    assert record.validator_version == "V1+V2+V3_BASELINE_AWARE"
    assert record.validation_status == "PASS"
    assert record.source_hash == hashlib.sha256(
        generated_path.read_bytes()
    ).hexdigest()


def _process_single_variant(
    tmp_path,
    *,
    write_error=None,
    write_after_error=False,
    hash_error=None,
    hash_value=None,
    registry_error=None,
    persist_before_registry_error=False,
    conflicting_registry_row=False,
    return_context=False,
):
    from src.transformations.variant_generator import GeneratedVariant

    variant = GeneratedVariant(
        variant_id="sample001_v001",
        original_sample_id="sample001",
        variant_index=1,
        transformation_type="whitespace",
        generation_seed=42,
        source_text="int main(){return 0;}",
        transformed_text="int main() { return 0; }",
    )
    generation_result = Mock()
    generation_result.accepted_variants = [variant]

    generator = Mock()
    generator.generate.return_value = generation_result

    artifact_path = tmp_path / "variant.cpp"

    writer = Mock()
    writer.write_variant.return_value = artifact_path
    writer.variants_root = tmp_path
    writer.build_path.return_value = artifact_path
    if write_error is not None:
        if write_after_error:
            def write_then_fail(*args, **kwargs):
                artifact_path.write_text(
                    variant.transformed_text,
                    encoding="utf-8",
                )
                raise write_error

            writer.write_variant.side_effect = write_then_fail
        else:
            writer.write_variant.side_effect = write_error
    else:
        artifact_path.write_text(variant.transformed_text, encoding="utf-8")

    registry = Mock()
    registry.read_all.return_value = []
    registry_rows = []
    registry.read_all.side_effect = lambda: list(registry_rows)
    registry.compute_sha256.return_value = hashlib.sha256(
        variant.transformed_text.encode("utf-8")
    ).hexdigest()
    if hash_value is not None:
        registry.compute_sha256.return_value = hash_value
    registry.utc_now_iso.return_value = "2026-01-01T00:00:00Z"

    def row_for(record):
        return {
            column: str(getattr(record, column))
            for column in (
                "variant_id",
                "original_sample_id",
                "problem_id",
                "split",
                "variant_index",
                "transformation_type",
                "generation_seed",
                "validator_version",
                "validation_status",
                "source_path",
                "original_source_path",
                "source_hash",
                "created_at",
            )
        }

    def register_success(record):
        registry_rows.append(row_for(record))

    def register_record(record):
        if registry_error is not None:
            if persist_before_registry_error:
                row = row_for(record)
                if conflicting_registry_row:
                    row["source_path"] = str(tmp_path / "conflicting.txt")
                registry_rows.append(row)
            raise registry_error
        register_success(record)

    registry.register.side_effect = register_record
    if hash_error is not None:
        registry.compute_sha256.side_effect = hash_error

    orchestrator = VariantPipelineOrchestrator(
        generator=generator,
        writer=writer,
        registry=registry,
        report=Mock(),
        validator_version="v1",
    )

    result = orchestrator.process_sample(
        sample_id="sample001",
        problem_id="100",
        split="train",
        original_source="int main(){return 0;}",
        original_source_path=tmp_path / "original.cpp",
        seed=42,
    )

    if return_context:
        return (
            result.persistence_results[0],
            orchestrator,
            registry,
            registry_rows,
            register_success,
        )
    return result.persistence_results[0]


def test_write_failure_records_structured_error_and_cause(tmp_path):
    root_cause = OSError("disk unavailable")
    write_error = RuntimeError("writer failed")
    write_error.__cause__ = root_cause

    result = _process_single_variant(
        tmp_path,
        write_error=write_error,
    )

    assert result.success is False
    assert result.written is False
    assert result.transaction_id
    assert result.error == "RuntimeError: writer failed"
    assert result.error_details.error_type == "RuntimeError"
    assert result.error_details.stage is VariantPersistenceStage.WRITE
    assert result.error_details.transaction_id == result.transaction_id
    assert result.error_details.artifact_path == str(
        (tmp_path / "variant.cpp").resolve()
    )
    assert result.error_details.original_exception is write_error
    assert result.error_details.cause is root_cause
    journal_path = tmp_path / (
        f".variant-transaction-{result.transaction_id}.json"
    )
    assert json.loads(journal_path.read_text(encoding="utf-8"))["state"] == (
        VariantPersistenceState.FAILED.value
    )


def test_hash_failure_records_artifact_and_original_exception(tmp_path):
    hash_error = PermissionError("cannot read variant")

    result = _process_single_variant(
        tmp_path,
        hash_error=hash_error,
    )

    assert result.success is False
    assert result.written is True
    assert result.state is VariantPersistenceState.WRITTEN
    assert result.error_details.error_type == "PermissionError"
    assert result.error_details.stage is (
        VariantPersistenceStage.HASH_VERIFICATION
    )
    assert result.error_details.transaction_id == result.transaction_id
    assert result.error_details.artifact_path == str(
        (tmp_path / "variant.cpp").resolve()
    )
    assert result.error_details.original_exception is hash_error


def test_registry_failure_has_distinct_stage_and_transaction_context(
    tmp_path,
):
    registry_error = LookupError("registry rejected variant")

    result, _, registry, registry_rows, _ = _process_single_variant(
        tmp_path,
        registry_error=registry_error,
        return_context=True,
    )

    assert result.success is False
    assert result.written is True
    assert result.state is VariantPersistenceState.WRITTEN
    assert result.error_details.error_type == "LookupError"
    assert result.error_details.stage is VariantPersistenceStage.REGISTRY
    assert result.error_details.transaction_id == result.transaction_id
    assert result.error_details.artifact_path == str(
        (tmp_path / "variant.cpp").resolve()
    )
    assert result.error_details.original_exception is registry_error
    assert Path(result.source_path).is_file()
    assert registry_rows == []
    journal_path = tmp_path / (
        f".variant-transaction-{result.transaction_id}.json"
    )
    assert json.loads(journal_path.read_text(encoding="utf-8"))["state"] == (
        VariantPersistenceState.WRITTEN.value
    )


def test_invalid_sha256_digest_is_classified_as_hash_failure(tmp_path):
    result = _process_single_variant(
        tmp_path,
        hash_value="not-a-digest",
    )
    assert result.success is False
    assert result.error_details.error_type == "ValueError"
    assert result.error_details.stage is (
        VariantPersistenceStage.HASH_VERIFICATION
    )


def test_registry_source_hash_mismatch_is_classified_as_hash_failure(
    tmp_path,
):
    hash_error = VariantRegistryHashError(
        "source_hash does not match variant source file."
    )

    result = _process_single_variant(
        tmp_path,
        registry_error=hash_error,
    )

    assert result.error_details.error_type == "VariantRegistryHashError"
    assert result.error_details.stage is (
        VariantPersistenceStage.HASH_VERIFICATION
    )
    assert result.error_details.original_exception is hash_error


def test_interrupted_registration_is_verified_before_success(tmp_path):
    registration_error = OSError("registry response interrupted")
    result = _process_single_variant(
        tmp_path,
        registry_error=registration_error,
        persist_before_registry_error=True,
    )

    assert result.success is True
    assert result.state is VariantPersistenceState.REGISTERED
    assert result.error_details.original_exception is registration_error


def test_duplicate_registration_with_exact_row_is_idempotent(tmp_path):
    duplicate_error = DuplicateVariantError("variant ID already exists")
    result = _process_single_variant(
        tmp_path,
        registry_error=duplicate_error,
        persist_before_registry_error=True,
    )

    assert result.success is True
    assert result.state is VariantPersistenceState.REGISTERED
    assert result.error_details.original_exception is duplicate_error


def test_duplicate_registration_with_conflicting_row_remains_unknown(
    tmp_path,
):
    duplicate_error = DuplicateVariantError("variant ID already exists")
    result = _process_single_variant(
        tmp_path,
        registry_error=duplicate_error,
        persist_before_registry_error=True,
        conflicting_registry_row=True,
    )

    assert result.success is False
    assert result.state is VariantPersistenceState.UNKNOWN
    assert result.error_details.original_exception is duplicate_error


def test_reconcile_registers_only_verified_written_artifacts(tmp_path):
    registration_error = OSError("temporary registry failure")
    (
        result,
        orchestrator,
        registry,
        registry_rows,
        register_success,
    ) = _process_single_variant(
        tmp_path,
        registry_error=registration_error,
        return_context=True,
    )

    assert result.state is VariantPersistenceState.WRITTEN
    assert registry_rows == []

    registry.register.side_effect = register_success
    report = orchestrator.reconcile()

    assert report.succeeded is True
    assert registry_rows and len(registry_rows) == 1
    assert result.source_path is not None
    assert Path(result.source_path).is_file()
    assert any(
        item.transaction_id == result.transaction_id
        and item.state is VariantPersistenceState.REGISTERED
        and item.outcome == "registered_after_verification"
        for item in report.diagnostics
    )
    journal_path = tmp_path / (
        f".variant-transaction-{result.transaction_id}.json"
    )
    assert json.loads(journal_path.read_text(encoding="utf-8"))["state"] == (
        VariantPersistenceState.REGISTERED.value
    )


def test_orphan_artifact_is_preserved_and_not_registered(tmp_path):
    (
        _,
        orchestrator,
        registry,
        registry_rows,
        _,
    ) = _process_single_variant(
        tmp_path,
        return_context=True,
    )
    orphan = tmp_path / "100" / "sample001_v002.txt"
    orphan.parent.mkdir(parents=True, exist_ok=True)
    orphan.write_text("unregistered artifact", encoding="utf-8")
    registered_count = len(registry_rows)

    report = orchestrator.reconcile()

    assert orphan in report.orphan_artifacts
    assert orphan in report.unresolved
    assert orphan.is_file()
    assert len(registry_rows) == registered_count
    registry.register.assert_called_once()


def test_partial_write_is_unknown_and_never_auto_registered(tmp_path):
    write_error = OSError("interrupted during write")
    (
        result,
        orchestrator,
        registry,
        registry_rows,
        _,
    ) = _process_single_variant(
        tmp_path,
        write_error=write_error,
        write_after_error=True,
        return_context=True,
    )

    artifact = Path(result.source_path)
    assert result.state is VariantPersistenceState.UNKNOWN
    assert artifact.is_file()
    assert registry_rows == []
    assert registry.register.call_count == 0

    report = orchestrator.reconcile()

    assert report.succeeded is True
    assert artifact in report.unresolved
    assert artifact.is_file()
    assert registry.register.call_count == 0


def test_reconciliation_preserves_replaced_artifact_identity(tmp_path):
    registration_error = OSError("temporary registry failure")
    (
        result,
        orchestrator,
        registry,
        registry_rows,
        _,
    ) = _process_single_variant(
        tmp_path,
        registry_error=registration_error,
        return_context=True,
    )
    artifact = Path(result.source_path)
    replacement = artifact.with_name("replacement.txt")
    replacement.write_bytes(artifact.read_bytes())
    os.replace(replacement, artifact)

    report = orchestrator.reconcile()

    assert report.succeeded is True
    assert result.transaction_id is not None
    assert any(
        diagnostic.transaction_id == result.transaction_id
        and diagnostic.state is VariantPersistenceState.UNKNOWN
        and diagnostic.outcome == "artifact_unverified"
        for diagnostic in report.diagnostics
    )
    assert artifact.is_file()
    assert registry_rows == []
    assert registry.register.call_count == 1


def test_corrupt_variant_journal_blocks_following_writer_activity(tmp_path):
    (
        _,
        orchestrator,
        _,
        _,
        _,
    ) = _process_single_variant(
        tmp_path,
        return_context=True,
    )
    corrupt_journal = tmp_path / (
        ".variant-transaction-" + "0" * 32 + ".json"
    )
    corrupt_journal.write_text("{", encoding="utf-8")
    writes_before = orchestrator.writer.write_variant.call_count

    try:
        orchestrator.process_sample(
            sample_id="next",
            problem_id="100",
            split="train",
            original_source="int main(){}",
            original_source_path=tmp_path / "original.cpp",
            seed=43,
        )
    except VariantReconciliationError:
        pass
    else:
        raise AssertionError("Corrupt journal should fail closed.")

    assert orchestrator.writer.write_variant.call_count == writes_before


def test_e2e_real_generator_writer_registry(tmp_path):
    import csv

    from src.data.variant_output_writer import VariantOutputWriter
    from src.data.variant_registry import (
        VariantRegistry,
        VARIANT_REGISTRY_COLUMNS,
    )
    from src.transformations.base import Transformation
    from src.transformations.whitespace import WhitespaceTransformation
    from src.transformations.variant_generator import (
        VariantGenerator,
        VariantValidationOutcome,
    )

    original_source = "int main() {\n\treturn 0;\n}\n"
    original_path = tmp_path / "original.cpp"
    original_path.write_text(original_source, encoding="utf-8")

    generator = VariantGenerator(
        transformations=[WhitespaceTransformation()],
        probabilities={"whitespace": 1.0},
        validator=lambda original, candidate, transformation: (
            VariantValidationOutcome(passed=True)
        ),
        target_variants=1,
        max_attempts_per_variant=1,
    )

    variants_root = tmp_path / "variants"
    registry_path = tmp_path / "registry.csv"

    writer = VariantOutputWriter(variants_root)
    registry = VariantRegistry(registry_path)

    class Report:
        def __init__(self):
            self.results = []

        def add_result(self, result, *, split):
            self.results.append((result, split))

    report = Report()

    orchestrator = VariantPipelineOrchestrator(
        generator=generator,
        writer=writer,
        registry=registry,
        report=report,
        validator_version="E2E_TEST_V1",
    )

    result = orchestrator.process_sample(
        sample_id="e2e_sample",
        problem_id="100",
        split="train",
        original_source=original_source,
        original_source_path=original_path,
        seed=42,
    )

    assert result.generation_result.accepted_count == 1
    assert result.written_count == 1
    assert result.registered_count == 1
    assert result.failed_count == 0

    variant = result.generation_result.accepted_variants[0]
    output_path = Path(result.persistence_results[0].source_path)

    assert output_path.is_file()
    assert output_path.read_text(encoding="utf-8") == variant.transformed_text
    assert output_path.parent == (variants_root / "100").resolve()

    with registry_path.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))

    assert len(rows) == 1
    row = rows[0]

    assert list(row.keys()) == VARIANT_REGISTRY_COLUMNS
    assert row["variant_id"] == "e2e_sample_v001"
    assert row["original_sample_id"] == "e2e_sample"
    assert row["problem_id"] == "100"
    assert row["split"] == "train"
    assert row["transformation_type"] == "whitespace"
    assert row["validator_version"] == "E2E_TEST_V1"
    assert row["validation_status"] == "PASS"
    assert row["source_hash"] == registry.compute_sha256(output_path)
    assert result.persistence_results[0].success is True

    reconciliation = orchestrator.reconcile()
    assert reconciliation.succeeded is True
    assert any(
        diagnostic.state is VariantPersistenceState.REGISTERED
        and diagnostic.artifact_path == str(output_path.resolve())
        for diagnostic in reconciliation.diagnostics
    )
    assert registry.count() == 1
