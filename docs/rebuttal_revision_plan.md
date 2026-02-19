# Author Rebuttal and Revision Plan

## Rebuttal Overview
We thank the reviewer for a rigorous and constructive assessment. We agree the current repository is a scaffold and that top-tier readiness requires stronger empirical substantiation. Below we provide a point-by-point rebuttal and a concrete revision plan with deliverables, acceptance criteria, and timelines.

Our central clarification is:
- The current codebase intentionally implements the **research scaffold** (data model, retrieval search, training/evaluation interfaces),
- while the next revision will add the **full learned system and benchmarked experiments** to match paper-level claims.

We will revise the manuscript to clearly separate **implemented prototype** vs **completed experimental system** and avoid overstating results.

---

## Point-by-Point Rebuttal

### R1. “Claim–implementation mismatch (learned model vs heuristic scaffold)”
**Reviewer concern:** The paper describes learned query-conditioned joinability and executability-driven set scoring, while implementation is currently heuristic/proxy.

**Response:** We agree and will fix this in two ways:
1. **Paper revision (immediate):** clearly label current release as scaffold and move “learned model” wording from present-tense claims to “implemented in revision.”
2. **System revision (blocking):** add trainable joinability and set-scoring modules with Spider/BIRD supervision, plus reproducible scripts.

**Concrete change:** Introduce `train_joinability.py`, `train_set_scorer.py`, and checkpointed model artifacts with deterministic configs.

---

### R2. “Evaluation insufficient; proxy metrics are not enough”
**Reviewer concern:** execution proxy is not end-to-end execution accuracy; current metrics are scaffolding-level.

**Response:** Agreed. We will add full benchmark reporting with fixed parser, exact splits, and significance analysis.

**Concrete change:**
- Add end-to-end evaluation scripts for Spider/BIRD with fixed downstream parser.
- Report execution accuracy, table-set Recall@K, join-edge accuracy, and minimality.
- Add budget curves and bootstrap confidence intervals.

---

### R3. “Novelty needs sharper comparative grounding”
**Reviewer concern:** novelty boundary versus related retrieval/reranking methods is under-specified.

**Response:** We agree. The revision will sharpen novelty by isolating the three proposed shifts and proving each with controlled ablations.

**Concrete change:** Add dedicated subsection “Novelty decomposition” with a component-wise gain table:
- + query-conditioned data-aware joinability,
- + set-level executability training,
- + counterfactual confusable negatives,
- + stress-suite diagnostics.

---

### R4. “Stress-suite construction may be cherry-picked”
**Reviewer concern:** under-specified construction and leakage risk.

**Response:** Agreed. We will release deterministic generation rules with anti-leakage checks and frozen manifests.

**Concrete change:**
- Add `stress_suite_builder.py` with deterministic seeds.
- Publish split manifests and filtering rules.
- Include leakage audit report in appendix.

---

### R5. “Ambiguity handling and top-H hypotheses missing”
**Reviewer concern:** single-best joins are brittle in multi-FK ambiguity.

**Response:** Agreed. We will upgrade to top-H join hypotheses and uncertainty-aware reranking.

**Concrete change:**
- Expand retrieval outputs to include top-H edge hypotheses per table pair.
- Add calibration/error-vs-confidence plots.

---

### R6. “Complexity/scaling analysis is missing”
**Reviewer concern:** runtime behavior across schema size not characterized.

**Response:** Agreed. We will add complexity and scaling sections with empirical runtime/memory profiles.

**Concrete change:**
- Benchmark search variants (greedy/beam/diversified beam) over schema sizes.
- Report latency vs accuracy tradeoff and budget Pareto frontiers.

---

## Revision Plan (Execution-Focused)

## Phase 0 — Paper hygiene (1–2 days)
**Goal:** remove ambiguity about what is already implemented.

**Tasks**
1. Mark scaffold-only claims explicitly.
2. Replace proxy-result language with “planned/ongoing” where appropriate.
3. Add a revised contribution statement with evidence commitments.

**Done criteria**
- No claim in abstract/conclusion implies completed full-scale experiments unless reported.

---

## Phase 1 — Learned joinability model (3–5 days)
**Goal:** replace hand-tuned join scoring with trainable module.

**Tasks**
1. Add training dataset builder from SQL joins and FK/PK.
2. Add hard-negative sampler (schema twins, temporal/measure confounders, multi-FK alternatives).
3. Train model with reproducible configs.

**Code deliverables**
- `src/stein/learning/joinability_model.py`
- `scripts/train_joinability.py`
- `configs/joinability/*.yaml`

**Done criteria**
- Model checkpoint trains reproducibly.
- Validation AUC / join-edge F1 exceeds heuristic baseline.

---

## Phase 2 — Set-level scorer + counterfactual training (3–5 days)
**Goal:** implement true set-level learning objective.

**Tasks**
1. Generate candidate positive/negative sets from gold SQL graph derivations.
2. Train pairwise ranking scorer with counterfactual negatives.
3. Integrate scorer into retrieve–expand–score inference.

**Code deliverables**
- `src/stein/learning/set_scorer.py`
- `scripts/train_set_scorer.py`
- `scripts/mine_counterfactual_sets.py`

**Done criteria**
- Ranking loss converges.
- Significant gain in table-set Recall@K and join-edge accuracy over non-counterfactual training.

---

## Phase 3 — End-to-end evaluation (4–7 days)
**Goal:** verify real downstream impact.

**Tasks**
1. Integrate a fixed downstream parser for all methods.
2. Implement benchmark runner for Spider/BIRD.
3. Add confidence intervals and significance testing.

**Code deliverables**
- `scripts/eval_end_to_end.py`
- `scripts/eval_retrieval.py`
- `results/main_tables/*.csv`

**Done criteria**
- Reproducible execution accuracy table.
- Ablation matrix completed.
- Budget robustness curves generated.

---

## Phase 4 — Stress-suite operationalization (3–4 days)
**Goal:** make the differentiator review-proof.

**Tasks**
1. Deterministic stress split generator.
2. Confusion-type labeling and error taxonomy.
3. Leakage checks and public manifests.

**Code deliverables**
- `scripts/build_stress_suite.py`
- `data/stress_suite/manifests/*.jsonl`
- `results/stress_suite/*.csv`

**Done criteria**
- Stress-suite reproducible from seed.
- Clear gains reported on targeted confusion categories.

---

## Phase 5 — Final paper revision (2–3 days)
**Goal:** align narrative with evidence and polish for submission.

**Tasks**
1. Update methods with actual learned architecture details.
2. Fill experiments section with all required baselines/ablations.
3. Add limitations, compute cost table, and artifact checklist.

**Done criteria**
- Paper claims fully backed by results.
- Camera-ready artifact package (configs, seeds, scripts, manifests).

---

## Prioritized “Must-Fix Before Submission” Checklist
1. [ ] Replace heuristic-only core with learned modules.
2. [ ] Report real end-to-end execution accuracy on Spider and BIRD.
3. [ ] Include strong baseline suite and full ablations.
4. [ ] Release deterministic stress-suite generation + leakage audit.
5. [ ] Add scaling/cost analysis and uncertainty-aware top-H joins.

---

## Risk Register and Mitigations

1. **Risk:** learned model underperforms heuristics on small schemas.
   - **Mitigation:** hybrid fallback with calibration gate.

2. **Risk:** stress-suite too small to show reliable effects.
   - **Mitigation:** broaden generation templates and require minimum per-category size.

3. **Risk:** parser integration confounds retrieval gains.
   - **Mitigation:** keep parser fixed and report retrieval-only plus end-to-end deltas.

4. **Risk:** compute budget overruns.
   - **Mitigation:** start with lightweight encoders and cached sketches.

---

## Expected Revised Contribution Statement
In the revised submission, we will claim contributions only where evidence is complete:
1. A trained query-conditioned, data-aware joinability model that improves join-edge recovery.
2. A counterfactual set-level retriever optimizing executability under cost constraints.
3. A reproducible join-confusion stress suite with leakage-safe construction.
4. Strong end-to-end and retrieval diagnostics on Spider/BIRD with robust ablations.

---

## Closing Statement
We appreciate the reviewer’s direct feedback. It accurately identified the current scaffold/evidence gap. Our revision plan is designed to close that gap decisively by pairing architectural novelty with reproducible, high-rigor empirical validation.
