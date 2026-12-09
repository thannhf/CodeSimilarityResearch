
from __future__ import annotations

import argparse
from pathlib import Path
import shutil
from typing import Any, Callable, Sequence

from datetime import datetime, timezone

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
        description="Generate code variants for the POJ104 dataset."
    )

    parser.add_argument(
        "--dataset-root",
        type=Path,
        default=Path("data/processed/poj104"),
        help="Root directory of the processed dataset.",
    )

    parser.add_argument(
        "--split",
        choices=["train", "validation", "test", "all"],
        default="train",
        help="Dataset split to process.",
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Master random seed.",
    )

    parser.add_argument(
        "--variants-root",
        type=Path,
        default=Path("data/processed/poj104/variants"),
        help="Directory for generated variant source files.",
    )

    parser.add_argument(
        "--registry-path",
        type=Path,
        default=Path("data/processed/poj104/metadata/variant_registry.csv"),
        help="Path to the variant registry CSV.",
    )

    parser.add_argument(
        "--report-path",
        type=Path,
        default=Path("data/pairs/reports/variant_generation_report.json"),
        help="Path for the generation report JSON.",
    )

    return parser


def validate_cli_args(args: argparse.Namespace) -> None:
    if args.seed < 0:
        raise ValueError("--seed must be >= 0.")

    if not args.dataset_root.exists():
        raise ValueError(
            f"Dataset root does not exist: {args.dataset_root}"
        )

    if not args.dataset_root.is_dir():
        raise ValueError(
            f"Dataset root is not a directory: {args.dataset_root}"
        )


def run_cli(
    args: argparse.Namespace,
    runner_factory: Callable[..., Any],
    loader_factory: Callable[..., Any],
) -> Any:
    validate_cli_args(args)

    metadata_path = args.dataset_root / "metadata" / "samples.csv"
    splits_path = args.dataset_root / "metadata" / "source_splits.csv"
    source_root = args.dataset_root

    loader = loader_factory(
        metadata_path=metadata_path,
        splits_path=splits_path,
        source_root=source_root,
    )

    samples = loader.load()

    if args.split != "all":
        samples = [
            sample for sample in samples
            if sample.split == args.split
        ]

    runner = runner_factory(
        master_seed=args.seed,
        variants_root=args.variants_root,
        registry_path=args.registry_path,
        report_path=args.report_path,
    )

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
        result = run_cli(
            args=args,
            runner_factory=runner_factory,
            loader_factory=loader_factory,
        )

        finished_at = datetime.now(timezone.utc).isoformat()

        summary = VariantGenerationRunSummaryBuilder.build(
            result,
            dataset=args.dataset_root.name,
            split=args.split,
            started_at=started_at,
            finished_at=finished_at,
        )

        VariantGenerationRunSummaryExporter.export_json(
            summary,
            args.report_path,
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
    print(f"Samples failed: {summary.samples_failed}")
    print(f"Success rate: {summary.success_rate:.2%}")
    print(f"Variants written: {summary.variants_written}")
    print(f"Variants registered: {summary.variants_registered}")
    print(f"Errors: {summary.error_count}")
    print(f"Started at: {summary.started_at}")
    print(f"Finished at: {summary.finished_at}")
    print(f"Report: {args.report_path}")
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
