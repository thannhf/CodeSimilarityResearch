from __future__ import annotations

import hashlib
import json
import math
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.data.canonical_metadata import (
    CanonicalMetadataError,
    normalize_language,
    normalize_split,
)
from src.data.pair_generation_config import PairGenerationConfig


SUPPORTED_SPLITS = ("train", "validation", "test")
SUPPORTED_TRANSFORMATIONS = frozenset(
    {"whitespace", "formatting", "comments"}
)
_VERSION_PATTERN = re.compile(r"^\d+\.\d+\.\d+$")


class UnifiedPipelineConfigError(ValueError):
    """Raised when the unified pipeline configuration is invalid."""


@dataclass(frozen=True)
class VariantQuota:
    target_per_original: int
    max_variants_per_original: int
    max_attempts_per_variant: int
    allow_partial_quota: bool


@dataclass(frozen=True)
class PairQuota:
    target_per_anchor: int
    selection_count: str
    target_ratio: float
    balance_labels_per_split: bool


@dataclass(frozen=True)
class UnifiedPipelineConfig:
    """Strict, versioned configuration shared by data pipeline stages."""

    config_path: Path
    _canonical_json: str
    _pipeline_fingerprint: str

    @classmethod
    def load(
        cls,
        config_path: str | Path = "config/pair_generation_config.json",
    ) -> UnifiedPipelineConfig:
        path = Path(config_path).resolve()
        try:
            legacy = PairGenerationConfig(path)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise UnifiedPipelineConfigError(str(exc)) from exc
        return cls._build(path, legacy.raw)

    @classmethod
    def from_legacy_pair_config(
        cls,
        config_path: str | Path,
    ) -> UnifiedPipelineConfig:
        """Adapt the pre-unified pair config with documented defaults."""
        path = Path(config_path).resolve()
        try:
            legacy = PairGenerationConfig(path)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise UnifiedPipelineConfigError(str(exc)) from exc

        data = json.loads(json.dumps(legacy.raw))
        dataset = data["dataset"]
        processed_dir = dataset["processed_dir"]
        cls._require_nonempty_string(
            processed_dir,
            "dataset.processed_dir",
        )
        cls._require_nonempty_string(
            dataset.get("source_metadata_file"),
            "dataset.source_metadata_file",
        )
        processed_root = cls._resolve_legacy_path(
            processed_dir,
            path,
            "dataset.processed_dir",
        )
        metadata_path = cls._resolve_legacy_path(
            dataset["source_metadata_file"],
            path,
            "dataset.source_metadata_file",
        )
        if not metadata_path.is_relative_to(processed_root):
            raise UnifiedPipelineConfigError(
                "Legacy source metadata must remain within dataset.processed_dir."
            )
        source_root = metadata_path.parent
        source_root_relative = source_root.relative_to(
            processed_root
        ).as_posix()
        dataset.setdefault("root", processed_dir)
        data.setdefault("schema_version", data.get("config_version"))
        data.setdefault(
            "source",
            {
                "root": source_root_relative or ".",
                "metadata_file": metadata_path.name,
                "split_file": "source_splits.csv",
            },
        )
        language = normalize_language(dataset["language"])
        data.setdefault(
            "selection",
            {
                "language": language,
                "splits": ["train"],
            },
        )
        data.setdefault(
            "pair_quota",
            {
                "target_per_anchor": data["negative_pairs"][
                    "target_per_anchor"
                ],
                "selection_count": data["pair_selection"][
                    "selection_count"
                ],
                "target_ratio": data["pair_selection"]["target_ratio"],
                "balance_labels_per_split": data["pair_selection"][
                    "balance_labels_per_split"
                ],
            },
        )
        output = data["output"]
        output.setdefault("variant_sources_dir", "variants")
        output.setdefault(
            "variant_registry_path",
            "metadata/variant_registry.csv",
        )
        output.setdefault(
            "variant_report_path",
            "data/pairs/reports/variant_generation_report.json",
        )
        output.setdefault(
            "pipeline_manifest_path",
            "data/pairs/reports/pipeline_artifact_manifest.json",
        )
        validation = data["validation"]
        validation.setdefault(
            "compiler_profiles",
            {
                "C": {"name": "clang", "standard": "c17"},
                "CPP": {
                    "name": validation["compiler"]["name"],
                    "standard": validation["compiler"]["standard"],
                },
            },
        )
        data.setdefault(
            "release",
            {
                "require_validation_pass": True,
                "allow_validation_warnings": False,
                "require_verified_persistence": True,
            },
        )
        return cls._build(path, data)

    @staticmethod
    def _resolve_legacy_path(
        value: str | Path,
        config_path: Path,
        field: str,
    ) -> Path:
        configured_path = Path(value)
        if ".." in configured_path.parts:
            raise UnifiedPipelineConfigError(
                f"Legacy {field} must not contain parent traversal."
            )
        project_root = config_path.parent.parent.resolve()
        return (
            configured_path
            if configured_path.is_absolute()
            else project_root / configured_path
        ).resolve()

    @classmethod
    def _build(
        cls,
        config_path: Path,
        source_data: Mapping[str, Any],
        *,
        pipeline_fingerprint: str | None = None,
    ) -> UnifiedPipelineConfig:
        if not isinstance(source_data, Mapping):
            raise UnifiedPipelineConfigError(
                "Configuration root must be an object."
            )
        data = json.loads(json.dumps(source_data))
        cls._validate(data, config_path)
        try:
            canonical_json = json.dumps(
                data,
                ensure_ascii=False,
                allow_nan=False,
                sort_keys=True,
                separators=(",", ":"),
            )
        except (TypeError, ValueError) as exc:
            raise UnifiedPipelineConfigError(
                "Configuration cannot be serialized as canonical JSON."
            ) from exc
        return cls(
            config_path=config_path,
            _canonical_json=canonical_json,
            _pipeline_fingerprint=(
                pipeline_fingerprint
                or hashlib.sha256(
                    canonical_json.encode("utf-8")
                ).hexdigest()
            ),
        )

    @classmethod
    def _validate(
        cls,
        data: dict[str, Any],
        config_path: Path,
    ) -> None:
        required_sections = {
            "schema_version",
            "config_version",
            "pipeline_version",
            "dataset",
            "source",
            "selection",
            "reproducibility",
            "split",
            "duplicate_detection",
            "variants",
            "transformations",
            "negative_pairs",
            "negative_screening",
            "pair_selection",
            "pair_quota",
            "validation",
            "release",
            "output",
        }
        missing = required_sections - set(data)
        unknown = set(data) - required_sections
        if missing:
            raise UnifiedPipelineConfigError(
                f"Missing configuration settings: {sorted(missing)}."
            )
        if unknown:
            raise UnifiedPipelineConfigError(
                f"Unknown configuration settings: {sorted(unknown)}."
            )

        for field in ("schema_version", "config_version", "pipeline_version"):
            version = data[field]
            if not isinstance(version, str) or not _VERSION_PATTERN.fullmatch(
                version
            ):
                raise UnifiedPipelineConfigError(
                    f"{field} must be a semantic version."
                )
        if data["schema_version"] != data["config_version"]:
            raise UnifiedPipelineConfigError(
                "schema_version and legacy config_version must match."
            )
        if data["schema_version"] != "1.0.0":
            raise UnifiedPipelineConfigError(
                f"Unsupported schema_version: {data['schema_version']!r}."
            )

        dataset = cls._object(data, "dataset")
        source = cls._object(data, "source")
        selection = cls._object(data, "selection")
        reproducibility = cls._object(data, "reproducibility")
        variants = cls._object(data, "variants")
        pair_quota = cls._object(data, "pair_quota")
        pair_selection = cls._object(data, "pair_selection")
        negative_pairs = cls._object(data, "negative_pairs")
        validation = cls._object(data, "validation")
        parser_config = cls._object(validation, "parser")
        compiler_config = cls._object(validation, "compiler")
        release = cls._object(data, "release")
        output = cls._object(data, "output")
        split_config = cls._object(data, "split")
        duplicate_detection = cls._object(data, "duplicate_detection")
        transformations = cls._object(data, "transformations")
        negative_screening = cls._object(data, "negative_screening")

        cls._require_keys(
            dataset,
            {
                "name",
                "language",
                "root",
                "raw_dir",
                "processed_dir",
                "metadata_dir",
                "source_metadata_file",
            },
            "dataset",
        )
        cls._require_keys(
            source,
            {"root", "metadata_file", "split_file"},
            "source",
        )
        cls._require_keys(
            selection,
            {"language", "splits"},
            "selection",
        )
        cls._require_keys(
            reproducibility,
            {"seed", "deterministic"},
            "reproducibility",
        )
        cls._require_keys(
            split_config,
            {
                "strategy",
                "ratios",
                "group_by_problem",
                "group_duplicates",
            },
            "split",
        )
        cls._require_keys(
            duplicate_detection,
            {
                "exact_duplicates_only",
                "keep_all_sources",
                "same_split_required",
            },
            "duplicate_detection",
        )
        cls._require_keys(
            variants,
            {
                "target_per_original",
                "max_variants_per_original",
                "max_attempts_per_variant",
                "allow_partial_quota",
                "allow_variant_chaining",
                "accepted_status",
            },
            "variants",
        )
        cls._require_keys(
            transformations,
            {
                "enabled",
                "probabilities",
                "sampling",
                "prefer_distinct_types",
            },
            "transformations",
        )
        cls._require_keys(
            negative_pairs,
            {
                "target_per_anchor",
                "prefer_different_problem_ids",
                "originals_only",
                "same_problem_allowed",
                "same_lineage_allowed",
                "max_sampling_attempts",
            },
            "negative_pairs",
        )
        cls._require_keys(
            negative_screening,
            {
                "metric",
                "token_mode",
                "threshold",
                "reject_if_score_greater_than_or_equal",
                "remove_comments",
                "ignore_whitespace",
                "ignore_formatting",
                "preserve_identifiers",
                "preserve_literals",
                "fail_closed",
            },
            "negative_screening",
        )
        cls._require_keys(
            pair_selection,
            {
                "balance_labels_per_split",
                "target_ratio",
                "selection_count",
                "oversampling",
                "cross_split_transfer",
                "prefer_endpoint_diversity",
                "prefer_problem_distribution_balance",
            },
            "pair_selection",
        )
        cls._require_keys(
            pair_quota,
            {
                "target_per_anchor",
                "selection_count",
                "target_ratio",
                "balance_labels_per_split",
            },
            "pair_quota",
        )
        cls._require_keys(
            release,
            {
                "require_validation_pass",
                "allow_validation_warnings",
                "require_verified_persistence",
            },
            "release",
        )
        cls._require_keys(
            validation,
            {
                "fail_closed",
                "require_structural_validation",
                "require_transformation_validation",
                "require_syntax_validation",
                "semantic_validation_required",
                "parser",
                "compiler",
                "compiler_profiles",
            },
            "validation",
        )
        cls._require_keys(
            parser_config,
            {"name", "language", "timeout_seconds"},
            "validation.parser",
        )
        cls._require_keys(
            compiler_config,
            {"name", "standard", "syntax_only", "timeout_seconds"},
            "validation.compiler",
        )
        output_required = {
            "candidate_dir",
            "selected_dir",
            "pairs_dir",
            "split_dir",
            "reports_dir",
            "config_snapshot_dir",
            "variant_sources_dir",
            "variant_registry_path",
            "variant_report_path",
            "pipeline_manifest_path",
            "final_dataset_path",
            "pipeline_report_path",
            "release_manifest_path",
        }
        cls._require_keys(output, output_required, "output")
        cls._require_nonempty_string(
            parser_config.get("name"),
            "validation.parser.name",
        )
        cls._require_nonempty_string(
            compiler_config.get("name"),
            "validation.compiler.name",
        )
        cls._require_nonempty_string(
            compiler_config.get("standard"),
            "validation.compiler.standard",
        )
        cls._validate_positive_int_fields(
            parser_config,
            "validation.parser",
            ("timeout_seconds",),
        )
        cls._validate_positive_int_fields(
            compiler_config,
            "validation.compiler",
            ("timeout_seconds",),
        )
        if compiler_config.get("syntax_only") is not True:
            raise UnifiedPipelineConfigError(
                "validation.compiler.syntax_only must be true."
            )

        for name in ("name", "root", "processed_dir", "metadata_dir"):
            cls._require_nonempty_string(dataset.get(name), f"dataset.{name}")
        cls._require_nonempty_string(dataset.get("raw_dir"), "dataset.raw_dir")
        cls._require_nonempty_string(
            dataset.get("source_metadata_file"),
            "dataset.source_metadata_file",
        )
        try:
            language = normalize_language(selection.get("language"))
            dataset_language = normalize_language(dataset.get("language"))
        except CanonicalMetadataError as exc:
            raise UnifiedPipelineConfigError(str(exc)) from exc
        if language != dataset_language:
            raise UnifiedPipelineConfigError(
                "selection.language conflicts with dataset.language."
            )
        dataset["language"] = language
        selection["language"] = language
        parser = cls._object(validation, "parser")
        expected_parser_language = language.lower()
        if parser.get("language") != expected_parser_language:
            raise UnifiedPipelineConfigError(
                "validation.parser.language conflicts with selection.language."
            )

        raw_splits = selection.get("splits")
        if not isinstance(raw_splits, list) or not raw_splits:
            raise UnifiedPipelineConfigError(
                "selection.splits must be a non-empty array."
            )
        try:
            splits = [normalize_split(value) for value in raw_splits]
        except CanonicalMetadataError as exc:
            raise UnifiedPipelineConfigError(str(exc)) from exc
        if len(splits) != len(set(splits)):
            raise UnifiedPipelineConfigError(
                "selection.splits must not contain duplicates."
            )
        selection["splits"] = [
            split for split in SUPPORTED_SPLITS if split in splits
        ]
        if not set(splits).issubset(cls._object(data, "split")["ratios"]):
            raise UnifiedPipelineConfigError(
                "selection.splits must be covered by split.ratios."
            )

        seed = reproducibility.get("seed")
        if type(seed) is not int or seed < 0:
            raise UnifiedPipelineConfigError(
                "reproducibility.seed must be a non-negative integer."
            )
        if reproducibility.get("deterministic") is not True:
            raise UnifiedPipelineConfigError(
                "reproducibility.deterministic must be true."
            )

        cls._validate_positive_int_fields(
            variants,
            "variants",
            (
                "target_per_original",
                "max_variants_per_original",
                "max_attempts_per_variant",
            ),
        )
        if (
            variants["target_per_original"]
            > variants["max_variants_per_original"]
        ):
            raise UnifiedPipelineConfigError(
                "Variant target cannot exceed maximum variants per original."
            )
        cls._require_bool(
            variants.get("allow_partial_quota"),
            "variants.allow_partial_quota",
        )
        if variants.get("allow_partial_quota") is not True:
            raise UnifiedPipelineConfigError(
                "The configured variant runner requires "
                "variants.allow_partial_quota=true."
            )
        if variants.get("allow_variant_chaining") is not False:
            raise UnifiedPipelineConfigError(
                "variants.allow_variant_chaining must be false."
            )
        if variants.get("accepted_status") != "accepted":
            raise UnifiedPipelineConfigError(
                "variants.accepted_status must be 'accepted'."
            )

        cls._validate_positive_int_fields(
            pair_quota,
            "pair_quota",
            ("target_per_anchor",),
        )
        if pair_quota["target_per_anchor"] != negative_pairs.get(
            "target_per_anchor"
        ):
            raise UnifiedPipelineConfigError(
                "pair_quota.target_per_anchor conflicts with "
                "negative_pairs.target_per_anchor."
            )
        if pair_quota.get("selection_count") != pair_selection.get(
            "selection_count"
        ):
            raise UnifiedPipelineConfigError(
                "pair_quota.selection_count conflicts with "
                "pair_selection.selection_count."
            )
        ratio = pair_quota.get("target_ratio")
        if (
            isinstance(ratio, bool)
            or not isinstance(ratio, (int, float))
            or not math.isfinite(ratio)
            or ratio <= 0
            or ratio != pair_selection.get("target_ratio")
        ):
            raise UnifiedPipelineConfigError(
                "pair_quota.target_ratio must be positive and match "
                "pair_selection.target_ratio."
            )
        balance = pair_quota.get("balance_labels_per_split")
        cls._require_bool(balance, "pair_quota.balance_labels_per_split")
        if balance != pair_selection.get("balance_labels_per_split"):
            raise UnifiedPipelineConfigError(
                "pair_quota.balance_labels_per_split conflicts with "
                "pair_selection.balance_labels_per_split."
            )
        if pair_quota["selection_count"] != "min_class_count":
            raise UnifiedPipelineConfigError(
                "Only pair_quota.selection_count='min_class_count' is supported."
            )

        transformations = cls._object(data, "transformations")
        enabled = transformations.get("enabled")
        if (
            not isinstance(enabled, list)
            or not enabled
            or any(
                not isinstance(name, str)
                or name not in SUPPORTED_TRANSFORMATIONS
                for name in enabled
            )
            or len(enabled) != len(set(enabled))
        ):
            raise UnifiedPipelineConfigError(
                "transformations.enabled contains missing, duplicate, or "
                "unsupported transformations."
            )
        if transformations.get("sampling") != "without_replacement":
            raise UnifiedPipelineConfigError(
                "transformations.sampling must be 'without_replacement'."
            )
        if transformations.get("prefer_distinct_types") is not True:
            raise UnifiedPipelineConfigError(
                "transformations.prefer_distinct_types must be true."
            )
        probabilities = transformations.get("probabilities")
        if not isinstance(probabilities, dict):
            raise UnifiedPipelineConfigError(
                "transformations.probabilities must be an object."
            )
        if set(enabled) != set(probabilities):
            raise UnifiedPipelineConfigError(
                "Transformation probability keys must match enabled "
                "transformations."
            )
        if any(
            isinstance(probability, bool)
            or not isinstance(probability, (int, float))
            or not math.isfinite(probability)
            or not 0 <= probability <= 1
            for probability in probabilities.values()
        ):
            raise UnifiedPipelineConfigError(
                "Transformation probabilities must be finite values in [0, 1]."
            )
        if abs(sum(probabilities.values()) - 1.0) > 1e-8:
            raise UnifiedPipelineConfigError(
                "Transformation probabilities must sum to 1.0."
            )

        cls._require_bool(validation.get("fail_closed"), "validation.fail_closed")
        if validation["fail_closed"] is not True:
            raise UnifiedPipelineConfigError(
                "validation.fail_closed must be true."
            )
        for key in (
            "require_structural_validation",
            "require_transformation_validation",
            "require_syntax_validation",
        ):
            if validation.get(key) is not True:
                raise UnifiedPipelineConfigError(
                    f"validation.{key} must be true for the configured runner."
                )
        if validation.get("semantic_validation_required") is not False:
            raise UnifiedPipelineConfigError(
                "The configured variant runner does not support required "
                "semantic validation."
            )

        supported_boolean_settings = {
            "split": {
                "group_by_problem": True,
                "group_duplicates": True,
            },
            "duplicate_detection": {
                "exact_duplicates_only": True,
                "keep_all_sources": True,
                "same_split_required": True,
            },
            "negative_pairs": {
                "prefer_different_problem_ids": True,
                "originals_only": True,
                "same_problem_allowed": False,
                "same_lineage_allowed": False,
            },
            "negative_screening": {
                "reject_if_score_greater_than_or_equal": True,
                "remove_comments": True,
                "ignore_whitespace": True,
                "ignore_formatting": True,
                "preserve_identifiers": True,
                "preserve_literals": True,
                "fail_closed": True,
            },
            "pair_selection": {
                "oversampling": False,
                "cross_split_transfer": False,
            },
        }
        for section_name, settings in supported_boolean_settings.items():
            section = cls._object(data, section_name)
            for name, required_value in settings.items():
                value = section.get(name)
                cls._require_bool(value, f"{section_name}.{name}")
                if value is not required_value:
                    raise UnifiedPipelineConfigError(
                        f"{section_name}.{name} must be "
                        f"{str(required_value).lower()}."
                    )

        if negative_screening.get("metric") != "token_jaccard":
            raise UnifiedPipelineConfigError(
                "negative_screening.metric must be 'token_jaccard'."
            )
        compiler_profiles = validation.get("compiler_profiles")
        if not isinstance(compiler_profiles, dict) or set(
            compiler_profiles
        ) != {"C", "CPP"}:
            raise UnifiedPipelineConfigError(
                "validation.compiler_profiles must define C and CPP."
            )
        for language_name, profile in compiler_profiles.items():
            if not isinstance(profile, dict):
                raise UnifiedPipelineConfigError(
                    f"validation.compiler_profiles.{language_name} must be an object."
                )
            cls._require_keys(
                profile,
                {"name", "standard"},
                f"validation.compiler_profiles.{language_name}",
            )
            cls._require_nonempty_string(
                profile.get("name"),
                f"validation.compiler_profiles.{language_name}.name",
            )
            cls._require_nonempty_string(
                profile.get("standard"),
                f"validation.compiler_profiles.{language_name}.standard",
            )
            standard = profile["standard"].lower()
            if (
                language_name == "C"
                and (
                    not standard.startswith("c")
                    or standard.startswith("c++")
                )
            ) or (
                language_name == "CPP"
                and not standard.startswith(("c++", "gnu++"))
            ):
                raise UnifiedPipelineConfigError(
                    f"Compiler standard does not match {language_name}."
                )
        legacy_compiler = validation["compiler"]
        cpp_profile = compiler_profiles["CPP"]
        if (
            legacy_compiler.get("name") != cpp_profile["name"]
            or legacy_compiler.get("standard") != cpp_profile["standard"]
        ):
            raise UnifiedPipelineConfigError(
                "Legacy validation.compiler settings conflict with the "
                "CPP compiler profile."
            )

        for key in (
            "require_validation_pass",
            "allow_validation_warnings",
            "require_verified_persistence",
        ):
            cls._require_bool(release.get(key), f"release.{key}")
        if (
            release["require_validation_pass"] is not True
            or release["require_verified_persistence"] is not True
            or release["allow_validation_warnings"] is not False
        ):
            raise UnifiedPipelineConfigError(
                "Release must require passing validation, disallow validation "
                "warnings, and require verified persistence."
            )

        project_root = config_path.parent.parent.resolve()
        dataset_root = cls._resolve_path(
            dataset["root"],
            project_root,
            "dataset.root",
        )
        processed_dir = cls._resolve_path(
            dataset["processed_dir"],
            project_root,
            "dataset.processed_dir",
        )
        if dataset_root != processed_dir:
            raise UnifiedPipelineConfigError(
                "dataset.root conflicts with legacy dataset.processed_dir."
            )
        dataset["root"] = cls._path_text(dataset["root"])
        raw_dir = cls._resolve_path(
            dataset["raw_dir"],
            project_root,
            "dataset.raw_dir",
        )
        if cls._paths_overlap(dataset_root, raw_dir):
            raise UnifiedPipelineConfigError(
                "dataset.raw_dir and dataset.root must be separate paths."
            )

        source_root = cls._resolve_path(
            source["root"],
            dataset_root,
            "source.root",
        )
        if not source_root.is_relative_to(dataset_root):
            raise UnifiedPipelineConfigError(
                "source.root must remain within dataset.root."
            )
        metadata_path = cls._resolve_path(
            source["metadata_file"],
            source_root,
            "source.metadata_file",
        )
        split_path = cls._resolve_path(
            source["split_file"],
            source_root,
            "source.split_file",
        )
        if (
            not metadata_path.is_relative_to(source_root)
            or not split_path.is_relative_to(source_root)
        ):
            raise UnifiedPipelineConfigError(
                "Source metadata and split files must remain within source.root."
            )
        if metadata_path == split_path:
            raise UnifiedPipelineConfigError(
                "Source metadata and split files must be different paths."
            )
        legacy_metadata = cls._resolve_path(
            dataset["source_metadata_file"],
            project_root,
            "dataset.source_metadata_file",
        )
        legacy_metadata_dir = cls._resolve_path(
            dataset["metadata_dir"],
            project_root,
            "dataset.metadata_dir",
        )
        if legacy_metadata != metadata_path:
            raise UnifiedPipelineConfigError(
                "dataset.source_metadata_file conflicts with source.metadata_file."
            )
        if legacy_metadata_dir != metadata_path.parent:
            raise UnifiedPipelineConfigError(
                "dataset.metadata_dir conflicts with source.metadata_file."
            )

        resolved_outputs: list[Path] = []
        output_groups = (
            (
                ("variant_sources_dir", "variant_registry_path"),
                dataset_root,
            ),
            (
                (
                    "candidate_dir",
                    "selected_dir",
                    "pairs_dir",
                    "split_dir",
                    "reports_dir",
                    "config_snapshot_dir",
                    "variant_report_path",
                    "pipeline_manifest_path",
                    "final_dataset_path",
                    "pipeline_report_path",
                    "release_manifest_path",
                ),
                project_root,
            ),
        )
        for names, base in output_groups:
            for name in names:
                path = cls._resolve_path(
                    output[name],
                    base,
                    f"output.{name}",
                )
                if path in resolved_outputs:
                    raise UnifiedPipelineConfigError(
                        f"Output paths must be unique; collision at "
                        f"output.{name}."
                    )
                if path in (dataset_root, metadata_path, split_path):
                    raise UnifiedPipelineConfigError(
                        f"output.{name} conflicts with an input path."
                    )
                if cls._paths_overlap(path, raw_dir):
                    raise UnifiedPipelineConfigError(
                        f"output.{name} overlaps dataset.raw_dir."
                    )
                if name == "variant_sources_dir" and (
                    path.is_relative_to(legacy_metadata_dir)
                    or legacy_metadata_dir.is_relative_to(path)
                    or dataset_root.is_relative_to(path)
                ):
                    raise UnifiedPipelineConfigError(
                        "output.variant_sources_dir overlaps dataset metadata "
                        "or contains the dataset root."
                    )
                if name not in {
                    "variant_sources_dir",
                    "variant_registry_path",
                } and (
                    path.is_relative_to(dataset_root)
                    or dataset_root.is_relative_to(path)
                ):
                    raise UnifiedPipelineConfigError(
                        f"output.{name} must not overlap dataset.root."
                    )
                resolved_outputs.append(path)

        source["root"] = cls._path_text(source["root"])
        for field in ("metadata_file", "split_file"):
            source[field] = cls._path_text(source[field])
        for name in output:
            cls._require_nonempty_string(
                output[name],
                f"output.{name}",
            )

    @staticmethod
    def _object(data: Mapping[str, Any], key: str) -> dict[str, Any]:
        value = data.get(key)
        if not isinstance(value, dict):
            raise UnifiedPipelineConfigError(
                f"{key} must be an object."
            )
        return value

    @staticmethod
    def _require_keys(
        value: Mapping[str, Any],
        required: set[str],
        field: str,
    ) -> None:
        missing = required - set(value)
        unknown = set(value) - required
        if missing or unknown:
            raise UnifiedPipelineConfigError(
                f"{field} fields invalid; missing={sorted(missing)}, "
                f"unknown={sorted(unknown)}."
            )

    @staticmethod
    def _require_nonempty_string(value: Any, field: str) -> None:
        if not isinstance(value, str) or not value.strip() or "\x00" in value:
            raise UnifiedPipelineConfigError(
                f"{field} must be a non-empty string."
            )

    @staticmethod
    def _require_bool(value: Any, field: str) -> None:
        if type(value) is not bool:
            raise UnifiedPipelineConfigError(f"{field} must be a boolean.")

    @classmethod
    def _validate_positive_int_fields(
        cls,
        section: Mapping[str, Any],
        section_name: str,
        field_names: Sequence[str],
    ) -> None:
        for field in field_names:
            value = section.get(field)
            if type(value) is not int or value < 1:
                raise UnifiedPipelineConfigError(
                    f"{section_name}.{field} must be a positive integer."
                )

    @classmethod
    def _resolve_path(
        cls,
        value: Any,
        base: Path,
        field: str,
    ) -> Path:
        cls._require_nonempty_string(value, field)
        if value != value.strip():
            raise UnifiedPipelineConfigError(
                f"{field} must not contain surrounding whitespace."
            )
        path = Path(value)
        if path.drive and not path.is_absolute():
            raise UnifiedPipelineConfigError(
                f"{field} must not use a drive-relative path."
            )
        if ".." in path.parts:
            raise UnifiedPipelineConfigError(
                f"{field} must not contain parent traversal."
            )
        return (path if path.is_absolute() else base / path).resolve()

    @staticmethod
    def _path_text(value: Any) -> str:
        return str(value)

    @staticmethod
    def _paths_overlap(first: Path, second: Path) -> bool:
        return (
            first == second
            or first.is_relative_to(second)
            or second.is_relative_to(first)
        )

    @property
    def raw(self) -> dict[str, Any]:
        return json.loads(self._canonical_json)

    @property
    def schema_version(self) -> str:
        return self.raw["schema_version"]

    @property
    def pipeline_version(self) -> str:
        return self.raw["pipeline_version"]

    @property
    def dataset_name(self) -> str:
        return self.raw["dataset"]["name"]

    @property
    def dataset_root(self) -> Path:
        return self._resolve_path(
            self.raw["dataset"]["root"],
            self.project_root,
            "dataset.root",
        )

    @property
    def source_root(self) -> Path:
        return self._resolve_path(
            self.raw["source"]["root"],
            self.dataset_root,
            "source.root",
        )

    @property
    def metadata_path(self) -> Path:
        return self._resolve_path(
            self.raw["source"]["metadata_file"],
            self.source_root,
            "source.metadata_file",
        )

    @property
    def splits_path(self) -> Path:
        return self._resolve_path(
            self.raw["source"]["split_file"],
            self.source_root,
            "source.split_file",
        )

    @property
    def language(self) -> str:
        return self.raw["selection"]["language"]

    @property
    def selected_splits(self) -> tuple[str, ...]:
        return tuple(self.raw["selection"]["splits"])

    @property
    def split_label(self) -> str:
        if self.selected_splits == SUPPORTED_SPLITS:
            return "all"
        return ",".join(self.selected_splits)

    @property
    def random_seed(self) -> int:
        return self.raw["reproducibility"]["seed"]

    @property
    def variant_quota(self) -> VariantQuota:
        value = self.raw["variants"]
        return VariantQuota(
            target_per_original=value["target_per_original"],
            max_variants_per_original=value[
                "max_variants_per_original"
            ],
            max_attempts_per_variant=value["max_attempts_per_variant"],
            allow_partial_quota=value["allow_partial_quota"],
        )

    @property
    def pair_quota(self) -> PairQuota:
        value = self.raw["pair_quota"]
        return PairQuota(
            target_per_anchor=value["target_per_anchor"],
            selection_count=value["selection_count"],
            target_ratio=float(value["target_ratio"]),
            balance_labels_per_split=value["balance_labels_per_split"],
        )

    @property
    def enabled_transformations(self) -> tuple[str, ...]:
        return tuple(self.raw["transformations"]["enabled"])

    @property
    def transformation_probabilities(self) -> dict[str, float]:
        probabilities = self.raw["transformations"]["probabilities"]
        return {
            name: float(probabilities[name])
            for name in self.enabled_transformations
        }

    @property
    def compiler_profile(self) -> dict[str, Any]:
        validation = self.raw["validation"]
        profile = dict(
            validation["compiler_profiles"][self.language]
        )
        profile["timeout_seconds"] = validation["compiler"][
            "timeout_seconds"
        ]
        return profile

    @property
    def variants_root(self) -> Path:
        return self._resolve_path(
            self.raw["output"]["variant_sources_dir"],
            self.dataset_root,
            "output.variant_sources_dir",
        )

    @property
    def registry_path(self) -> Path:
        return self._resolve_path(
            self.raw["output"]["variant_registry_path"],
            self.dataset_root,
            "output.variant_registry_path",
        )

    @property
    def report_path(self) -> Path:
        return self._resolve_path(
            self.raw["output"]["variant_report_path"],
            self.project_root,
            "output.variant_report_path",
        )

    @property
    def pipeline_manifest_path(self) -> Path:
        return self.output_path("pipeline_manifest_path")

    @property
    def final_dataset_path(self) -> Path:
        return self.output_path("final_dataset_path")

    @property
    def pipeline_report_path(self) -> Path:
        return self.output_path("pipeline_report_path")

    @property
    def release_manifest_path(self) -> Path:
        return self.output_path("release_manifest_path")

    def output_path(self, name: str) -> Path:
        output = self.raw["output"]
        if name not in output:
            raise UnifiedPipelineConfigError(
                f"Unknown output path: {name!r}."
            )
        base = (
            self.dataset_root
            if name in {"variant_sources_dir", "variant_registry_path"}
            else self.project_root
        )
        return self._resolve_path(
            output[name],
            base,
            f"output.{name}",
        )

    @property
    def project_root(self) -> Path:
        return self.config_path.parent.parent.resolve()

    @property
    def canonical_json(self) -> str:
        return self._canonical_json

    @property
    def fingerprint(self) -> str:
        return hashlib.sha256(
            self._canonical_json.encode("utf-8")
        ).hexdigest()

    @property
    def pipeline_fingerprint(self) -> str:
        return self._pipeline_fingerprint

    @property
    def dataset_identity(self) -> str:
        identity = {
            "dataset": self.dataset_name,
            "language": self.language,
            "root": str(self.dataset_root),
            "metadata": str(self.metadata_path),
        }
        payload = json.dumps(
            identity,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        return hashlib.sha256(payload).hexdigest()

    def validate_runtime_inputs(
        self,
        *,
        require_split_file: bool = True,
    ) -> None:
        if not self.dataset_root.is_dir():
            raise UnifiedPipelineConfigError(
                f"Dataset root is not a directory: {self.dataset_root}"
            )
        if not self.source_root.is_dir():
            raise UnifiedPipelineConfigError(
                f"Source root is not a directory: {self.source_root}"
            )
        if not self.metadata_path.is_file():
            raise UnifiedPipelineConfigError(
                f"Source metadata file does not exist: {self.metadata_path}"
            )
        if require_split_file and not self.splits_path.is_file():
            raise UnifiedPipelineConfigError(
                f"Split metadata file does not exist: {self.splits_path}"
            )

    def with_overrides(
        self,
        *,
        dataset_root: Path | None = None,
        language: str | None = None,
        split: str | None = None,
        random_seed: int | None = None,
        variants_root: Path | None = None,
        registry_path: Path | None = None,
        report_path: Path | None = None,
        pipeline_manifest_path: Path | None = None,
    ) -> UnifiedPipelineConfig:
        data = self.raw
        if dataset_root is not None:
            root = str(dataset_root.resolve())
            data["dataset"]["root"] = root
            data["dataset"]["processed_dir"] = root
            data["dataset"]["metadata_dir"] = str(
                dataset_root.resolve() / "metadata"
            )
            data["dataset"]["source_metadata_file"] = str(
                dataset_root.resolve() / "metadata" / "samples.csv"
            )
            data["source"]["root"] = "."
            data["source"]["metadata_file"] = "metadata/samples.csv"
            data["source"]["split_file"] = "metadata/source_splits.csv"
        if language is not None:
            try:
                normalized_language = normalize_language(language)
            except CanonicalMetadataError as exc:
                raise UnifiedPipelineConfigError(str(exc)) from exc
            data["dataset"]["language"] = normalized_language
            data["selection"]["language"] = normalized_language
            data["validation"]["parser"]["language"] = (
                normalized_language.lower()
            )
        if split is not None:
            if split == "all":
                data["selection"]["splits"] = list(SUPPORTED_SPLITS)
            else:
                try:
                    data["selection"]["splits"] = [normalize_split(split)]
                except CanonicalMetadataError as exc:
                    raise UnifiedPipelineConfigError(str(exc)) from exc
        if random_seed is not None:
            data["reproducibility"]["seed"] = random_seed
        if variants_root is not None:
            data["output"]["variant_sources_dir"] = str(
                variants_root.resolve()
            )
        if registry_path is not None:
            data["output"]["variant_registry_path"] = str(
                registry_path.resolve()
            )
        if report_path is not None:
            data["output"]["variant_report_path"] = str(
                report_path.resolve()
            )
        if pipeline_manifest_path is not None:
            data["output"]["pipeline_manifest_path"] = str(
                pipeline_manifest_path.resolve()
            )
        return self._build(
            self.config_path,
            data,
            pipeline_fingerprint=self.pipeline_fingerprint,
        )
