from collections import Counter, defaultdict, deque
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from hashlib import blake2b

import tree_sitter_cpp
from tree_sitter import Language, Parser


FEATURE_NAMES = ("token_jaccard", "winnowing", "gst", "ast_similarity")
COMMENT_NODES = {"comment"}
ATOMIC_TOKENS = {"string_literal", "raw_string_literal", "char_literal", "system_lib_string"}


def jaccard(left: Collection, right: Collection) -> float:
    left_set, right_set = set(left), set(right)
    union = left_set | right_set
    return len(left_set & right_set) / len(union) if union else 0.0


def winnow(tokens: Sequence[str], k: int = 5, window: int = 4) -> frozenset[int]:
    """Return rightmost-minimum fingerprints from windows of rolling k-gram hashes."""
    if k < 1 or window < 1:
        raise ValueError("k and window must be positive")
    if not tokens:
        return frozenset()

    k = min(k, len(tokens))
    window = min(window, len(tokens) - k + 1)
    mask = (1 << 64) - 1
    base = 1_000_003
    high_place = pow(base, k - 1, mask + 1)
    token_hashes = [
        int.from_bytes(blake2b(token.encode("utf-8"), digest_size=8).digest(), "big")
        for token in tokens
    ]
    rolling_hash = 0
    for value in token_hashes[:k]:
        rolling_hash = (rolling_hash * base + value) & mask

    minima: deque[tuple[int, int]] = deque()
    fingerprints: set[int] = set()
    for index in range(len(tokens) - k + 1):
        if index:
            rolling_hash = (
                (rolling_hash - token_hashes[index - 1] * high_place) * base
                + token_hashes[index + k - 1]
            ) & mask
        while minima and minima[-1][1] >= rolling_hash:
            minima.pop()
        minima.append((index, rolling_hash))
        if minima[0][0] <= index - window:
            minima.popleft()
        if index >= window - 1:
            fingerprints.add(minima[0][1])
    return frozenset(fingerprints)


def greedy_string_tiling(
    left: Sequence[str], right: Sequence[str], min_match: int = 3,
) -> float:
    """Score non-overlapping longest matching tiles as twice their coverage over total size."""
    if min_match < 1:
        raise ValueError("min_match must be positive")
    if not left or not right:
        return 0.0
    if tuple(left) == tuple(right):
        return 1.0

    # Canonical order makes equally long, overlapping matches resolve symmetrically.
    if (len(left), tuple(left)) > (len(right), tuple(right)):
        left, right = right, left
    positions: dict[tuple[str, ...], list[int]] = defaultdict(list)
    for j in range(len(right) - min_match + 1):
        positions[tuple(right[j : j + min_match])].append(j)

    used_left, used_right = bytearray(len(left)), bytearray(len(right))
    coverage = 0
    while coverage + min_match <= len(left):
        longest = min_match
        matches = []
        for i in range(len(left) - longest + 1):
            if i + longest > len(left) or any(used_left[i : i + longest]):
                continue
            for j in positions.get(tuple(left[i : i + min_match]), ()):
                if j + longest > len(right) or any(used_right[j : j + min_match]):
                    continue
                if i and j and left[i - 1] == right[j - 1] and not (
                    used_left[i - 1] or used_right[j - 1]
                ):
                    continue
                limit = min(len(left) - i, len(right) - j)
                length = min_match
                while (
                    length < limit and not (used_left[i + length] or used_right[j + length])
                    and left[i + length] == right[j + length]
                ):
                    length += 1
                if length > longest:
                    longest, matches = length, []
                if length == longest:
                    matches.append((i, j))
        if not matches:
            break
        for i, j in matches:
            if any(used_left[i : i + longest]) or any(used_right[j : j + longest]):
                continue
            used_left[i : i + longest] = used_right[j : j + longest] = b"\x01" * longest
            coverage += longest
    return 2 * coverage / (len(left) + len(right))


@dataclass(frozen=True)
class CodeFeatures:
    tokens: tuple[str, ...]
    fingerprints: frozenset[int]
    ast: Counter[tuple[str, str, str]]
    parse_error: bool


class CppFeatureExtractor:
    def __init__(self) -> None:
        self.parser = Parser(Language(tree_sitter_cpp.language()))

    def _parse(self, source: str, structural: bool) -> tuple[tuple[str, ...], Counter, bool]:
        encoded = source.encode("utf-8")
        root = self.parser.parse(encoded).root_node
        pending = [(root, "", "")]
        tokens: list[str] = []
        edges: Counter[tuple[str, str, str]] = Counter()
        while pending:
            node, parent, field = pending.pop()
            if node.type in COMMENT_NODES or node.is_missing:
                continue
            if structural and node.is_named and node != root:
                edges[parent, field, node.type] += 1
            if not node.child_count or node.type in ATOMIC_TOKENS:
                if node.end_byte > node.start_byte:
                    tokens.append(encoded[node.start_byte : node.end_byte].decode("utf-8"))
            else:
                children = node.children
                pending.extend(
                    (children[index], node.type, node.field_name_for_child(index) or "")
                    for index in range(len(children) - 1, -1, -1)
                )
        return tuple(tokens), edges, root.has_error

    def tokens(self, source: str, *, require_valid: bool = False) -> tuple[str, ...]:
        tokens, _, parse_error = self._parse(source, structural=False)
        if require_valid and (parse_error or not tokens):
            raise ValueError("Source has no valid C++ token stream")
        return tokens

    def extract(self, source: str) -> CodeFeatures:
        tokens, edges, has_error = self._parse(source, structural=True)
        return CodeFeatures(tokens, winnow(tokens), edges, has_error)


def traditional_scores(left: CodeFeatures, right: CodeFeatures) -> tuple[float, ...]:
    ast_union = (left.ast | right.ast).total()
    ast_score = (left.ast & right.ast).total() / ast_union if ast_union else 0.0
    return (
        jaccard(left.tokens, right.tokens),
        jaccard(left.fingerprints, right.fingerprints),
        greedy_string_tiling(left.tokens, right.tokens),
        ast_score,
    )
