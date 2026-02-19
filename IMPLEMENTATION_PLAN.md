# Implementation plan for query-conditioned data-aware join set retrieval

## Phase 1 — Core abstractions
- Define immutable schema/query/join primitives.
- Represent retrieved evidence as connected `TableSet` plus join hints.
- Keep explicit room for training/evaluation metadata.

## Phase 2 — Data-aware join evidence
- Build privacy-friendly `ColumnSketch` with minhash, null-rate, entropy, keyness, and numeric quantiles.
- Implement candidate join graph construction by combining explicit FK/PK edges with plausible edges from sketch overlap and column semantics.

## Phase 3 — Query-conditioned retrieval engine
- Implement query-conditioned joinability scoring at column-pair and table-pair level.
- Implement retrieve-expand-score search:
  - Seed retrieval by schema-text relevance.
  - Graph expansion with join-threshold gating.
  - Set-level scoring with coverage, coherence, executability proxy, redundancy, and budget cost.
- Return ranked connected table sets with join hints.

## Phase 4 — Counterfactual set training
- Implement negative mining from confusable-but-wrong retrieved sets.
- Implement pairwise hinge ranking objective over set scores.

## Phase 5 — Evaluation & stress diagnostics
- Implement retrieval metrics:
  - table-set recall@K
  - join-edge accuracy
  - minimality/precision proxy
- Implement stress-suite hooks for schema twins, ambiguous keys, measure confounders, temporal mismatch.

## (revision) Implemented corrections and upgrades
1. **Multi-hop path correctness fix**
   - Beam expansion now preserves previously selected join edges across hops.
2. **Top-H join hypotheses tracking**
   - `TableSet` includes optional `join_hypotheses` for ambiguity-aware downstream use.
3. **Orientation-invariant join evaluation**
   - Canonical edge normalization prevents false negatives from reversed join direction.
4. **Regression coverage**
   - Added tests for the multi-hop edge regression and orientation-invariant join-edge scoring.

## Next technical priorities
- Replace heuristic joinability with trainable model components.
- Add dataset loaders and reproducible training scripts.
- Integrate fixed downstream parser for end-to-end execution metrics.
