from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass
from typing import Dict, List, Sequence

from .graph_builder import ColumnProfile
from .sketches import jaccard_minhash_estimate
from .types import JoinEdge, Query, Table


def _tokenize(text: str) -> list[str]:
    return [t for t in text.lower().replace("_", " ").split() if t]


def text_overlap_score(query: Query, table: Table) -> float:
    q = Counter(_tokenize(query.text) + [f.lower() for f in query.facets])
    t = Counter(_tokenize(table.name + " " + table.description + " " + " ".join(c.name for c in table.columns)))
    if not q or not t:
        return 0.0
    inter = sum((q & t).values())
    return inter / max(1, sum(q.values()))


@dataclass
class QueryConditionedJoinability:
    profiles_by_table: Dict[str, List[ColumnProfile]]

    def score_columns(self, left: ColumnProfile, right: ColumnProfile, query: Query) -> float:
        query_tokens = set(_tokenize(query.text) + [x.lower() for x in query.facets])
        col_match = float(bool(set(_tokenize(left.column.name)) & query_tokens)) + float(
            bool(set(_tokenize(right.column.name)) & query_tokens)
        )
        overlap = jaccard_minhash_estimate(left.sketch, right.sketch)
        uniqueness = 0.5 * (left.sketch.uniqueness_ratio + right.sketch.uniqueness_ratio)
        type_gate = 1.0 if left.column.dtype == right.column.dtype else 0.2
        raw = 0.40 * overlap + 0.35 * uniqueness + 0.25 * min(col_match, 1.0)
        return 1 / (1 + math.exp(-4.0 * (raw - 0.45))) * type_gate

    def score_table_hypotheses(self, left_table: str, right_table: str, query: Query, top_h: int = 1) -> list[JoinEdge]:
        candidates: list[JoinEdge] = []
        for lc in self.profiles_by_table.get(left_table, []):
            for rc in self.profiles_by_table.get(right_table, []):
                s = self.score_columns(lc, rc, query)
                candidates.append(
                    JoinEdge(
                        left_table=left_table,
                        right_table=right_table,
                        left_col=lc.column.name,
                        right_col=rc.column.name,
                        score=s,
                        source="predicted",
                    )
                )
        candidates.sort(key=lambda e: e.score, reverse=True)
        return candidates[: max(1, top_h)]

    def score_tables(self, left_table: str, right_table: str, query: Query) -> JoinEdge | None:
        hypotheses = self.score_table_hypotheses(left_table, right_table, query, top_h=1)
        return hypotheses[0] if hypotheses else None


@dataclass
class SetScorer:
    alpha: float = 1.2
    beta: float = 1.0
    gamma: float = 1.1
    delta: float = 0.4
    lam: float = 0.25

    def score(
        self,
        query: Query,
        tables: Sequence[Table],
        edges: Sequence[JoinEdge],
        execution_likelihood: float,
        estimated_tokens: int,
    ) -> float:
        coverage = sum(text_overlap_score(query, t) for t in tables) / max(1, len(tables))
        coherence = sum(e.score for e in edges) / max(1, len(edges))
        redundancy = max(0, len(tables) - len({t.name for t in tables}))
        cost = len(tables) + estimated_tokens / 256
        return (
            self.alpha * coverage
            + self.beta * coherence
            + self.gamma * execution_likelihood
            - self.delta * redundancy
            - self.lam * cost
        )


def estimate_execution_likelihood(coverage: float, coherence: float, size: int) -> float:
    # proxy model intended for bootstrapping and offline ablations
    return max(0.0, min(1.0, 0.5 * coverage + 0.5 * coherence - 0.03 * max(size - 3, 0)))
