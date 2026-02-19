from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from .types import EvalResult, JoinEdge, TableSet


@dataclass
class GoldQueryGraph:
    tables: set[str]
    joins: set[tuple[str, str, str, str]]  # lt, lc, rt, rc


def _canonical_edge_key(lt: str, lc: str, rt: str, rc: str) -> tuple[str, str, str, str]:
    # (revision) undirected canonical form avoids penalizing equivalent join orientation.
    if (lt, lc) <= (rt, rc):
        return (lt, lc, rt, rc)
    return (rt, rc, lt, lc)


def _edge_key(e: JoinEdge) -> tuple[str, str, str, str]:
    return _canonical_edge_key(e.left_table, e.left_col, e.right_table, e.right_col)


def evaluate_retrieval(predicted: Sequence[TableSet], gold: GoldQueryGraph, k: int = 5) -> EvalResult:
    topk = predicted[:k]
    table_hit = any(gold.tables.issubset(set(ps.tables)) for ps in topk)
    recalls = 1.0 if table_hit else 0.0

    edge_preds = set()
    for ps in topk:
        edge_preds.update(_edge_key(e) for e in ps.edges)

    gold_edges = {_canonical_edge_key(*j) for j in gold.joins}
    join_acc = len(edge_preds & gold_edges) / max(1, len(gold_edges))

    extra_tables = [len(set(ps.tables) - gold.tables) for ps in topk]
    precision = 1.0 - (sum(extra_tables) / max(1, len(extra_tables) * max(1, len(gold.tables) + 1)))

    execution_proxy = 0.5 * recalls + 0.5 * join_acc
    return EvalResult(
        table_set_recall=recalls,
        join_edge_accuracy=join_acc,
        precision=max(0.0, min(1.0, precision)),
        execution_proxy=execution_proxy,
        diagnostics={"k": k, "num_candidates": len(predicted), "gold_join_edges": len(gold_edges)},
    )


def evaluate_stress_suite(predictions: dict[str, Sequence[TableSet]], golds: dict[str, GoldQueryGraph]) -> dict[str, float]:
    metrics: dict[str, float] = {}
    for split_name in ["schema_twins", "ambiguous_keys", "measure_confounders", "temporal_mismatch"]:
        preds = predictions.get(split_name, [])
        gold = golds.get(split_name)
        if not gold:
            metrics[f"{split_name}_execution_proxy"] = 0.0
            continue
        metrics[f"{split_name}_execution_proxy"] = evaluate_retrieval(preds, gold, k=3).execution_proxy
    metrics["stress_macro_execution_proxy"] = sum(metrics.values()) / max(1, len(metrics))
    return metrics
