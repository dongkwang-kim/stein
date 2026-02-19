from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Sequence

from .sketches import ColumnSketch, jaccard_minhash_estimate
from .types import Column, JoinEdge, SchemaGraph, Table


@dataclass
class ColumnProfile:
    column: Column
    sketch: ColumnSketch


def _name_similarity(a: str, b: str) -> float:
    a_tokens = set(a.lower().replace("_", " ").split())
    b_tokens = set(b.lower().replace("_", " ").split())
    if not a_tokens or not b_tokens:
        return 0.0
    return len(a_tokens & b_tokens) / len(a_tokens | b_tokens)


def plausible_join_score(left: ColumnProfile, right: ColumnProfile) -> float:
    name_sim = _name_similarity(left.column.name, right.column.name)
    type_bonus = 1.0 if left.column.dtype == right.column.dtype else 0.7
    overlap = jaccard_minhash_estimate(left.sketch, right.sketch)
    key_bonus = 0.5 * (left.sketch.uniqueness_ratio + right.sketch.uniqueness_ratio)
    return (0.35 * name_sim + 0.45 * overlap + 0.20 * key_bonus) * type_bonus


def build_candidate_graph(
    tables: Sequence[Table],
    explicit_edges: Iterable[JoinEdge],
    profiles_by_table: Dict[str, List[ColumnProfile]],
    threshold: float = 0.45,
) -> SchemaGraph:
    graph = SchemaGraph(tables={t.name: t for t in tables}, edges=list(explicit_edges))

    existing_pairs = {
        tuple(sorted((e.left_table, e.right_table, e.left_col, e.right_col)))
        for e in graph.edges
    }

    table_list = list(tables)
    for i, lt in enumerate(table_list):
        for rt in table_list[i + 1 :]:
            best: JoinEdge | None = None
            for lc in profiles_by_table.get(lt.name, []):
                for rc in profiles_by_table.get(rt.name, []):
                    if lc.column.dtype != rc.column.dtype:
                        continue
                    score = plausible_join_score(lc, rc)
                    if best is None or score > best.score:
                        best = JoinEdge(
                            left_table=lt.name,
                            right_table=rt.name,
                            left_col=lc.column.name,
                            right_col=rc.column.name,
                            score=score,
                            source="plausible",
                        )
            if best and best.score >= threshold:
                key = tuple(sorted((best.left_table, best.right_table, best.left_col, best.right_col)))
                if key not in existing_pairs:
                    graph.edges.append(best)
    return graph
