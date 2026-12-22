# Experiments log - section order

Mirror `examples/quantized-inference-experiments.md` (per-hypothesis regime - lever-detail paragraph + `<br>` Experiment - the primary reference), `examples/wmd-docdistance-experiments.md` (compact, shared Setup), or `examples/lexical-grounding-experiments.md` (long multi-round arc).

- **Title + marker + overview** - H1, then `**Canonical Experiments Document**`, then one paragraph: what the experiment is, the branch/artefacts, where the data lives
- **Problem overview** - dataset (size, labels, class balance, domain/language spread, exact counts), caveats (cohort effects, what the split does and does not test), the core difficulty; facts only - a reader grasps the problem from this section alone
- **Executive summary** - headline result first; the research-at-a-glance table (one row per hypothesis: id + slug, lever, mechanism, predicted, result, verdict); key findings (beats X, lever is Y, replicated across Z, residual W); the baseline/performance table anchored on the naive baseline; a gain-trajectory diagram only if it earns its place; define the key comparison metrics (the axes every hypothesis is scored on) and every round add the round's rows to its table and refresh the headline, so it always states the current best; a row already in the table keeps its result and its verdict - see `references/execution-and-ablation.md`
- **Methodology and metrics** - the metrics each lever moves, each carrying the naive baseline's reading (e.g. `baseline +0.79`); define and describe the naive baseline here - the simplest reasonable method (raw embeddings + cosine, majority class, lexical overlap), named, what it does, its per-metric score - the floor every hypothesis must beat; then the verdict head, the cross-validation splits, the guardrails
- **Setup** - data/fixtures, dependencies, operating point, execution vehicle (notebook/CLI), reproducibility - exact enough to re-run
- **Hypothesis rounds/batches** - one section per `E<batch>` / `R<round>`; opens with one line - what the batch tests and the standing guardrails every hypothesis in it holds, so no block restates them - then a subsection per hypothesis, then a per-batch results table and benchmarks
- **Lessons learned** - generalisable insights, not a result restatement
- **Conclusions** - what ships and why
- **Next steps** - open threads; a "refuted, do not revisit" list

## Where files live

One home per kind so experiment work is never scattered:

- `docs/experiments/<project>-experiments.md`, `docs/<project>-sota.md` - canonical log + SOTA
- `src/experiments/` - durable experiment code + the notebook that runs a hypothesis; the Experiment block's execution-artefact points here; plain `scripts/` only for one-offs that do not belong in `src/`
- `reports/experiments/` - written-up experiment reports
- `tmp/<kind>/` - transient only (temp models, temp data, scratch notebooks); nothing durable lands here

**Experiment code naming** - name each code file for the id it serves so it maps back to the log: `E<batch>|R<round>-H<n>` when specific to one hypothesis, `E<batch>|R<round>` when it covers the whole batch (`R30-H106_throughput.ipynb`, `R30_setup.py`). Pick one token per project and keep it.
