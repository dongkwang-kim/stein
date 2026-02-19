from stein.sketches import build_column_sketch, jaccard_minhash_estimate


def test_build_column_sketch_basic_stats():
    s = build_column_sketch([1, 2, 2, None, 3, 3, 3])
    assert s.approx_distinct == 3
    assert 0.1 < s.null_rate < 0.2
    assert s.numeric_min == 1.0
    assert s.numeric_max == 3.0


def test_minhash_similarity_higher_for_overlap():
    a = build_column_sketch(["us", "uk", "fr", "de"])
    b = build_column_sketch(["us", "uk", "ca", "mx"])
    c = build_column_sketch(["x1", "x2", "x3", "x4"])
    assert jaccard_minhash_estimate(a, b) > jaccard_minhash_estimate(a, c)
