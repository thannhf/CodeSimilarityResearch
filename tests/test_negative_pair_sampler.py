
import hashlib
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from src.data.canonical_metadata import CANONICAL_SCHEMA_VERSION
from src.data.negative_pair_generator import NegativePairGenerator
from src.data.negative_pair_sampler import NegativePairSampler


def make_sample(
    sample_id,
    problem_id,
    split="train",
    source_id=None,
    language="CPP",
):
    source_text = f"code for {sample_id}"
    return SimpleNamespace(
        sample_id=sample_id,
        problem_id=str(problem_id),
        split=split,
        source_id=source_id or sample_id,
        original_sample_id=None,
        language=language,
        source_path=f"sources/{problem_id}/{sample_id}.cpp",
        status="success",
        sha256=hashlib.sha256(source_text.encode("utf-8")).hexdigest(),
        schema_version=CANONICAL_SCHEMA_VERSION,
        source_text=source_text,
    )


def audited_groups(*samples):
    return {
        sample.sample_id: None
        for sample in samples
    }


def make_sampler(quota=3):
    generator = NegativePairGenerator(
        similarity_screener=Mock(return_value=True)
    )
    return NegativePairSampler(
        generator=generator,
        quota_per_anchor=quota,
    )


def make_candidates():
    return [
        make_sample("candidate_2a", "2"),
        make_sample("candidate_2b", "2"),
        make_sample("candidate_3a", "3"),
        make_sample("candidate_4a", "4"),
        make_sample("candidate_5a", "5"),
    ]


def test_samples_up_to_quota():
    anchor = make_sample("anchor", "1")
    candidates = make_candidates()

    result = make_sampler(quota=3).sample(
        anchor,
        candidates,
        duplicate_groups=audited_groups(anchor, *candidates),
        seed=42,
    )

    assert result.sampled_count == 3
    assert result.quota_reached is True


def test_prioritizes_distinct_problem_ids():
    anchor = make_sample("anchor", "1")
    candidates = make_candidates()

    result = make_sampler(quota=3).sample(
        anchor,
        candidates,
        duplicate_groups=audited_groups(anchor, *candidates),
        seed=42,
    )

    assert result.unique_problem_count == 3
    assert len(set(result.problem_ids_selected)) == 3


def test_one_pair_per_problem_when_diversity_is_available():
    anchor = make_sample("anchor", "1")
    candidates = make_candidates()

    result = make_sampler(quota=3).sample(
        anchor,
        candidates,
        duplicate_groups=audited_groups(anchor, *candidates),
        seed=42,
    )

    problems = result.problem_ids_selected

    assert len(problems) == 3
    assert len(set(problems)) == 3


def test_partial_quota_when_candidates_are_insufficient():
    anchor = make_sample("anchor", "1")
    candidates = [
        make_sample("candidate_2", "2"),
        make_sample("candidate_3", "3"),
    ]

    result = make_sampler(quota=3).sample(
        anchor,
        candidates,
        duplicate_groups=audited_groups(anchor, *candidates),
        seed=42,
    )

    assert result.sampled_count == 2
    assert result.quota_reached is False
    assert result.quota_remaining == 1


def test_empty_candidates():
    anchor = make_sample("anchor", "1")

    result = make_sampler().sample(
        anchor,
        [],
        duplicate_groups=audited_groups(anchor),
    )

    assert result.sampled_count == 0
    assert result.quota_reached is False
    assert result.quota_remaining == 3
    assert result.candidates_seen == 0
    assert result.candidates_rejected == 0


def test_deterministic_for_same_seed():
    sampler = make_sampler()
    anchor = make_sample("anchor", "1")
    candidates = make_candidates()
    audit = audited_groups(anchor, *candidates)

    first = sampler.sample(
        anchor,
        candidates,
        duplicate_groups=audit,
        seed=123,
    )

    second = sampler.sample(
        anchor,
        candidates,
        duplicate_groups=audit,
        seed=123,
    )

    assert [p.pair_id for p in first.pairs] == [
        p.pair_id for p in second.pairs
    ]


def test_same_seed_is_independent_of_candidate_input_order():
    sampler = make_sampler()
    anchor = make_sample("anchor", "1")
    candidates = make_candidates()
    audit = audited_groups(anchor, *candidates)

    first = sampler.sample(
        anchor,
        candidates,
        duplicate_groups=audit,
        seed=123,
    )

    second = sampler.sample(
        anchor,
        list(reversed(candidates)),
        duplicate_groups=audit,
        seed=123,
    )

    assert {p.pair_id for p in first.pairs} == {
        p.pair_id for p in second.pairs
    }


def test_different_seeds_can_change_sampling():
    anchor = make_sample("anchor", "1")
    candidates = [
        make_sample(f"candidate_{i}", str(i + 2))
        for i in range(10)
    ]

    sampler = make_sampler(quota=3)
    audit = audited_groups(anchor, *candidates)

    first = sampler.sample(
        anchor,
        candidates,
        duplicate_groups=audit,
        seed=10,
    )

    second = sampler.sample(
        anchor,
        candidates,
        duplicate_groups=audit,
        seed=99,
    )

    assert {p.pair_id for p in first.pairs} != {
        p.pair_id for p in second.pairs
    }


def test_fill_quota_when_distinct_problems_are_fewer():
    anchor = make_sample("anchor", "1")
    candidates = [
        make_sample("candidate_2a", "2"),
        make_sample("candidate_2b", "2"),
        make_sample("candidate_3a", "3"),
    ]

    result = make_sampler(quota=3).sample(
        anchor,
        candidates,
        duplicate_groups=audited_groups(anchor, *candidates),
        seed=42,
    )

    assert result.sampled_count == 3
    assert result.unique_problem_count == 2
    assert result.quota_reached is True


def test_sampling_statistics_preserved():
    anchor = make_sample("anchor", "1")
    candidates = make_candidates()

    result = make_sampler().sample(
        anchor,
        candidates,
        duplicate_groups=audited_groups(anchor, *candidates),
        seed=42,
    )

    assert result.candidates_seen == 5
    assert result.candidates_eligible == 5
    assert result.candidates_rejected == 0


def test_rejections_preserved():
    anchor = make_sample("anchor", "1")
    candidates = [
        make_sample("same_problem", "1"),
        make_sample("valid", "2"),
    ]

    result = make_sampler(quota=1).sample(
        anchor,
        candidates,
        duplicate_groups=audited_groups(anchor, *candidates),
        seed=42,
    )

    assert result.candidates_rejected == 1
    assert len(result.rejections) == 1
    assert result.sampled_count == 1


def test_invalid_quota():
    generator = NegativePairGenerator(Mock(return_value=True))

    with pytest.raises(ValueError):
        NegativePairSampler(generator, quota_per_anchor=0)

    with pytest.raises(TypeError):
        NegativePairSampler(generator, quota_per_anchor=1.5)

    with pytest.raises(TypeError):
        NegativePairSampler(generator, quota_per_anchor=True)


def test_invalid_seed_rejected():
    sampler = make_sampler()
    anchor = make_sample("anchor", "1")
    candidate = make_sample("candidate", "2")

    audit = audited_groups(anchor, candidate)

    with pytest.raises(TypeError):
        sampler.sample(
            anchor,
            [candidate],
            duplicate_groups=audit,
            seed=True,
        )

    with pytest.raises(TypeError):
        sampler.sample(
            anchor,
            [candidate],
            duplicate_groups=audit,
            seed="42",
        )


def test_missing_anchor_problem_id_does_not_crash_sampler():
    sampler = make_sampler()

    anchor = make_sample("anchor", "1")
    del anchor.problem_id

    candidate = make_sample("candidate", "2")

    result = sampler.sample(
        anchor,
        [candidate],
        duplicate_groups=audited_groups(anchor, candidate),
        seed=42,
    )

    assert result.sampled_count == 0
    assert result.quota_reached is False
    assert result.candidates_rejected == 1


def test_mapping_anchor_is_supported():
    sampler = make_sampler()

    anchor = vars(make_sample("anchor", "1"))

    candidate = make_sample("candidate", "2")

    result = sampler.sample(
        anchor,
        [candidate],
        duplicate_groups={
            "anchor": None,
            "candidate": None,
        },
        seed=42,
    )

    assert result.sampled_count == 1
    assert result.unique_problem_count == 1


def test_cross_split_candidate_never_sampled():
    sampler = make_sampler()

    anchor = make_sample("anchor", "1", split="train")
    candidate = make_sample("candidate", "2", split="test")

    result = sampler.sample(
        anchor,
        [candidate],
        duplicate_groups=audited_groups(anchor, candidate),
        seed=42,
    )

    assert result.sampled_count == 0
    assert result.candidates_rejected == 1


def test_cross_language_candidate_never_sampled():
    sampler = make_sampler()

    anchor = make_sample("anchor", "1", language="CPP")
    candidate = make_sample("candidate", "2", language="C")

    result = sampler.sample(
        anchor,
        [candidate],
        duplicate_groups=audited_groups(anchor, candidate),
        seed=42,
    )

    assert result.sampled_count == 0
    assert result.candidates_rejected == 1


def test_known_duplicate_group_never_sampled():
    sampler = make_sampler()

    anchor = make_sample("anchor", "1")
    candidate = make_sample("candidate", "2")

    result = sampler.sample(
        anchor,
        [candidate],
        duplicate_groups={
            "anchor": "dup_001",
            "candidate": "dup_001",
        },
        seed=42,
    )

    assert result.sampled_count == 0
    assert result.candidates_rejected == 1


def test_missing_duplicate_group_audit_never_sampled():
    sampler = make_sampler()

    anchor = make_sample("anchor", "1")
    candidate = make_sample("candidate", "2")

    result = sampler.sample(
        anchor,
        [candidate],
        duplicate_groups=None,
        seed=42,
    )

    assert result.sampled_count == 0
    assert result.candidates_rejected == 1
