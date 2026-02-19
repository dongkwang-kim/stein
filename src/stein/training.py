from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List

from .types import TableSet, TrainingExample


@dataclass
class RankingLossResult:
    loss: float
    margins: list[float]


def pairwise_hinge_loss(examples: Iterable[TrainingExample], margin: float = 1.0) -> RankingLossResult:
    losses: list[float] = []
    margins: list[float] = []
    for ex in examples:
        pos = ex.positive_set.score
        for neg in ex.negative_sets:
            m = pos - neg.score
            margins.append(m)
            losses.append(max(0.0, margin - m))
    return RankingLossResult(loss=(sum(losses) / max(1, len(losses))), margins=margins)


def mine_counterfactual_negatives(candidates: List[TableSet], positive: TableSet, top_k: int = 3) -> list[TableSet]:
    pos_tables = set(positive.tables)

    def confusability(c: TableSet) -> tuple[float, float]:
        table_overlap = len(pos_tables & set(c.tables)) / max(1, len(pos_tables | set(c.tables)))
        score_gap = abs(positive.score - c.score)
        return (table_overlap, -score_gap)

    negatives = [c for c in candidates if set(c.tables) != pos_tables]
    negatives.sort(key=confusability, reverse=True)
    return negatives[:top_k]
