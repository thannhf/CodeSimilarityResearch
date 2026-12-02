from __future__ import annotations
import random
from collections import defaultdict
from typing import Any

SPLIT_NAMES = ("train", "validation", "test")

class SourceSplitError(RuntimeError):
    """Raised when source splitting cannot be completed."""

def _build_groups(samples: list[dict], duplicate_groups: list[dict]) -> tuple[list[dict], int]:
    """Build indivisible components: problems joined by cross-problem duplicate groups."""
    sample_ids = {str(sample["sample_id"]) for sample in samples}
    sample_to_problem: dict[str, str] = {}
    problems: set[str] = set()
    for sample in samples:
        sid = str(sample["sample_id"])
        raw_pid = sample.get("problem_id")
        if raw_pid is None or not str(raw_pid).strip():
            raise SourceSplitError(f"Sample has missing/empty problem_id: {sid}")
        pid = str(raw_pid)
        sample_to_problem[sid] = pid
        problems.add(pid)

    # Union-find: problem IDs linked by duplicate groups share one split.
    parent = {pid: pid for pid in problems}
    def find(pid: str) -> str:
        while parent[pid] != pid:
            parent[pid] = parent[parent[pid]]
            pid = parent[pid]
        return pid
    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            # Deterministic root choice independent of input order.
            if ra < rb:
                parent[rb] = ra
            else:
                parent[ra] = rb

    seen_group_ids: set[str] = set()
    seen_group_members: dict[str, str] = {}
    cross_problem_duplicate_groups = 0
    for duplicate_group in duplicate_groups:
        group_id = str(duplicate_group.get("duplicate_group_id", "")).strip()
        if not group_id:
            raise SourceSplitError("Duplicate group has missing/empty duplicate_group_id")
        if group_id in seen_group_ids:
            raise SourceSplitError(f"Duplicate duplicate_group_id: {group_id}")
        seen_group_ids.add(group_id)
        raw_members = duplicate_group.get("sample_ids")
        if raw_members is None:
            raise SourceSplitError(f"Duplicate group missing sample_ids: {group_id}")
        members = [str(sid) for sid in raw_members]
        if not members:
            raise SourceSplitError(f"Duplicate group is empty: {group_id}")
        member_problems = []
        for sid in members:
            if sid not in sample_ids:
                raise SourceSplitError(f"Duplicate group references unknown sample: {sid}")
            if sid in seen_group_members:
                raise SourceSplitError(f"Sample belongs to multiple duplicate groups: {sid}")
            seen_group_members[sid] = group_id
            member_problems.append(sample_to_problem[sid])
        if len(set(member_problems)) > 1:
            cross_problem_duplicate_groups += 1
        for pid in member_problems[1:]:
            union(member_problems[0], pid)

    component_members: dict[str, list[dict]] = defaultdict(list)
    component_problem_ids: dict[str, set[str]] = defaultdict(set)
    for sample in samples:
        pid = sample_to_problem[str(sample["sample_id"])]
        component_id = find(pid)
        component_members[component_id].append(sample)
        component_problem_ids[component_id].add(pid)

    result = []
    for component_id, members in component_members.items():
        problem_counts: dict[str, int] = defaultdict(int)
        for member in members:
            problem_counts[str(member["problem_id"])] += 1
        result.append({
            "group_id": component_id,
            "members": members,
            "size": len(members),
            "problem_counts": dict(problem_counts),
            "component_problem_ids": sorted(component_problem_ids[component_id]),
        })
    # Return extra audit info with the internal groups.
    return result, cross_problem_duplicate_groups

def _assignment_delta(
    split_name: str,
    group: dict,
    counts: dict[str, int],
    global_targets: dict[str, float],
    problem_split_counts: dict[str, int],
    problem_targets: dict[str, float],
) -> float:
    """Compute incremental normalized squared deviation cost."""
    # Problem-count balancing is primary because problems are now indivisible.
    group_problem_count = len(group["component_problem_ids"])
    current_problem_count = problem_split_counts[split_name]
    target_problem_count = problem_targets[split_name]
    new_problem_count = current_problem_count + group_problem_count
    delta = ((new_problem_count - target_problem_count) / max(target_problem_count, 1.0)) ** 2 - (
        (current_problem_count - target_problem_count) / max(target_problem_count, 1.0)
    ) ** 2

    # Sample-count balance remains as a lower-weight secondary objective.
    new_global = counts[split_name] + group["size"]
    target_global = global_targets[split_name]
    sample_delta = ((new_global - target_global) / max(target_global, 1.0)) ** 2 - (
        (counts[split_name] - target_global) / max(target_global, 1.0)
    ) ** 2
    return delta + 0.20 * sample_delta

def assign_source_splits(
    samples: list[dict],
    duplicate_groups: list[dict],
    ratios: dict[str, float],
    seed: int,
) -> tuple[dict[str, str], dict[str, Any]]:
    """Assign samples with hard problem isolation and duplicate-group constraints.


    A problem is indivisible. Cross-problem duplicate groups merge the involved
    problems into one split component. Ratios are best-effort under these constraints.
    """
    if not samples:
        raise SourceSplitError("Samples list is empty.")
    if set(ratios) != set(SPLIT_NAMES):
        raise SourceSplitError("Ratios must contain train, validation, and test.")
    if any(value <= 0 for value in ratios.values()):
        raise SourceSplitError("All split ratios must be positive.")
    if abs(sum(ratios.values()) - 1.0) > 1e-8:
        raise SourceSplitError("Split ratios must sum to 1.0.")

    sample_ids = [str(sample["sample_id"]) for sample in samples]
    if len(sample_ids) != len(set(sample_ids)):
        raise SourceSplitError("Duplicate sample_id found in input.")

    groups, cross_problem_duplicate_groups = _build_groups(samples, duplicate_groups)
    total_samples = len(samples)
    global_targets = {split: total_samples * ratios[split] for split in SPLIT_NAMES}
    total_per_problem: dict[str, int] = defaultdict(int)
    for sample in samples:
        total_per_problem[str(sample["problem_id"])] += 1
    problem_targets = {split: len(total_per_problem) * ratios[split] for split in SPLIT_NAMES}

    rng = random.Random(seed)
    rng.shuffle(groups)
    groups.sort(key=lambda group: (-group["size"], -len(group["problem_counts"])))
    counts = {split: 0 for split in SPLIT_NAMES}
    problem_counts = {pid: {split: 0 for split in SPLIT_NAMES} for pid in total_per_problem}
    problem_split_counts = {split: 0 for split in SPLIT_NAMES}
    assignments: dict[str, str] = {}


    for group_index, group in enumerate(groups):
        missing_splits = [split for split in SPLIT_NAMES if problem_split_counts[split] == 0]
        remaining_components = len(groups) - group_index
        eligible_splits = missing_splits if len(missing_splits) > 0 and remaining_components >= len(missing_splits) else list(SPLIT_NAMES)
        costs = {
            split: _assignment_delta(split, group, counts, global_targets, problem_split_counts, problem_targets)
            for split in eligible_splits
        }
        best_cost = min(costs.values())
        best_splits = [split for split, cost in costs.items() if abs(cost - best_cost) <= 1e-12]
        selected_split = rng.choice(best_splits)
        counts[selected_split] += group["size"]
        problem_split_counts[selected_split] += len(group["component_problem_ids"])
        for pid, group_count in group["problem_counts"].items():
            problem_counts[pid][selected_split] += group_count
        for member in group["members"]:
            assignments[str(member["sample_id"])] = selected_split

    if len(assignments) != total_samples:
        raise SourceSplitError("Split assignment does not cover all samples.")
    report = {
        "seed": seed,
        "ratios": dict(ratios),
        "total_samples": total_samples,
        "total_groups": len(groups),
        "total_problem_components": len(groups),
        "duplicate_groups": len(duplicate_groups),
        "cross_problem_duplicate_groups": cross_problem_duplicate_groups,
        "split_counts": counts,
        "split_actual_ratios": {split: counts[split] / total_samples for split in SPLIT_NAMES},
        "problem_counts": dict(problem_counts),
        "problem_split_counts": problem_split_counts,
        "problem_targets": problem_targets,
    }
    return assignments, report
