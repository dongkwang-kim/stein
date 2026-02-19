from stein.evaluation import GoldQueryGraph, evaluate_retrieval
from stein.graph_builder import ColumnProfile, build_candidate_graph
from stein.model import QueryConditionedJoinability, SetScorer
from stein.retrieval import RetrievalConfig, RetrieveExpandScore
from stein.sketches import build_column_sketch
from stein.training import mine_counterfactual_negatives, pairwise_hinge_loss
from stein.types import Column, JoinEdge, Query, Table, TableSet, TrainingExample


def _table(name, cols, description=""):
    columns = [Column(table=name, name=c, dtype=t) for c, t in cols]
    return Table(name=name, columns=columns, description=description)


def test_end_to_end_retrieval_and_eval():
    orders = _table("orders", [("order_id", "int"), ("customer_id", "int"), ("amount", "float")], "sales orders")
    customers = _table("customers", [("customer_id", "int"), ("country", "str")], "customer master by country")
    products = _table("products", [("product_id", "int"), ("category", "str")], "product catalog")

    profiles = {
        "orders": [
            ColumnProfile(orders.columns[0], build_column_sketch([1, 2, 3])),
            ColumnProfile(orders.columns[1], build_column_sketch([10, 11, 12])),
        ],
        "customers": [
            ColumnProfile(customers.columns[0], build_column_sketch([10, 11, 12, 13])),
            ColumnProfile(customers.columns[1], build_column_sketch(["us", "uk", "us"])),
        ],
        "products": [
            ColumnProfile(products.columns[0], build_column_sketch([200, 201, 202])),
            ColumnProfile(products.columns[1], build_column_sketch(["a", "b"])),
        ],
    }

    explicit = [
        JoinEdge("orders", "customers", "customer_id", "customer_id", 0.9, "fkpk"),
    ]
    graph = build_candidate_graph([orders, customers, products], explicit, profiles, threshold=0.5)
    query = Query("total sales by country", facets=["sales", "country"])

    engine = RetrieveExpandScore(
        config=RetrievalConfig(top_n_seeds=2, beam_width=3, max_tables=3, join_threshold=0.5, top_h_join_hypotheses=2),
        scorer=SetScorer(),
        join_model=QueryConditionedJoinability(profiles),
    )
    ranked = engine.run(query, graph)
    assert ranked, "should retrieve at least one set"

    gold = GoldQueryGraph(
        tables={"orders", "customers"},
        joins={("orders", "customer_id", "customers", "customer_id")},
    )
    result = evaluate_retrieval(ranked, gold, k=3)
    assert result.table_set_recall == 1.0
    assert result.join_edge_accuracy >= 1.0
    assert ranked[0].join_hypotheses  # (revision) top-H join hypotheses are populated


def test_retrieval_keeps_existing_edges_across_multi_hop_expansion():
    a = _table("a", [("aid", "int")], "base")
    b = _table("b", [("aid", "int"), ("bid", "int")], "mid")
    c = _table("c", [("bid", "int")], "leaf")

    profiles = {
        "a": [ColumnProfile(a.columns[0], build_column_sketch([1, 2, 3]))],
        "b": [
            ColumnProfile(b.columns[0], build_column_sketch([1, 2, 3])),
            ColumnProfile(b.columns[1], build_column_sketch([8, 9, 10])),
        ],
        "c": [ColumnProfile(c.columns[0], build_column_sketch([8, 9, 10]))],
    }
    explicit = [
        JoinEdge("a", "b", "aid", "aid", 0.95, "fkpk"),
        JoinEdge("b", "c", "bid", "bid", 0.92, "fkpk"),
    ]
    graph = build_candidate_graph([a, b, c], explicit, profiles, threshold=0.5)

    engine = RetrieveExpandScore(
        config=RetrievalConfig(top_n_seeds=1, beam_width=3, max_tables=3, join_threshold=0.5),
        scorer=SetScorer(),
        join_model=QueryConditionedJoinability(profiles),
    )
    ranked = engine.run(Query("find c from a through b", facets=["a", "b", "c"]), graph)
    full = next(x for x in ranked if set(x.tables) == {"a", "b", "c"})
    assert len(full.edges) == 2, "multi-hop retrieval must keep previously chosen edges"


def test_join_edge_accuracy_is_orientation_invariant():
    pred = TableSet(
        tables=["orders", "customers"],
        edges=[JoinEdge("customers", "orders", "customer_id", "customer_id", 0.8, "predicted")],
        join_hints={"customers-orders": ("customer_id", "customer_id")},
        score=1.0,
    )
    gold = GoldQueryGraph(
        tables={"orders", "customers"},
        joins={("orders", "customer_id", "customers", "customer_id")},
    )
    result = evaluate_retrieval([pred], gold, k=1)
    assert result.join_edge_accuracy == 1.0


def test_counterfactual_training_utilities():
    base = JoinEdge("a", "b", "id", "id", 0.8, "predicted")

    pos = TableSet(tables=["a", "b"], edges=[base], join_hints={"a-b": ("id", "id")}, score=2.0)
    neg1 = TableSet(tables=["a", "c"], edges=[base], join_hints={"a-c": ("id", "id")}, score=1.7)
    neg2 = TableSet(tables=["a", "d"], edges=[base], join_hints={"a-d": ("id", "id")}, score=0.8)
    candidates = [neg1, neg2]

    hard_negs = mine_counterfactual_negatives(candidates, pos, top_k=1)
    assert hard_negs[0].tables == ["a", "c"]

    ex = TrainingExample(query=Query("q"), positive_set=pos, negative_sets=hard_negs)
    loss = pairwise_hinge_loss([ex], margin=1.0)
    assert loss.loss > 0
