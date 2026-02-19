# Stein

Stein is a research codebase for **query-conditioned, data-aware table-set retrieval** for relational QA.

## What is implemented now

- Core schema/query/join data model.
- Value-sketch extraction (minhash, null rate, entropy, keyness proxies).
- Candidate join-graph construction from explicit and plausible edges.
- Query-conditioned retrieve–expand–score pipeline.
- Counterfactual set-ranking utilities.
- Retrieval evaluation scaffolding and tests.

## (revision) What changed in this revision

1. **Multi-hop edge retention bug fix**
   - Expansion now carries forward previously selected edges; multi-hop table sets keep full join chains.
2. **Top-H join hypotheses support**
   - Retrieval now records top-H column-pair hypotheses per table pair (not only best-1 join hint).
3. **Canonical edge handling**
   - Join-edge identities and evaluation are now orientation-invariant for equivalent joins.
4. **Expanded tests**
   - Added regression tests for multi-hop edge retention and orientation-invariant join accuracy.

## Files

- Paper draft: `docs/paper_draft.md`
- Implementation review: `docs/paper_implementation_review.md`
- Rebuttal + roadmap: `docs/rebuttal_revision_plan.md`
- (revision) Updated implementation plan: `IMPLEMENTATION_PLAN.md`
