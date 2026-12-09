
from __future__ import annotations

import argparse
from pathlib import Path
import shutil
from typing import Any, Callable, Sequence

from datetime import datetime, timezone
from src.data.variant_generation_bootstrap import (
    build_default_loader,
    build_default_runner,
)
from src.data.canonical_metadata import normalize_language
from src.data.unified_pipeline_config import UnifiedPipelineConfig
from src.data.pipeline_artifacts import PipelineArtifactStore
from src.data.pipeline_stage_io import (
    loaded_sample_index,
    persist_verified_json,
)

from src.data.variant_generation_run_summary import (
    VariantGenerationRunSummaryBuilder,
    VariantGenerationRunSummaryExporter,
)


def build_runner(*, master_seed, variants_root, registry_path, report_path):
    from src.data.variant_generation_report import VariantGenerationReport
    from src.data.variant_generation_runner import VariantGenerationRunner
    from src.data.variant_output_writer import VariantOutputWriter
    from src.data.variant_pipeline_orchestrator import VariantPipelineOrchestrator
    from src.data.variant_registry import VariantRegistry
    from src.transformations.comments import CommentsTransformation
    from src.transformations.formatting import FormattingTransformation
    from src.transformations.validation.v3_syntax import SyntaxValidator
    from src.transformations.validation.validator import VariantValidator
    from src.transformations.variant_generator import VariantGenerator
    from src.transformations.whitespace import WhitespaceTransformation

    compiler = shutil.which("clang++") or shutil.which("g++")
    if compiler is None:
        raise ValueError("Install clang++ or g++ and make it available on PATH.")
    transformations = [WhitespaceTransformation(), FormattingTransformation(), CommentsTransformation()]
    generator = VariantGenerator(
        transformations,
        {transformation.name: 1 / len(transformations) for transformation in transformations},
        VariantValidator(v3=SyntaxValidator(compiler=compiler)),
    )
    orchestrator = VariantPipelineOrchestrator(
        generator, VariantOutputWriter(variants_root), VariantRegistry(registry_path),
        VariantGenerationReport(dataset=Path(registry_path).parent.parent.name, quota_target=2),
        validator_version="1.0.0",
    )
    return VariantGenerationRunner(orchestrator, master_seed)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate code variants using the configured dataset."
    )

    parser.add_argument(
        "--config",
        type=Path,
        default=Path("config/pair_generation_config.json"),
        help="Versioned unified pipeline configuration.",
    )

    parser.add_argument(
        "--dataset-root",
        type=Path,
        default=None,
        help="Override the configured dataset root.",
    )

    parser.add_argument(
        "--split",
        choices=["train", "validation", "test", "all"],
        default=None,
        help="Override configured splits; 'all' selects every split.",
    )

    parser.add_argument(
        "--language",
        choices=["C", "CPP"],
        default=None,
        help="Override the configured canonical language.",
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Override the configured master random seed.",
    )

    parser.add_argument(
        "--variants-root",
        type=Path,
        default=None,
        help="Override the configured variant source directory.",
    )

    parser.add_argument(
        "--registry-path",
        type=Path,
        default=None,
        help="Override the configured variant registry path.",
    )

    parser.add_argument(
        "--report-path",
        type=Path,
        default=None,
        help="Override the configured generation report path.",
    )

    parser.add_argument(
        "--pipeline-manifest-path",
        type=Path,
        default=None,
        help="Override the configured pipeline artifact manifest path.",
    )

    return parser


def validate_cli_args(args: argparse.Namespace) -> UnifiedPipelineConfig:
    config = UnifiedPipelineConfig.load(args.config).with_overrides(
        dataset_root=args.dataset_root,
        language=args.language,
        split=args.split,
        random_seed=args.seed,
        variants_root=args.variants_root,
        registry_path=args.registry_path,
        report_path=args.report_path,
        pipeline_manifest_path=args.pipeline_manifest_path,
    )
    config.validate_runtime_inputs()
    PipelineArtifactStore(config).verify_stage_inputs(
        "sample_loading"
    )
    return config


def prepare_samples_for_pipeline(
    config: UnifiedPipelineConfig,
    loader_factory: Callable[..., Any],
) -> tuple[list[Any], dict[str, Any]]:
    artifact_store = PipelineArtifactStore(config)
    sample_inputs = artifact_store.verify_stage_inputs("sample_loading")
    loader = loader_factory(
        metadata_path=config.metadata_path,
        splits_path=config.splits_path,
        source_root=config.source_root,
        language=config.language,
    )
    samples = loader.load()
    samples = [
        sample
        for sample in samples
        if normalize_language(sample.language) == config.language
    ]

    sample_index_path = artifact_store.expected_output_paths(
        "sample_loading"
    )["sample_index"]
    persist_verified_json(
        sample_index_path,
        loaded_sample_index(samples, source_root=config.source_root),
    )
    artifact_store.publish_stage(
        stage="sample_loading",
        inputs=sample_inputs,
        outputs={"sample_index": sample_index_path},
        counts={"samples_loaded": len(samples)},
    )
    verified_variant_inputs = artifact_store.verify_stage_inputs(
        "variant_generation"
    )
    return samples, verified_variant_inputs


def run_cli(
    args: argparse.Namespace,
    runner_factory: Callable[..., Any],
    loader_factory: Callable[..., Any],
    *,
    pipeline_config: UnifiedPipelineConfig | None = None,
    stage_inputs: dict[str, Any] | None = None,
) -> Any:
    if pipeline_config is None:
        config = validate_cli_args(args)
    else:
        config = pipeline_config
        config.validate_runtime_inputs()

    samples, verified_inputs = prepare_samples_for_pipeline(
        config,
        loader_factory,
    )
    if stage_inputs is not None:
        stage_inputs.update(verified_inputs)
    selected_splits = set(config.selected_splits)
    samples = [
        sample
        for sample in samples
        if sample.split in selected_splits
    ]

    runner = runner_factory(pipeline_config=config)

    result = runner.run(samples)
    return result



def main(
    argv: Sequence[str] | None = None,
    *,
    runner_factory: Callable[..., Any] | None = None,
    loader_factory: Callable[..., Any] | None = None,
) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if loader_factory is None:
        from src.data.variant_source_loader import VariantSourceLoader

        loader_factory = VariantSourceLoader
    if runner_factory is None:
        runner_factory = build_runner

    started_at = datetime.now(timezone.utc).isoformat()

    try:
        config = validate_cli_args(args)
        artifact_store = PipelineArtifactStore(config)
        verified_inputs: dict[str, Any] = {}
        result = run_cli(
            args=args,
            runner_factory=runner_factory,
            loader_factory=loader_factory,
            pipeline_config=config,
            stage_inputs=verified_inputs,
        )

        finished_at = datetime.now(timezone.utc).isoformat()

        summary = VariantGenerationRunSummaryBuilder.build(
            result,
            dataset=config.dataset_name,
            split=config.split_label,
            started_at=started_at,
            finished_at=finished_at,
        )

        VariantGenerationRunSummaryExporter.export_json(
            summary,
            config.report_path,
        )
        if summary.status == "SUCCESS":
            artifact_store.publish_stage(
                stage="variant_generation",
                inputs=verified_inputs,
                outputs=artifact_store.expected_output_paths(
                    "variant_generation"
                ),
            )

    except Exception as exc:
        print(f"Variant generation run failed: {exc}")
        return 1

    print("=" * 60)
    print("VARIANT GENERATION RUN SUMMARY")
    print("=" * 60)
    print(f"Dataset: {summary.dataset}")
    print(f"Split: {summary.split}")
    print(f"Master seed: {summary.master_seed}")
    print(f"Status: {summary.status}")
    print(f"Samples processed: {summary.samples_processed}")
    print(f"Samples succeeded: {summary.samples_succeeded}")
    print(f"Samples partially successful: {summary.samples_partial}")
    print(f"Samples failed: {summary.samples_failed}")
    print(f"Success rate: {summary.success_rate:.2%}")
    print(f"Variants written: {summary.variants_written}")
    print(f"Variants registered: {summary.variants_registered}")
    print(f"Errors: {summary.error_count}")
    print(f"Started at: {summary.started_at}")
    print(f"Finished at: {summary.finished_at}")
    print(f"Report: {config.report_path}")
    print("=" * 60)

    if summary.errors:
        print("SAMPLE ERRORS:")
        for error in summary.errors[:10]:
            print(
                f"- {error['sample_id']} | "
                f"{error['error_type']} | "
                f"{error['message']}"
            )

        if summary.error_count > 10:
            print(
                f"... and {summary.error_count - 10} more errors."
            )

    return 0 if summary.status == "COMPLETED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
