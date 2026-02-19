# Review of “Query-Conditioned Data-Aware Join Set Retrieval for Relational QA”

**Venue target:** top-tier AI/NLP conference (e.g., NeurIPS/ICLR/ACL/EMNLP)

**Reviewer stance:** constructive but critical

## 1) Summary and Overall Assessment
This submission argues that relational QA failures are often retrieval failures—specifically, selecting joinable-but-wrong table subgraphs. The paper proposes a query-conditioned, data-aware retriever that returns connected table sets and join hints, optimized for executability rather than pure relevance. The implementation includes a modular prototype with schema abstractions, column sketches, candidate join graph construction, query-conditioned join scoring, retrieve–expand–score search, counterfactual ranking utilities, and retrieval diagnostics scaffolding.

The core research direction is strong and timely. However, in its current form, the implementation does not yet substantiate several claims in the draft paper. The code is best interpreted as a **proof-of-concept scaffold** rather than an empirical system suitable for top-tier acceptance. The paper can become competitive if the authors close the claim-to-evidence gap with rigorous experiments and clearer novelty positioning.

**Current recommendation:** **Weak Reject** (for now), with a plausible path to **Weak Accept / Accept** after substantial empirical strengthening.

---

## 2) Strengths

1. **Important problem framing.**
   The paper correctly identifies join confusion as a first-order failure mode in Text-to-SQL and relational QA, and explicitly distinguishes set-level retrieval from classic item-level schema linking.

2. **Good decomposition of method.**
   The retrieve–expand–score pipeline is conceptually clean and operationally plausible for large schemas.

3. **Practical attention to budget and privacy.**
   Cost-aware scoring and sketch-based value evidence are both practical additions for real deployments.

4. **Right evaluation instincts.**
   The proposed stress suite (schema twins, ambiguous keys, temporal and measure confounders) addresses exactly where many systems fail and where average execution accuracy can be misleading.

5. **Reasonable software modularity.**
   The codebase is organized into understandable components that map well to the paper sections.

---

## 3) Major Weaknesses / Gaps

### A. Claim–implementation mismatch (critical)
The draft paper presents a learned query-conditioned model and executability-optimized retrieval, but the current implementation is mostly heuristic/proxy-based:
- query-conditioned scoring is hand-designed and lexical/similarity based, not learned,
- executability is a hand-crafted proxy,
- no training pipeline over Spider/BIRD is provided,
- no end-to-end parser integration is implemented.

For top-tier standards, this mismatch must be resolved by either:
1) delivering the learned system and full experiments, or
2) reframing the paper as a systems/prototype note with correspondingly limited claims.

### B. Evaluation is currently insufficient
The provided evaluation utilities are scaffolding-level and do not constitute a publishable experimental section:
- retrieval recall is binary hit-at-k over one candidate list,
- join-edge accuracy ignores direction normalization and equivalent join representations,
- “execution_proxy” is not execution accuracy,
- no robustness curves, significance tests, or dataset-scale results.

### C. Novelty needs sharper comparative grounding
The paper positions itself against schema linking and generic reranking, but lacks concrete comparison protocols and formal novelty boundaries versus:
- retrieval-augmented schema selection,
- graph-based schema pruning,
- query planning style methods,
- agentic schema exploration approaches.

Top-tier reviewers will ask: “What exactly is new beyond combining known ingredients?” The paper needs direct evidence that **counterfactual set training + query-conditioned value-aware joinability** yields non-trivial gains.

### D. Stress-suite construction risk
The stress-suite idea is excellent but under-specified. Without strict anti-leakage and construction rules, reviewers may view this as potentially cherry-picked.

---

## 4) Paper–Code Alignment Audit

### What aligns well
- Problem framing around connected table-set retrieval and join hints is reflected in typed abstractions.
- Candidate graph + expansion search + cost-aware set scoring are represented in code.
- Counterfactual ranking objective is present as pairwise hinge utility.

### What is missing relative to paper claims
1. **Learned models:** no trainable architecture for joinability or set scoring.
2. **Dataset integration:** no Spider/BIRD loaders, split handling, or reproducible training scripts.
3. **End-to-end execution:** no downstream SQL model integration for true execution accuracy.
4. **Full diagnostics:** no real stress-suite generator and error taxonomy tooling.
5. **Top-H join hypotheses:** paper mentions this; implementation largely emits top-1 edge per relation.

---

## 5) Technical Concerns That Could Trigger Rejection

1. **Heuristic dependence and calibration risk.**
   Fixed weighting in join and set scoring may not transfer across schemas/domains.

2. **Potential search/path issues.**
   Expansion currently prioritizes local edge scores; globally optimal join structures may be pruned early without diversified search guarantees.

3. **Ambiguity handling is underdeveloped.**
   Ambiguous multi-FK settings likely require multi-hypothesis propagation, confidence calibration, and path-level uncertainty, not single-edge maxima.

4. **Evaluation metric validity.**
   The current precision/minimality computation is simplistic and could misrepresent performance on larger, denser schemas.

5. **Privacy discussion is incomplete.**
   Hashed top-k values are safer than raw values but may still leak if domains are small; threat model and mitigation should be formalized.

---

## 6) Required Revisions for Top-Tier Competitiveness

### Must-have (blocking)
1. **Implement learned components and real training.**
   - Train joinability and/or set scorer with Spider/BIRD supervision.
   - Report hyperparameters, data splits, and reproducibility artifacts.

2. **Run real end-to-end evaluation.**
   - Fix a downstream parser for all methods.
   - Report execution accuracy, not proxy-only metrics.

3. **Deliver strong baselines and ablations.**
   - relevance-only, join-aware reranking, retrieve-expand baselines.
   - ablate sketches/query conditioning/counterfactuals/search/cost term.

4. **Operationalize the stress suite.**
   - Release deterministic construction pipeline.
   - Include anti-leakage checks and confusion-type breakdown.

### Should-have (high impact)
5. **Uncertainty-aware retrieval outputs.**
   - Top-H join hypotheses with confidence calibration.

6. **Complexity and scaling analysis.**
   - Runtime/memory vs schema size.
   - Search-depth and beam sensitivity.

7. **Error analysis grounded in examples.**
   - Show representative corrected/failed join graphs with root-cause labels.

---

## 7) Suggested Reframing Options

### Option A (preferred): Full research paper
Keep current framing, but add complete experiments and learned training to support claims.

### Option B: Position as “strong systems scaffold”
If implementation time is limited, reduce novelty claims and present as reproducible infrastructure + diagnostic benchmark proposal. This is less likely to land in top-tier main tracks but may fit workshops.

---

## 8) Scorecard (current snapshot)
- **Novelty:** 3.5 / 5 (promising composite idea; needs stronger differentiation evidence)
- **Technical quality:** 2.5 / 5 (clean scaffold, but core claims not empirically validated)
- **Empirical rigor:** 1.5 / 5 (currently insufficient for top-tier standards)
- **Clarity:** 4.0 / 5 (paper draft is readable and well structured)
- **Reproducibility readiness:** 2.5 / 5 (good skeleton; missing data/training/e2e scripts)

**Overall:** **Weak Reject (leaning borderline)**

---

## 9) Meta-Review Style One-Paragraph Verdict
This work identifies an important and under-addressed failure mode in relational QA—join confusion during retrieval—and proposes a sensible direction: query-conditioned, data-aware table-set retrieval trained with counterfactual negatives. The conceptual framing and software modularization are both good. However, the current submission is not yet top-tier ready because key claims are not backed by full learned training and dataset-scale end-to-end evidence; most components are still heuristic/proxy. With a complete experimental section (Spider/BIRD + stress-suite + strong baselines/ablations), this could become a competitive paper.
