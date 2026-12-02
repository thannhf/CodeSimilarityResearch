from __future__ import annotations

from pathlib import Path
from typing import Any

from src.transformations.validation.baseline_aware_variant_validator import (
    BaselineAwareVariantValidator,
)
from src.transformations.validation.v3_baseline_aware import (
    BaselineAwareSyntaxValidator,
)

from src.data.variant_generation_report import VariantGenerationReport
from src.data.variant_generation_runner import VariantGenerationRunner
from src.data.variant_pipeline_orchestrator import VariantPipelineOrchestrator
from src.data.variant_output_writer import VariantOutputWriter
from src.data.variant_registry import VariantRegistry
from src.data.variant_source_loader import VariantSourceLoader
from src.data.unified_pipeline_config import UnifiedPipelineConfig

from src.transformations import (
    CommentsTransformation,
    FormattingTransformation,
    WhitespaceTransformation,
)
from src.transformations.variant_generator import (
    VariantGenerator,
    VariantValidationOutcome,
)
from src.transformations.validation.validator import VariantValidator
from src.transformations.validation.v3_syntax import SyntaxValidator


def build_default_loader(
    *,
    metadata_path: Path,
    splits_path: Path,
    source_root: Path,
    language: str | None = None,
) -> VariantSourceLoader:
    return VariantSourceLoader(
        metadata_path=metadata_path,
        splits_path=splits_path,
        source_root=source_root,
        language=language,
    )


def build_default_runner(
    *,
    pipeline_config: UnifiedPipelineConfig,
) -> VariantGenerationRunner:
    available_transformations = {
        transformation.name: transformation
        for transformation in (
            WhitespaceTransformation(),
            FormattingTransformation(),
            CommentsTransformation(),
        )
    }
    transformations = [
        available_transformations[name]
        for name in pipeline_config.enabled_transformations
    ]

    transformation_by_name = {
        transformation.name: transformation
        for transformation in transformations
    }

    compiler_profile = pipeline_config.compiler_profile
    validator = VariantValidator(
        v3=SyntaxValidator(
            compiler=compiler_profile["name"],
            standard=compiler_profile["standard"],
            timeout_seconds=compiler_profile["timeout_seconds"],
            language=pipeline_config.language,
        )
    )

    def validation_adapter(
        original: str,
        candidate: str,
        transformation_name: str,
    ) -> VariantValidationOutcome:
        transformation = transformation_by_name.get(
            transformation_name
        )

        if transformation is None:
            return VariantValidationOutcome(
                passed=False,
                reason="UNKNOWN_TRANSFORMATION",
            )

        validation_report = validator.validate(
            variant_id="bootstrap_validation_candidate",
            original_sample_id="bootstrap_validation_sample",
            original=original,
            candidate=candidate,
            transformation=transformation,
            seed=None,
        )

        if validation_report.accepted:
            return VariantValidationOutcome(passed=True)

        return VariantValidationOutcome(
            passed=False,
            reason="VALIDATION_FAILED",
        )

    generator = VariantGenerator(
        transformations=transformations,
        probabilities=pipeline_config.transformation_probabilities,
        validator=validation_adapter,
        target_variants=(
            pipeline_config.variant_quota.target_per_original
        ),
        max_attempts_per_variant=(
            pipeline_config.variant_quota.max_attempts_per_variant
        ),
    )

    writer = VariantOutputWriter(
        variants_root=pipeline_config.variants_root
    )
    registry = VariantRegistry(
        registry_path=pipeline_config.registry_path
    )

    generation_report = VariantGenerationReport(
        dataset=pipeline_config.dataset_name,
        quota_target=pipeline_config.variant_quota.target_per_original,
    )

    orchestrator = VariantPipelineOrchestrator(
        generator=generator,
        writer=writer,
        registry=registry,
        report=generation_report,
        validator_version="V1+V2+V3",
    )

    return VariantGenerationRunner(
        orchestrator=orchestrator,
        master_seed=pipeline_config.random_seed,
    )


def build_baseline_aware_runner(
    *,
    pipeline_config: UnifiedPipelineConfig,
) -> VariantGenerationRunner:
    available_transformations = {
        transformation.name: transformation
        for transformation in (
            WhitespaceTransformation(),
            FormattingTransformation(),
            CommentsTransformation(),
        )
    }
    transformations = [
        available_transformations[name]
        for name in pipeline_config.enabled_transformations
    ]

    transformation_by_name = {
        transformation.name: transformation
        for transformation in transformations
    }

    compiler_profile = pipeline_config.compiler_profile
    validator = BaselineAwareVariantValidator(
        v3=BaselineAwareSyntaxValidator(
            compiler=compiler_profile["name"],
            standard=compiler_profile["standard"],
            timeout_seconds=compiler_profile["timeout_seconds"],
            language=pipeline_config.language,
        )
    )

    def validation_adapter(
        original: str,
        candidate: str,
        transformation_name: str,
    ) -> VariantValidationOutcome:
        transformation = transformation_by_name.get(
            transformation_name
        )

        if transformation is None:
            return VariantValidationOutcome(
                passed=False,
                reason="UNKNOWN_TRANSFORMATION",
            )

        validation_report = validator.validate(
            variant_id="bootstrap_validation_candidate",
            original_sample_id="bootstrap_validation_sample",
            original=original,
            candidate=candidate,
            transformation=transformation,
            seed=None,
        )

        if validation_report.accepted:
            return VariantValidationOutcome(passed=True)

        diagnostics = []

        for label, component in (
            ("V1", validation_report.v1),
            ("V2", validation_report.v2),
            ("V3", validation_report.v3),
        ):
            status = getattr(
                component.status,
                "value",
                str(component.status),
            )

            codes = ",".join(component.reason_codes) or "-"
            message = component.message.strip().replace(
                "`r", " "
            ).replace("`n", " ")

            if len(message) > 160:
                message = message[:160] + "..."

            diagnostics.append(
                f"{label}={status} codes={codes} msg={message or '-'}"
            )

        return VariantValidationOutcome(
            passed=False,
            reason="VALIDATION_FAILED [" + " | ".join(diagnostics) + "]",
        )

    generator = VariantGenerator(
        transformations=transformations,
        probabilities=pipeline_config.transformation_probabilities,
        validator=validation_adapter,
        target_variants=(
            pipeline_config.variant_quota.target_per_original
        ),
        max_attempts_per_variant=(
            pipeline_config.variant_quota.max_attempts_per_variant
        ),
    )

    writer = VariantOutputWriter(
        variants_root=pipeline_config.variants_root
    )
    registry = VariantRegistry(
        registry_path=pipeline_config.registry_path
    )

    generation_report = VariantGenerationReport(
        dataset=pipeline_config.dataset_name,
        quota_target=pipeline_config.variant_quota.target_per_original,
    )

    orchestrator = VariantPipelineOrchestrator(
        generator=generator,
        writer=writer,
        registry=registry,
        report=generation_report,
        validator_version="V1+V2+V3_BASELINE_AWARE",
    )

    return VariantGenerationRunner(
        orchestrator=orchestrator,
        master_seed=pipeline_config.random_seed,
    )


