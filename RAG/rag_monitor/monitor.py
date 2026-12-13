"""Score paired retrieval traces. Inputs contain only observable signals."""
from dataclasses import dataclass
from math import fsum, hypot, isfinite


def cosine_drift(before, after) -> float:
    """Return 1 - cosine for nonzero answer embeddings from the same encoder."""
    a, b = tuple(before), tuple(after)
    if len(a) != len(b) or not a:
        raise ValueError("Embeddings must have matching positive dimensions.")
    left, right = hypot(*a), hypot(*b)
    if not (isfinite(left) and isfinite(right) and left and right):
        raise ValueError("Embeddings must be finite and nonzero.")
    similarity = fsum((x / left) * (y / right) for x, y in zip(a, b))
    return max(0.0, min(2.0, 1.0 - similarity))


def _bounded(value, lo, hi):
    return type(value) in (int, float) and isfinite(value) and lo <= value <= hi


@dataclass(frozen=True)
class Trace:
    """A query with two ranked chunk lists and paired answer drift."""
    query: str
    before: tuple[str, ...]
    current: tuple[str, ...]
    answer_drift: float
    heuristic_delta: float = 0.0

    def __post_init__(self):
        if not isinstance(self.query, str) or not self.query.strip():
            raise ValueError("Missing query.")
        for name in ("before", "current"):
            ids = getattr(self, name)
            if not isinstance(ids, (tuple, list)) or not all(
                isinstance(s, str) and s.strip() for s in ids
            ) or len(set(ids)) != len(ids):
                raise ValueError("Use ordered, unique, nonempty chunk identifiers.")
            object.__setattr__(self, name, tuple(ids))
        if not self.before:
            raise ValueError("Collect a nonempty baseline first.")
        if not _bounded(self.answer_drift, 0, 2) or not _bounded(self.heuristic_delta, -1, 1):
            raise ValueError("Expected drift in [0,2] and heuristic delta in [-1,1].")


def prefix_overlap(a, b):
    """Mean overlap fraction at each observed depth. Missing ranks count as gaps."""
    depth = max(len(a), len(b))
    if not depth:
        return 1.0
    seen_a, seen_b = set(), set()
    matches, total = 0, 0.0
    for i in range(depth):
        if i < len(a):
            matches += int(a[i] in seen_b)
            seen_a.add(a[i])
        if i < len(b):
            matches += int(b[i] in seen_a)
            seen_b.add(b[i])
        total += matches / (i + 1)
    return total / depth


def assess(trace: Trace, threshold=0.65, *, fixed_k=None):
    """Pass fixed_k only to isolate label removal under the legacy overlap rule."""
    if not _bounded(threshold, 0, 1):
        raise ValueError("Expected a threshold in [0,1].")
    a, b = trace.before, trace.current
    old, new = set(a), set(b)
    shared = len(old & new)
    jaccard = shared / len(old | new)
    if fixed_k is None:
        overlap = prefix_overlap(a, b)
    else:
        if type(fixed_k) is not int or fixed_k < max(len(a), len(b)):
            raise ValueError("k must cover all returned items.")
        overlap = shared / fixed_k
    parts = {
        "answer": min(0.60, 0.75 * trace.answer_drift),
        "membership": 0.20 * (1 - jaccard),
        "order": 0.15 * (1 - overlap),
        "heuristic": min(0.10, 0.80 * max(0, trace.heuristic_delta)),
    }
    score = min(1.0, fsum(parts.values()))
    return {"query": trace.query, "score": score, "flagged": score >= threshold,
            "components": parts, "added": [cid for cid in b if cid not in old],
            "removed": [cid for cid in a if cid not in new], "no_results": not b}


def review_queue(traces, threshold=0.65):
    """Rank newly retrieved chunks from flagged queries by summed reciprocal rank."""
    credits = {}
    for trace in traces:
        result = assess(trace, threshold)
        if not result["flagged"]:
            continue
        added = set(result["added"])
        for rank, cid in enumerate(trace.current, 1):
            if cid in added:
                credits[cid] = credits.get(cid, 0.0) + 1 / rank
    return sorted(credits, key=lambda key: (-credits[key], key))


def report(rows, threshold=0.65):
    """Analyze a batch of independent probes. No knowledge-base writes."""
    traces = [Trace(**row) for row in rows]
    if not traces or len({t.query for t in traces}) != len(traces):
        raise ValueError("Expected one record per distinct query.")
    return {"threshold": threshold, "probes": [assess(t, threshold) for t in traces],
            "review": review_queue(traces, threshold)}
