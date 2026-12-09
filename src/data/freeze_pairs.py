"""Build and freeze Phase I pairs from processed sources and a variant registry."""

import argparse
from collections import Counter, defaultdict
from dataclasses import asdict
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
import random
import sys

from src.data.final_dataset_validator import FinalDatasetValidator
from src.data.frozen_pairs import (
    PAIR_COLUMNS, FrozenSource, pair_row, sha256, staged_run, write_csv, write_json, write_snapshot,
)
from src.data.negative_pair_generator import NegativePairGenerator
from src.data.negative_pair_sampler import NegativePairSampler
from src.data.pair_assembler import PairAssembler
from src.data.pair_candidate_partitioner import PairCandidatePartitioner
from src.data.pair_cross_validator import PairCrossValidator
from src.data.pair_final_selector import PairFinalSelector
from src.data.pair_generation_config import PairGenerationConfig
from src.data.pair_label_quota_planner import PairLabelQuotaPlanner
from src.data.pair_models import PairSplit
from src.data.pair_selection_models import PairSelectionConfig
from src.data.pair_selection_result_assembler import PairSelectionResultAssembler
from src.data.positive_pair_generator import PositivePairGenerator
from src.data.variant_registry import VariantRegistry, VariantRegistryError, VariantRegistryRecord
from src.data.variant_source_loader import LoadedSample, VariantSourceLoader, VariantSourceLoaderError
from src.similarity.traditional import CppFeatureExtractor, jaccard


def _read_variants(
    path: Path, dataset_root: Path, variants_root: Path, originals: dict[str, LoadedSample],
) -> tuple[dict[str, VariantRegistryRecord], dict[str, FrozenSource]]:
    records: dict[str, VariantRegistryRecord] = {}
    sources: dict[str, FrozenSource] = {}
    registry = VariantRegistry(path)
    variants_root = variants_root.resolve()
    for row in registry.read_all():
        variant = VariantRegistryRecord(**{
            **row, "variant_index": int(row["variant_index"]), "generation_seed": int(row["generation_seed"]),
        })
        key = variant.variant_id
        original = originals.get(variant.original_sample_id)
        if key in originals or key in records or original is None:
            raise ValueError(f"Invalid or duplicate variant identity: {key}")
        reference = (dataset_root / variant.original_source_path).resolve()
        if reference != original.source_path:
            raise ValueError(f"Variant registry points to a different original: {key}")
        source_path = (dataset_root / variant.source_path).resolve()
        if not source_path.is_relative_to(variants_root):
            raise ValueError(f"Variant path is outside the variants directory: {key}")
        payload = source_path.read_bytes()
        if sha256(payload) != variant.source_hash:
            raise ValueError(f"Variant source hash has changed: {key}")
        source = FrozenSource(variant.original_sample_id, variant.problem_id, PairSplit(variant.split), payload.decode("utf-8"))
        if source.text.replace("\r\n", "\n").replace("\r", "\n") == original.source_text:
            raise ValueError(f"Variant has identical content to its original: {key}")
        records[key] = variant
        sources[key] = source
    if not records:
        raise ValueError(f"Variant registry is empty: {path}")
    return records, sources


def _candidate_pool(anchor: LoadedSample, by_problem, limit: int, seed: int) -> list[LoadedSample]:
    rng = random.Random(seed)
    problems = [problem for problem in by_problem if problem != anchor.problem_id]
    rng.shuffle(problems)
    pools = [iter(rng.sample(by_problem[problem], min(limit, len(by_problem[problem])))) for problem in problems[:limit]]
    candidates = []
    while pools and len(candidates) < limit:
        remaining = []
        for pool in pools:
            candidate = next(pool, None)
            if candidate is not None:
                candidates.append(candidate)
                remaining.append(pool)
                if len(candidates) == limit:
                    break
        pools = remaining
    return candidates


def freeze_pairs(
    dataset_root: Path, registry_path: Path, variants_root: Path, config: PairGenerationConfig, output: Path,
) -> int:
    started_at = datetime.now(timezone.utc).isoformat()
    metadata_path = dataset_root / "metadata" / "samples.csv"
    split_path = dataset_root / "metadata" / "source_splits.csv"
    input_files = {"samples": metadata_path, "source_splits": split_path, "variants": registry_path}
    input_hashes = {name: sha256(path.read_bytes()) for name, path in input_files.items()}
    samples = VariantSourceLoader(metadata_path, split_path, dataset_root, verify_split_hashes=True).load()
    if config.get("dataset", "language") != "cpp" or any(sample.language != "cpp" for sample in samples):
        raise ValueError("Pair freezing currently supports C++ datasets")

    by_id = {sample.sample_id: sample for sample in samples}
    variants, sources = _read_variants(registry_path, dataset_root, variants_root, by_id)
    positive = PositivePairGenerator().generate(samples, variants.values())
    if positive.rejections:
        first = positive.rejections[0]
        raise ValueError(f"Rejected {positive.variants_rejected} registered variants. {first.variant_id}: {first.reason}")
    distinct_positive = {}
    for pair in sorted(positive.pairs, key=lambda item: item.canonical_key):
        variant_id = pair.sample_b_id if pair.sample_a_id == pair.source_a_id else pair.sample_a_id
        variant = sources[variant_id]
        distinct_positive.setdefault((variant.source_id, sha256(variant.text.encode("utf-8"))), pair)

    screening = config.get("negative_screening")
    required_screening = {
        "token_mode": "unique_tokens", "remove_comments": True, "ignore_whitespace": True,
        "ignore_formatting": True, "preserve_identifiers": True, "preserve_literals": True,
    }
    if any(screening.get(key) != value for key, value in required_screening.items()):
        raise ValueError("Unsupported negative screening token configuration")
    extractor = CppFeatureExtractor()

    @lru_cache(maxsize=None)
    def unique_tokens(sample_id: str) -> frozenset[str] | None:
        try:
            return frozenset(extractor.tokens(by_id[sample_id].source_text, require_valid=True))
        except ValueError:
            return None

    def similarity(left: LoadedSample, right: LoadedSample) -> float:
        left_tokens, right_tokens = unique_tokens(left.sample_id), unique_tokens(right.sample_id)
        if left_tokens is None or right_tokens is None:
            raise ValueError("Negative candidate has invalid C++ tokens")
        return jaccard(left_tokens, right_tokens)

    def passes(left: LoadedSample, right: LoadedSample) -> bool:
        score = similarity(left, right)
        if screening.get("reject_if_score_greater_than_or_equal", True):
            return score < screening["threshold"]
        return score <= screening["threshold"]

    by_split = defaultdict(lambda: defaultdict(list))
    duplicate_groups = {}
    for sample in samples:
        by_split[sample.split][sample.problem_id].append(sample)
        duplicate_groups[sample.sample_id] = sample.content_sha256
        sources[sample.sample_id] = FrozenSource(
            sample.sample_id, sample.problem_id, PairSplit(sample.split), sample.source_text,
        )

    settings = config.get("negative_pairs")
    sampler = NegativePairSampler(NegativePairGenerator(passes), settings["target_per_anchor"])
    negative = []
    sampling_stats = Counter()
    screening_records = {}
    for anchor in samples:
        seed = int(sha256(f"{config.seed}:{anchor.sample_id}".encode())[:8], 16)
        candidates = _candidate_pool(anchor, by_split[anchor.split], settings["max_sampling_attempts"], seed)
        sampled = sampler.sample(anchor, candidates, duplicate_groups=duplicate_groups, seed=seed)
        sampling_stats.update({
            "anchors": 1, "anchors_with_shortfall": int(not sampled.quota_reached),
            "considered": sampled.candidates_seen, "rejected": sampled.candidates_rejected,
        })
        negative.extend(sampled.pairs)
        for pair in sampled.pairs:
            screening_records[pair.pair_id] = {
                "status": "PASS", "method": "token_jaccard",
                "score": similarity(by_id[pair.sample_a_id], by_id[pair.sample_b_id]),
                "threshold": screening["threshold"],
            }

    assembled = PairAssembler().assemble(distinct_positive.values(), negative)
    cross_report = PairCrossValidator().validate_batch(
        assembled.pairs, sources, variants, screening_records, duplicate_groups,
    )
    if cross_report.error_count or cross_report.warning_count:
        first = next(issue for result in cross_report.pair_results for issue in result.issues)
        raise ValueError(f"Candidate validation failed: {first.code}: {first.message} ({first.pair_id})")

    selection = config.get("pair_selection")
    balance = selection["balance_labels_per_split"]
    if balance and selection["target_ratio"] != 1.0:
        raise ValueError("Balanced selection requires target_ratio=1.0")
    selection_config = PairSelectionConfig(
        seed=config.seed, balance_labels=balance,
        prefer_endpoint_diversity=selection["prefer_endpoint_diversity"],
        prefer_problem_balance=selection["prefer_problem_distribution_balance"],
    )
    partition = PairCandidatePartitioner().partition(assembled.pairs)
    quotas = PairLabelQuotaPlanner().plan(partition, selection_config)
    selector = PairFinalSelector()
    selected_pairs = tuple(
        pair
        for quota in quotas
        for pair in selector.select(
            getattr(partition, f"{quota.split}_pairs"), quota, seed=config.seed,
            prefer_endpoint_diversity=selection_config.prefer_endpoint_diversity,
            prefer_problem_balance=selection_config.prefer_problem_balance,
        )
    )
    selected, selection_report = PairSelectionResultAssembler().assemble(
        partition, quotas, selected_pairs, seed=config.seed,
    )
    final_report = FinalDatasetValidator().validate(selected.selected_pairs, selected)
    if final_report.status.value != "PASS":
        raise ValueError(f"Final validation did not pass: {final_report.issues}")

    if input_hashes != {name: sha256(path.read_bytes()) for name, path in input_files.items()}:
        raise ValueError("Phase I metadata or registry changed while freezing pairs")
    endpoint_ids = {sample_id for pair in selected_pairs for sample_id in pair.canonical_key}
    with staged_run(output) as stage:
        write_csv(stage / "candidates/assembled_candidates.csv", PAIR_COLUMNS, map(pair_row, assembled.pairs))
        write_csv(stage / "reports/negative_screening.csv", ("pair_id", "status", "method", "score", "threshold"), (
            {"pair_id": pair.pair_id, **screening_records[pair.pair_id]} for pair in assembled.pairs if pair.label == 0
        ))
        write_json(stage / "reports/generation.json", {
            "candidates": assembled.total_count, "duplicates_removed": assembled.duplicate_pair_count,
            "positives": len(distinct_positive), "duplicate_variant_contents": positive.pairs_generated - len(distinct_positive),
            "negative_sampling": dict(sampling_stats),
            "validation": cross_report.to_dict(),
        })
        write_json(stage / "reports/selection.json", selection_report.to_dict())
        write_json(stage / "reports/final_validation.json", asdict(final_report))
        write_json(stage / "configs/pair_generation_config.json", config.raw)
        write_snapshot(stage, selected_pairs, {sample_id: sources[sample_id] for sample_id in endpoint_ids}, provenance={
            "run_id": output.name, "dataset": config.dataset_name, "seed": config.seed,
            "started_at": started_at, "finished_at": datetime.now(timezone.utc).isoformat(),
            "python_version": sys.version.split()[0], "inputs_sha256": input_hashes,
            "config_sha256": sha256((stage / "configs/pair_generation_config.json").read_bytes()),
            "pipeline_version": config.get("pipeline_version"),
        })
    return len(selected_pairs)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("config/pair_generation_config.json"))
    parser.add_argument("--dataset-root", type=Path)
    parser.add_argument("--registry-path", type=Path)
    parser.add_argument("--variants-root", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        config = PairGenerationConfig(args.config)
        root = args.dataset_root or config.resolve_path("dataset", "processed_dir")
        count = freeze_pairs(
            root, args.registry_path or root / "metadata/variant_registry.csv", args.variants_root or root / "variants",
            config, args.output,
        )
    except (OSError, ValueError, KeyError, VariantRegistryError, VariantSourceLoaderError) as error:
        parser.exit(1, f"Could not freeze pairs: {error}\n")
    print(f"Frozen {count} pairs in {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
