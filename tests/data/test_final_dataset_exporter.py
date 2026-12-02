import csv
import hashlib
import io
from dataclasses import replace
from unittest.mock import Mock

import pytest

from src.data.pair_models import PairRecord, PairSplit, PairType
from src.data.final_dataset_exporter import (
    FinalDatasetExportError,
    FinalDatasetExporter,
)
from src.data.final_dataset_contract import (
    FINAL_DATASET_CONTRACT_VERSION,
    dataset_payload_fingerprint,
)
from src.safety.safe_persistence import SafePersistence


def make_pairs():
    return (
        PairRecord(
            pair_id="pair_001",
            sample_a_id="original_001",
            sample_b_id="variant_001",
            label=1,
            pair_type=PairType.POSITIVE,
            split=PairSplit.TRAIN,
            language="CPP",
            source_a_id="original_001",
            source_b_id="original_001",
            problem_a_id="1",
            problem_b_id="1",
            generation_method="transformation",
            created_seed=42,
        ),
        PairRecord(
            pair_id="pair_002",
            sample_a_id="sample_001",
            sample_b_id="sample_002",
            label=0,
            pair_type=PairType.NEGATIVE,
            split=PairSplit.VALIDATION,
            language="C",
            source_a_id="source_001",
            source_b_id="source_002",
            problem_a_id="1",
            problem_b_id="2",
            generation_method="cross_problem_sampling",
            created_seed=42,
        ),
    )


def test_serialize_pairs_has_complete_schema_and_preserves_order():
    pairs = make_pairs()

    csv_text = FinalDatasetExporter.serialize_pairs(pairs)

    rows = list(csv.DictReader(io.StringIO(csv_text)))

    assert len(rows) == 2
    assert list(rows[0]) == [
        "pair_id",
        "sample_a_id",
        "sample_b_id",
        "label",
        "pair_type",
        "split",
        "language",
        "source_a_id",
        "source_b_id",
        "problem_a_id",
        "problem_b_id",
        "generation_method",
        "created_seed",
    ]

    assert rows[0]["pair_id"] == "pair_001"
    assert rows[0]["pair_type"] == PairType.POSITIVE.value
    assert rows[0]["split"] == PairSplit.TRAIN.value
    assert rows[0]["language"] == "CPP"
    assert rows[0]["created_seed"] == "42"

    assert rows[1]["pair_id"] == "pair_002"
    assert rows[1]["pair_type"] == PairType.NEGATIVE.value
    assert rows[1]["split"] == PairSplit.VALIDATION.value
    assert rows[1]["language"] == "C"


def test_serialize_pairs_is_deterministic():
    pairs = make_pairs()

    first = FinalDatasetExporter.serialize_pairs(pairs)
    second = FinalDatasetExporter.serialize_pairs(pairs)

    assert first == second


def test_serialize_pairs_rejects_missing_language():
    pair = make_pairs()[0]
    legacy_pair = PairRecord(
        pair_id=pair.pair_id,
        sample_a_id=pair.sample_a_id,
        sample_b_id=pair.sample_b_id,
        label=pair.label,
        pair_type=pair.pair_type,
        split=pair.split,
        source_a_id=pair.source_a_id,
        source_b_id=pair.source_b_id,
        problem_a_id=pair.problem_a_id,
        problem_b_id=pair.problem_b_id,
        generation_method=pair.generation_method,
        created_seed=pair.created_seed,
    )

    with pytest.raises(ValueError, match="missing language metadata"):
        FinalDatasetExporter.serialize_pairs([legacy_pair])

import pytest
from src.data.final_dataset_validation_models import (
    FinalDatasetValidationReport,
    FinalDatasetValidationStatus,
)


def make_validation_report(status):
    pairs = make_pairs()
    return FinalDatasetValidationReport(
        status=status,
        total_pairs=2,
        positive_count=1,
        negative_count=1,
        issues=(),
        dataset_fingerprint=dataset_payload_fingerprint(pairs),
        contract_version=FINAL_DATASET_CONTRACT_VERSION,
        config_fingerprint=hashlib.sha256(b"test-config").hexdigest(),
    )


def test_export_gate_accepts_pass():
    report = make_validation_report(
        FinalDatasetValidationStatus.PASS
    )

    FinalDatasetExporter.ensure_export_allowed(report)


def test_export_gate_rejects_warning_by_default():
    report = make_validation_report(
        FinalDatasetValidationStatus.WARNING
    )

    with pytest.raises(ValueError):
        FinalDatasetExporter.ensure_export_allowed(report)


def test_export_gate_accepts_warning_when_explicitly_allowed():
    report = make_validation_report(
        FinalDatasetValidationStatus.WARNING
    )

    FinalDatasetExporter.ensure_export_allowed(
        report,
        allow_warnings=True,
    )


def test_export_gate_never_allows_fail():
    report = make_validation_report(
        FinalDatasetValidationStatus.FAIL
    )

    with pytest.raises(ValueError):
        FinalDatasetExporter.ensure_export_allowed(
            report,
            allow_warnings=True,
        )

from src.safety.safe_persistence import (
    CollisionMode,
    CommitState,
    CleanupState,
    DurabilityState,
    PersistenceResult,
    PersistenceStatus,
    VerificationState,
)


def make_persistence_result(status, destination):
    states = {
        PersistenceStatus.COMMITTED: (
            CommitState.COMMITTED,
            VerificationState.PASSED,
            CleanupState.SUCCEEDED,
            DurabilityState.DIRECTORY_SYNCED,
            True,
            False,
        ),
        PersistenceStatus.COMMITTED_WITH_WARNINGS: (
            CommitState.COMMITTED,
            VerificationState.PASSED,
            CleanupState.FAILED,
            DurabilityState.PARTIAL,
            True,
            False,
        ),
        PersistenceStatus.COMMIT_UNKNOWN: (
            CommitState.OUTCOME_UNKNOWN,
            VerificationState.NOT_RUN,
            CleanupState.PRESERVED,
            DurabilityState.UNKNOWN,
            False,
            False,
        ),
        PersistenceStatus.VERIFY_FAILED: (
            CommitState.COMMITTED,
            VerificationState.FAILED,
            CleanupState.SUCCEEDED,
            DurabilityState.DIRECTORY_SYNCED,
            False,
            False,
        ),
        PersistenceStatus.FAILED: (
            CommitState.NOT_COMMITTED,
            VerificationState.NOT_RUN,
            CleanupState.SUCCEEDED,
            DurabilityState.DATA_SYNCED,
            False,
            False,
        ),
        PersistenceStatus.REJECTED: (
            CommitState.NOT_COMMITTED,
            VerificationState.NOT_REQUIRED,
            CleanupState.NOT_NEEDED,
            DurabilityState.NOT_REQUESTED,
            False,
            True,
        ),
    }
    (
        commit_state,
        verification_state,
        cleanup_state,
        durability_state,
        verified,
        no_temp,
    ) = states[status]
    return PersistenceResult(
        status=status,
        destination=destination,
        temp_path=None if no_temp else destination.with_suffix(".tmp"),
        commit_state=commit_state,
        verification_state=verification_state,
        cleanup_state=cleanup_state,
        durability_state=durability_state,
        bytes_written=0 if status is PersistenceStatus.REJECTED else 10,
        verified=verified,
        primary_error=(
            None
            if status is PersistenceStatus.COMMITTED
            else f"simulated {status.value}"
        ),
        secondary_errors=(
            ("simulated cleanup warning",)
            if status is PersistenceStatus.COMMITTED_WITH_WARNINGS
            else ()
        ),
    )


def test_export_csv_persists_and_verifies_artifact(tmp_path):
    pairs = make_pairs()
    report = make_validation_report(
        FinalDatasetValidationStatus.PASS
    )
    destination = tmp_path / "final_dataset.csv"

    result = FinalDatasetExporter.export_csv(
        pairs,
        report,
        destination=destination,
        authorized_root=tmp_path,
        collision_mode=CollisionMode.FAIL_IF_EXISTS,
        config_fingerprint=report.config_fingerprint,
    )

    assert result.commit_state is CommitState.COMMITTED
    assert result.verification_state is VerificationState.PASSED
    assert result.verified is True
    assert destination.is_file()
    assert destination.read_bytes() == (
        FinalDatasetExporter.serialize_pairs(pairs).encode("utf-8")
    )


def test_export_rejects_dataset_substitution(tmp_path):
    pairs_a = make_pairs()
    pairs_b = (
        replace(pairs_a[0], generation_method="different-transform"),
        pairs_a[1],
    )
    report = make_validation_report(FinalDatasetValidationStatus.PASS)

    with pytest.raises(ValueError, match="dataset fingerprint mismatch"):
        FinalDatasetExporter.export_csv(
            pairs_b,
            report,
            destination=tmp_path / "substituted.csv",
            authorized_root=tmp_path,
            collision_mode=CollisionMode.FAIL_IF_EXISTS,
            config_fingerprint=report.config_fingerprint,
        )


def test_export_rejects_post_validation_pair_mutation(tmp_path):
    pairs = make_pairs()
    report = make_validation_report(FinalDatasetValidationStatus.PASS)
    mutated_pairs = (
        pairs[0],
        replace(pairs[1], created_seed=999),
    )

    with pytest.raises(ValueError, match="dataset fingerprint mismatch"):
        FinalDatasetExporter.export_csv(
            mutated_pairs,
            report,
            destination=tmp_path / "mutated.csv",
            authorized_root=tmp_path,
            collision_mode=CollisionMode.FAIL_IF_EXISTS,
            config_fingerprint=report.config_fingerprint,
        )


def test_export_rejects_config_fingerprint_mismatch(tmp_path):
    report = make_validation_report(FinalDatasetValidationStatus.PASS)
    other_config_fingerprint = hashlib.sha256(b"other-config").hexdigest()

    with pytest.raises(ValueError, match="config fingerprint mismatch"):
        FinalDatasetExporter.export_csv(
            make_pairs(),
            report,
            destination=tmp_path / "config-mismatch.csv",
            authorized_root=tmp_path,
            collision_mode=CollisionMode.FAIL_IF_EXISTS,
            config_fingerprint=other_config_fingerprint,
        )


def test_export_rejects_contract_version_mismatch(tmp_path):
    report = replace(
        make_validation_report(FinalDatasetValidationStatus.PASS),
        contract_version="final-pair-dataset/99.0.0",
    )

    with pytest.raises(ValueError, match="contract version mismatch"):
        FinalDatasetExporter.export_csv(
            make_pairs(),
            report,
            destination=tmp_path / "schema-mismatch.csv",
            authorized_root=tmp_path,
            collision_mode=CollisionMode.FAIL_IF_EXISTS,
            config_fingerprint=report.config_fingerprint,
        )


def test_export_rejects_legacy_unbound_validation_report(tmp_path):
    report = FinalDatasetValidationReport(
        status=FinalDatasetValidationStatus.PASS,
        total_pairs=2,
        positive_count=1,
        negative_count=1,
        issues=(),
    )

    with pytest.raises(ValueError, match="config fingerprint mismatch"):
        FinalDatasetExporter.export_csv(
            make_pairs(),
            report,
            destination=tmp_path / "unbound.csv",
            authorized_root=tmp_path,
            collision_mode=CollisionMode.FAIL_IF_EXISTS,
            config_fingerprint=hashlib.sha256(b"test-config").hexdigest(),
        )

def test_export_fail_report_never_creates_artifact(tmp_path):
    pairs = make_pairs()
    report = make_validation_report(
        FinalDatasetValidationStatus.FAIL
    )
    destination = tmp_path / "blocked_fail.csv"

    with pytest.raises(ValueError, match="validation failed"):
        FinalDatasetExporter.export_csv(
            pairs,
            report,
            destination=destination,
            authorized_root=tmp_path,
            collision_mode=CollisionMode.FAIL_IF_EXISTS,
            config_fingerprint=report.config_fingerprint,
            allow_warnings=True,
        )

    assert not destination.exists()


def test_export_warning_default_does_not_create_artifact(tmp_path):
    pairs = make_pairs()
    report = make_validation_report(
        FinalDatasetValidationStatus.WARNING
    )
    destination = tmp_path / "blocked_warning.csv"

    with pytest.raises(ValueError, match="has warnings"):
        FinalDatasetExporter.export_csv(
            pairs,
            report,
            destination=destination,
            authorized_root=tmp_path,
            collision_mode=CollisionMode.FAIL_IF_EXISTS,
            config_fingerprint=report.config_fingerprint,
        )

    assert not destination.exists()

def test_export_warning_when_explicitly_allowed_persists_artifact(tmp_path):
    pairs = make_pairs()
    report = make_validation_report(
        FinalDatasetValidationStatus.WARNING
    )
    destination = tmp_path / "warning_allowed.csv"

    result = FinalDatasetExporter.export_csv(
        pairs,
        report,
        destination=destination,
        authorized_root=tmp_path,
        collision_mode=CollisionMode.FAIL_IF_EXISTS,
        config_fingerprint=report.config_fingerprint,
        allow_warnings=True,
    )

    assert result.commit_state is CommitState.COMMITTED
    assert result.verification_state is VerificationState.PASSED
    assert result.verified is True
    assert destination.is_file()

def test_export_collision_fail_if_exists_preserves_existing_artifact(tmp_path):
    pairs = make_pairs()
    report = make_validation_report(
        FinalDatasetValidationStatus.PASS
    )
    destination = tmp_path / "existing_dataset.csv"
    original_content = b"existing-artifact-must-not-be-overwritten"

    destination.write_bytes(original_content)

    with pytest.raises(FinalDatasetExportError) as error:
        FinalDatasetExporter.export_csv(
            pairs,
            report,
            destination=destination,
            authorized_root=tmp_path,
            collision_mode=CollisionMode.FAIL_IF_EXISTS,
            config_fingerprint=report.config_fingerprint,
        )

    assert (
        error.value.persistence_result.commit_state
        is CommitState.NOT_COMMITTED
    )
    assert destination.read_bytes() == original_content


def test_export_commit_unknown_is_not_retried_or_misclassified(
    tmp_path,
    monkeypatch,
):
    destination = tmp_path / "unknown.csv"
    result = make_persistence_result(
        PersistenceStatus.COMMIT_UNKNOWN,
        destination,
    )
    persist = Mock(return_value=result)
    monkeypatch.setattr(SafePersistence, "persist_bytes", persist)

    with pytest.raises(
        FinalDatasetExportError,
        match="do not retry automatically",
    ) as error:
        FinalDatasetExporter.export_csv(
            make_pairs(),
            report := make_validation_report(
                FinalDatasetValidationStatus.PASS
            ),
            destination=destination,
            authorized_root=tmp_path,
            collision_mode=CollisionMode.FAIL_IF_EXISTS,
            config_fingerprint=report.config_fingerprint,
        )

    assert error.value.persistence_result is result
    assert result.commit_state is CommitState.OUTCOME_UNKNOWN
    assert result.cleanup_state is CleanupState.PRESERVED
    assert result.durability_state is DurabilityState.UNKNOWN
    persist.assert_called_once()


def test_export_verify_failed_propagates_committed_but_unverified_state(
    tmp_path,
    monkeypatch,
):
    destination = tmp_path / "verify-failed.csv"
    result = make_persistence_result(
        PersistenceStatus.VERIFY_FAILED,
        destination,
    )
    monkeypatch.setattr(
        SafePersistence,
        "persist_bytes",
        lambda **_: result,
    )

    with pytest.raises(FinalDatasetExportError) as error:
        FinalDatasetExporter.export_csv(
            make_pairs(),
            report := make_validation_report(
                FinalDatasetValidationStatus.PASS
            ),
            destination=destination,
            authorized_root=tmp_path,
            collision_mode=CollisionMode.FAIL_IF_EXISTS,
            config_fingerprint=report.config_fingerprint,
        )

    assert error.value.persistence_result is result
    assert result.commit_state is CommitState.COMMITTED
    assert result.verification_state is VerificationState.FAILED
    assert result.verified is False


def test_export_committed_with_warnings_preserves_all_states(
    tmp_path,
    monkeypatch,
):
    destination = tmp_path / "warnings.csv"
    result = make_persistence_result(
        PersistenceStatus.COMMITTED_WITH_WARNINGS,
        destination,
    )
    monkeypatch.setattr(
        SafePersistence,
        "persist_bytes",
        lambda **_: result,
    )

    report = make_validation_report(FinalDatasetValidationStatus.PASS)
    exported = FinalDatasetExporter.export_csv(
        make_pairs(),
        report,
        destination=destination,
        authorized_root=tmp_path,
        collision_mode=CollisionMode.FAIL_IF_EXISTS,
        config_fingerprint=report.config_fingerprint,
    )

    assert exported is result
    assert exported.status is PersistenceStatus.COMMITTED_WITH_WARNINGS
    assert exported.commit_state is CommitState.COMMITTED
    assert exported.verification_state is VerificationState.PASSED
    assert exported.cleanup_state is CleanupState.FAILED
    assert exported.durability_state is DurabilityState.PARTIAL

def test_export_invalid_pair_input_does_not_create_artifact(tmp_path):
    report = make_validation_report(
        FinalDatasetValidationStatus.PASS
    )
    destination = tmp_path / "invalid_input.csv"

    with pytest.raises(TypeError, match="PairRecord"):
        FinalDatasetExporter.export_csv(
            [object()],
            report,
            destination=destination,
            authorized_root=tmp_path,
            collision_mode=CollisionMode.FAIL_IF_EXISTS,
            config_fingerprint=report.config_fingerprint,
        )

    assert not destination.exists()
