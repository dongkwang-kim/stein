from __future__ import annotations

from dataclasses import dataclass

from .model import QueryConditionedJoinability, SetScorer, estimate_execution_likelihood, text_overlap_score
from .types import JoinEdge, Query, SchemaGraph, Table, TableSet


def _pair_key(left_table: str, right_table: str) -> str:
    a, b = sorted([left_table, right_table])
    return f"{a}-{b}"


def _edge_identity(edge: JoinEdge) -> tuple[str, str, str, str]:
    # (revision) canonicalize undirected table pair to prevent duplicate edge paths.
    if (edge.left_table, edge.left_col) <= (edge.right_table, edge.right_col):
        return (edge.left_table, edge.left_col, edge.right_table, edge.right_col)
    return (edge.right_table, edge.right_col, edge.left_table, edge.left_col)


@dataclass
class RetrievalConfig:
    top_n_seeds: int = 5
    beam_width: int = 4
    max_tables: int = 6
    join_threshold: float = 0.45
    top_h_join_hypotheses: int = 1


class RetrieveExpandScore:
    def __init__(self, config: RetrievalConfig, scorer: SetScorer, join_model: QueryConditionedJoinability):
        self.config = config
        self.scorer = scorer
        self.join_model = join_model

    def _seed_tables(self, query: Query, graph: SchemaGraph) -> list[Table]:
        ranked = sorted(graph.tables.values(), key=lambda t: text_overlap_score(query, t), reverse=True)
        return ranked[: self.config.top_n_seeds]

    def _expand_once(
        self,
        query: Query,
        graph: SchemaGraph,
        curr_tables: list[str],
        curr_edges: list[JoinEdge],
    ) -> list[tuple[list[str], list[JoinEdge], dict[str, list[tuple[str, str, float]]]]]:
        proposals: list[tuple[list[str], list[JoinEdge], dict[str, list[tuple[str, str, float]]]]] = []
        frontier = set(curr_tables)
        seen_edge_ids = {_edge_identity(e) for e in curr_edges}

        for t in list(frontier):
            for graph_edge in graph.neighbors(t):
                other = graph_edge.right_table if graph_edge.left_table == t else graph_edge.left_table
                if other in frontier:
                    continue

                predicted_h = self.join_model.score_table_hypotheses(
                    t,
                    other,
                    query,
                    top_h=self.config.top_h_join_hypotheses,
                )
                all_candidates = [graph_edge] + predicted_h
                all_candidates.sort(key=lambda e: e.score, reverse=True)
                filtered = [e for e in all_candidates if e.score >= self.config.join_threshold]
                if not filtered:
                    continue

                best = filtered[0]
                edge_id = _edge_identity(best)
                if edge_id in seen_edge_ids:
                    continue

                new_tables = sorted(frontier | {other})
                hypotheses = [(e.left_col, e.right_col, e.score) for e in filtered[: self.config.top_h_join_hypotheses]]
                proposals.append((new_tables, curr_edges + [best], {_pair_key(t, other): hypotheses}))

        return proposals

    def _score_set(self, query: Query, graph: SchemaGraph, tables: list[str], edges: list[JoinEdge]) -> float:
        table_objs = [graph.tables[t] for t in tables]
        coverage = sum(text_overlap_score(query, t) for t in table_objs) / max(1, len(table_objs))
        coherence = sum(e.score for e in edges) / max(1, len(edges))
        exec_lik = estimate_execution_likelihood(coverage, coherence, len(tables))
        return self.scorer.score(query, table_objs, edges, exec_lik, estimated_tokens=64 * len(tables))

    def run(self, query: Query, graph: SchemaGraph) -> list[TableSet]:
        seeds = self._seed_tables(query, graph)
        beam: list[tuple[list[str], list[JoinEdge], dict[str, list[tuple[str, str, float]]]]] = [([s.name], [], {}) for s in seeds]
        completed: list[TableSet] = []

        for _ in range(max(1, self.config.max_tables - 1)):
            candidates: list[tuple[float, list[str], list[JoinEdge], dict[str, list[tuple[str, str, float]]]]] = []
            for tables, edges, hyps in beam:
                expansions = self._expand_once(query, graph, tables, edges)
                if not expansions:
                    score = self._score_set(query, graph, tables, edges)
                    join_hints = {f"{e.left_table}-{e.right_table}": (e.left_col, e.right_col) for e in edges}
                    completed.append(TableSet(tables=tables, edges=edges, join_hints=join_hints, score=score, join_hypotheses=hyps))
                    continue

                for new_tables, new_edges, new_h in expansions:
                    merged_h = dict(hyps)
                    merged_h.update(new_h)
                    score = self._score_set(query, graph, new_tables, new_edges)
                    candidates.append((score, new_tables, new_edges, merged_h))

            if not candidates:
                break
            candidates.sort(key=lambda x: x[0], reverse=True)
            beam = [(t, e, h) for _, t, e, h in candidates[: self.config.beam_width]]

        for tables, edges, hyps in beam:
            score = self._score_set(query, graph, tables, edges)
            join_hints = {f"{e.left_table}-{e.right_table}": (e.left_col, e.right_col) for e in edges}
            completed.append(TableSet(tables=tables, edges=edges, join_hints=join_hints, score=score, join_hypotheses=hyps))

        uniq: dict[tuple[str, ...], TableSet] = {}
        for c in completed:
            key = tuple(c.tables)
            prev = uniq.get(key)
            if prev is None or c.score > prev.score:
                uniq[key] = c
        return sorted(uniq.values(), key=lambda s: s.score, reverse=True)
