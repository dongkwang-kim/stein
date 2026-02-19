# Query-Conditioned Data-Aware Join Set Retrieval for Relational QA

**Draft v2 (revision)**

## Abstract
Natural-language querying over relational databases often fails because retrieval supplies joinable-but-wrong evidence subgraphs. We study **table-set retrieval with joinability**, where the retriever must return a connected table subset plus join-key hints under context budget constraints. We present a query-conditioned, data-aware retrieval framework that combines value sketches, candidate join-graph expansion, and set-level scoring for executability. We also define stress diagnostics targeting join confusion. This version reports a corrected prototype scaffold and clarifies implemented vs planned components.

## 1. Introduction
The bottleneck in relational QA is frequently **evidence identification**, not SQL surface generation. If a downstream model is conditioned on an incorrect join graph, it can produce executable but semantically wrong SQL. Traditional schema linking mainly ranks schema items, while our setting requires selecting a **connected table set** and **join-key disambiguation**.

## 2. Problem Formulation
Given schema graph \(G=(\mathcal{T},\mathcal{E})\) and NL query \(q\), output:
- a connected evidence set \(S\subseteq\mathcal{T}\),
- join hints \(J_S\) (possibly top-H alternatives per table pair).

Objective:
\[
S^*=\arg\max_{S\in\mathcal{S}(q)} \mathbb{P}(\text{correct}\mid q,S,J_S)-\lambda\cdot\text{Cost}(S).
\]

## 3. Method
### 3.1 Candidate Join Graph
Construct candidate edges from:
1. explicit FK/PK relations,
2. plausible cross-table column matches from schema/value evidence.

### 3.2 Data-Aware Sketches
Per-column sketch features:
- distinct estimate,
- null rate,
- entropy,
- top-k hashed frequencies,
- minhash signature,
- keyness proxies,
- numeric range/quantiles.

### 3.3 Query-Conditioned Joinability
Column-pair joinability combines query token alignment, value overlap, and type/key cues; table-pair joinability is aggregated from top-scoring column pairs.

### 3.4 Retrieve–Expand–Score
- **Seed:** relevance-based seed tables.
- **Expand:** graph traversal with joinability threshold.
- **Score:** coverage + coherence + executability proxy − redundancy − cost.

### 3.5 Counterfactual Set Training
Pairwise ranking over positive sets and confusable join-consistent negatives.

## 4. (revision) Implemented Prototype Updates
This revision includes three concrete implementation upgrades:

1. **Multi-hop edge preservation fix.**
   Beam expansion now keeps previously selected edges when expanding to additional tables, preventing path truncation in multi-hop retrieval.

2. **Top-H join hypotheses support.**
   Retrieval outputs now carry optional top-H column-pair hypotheses for each selected table pair, enabling ambiguity-aware downstream processing.

3. **Orientation-invariant join-edge evaluation.**
   Join-edge comparison in evaluation now canonicalizes edge direction so equivalent reversed joins are scored correctly.

Additionally, regression tests were added for:
- multi-hop edge retention,
- orientation-invariant join accuracy,
- top-H hypothesis population sanity.

## 5. Experimental Plan (unchanged target)
### Datasets
- Spider
- BIRD
- optional Spider 2.0

### Metrics
- Table-set Recall@K
- Join-edge accuracy
- Minimality/precision
- End-to-end execution accuracy with fixed parser
- Budget robustness curves

### Stress Suite
- schema twins,
- ambiguous keys,
- measure confounders,
- temporal mismatches.

## 6. Scope Clarification
**Implemented now:** modular scaffold with heuristic scoring, retrieval search, training/evaluation utilities, and regression tests.

**Planned next:** learned joinability/set scorer training on Spider/BIRD, full baseline matrix, end-to-end parser integration, deterministic stress-suite release.

## 7. Limitations
- Current executability term is still a proxy.
- Learned components are pending.
- Stress-suite generation and leakage auditing are pending full release.

## 8. Reproducibility Checklist (current state)
- [x] Modular code structure
- [x] Unit/regression tests for core retrieval mechanics
- [ ] Dataset loaders and train scripts for learned models
- [ ] End-to-end benchmark scripts and frozen results tables
- [ ] Stress-suite generation manifests and leakage report

## Appendix A: Current Repository Mapping
- `src/stein/sketches.py`: sketch extraction
- `src/stein/graph_builder.py`: candidate edge construction
- `src/stein/model.py`: joinability + set scoring utilities
- `src/stein/retrieval.py`: retrieve–expand–score engine
- `src/stein/evaluation.py`: retrieval diagnostics
- `tests/test_pipeline.py`: pipeline and regression tests
