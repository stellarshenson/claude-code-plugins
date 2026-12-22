# Execution and ablation

Procedural detail for running hypotheses as agents, ablating survivors into a SOTA design, and keeping the comparison current. SKILL.md carries the rules; this doc carries the how.

## Model roles
Plan is only as good as the model that wrote it, result only as trustworthy as the model that ran it.
- **Theorise + plan on the strongest model** - hypothesis, mechanism and Experiment test-plan must carry enough context for the executor; a thin plan wastes the run
- **Execute on opus by default** - offer the choice (opus / sonnet / haiku) before a costly sweep

## Agent-based execution
A hypothesis test - or a whole batch - is run by a spawned execution agent, never inline in the writing session. The writing/planning session theorises; the agent executes.
- **Selected model** - once chosen the model stands for the campaign, not re-asked per wave
- **Fully primed** - the agent gets the hypothesis's Experiment block verbatim: artefacts and their provenance, harness / apparatus, the operating point, the pre-registered acceptance bar and diagnostic kill-gate, the return schema (measured numbers + guardrail readings + the execution model it ran on), and the records that the SKILL.md Workflow and Records for later use name, with their reason
- **One hypothesis or the batch** - run a single hypothesis test, or spawn the whole `E<batch>` as a fleet (one agent per hypothesis); stagger large fleets to ~6-8 concurrent with a retry pass to avoid rate limits
- **Record what ran** - the returned numbers land in the immutable Result; the execution model lands in the Experiment `model:` line - the model is part of the regime
- **Kill cheaply** - an agent that hits the diagnostic kill-gate (precondition absent) returns the killed verdict without finishing the build

## Records for later use

Workflow hint in detail:

- **A script** - a row per item: raw output, naive baseline's answer, cost or tokens, time, error reason; a header: model, code, prompt and data versions; a limit option for a trial the reply says to run first; a field the trial shows missing is added before the full run
- **Each item in each arm** - exact input, raw output (force curve, signal), ranked results in order, what a limit removed
- **Each call or sample** - time per stage, tokens (cached apart), status, machine load; arms in turn
- **A folder per run and repeat**, never overwritten, outside `tmp/`, with program and inputs; `hypothesis-tools attach` the files
- **Once per run** - versions, lots, settings, seed, machine, data checked before and after
- **Large values** - never fewer values or coarser time steps
- **Content that may not be stored** - ids, hashes, lengths and each error's reason too; the log says what is left out
- **Saved records** - a bar set before anyone read the values is pre-registered
- **Not needed** - command logs, all file hashes, second copies, values computable from records, constants per item

## Ablation to SOTA
Once a batch has survivors, suggest an ablative study before finalizing the SOTA design - it is the step that turns "these levers each helped" into "this is the design, and here is each part's marginal worth".
- **What to ablate** - the strongest single hypothesis, or all survivors combined into the candidate design; turn OFF one component at a time, hold the rest fixed, measure the drop
- **Marginal contribution** - each component's worth is the metric delta when it is removed; a component whose removal costs nothing is dropped from the SOTA design
- **Record as a round** - the ablation is its own round (`E<batch>-H<n>` with an `-ablation` slug, or a dedicated batch); the removed-component arms are its hypotheses, each pre-registered like any other
- **SOTA carries survivors of ablation** - the SOTA doc keeps only components with positive marginal contribution; the ablation round is its evidence
- **Suggest, do not impose** - offer the ablation and its arms; the user decides whether to run it

## Key metrics and the executive summary
The comparison is only as good as the axes it scores on; define them once and keep them live.
- **Build the comparison metrics** - name the axes every hypothesis is judged on (each carrying the naive baseline's reading as the floor); these are the columns of the research-at-a-glance table and the ablation
- **Update every round** - each recorded round adds its rows to the research-at-a-glance table and refreshes the executive-summary headline, so the doc always states the current best and the gain trajectory; a row already in the table keeps its result and its verdict
- **Headline first** - the executive summary leads with the current winning result and its delta over the naive baseline, then the per-hypothesis at-a-glance rows (id + slug, lever, predicted, result, verdict)
