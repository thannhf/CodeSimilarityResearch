from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum


_SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")


class FinalDatasetValidationStatus(str, Enum):
    PASS = "PASS"
    WARNING = "WARNING"
    FAIL = "FAIL"


@dataclass(frozen=True)
class FinalDatasetValidationIssue:
    code: str
    message: str
    severity: FinalDatasetValidationStatus
    pair_id: str | None = None
    field: str | None = None
    details: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.code, str) or not self.code.strip():
            raise ValueError("code must be a non-empty string")
        if not isinstance(self.message, str) or not self.message.strip():
            raise ValueError("message must be a non-empty string")
        if not isinstance(self.severity, FinalDatasetValidationStatus):
            raise TypeError(
                "severity must be a FinalDatasetValidationStatus"
            )
        if self.pair_id is not None and (
            not isinstance(self.pair_id, str) or not self.pair_id.strip()
        ):
            raise ValueError("pair_id must be a non-empty string or None")
        if self.field is not None and (
            not isinstance(self.field, str) or not self.field.strip()
        ):
            raise ValueError("field must be a non-empty string or None")
        if not isinstance(self.details, tuple):
            raise TypeError("details must be a tuple")
        for item in self.details:
            if (
                not isinstance(item, tuple)
                or len(item) != 2
                or not isinstance(item[0], str)
                or not item[0].strip()
                or not isinstance(item[1], str)
            ):
                raise TypeError(
                    "details entries must be (non-empty key, string value) tuples"
                )
        detail_keys = [key for key, _ in self.details]
        if len(detail_keys) != len(set(detail_keys)):
            raise ValueError("details keys must be unique")


@dataclass(frozen=True)
class FinalDatasetValidationReport:
    status: FinalDatasetValidationStatus
    total_pairs: int
    positive_count: int
    negative_count: int
    issues: tuple[FinalDatasetValidationIssue, ...]
    dataset_fingerprint: str = ""
    contract_version: str = ""
    config_fingerprint: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.status, FinalDatasetValidationStatus):
            raise TypeError("status must be a FinalDatasetValidationStatus")

        if type(self.total_pairs) is not int or self.total_pairs < 0:
            raise ValueError("total_pairs must be a non-negative integer")

        if type(self.positive_count) is not int or self.positive_count < 0:
            raise ValueError("positive_count must be a non-negative integer")

        if type(self.negative_count) is not int or self.negative_count < 0:
            raise ValueError("negative_count must be a non-negative integer")

        if not isinstance(self.issues, tuple):
            raise TypeError("issues must be a tuple")

        if any(
            not isinstance(issue, FinalDatasetValidationIssue)
            for issue in self.issues
        ):
            raise TypeError(
                "issues must contain FinalDatasetValidationIssue instances"
            )
        if not isinstance(self.dataset_fingerprint, str):
            raise TypeError("dataset_fingerprint must be a string")
        if self.dataset_fingerprint and not _SHA256_PATTERN.fullmatch(
            self.dataset_fingerprint
        ):
            raise ValueError("dataset_fingerprint must be a lowercase SHA-256.")
        if not isinstance(self.contract_version, str):
            raise TypeError("contract_version must be a string")
        if not isinstance(self.config_fingerprint, str):
            raise TypeError("config_fingerprint must be a string")
        if self.config_fingerprint and not _SHA256_PATTERN.fullmatch(
            self.config_fingerprint
        ):
            raise ValueError("config_fingerprint must be a lowercase SHA-256.")