from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Sequence


@dataclass(frozen=True)
class Column:
    table: str
    name: str
    dtype: str

    @property
    def fqdn(self) -> str:
        return f"{self.table}.{self.name}"


@dataclass
class Table:
    name: str
    columns: List[Column]
    description: str = ""


@dataclass(frozen=True)
class JoinEdge:
    left_table: str
    right_table: str
    left_col: str
    right_col: str
    score: float
    source: str  # fkpk | plausible | predicted


@dataclass
class SchemaGraph:
    tables: Dict[str, Table]
    edges: List[JoinEdge] = field(default_factory=list)

    def neighbors(self, table_name: str) -> List[JoinEdge]:
        return [e for e in self.edges if e.left_table == table_name or e.right_table == table_name]


@dataclass
class Query:
    text: str
    facets: Sequence[str] = field(default_factory=list)


@dataclass
class TableSet:
    tables: List[str]
    edges: List[JoinEdge]
    join_hints: Dict[str, tuple[str, str]]
    score: float
    # (revision) carry optional top-H join hypotheses for ambiguous joins.
    join_hypotheses: Dict[str, List[tuple[str, str, float]]] = field(default_factory=dict)


@dataclass
class TrainingExample:
    query: Query
    positive_set: TableSet
    negative_sets: List[TableSet]


@dataclass
class EvalResult:
    table_set_recall: float
    join_edge_accuracy: float
    precision: float
    execution_proxy: float
    diagnostics: Dict[str, Any] = field(default_factory=dict)
