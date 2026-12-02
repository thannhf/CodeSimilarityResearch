from __future__ import annotations

import csv
import hashlib
import io
from collections.abc import Iterable
from pathlib import Path

from src.data.pair_models import PairRecord
from src.data.final_dataset_contract import (
    FINAL_DATASET_CONTRACT_VERSION,
    PAIR_EXPORT_FIELDS,
    serialize_pairs as serialize_pair_payload,
)
from src.data.final_dataset_validation_models import (
    FinalDatasetValidationReport,
    FinalDatasetValidationStatus,
)
from src.safety.safe_persistence import (
    SafePersistence,
    CollisionMode,
    PersistenceResult,
    PersistenceStatus,
    CommitState,
    VerificationState,
)


class FinalDatasetExportError(RuntimeError):
    def __init__(
        self,
        persistence_result: PersistenceResult,
        reason: str,
    ) -> None:
        self.persistence_result = persistence_result
        super().__init__(
            f"Final dataset export {persistence_result.status.value}: "
            f"{reason}"
        )


class FinalDatasetExporter:
    @staticmethod
    def serialize_pairs(
        pairs: Iterable[PairRecord],
    ) -> str:
        return serialize_pair_payload(pairs).decode("utf-8")

    @staticmethod
    def ensure_export_allowed(
        report: FinalDatasetValidationReport,
        *,
        allow_warnings: bool = False,
    ) -> None:
        if not isinstance(report, FinalDatasetValidationReport):
            raise TypeError(
                "report must be a FinalDatasetValidationReport."
            )

        if type(allow_warnings) is not bool:
            raise TypeError("allow_warnings must be a boolean.")

        if report.status == FinalDatasetValidationStatus.FAIL:
            raise ValueError(
                "Export blocked: final dataset validation failed."
            )

        if (
            report.status == FinalDatasetValidationStatus.WARNING
            and not allow_warnings
        ):
            raise ValueError(
                "Export blocked: final dataset validation has warnings."
            )

    @staticmethod
    def _validate_persistence_outcome(
        result: PersistenceResult,
    ) -> PersistenceResult:
        if result.status is PersistenceStatus.COMMIT_UNKNOWN:
            raise FinalDatasetExportError(
                result,
                "commit outcome is unknown; do not retry automatically.",
            )

        if result.status is PersistenceStatus.VERIFY_FAILED:
            raise FinalDatasetExportError(
                result,
                "committed artifact verification failed.",
            )

        if result.status not in (
            PersistenceStatus.COMMITTED,
            PersistenceStatus.COMMITTED_WITH_WARNINGS,
        ):
            raise FinalDatasetExportError(
                result,
                result.primary_error or "export was not committed.",
            )

        if (
            result.commit_state is not CommitState.COMMITTED
            or result.verification_state is not VerificationState.PASSED
            or not result.verified
        ):
            raise FinalDatasetExportError(
                result,
                "export did not satisfy the required commit and "
                "verification checks.",
            )

        return result

    @staticmethod
    def export_csv(
        pairs: Iterable[PairRecord],
        validation_report: FinalDatasetValidationReport,
        *,
        destination: str | Path,
        authorized_root: str | Path,
        collision_mode: CollisionMode,
        config_fingerprint: str,
        contract_version: str = FINAL_DATASET_CONTRACT_VERSION,
        allow_warnings: bool = False,
    ) -> PersistenceResult:
        FinalDatasetExporter.ensure_export_allowed(
            validation_report,
            allow_warnings=allow_warnings,
        )

        pair_list = tuple(pairs)
        if (
            not isinstance(config_fingerprint, str)
            or len(config_fingerprint) != 64
            or any(
                character not in "0123456789abcdef"
                for character in config_fingerprint
            )
        ):
            raise ValueError(
                "config_fingerprint must be a lowercase SHA-256 digest."
            )
        if validation_report.config_fingerprint != config_fingerprint:
            raise ValueError(
                "Export blocked: validation config fingerprint mismatch."
            )
        if (
            not isinstance(contract_version, str)
            or validation_report.contract_version != contract_version
        ):
            raise ValueError(
                "Export blocked: dataset contract version mismatch."
            )

        csv_payload = serialize_pair_payload(pair_list)
        actual_fingerprint = hashlib.sha256(csv_payload).hexdigest()
        if (
            not validation_report.dataset_fingerprint
            or actual_fingerprint != validation_report.dataset_fingerprint
        ):
            raise ValueError(
                "Export blocked: validated dataset fingerprint mismatch."
            )

        expected_count = len(pair_list)

        def validate_csv_artifact(artifact_path: Path) -> bool:
            try:
                artifact_bytes = artifact_path.read_bytes()

                if artifact_bytes != csv_payload:
                    return False

                csv_text = artifact_bytes.decode("utf-8")
                reader = csv.DictReader(
                    io.StringIO(csv_text, newline="")
                )

                if tuple(reader.fieldnames or ()) != PAIR_EXPORT_FIELDS:
                    return False

                rows = list(reader)

                if len(rows) != expected_count:
                    return False

                return all(
                    set(row.keys()) == set(PAIR_EXPORT_FIELDS)
                    for row in rows
                )
            except (OSError, UnicodeDecodeError, csv.Error):
                return False

        result = SafePersistence.persist_bytes(
            destination=Path(destination),
            payload=csv_payload,
            authorized_root=Path(authorized_root),
            collision_mode=collision_mode,
            validator=validate_csv_artifact,
            verification_required=True,
        )
        return FinalDatasetExporter._validate_persistence_outcome(result)
