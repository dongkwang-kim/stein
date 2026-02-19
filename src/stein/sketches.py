from __future__ import annotations

import hashlib
import math
from collections import Counter
from dataclasses import dataclass
from typing import Iterable, Sequence


@dataclass
class ColumnSketch:
    approx_distinct: int
    null_rate: float
    entropy: float
    topk_hashes: tuple[str, ...]
    minhash: tuple[int, ...]
    uniqueness_ratio: float
    numeric_min: float | None = None
    numeric_max: float | None = None
    q25: float | None = None
    q50: float | None = None
    q75: float | None = None


def _stable_hash(value: str) -> int:
    return int(hashlib.sha256(value.encode("utf-8")).hexdigest()[:16], 16)


def _minhash(values: Sequence[str], num_perm: int = 32) -> tuple[int, ...]:
    if not values:
        return tuple([0] * num_perm)
    mins: list[int] = []
    for i in range(num_perm):
        salt = f"perm_{i}:"
        mins.append(min(_stable_hash(salt + v) for v in values))
    return tuple(mins)


def _entropy(counter: Counter[str]) -> float:
    total = sum(counter.values())
    if total == 0:
        return 0.0
    ent = 0.0
    for c in counter.values():
        p = c / total
        ent -= p * math.log(max(p, 1e-12), 2)
    return ent


def build_column_sketch(values: Iterable[object], topk: int = 10) -> ColumnSketch:
    raw = list(values)
    n = len(raw)
    if n == 0:
        return ColumnSketch(0, 1.0, 0.0, tuple(), tuple([0] * 32), 0.0)

    normalized = ["__NULL__" if v is None else str(v).strip().lower() for v in raw]
    null_count = sum(v == "__NULL__" for v in normalized)
    non_null = [v for v in normalized if v != "__NULL__"]
    counter = Counter(non_null)

    top_vals = [k for k, _ in counter.most_common(topk)]
    topk_hashes = tuple(hashlib.md5(v.encode("utf-8")).hexdigest()[:8] for v in top_vals)

    minhash = _minhash(sorted(set(non_null)))
    distinct = len(set(non_null))
    uniqueness = distinct / max(1, len(non_null))

    # numeric stats if at least half parse as float
    numeric: list[float] = []
    for v in non_null:
        try:
            numeric.append(float(v))
        except ValueError:
            pass

    numeric_stats = (None, None, None, None, None)
    if numeric and len(numeric) >= max(1, len(non_null) // 2):
        numeric = sorted(numeric)
        q = lambda p: numeric[min(int((len(numeric) - 1) * p), len(numeric) - 1)]
        numeric_stats = (numeric[0], numeric[-1], q(0.25), q(0.50), q(0.75))

    return ColumnSketch(
        approx_distinct=distinct,
        null_rate=null_count / n,
        entropy=_entropy(counter),
        topk_hashes=topk_hashes,
        minhash=minhash,
        uniqueness_ratio=uniqueness,
        numeric_min=numeric_stats[0],
        numeric_max=numeric_stats[1],
        q25=numeric_stats[2],
        q50=numeric_stats[3],
        q75=numeric_stats[4],
    )


def jaccard_minhash_estimate(a: ColumnSketch, b: ColumnSketch) -> float:
    if not a.minhash or not b.minhash:
        return 0.0
    matches = sum(1 for x, y in zip(a.minhash, b.minhash) if x == y)
    return matches / min(len(a.minhash), len(b.minhash))
