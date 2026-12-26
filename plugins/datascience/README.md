# datascience

Data science project standards for Claude Code. Enforces notebook structure, naming conventions, rich output styling, and project layout. Creates new projects from a copier template and adopts existing ones to it, writes, fixes and reviews notebooks, writes and improves prompts (with DSPy optimisation where a metric exists), records datasets and papers, builds research plans, and structures hypothesis-driven experiment documentation - a canonical experiments log plus a SOTA design doc.

Unlike ad-hoc notebook cleanups, this plugin treats the notebook as a standardised artefact - fixed section order, GPU selection before torch/tf/jax imports, a single configuration cell with rich display, and completion-safe progress bars. Project scaffolding is driven by the [copier-data-science](https://github.com/stellarshenson/copier-data-science) template so new projects match existing ones on day one.

## Installation

Run in a terminal, then restart Claude Code or run `/reload-plugins`:

```bash
claude plugin marketplace add https://github.com/stellarshenson/claude-code-plugins.git
claude plugin install datascience@stellarshenson-marketplace
```

## Commands

| Command | What it does |
|---------|--------------|
| `/datascience:project` | Create a new project from the `copier-data-science` template, adopt an existing project to its standards, or bring in a newer template release |
| `/datascience:notebook` | Create, fix or review a Jupyter notebook against the standards - layout, rich styling, progress bars, footnotes, header; asks which when the request does not say |
| `/datascience:prompt` | Write or improve a prompt, system instruction or agent definition with a prompt engineering technique, or optimise the prompt of a DSPy program with GEPA or MIPROv2 |
| `/datascience:hypothesis` | Write or extend a hypothesis-driven experiments log and its SOTA design doc - record a round, fan out the next one, or conclude the design |
| `/datascience:dataset` | Acquire a dataset into `data/external/<task>-datasets/` - gitignored archive plus tracked licence sidecar rendered from one spec - or audit the corpora a project already holds |
| `/datascience:papers` | Download every cited paper and write a structured digest into `references/papers/` - the paper reference library for design, experiment and hypothesis docs |
| `/datascience:research` | Build a research plan for a problem as one self-contained HTML page - hypotheses, the experiment and yes/no gate per test, dead avenues, parallel lanes, duration, cost and resources per step, the critical path and the arrival at the goal |
| `/datascience:popular-science` | Create or update an accessible, well-sourced popular-science article or explainer from technical work - spine, sourced-and-numbered claims, best-in-class figures, arc-back kicker |
| `/datascience:adversarial-review` | Hostile independent review of an experiments log, pipeline, article or spec - the data-science entry point into the `devils-advocate:adversarial-review` skill (requires the `devils-advocate` plugin) |

## Skills

Auto-triggered based on context.

| Skill | Triggers when |
|-------|--------------|
| `datascience` | Naming or placing a project's notebooks, models, dataframes and tables, a house rule for Polars, sklearn and PyTorch code, outside data and its licence (`references/dataset.md`), a source for `references/papers/` (`references/papers.md`), or a research plan (`references/research-plan.md`) |
| `notebook` | Writing, tidying or checking a Jupyter notebook (`.ipynb` or Jupytext `.py`) - one cell or a whole notebook, printed output colours, progress bars, footnotes; the rich colour palette, equation, figure and progress-bar conventions live in `references/` |
| `project` | Creating a data science project repo, or bringing an existing one to the `copier-data-science` standard |
| `prompt` | Writing or improving a system prompt, agent instruction, judge or classifier prompt, or optimising the prompt of a DSPy program |
| `hypothesis` | Writing up an experiment, recording a hypothesis and result, fanning out the next round from persona generators, deciding which approach won, or drafting an experiments log / SOTA design doc |
| `popular-science` | Writing technical work for readers outside the field |
| `adversarial-review` | A data science result is in doubt and independent reviewers must attack it |

## Prompt engineering techniques

The `prompt` skill ships seven research-backed techniques. Each reference contains the paper, a template, and usage guidance. See [`skills/prompt/references/`](skills/prompt/references/) for full content.

| # | Technique | Best for |
|---|-----------|----------|
| 1 | Psychological Prompting | Complex tasks, maximum effort (+45-115%) |
| 2 | Chain of Thought | Math, logic, debugging (+46% on GSM8K) |
| 3 | Chain of Draft | Token-limited reasoning (~7.6% of CoT tokens) |
| 4 | Tree of Thought | Design decisions, architecture trade-offs |
| 5 | Few-Shot | Structured output, classification, format-sensitive extraction |
| 6 | Self-Refine | Code, documents, iterative quality improvement |
| 7 | Rephrase and Respond | Ambiguous requirements, multi-part questions |

Use `/datascience:prompt` to pick and apply a technique. A prompt that runs inside a program with a metric and labelled examples is optimised with DSPy GEPA or MIPROv2 instead; see [`skills/prompt/references/dspy.md`](skills/prompt/references/dspy.md).

## Hypothesis-driven documentation

The `hypothesis` skill structures and maintains two complementary research documents - a canonical, append-only **experiments log** (each hypothesis with its setup, prediction, result, and verdict) and a **SOTA document** that distils the winning hypotheses into a final design. The log is the system of record across runs: each run reads it, appends the next round, and never rewrites a recorded verdict.

| Aspect | What it enforces |
|--------|------------------|
| Per-hypothesis template | Hypothesis (one falsifiable causal claim) → Lever → Mechanism → Prediction → Acceptance bar → Result → Verdict |
| Canonical doc across runs | one log per track at `docs/experiments/<project>-experiments.md`, monotonic rounds, immutable verdicts (superseded by back-reference) |
| SOTA shape | Abstract → Problem → Solution → Pipeline → Mechanism → Performance → Limitations → FAQ → Implementation → Conclusions → Bibliography |
| Style | terse overview-then-bullets, numbers inline, sweeps as tables, maths as separated `$$…$$` display blocks, "private dataset" sanitisation |
| Fanout | next-round generation from the campaign kernel via persona generators; pre-registration (prediction + acceptance bar, user sign-off) is the prerequisite - nothing lands or runs before it |

The skill also **generates** hypotheses, not just records them. Seven pluggable hypothesisers under [`skills/hypothesis/generators/`](skills/hypothesis/generators/) - follower, contrarian, heretical, hybridizer, mechanist, deflationist, scout - each an exploration policy over the campaign's kernel (channel vocabulary, lever record, metric panel + naive baseline, verdict protocol) with an expected verdict signature that self-tests the round. A fanout asks for scale (probe 3-5 / round 8-12 / batch 15-25) and persona, dedupes against the global H-ordinal registry, kill-gates cheaply, then pre-registers the batch for sign-off; mechanics in [`skills/hypothesis/references/fanout.md`](skills/hypothesis/references/fanout.md).

Four worked examples ship under [`skills/hypothesis/examples/`](skills/hypothesis/examples/) - `quantized-inference-experiments.md` is the primary reference, the `wmd-docdistance-*` pair shows the SOTA-document shape, and the `lexical-grounding-*` pair a long 12-round arc. Use `/datascience:hypothesis` to record a round, fan out the next, or conclude the design.

## Example usage

Create a new project, scaffold the first notebook, then review it:

```bash
/datascience:project yolo-homeobjects "train YOLOv8 on 10 home object classes"
/datascience:notebook new: 01 baseline training on the assembled dataset
/datascience:notebook review notebooks/01-kj-baseline.py
```

## Reference

- [`skills/notebook/SKILL.md`](skills/notebook/SKILL.md) - create, fix and review modes; section order, GPU selection, imports, configuration, naming convention. Configuration cells use a sectioned Rich render; the active GPU's name (and compute capability + memory) appears in a `[bold]Device[/bold]` sub-section when CUDA is used. Each section carries a 1-2 sentence overview below its header so a scrolling reader can navigate without expanding code. LaTeX renders as equations inside notebook markdown (`$f(x)$`, `$$P(A|B) = \frac{P(B|A) P(A)}{P(B)}$$`); dollar amounts in prose escape as `\$`
- [`skills/notebook/references/rich-output.md`](skills/notebook/references/rich-output.md) - semantic colour palette, print patterns and the restyling steps
- [`skills/notebook/references/equations.md`](skills/notebook/references/equations.md) - unicode inline math + standalone `$$` display blocks for image rasterisation
- [`skills/notebook/references/progressbars.md`](skills/notebook/references/progressbars.md) - tqdm and rich progress bar recipes
- [`skills/notebook/references/footnotes.md`](skills/notebook/references/footnotes.md) - JupyterLab-compatible anchor pattern (standard `[^1]` does not render in JupyterLab)
- [`skills/prompt/SKILL.md`](skills/prompt/SKILL.md) - writing and improving prompts by hand, and DSPy optimisation; per-technique papers, templates and usage guidance under [`skills/prompt/references/`](skills/prompt/references/)
- [`skills/project/SKILL.md`](skills/project/SKILL.md) - create, adopt and update modes against the `copier-data-science` template; porting steps in [`skills/project/references/port-legacy.md`](skills/project/references/port-legacy.md)
- [`skills/datascience/SKILL.md`](skills/datascience/SKILL.md) - project conventions, naming, file format standards
- [`skills/hypothesis/SKILL.md`](skills/hypothesis/SKILL.md) - hypothesis-driven experiments log + SOTA doc structure and canonical-doc-across-runs management; the per-hypothesis template in [`skills/hypothesis/references/per-hypothesis-template.md`](skills/hypothesis/references/per-hypothesis-template.md); four worked examples under [`skills/hypothesis/examples/`](skills/hypothesis/examples/) (`quantized-inference-experiments.md` is the primary reference); fanout mechanics in [`skills/hypothesis/references/fanout.md`](skills/hypothesis/references/fanout.md) with persona generators under [`skills/hypothesis/generators/`](skills/hypothesis/generators/)
- [`skills/datascience/references/dataset.md`](skills/datascience/references/dataset.md) - two artifacts per corpus (gitignored `dataset-<name>.zip`, tracked `dataset-<name>.md` sidecar) in `data/external/<task>-datasets/` (location confirmed with the user first), the licence-first admission gate applied before downloading, and the restriction fields a private corpus carries ([`skills/datascience/references/dataset-restricted.md`](skills/datascience/references/dataset-restricted.md)); the sidecar is rendered from the fetcher's spec so it cannot drift from what was downloaded. Prototype sidecars and the fetcher skeleton under [`skills/datascience/examples/`](skills/datascience/examples/)
- [`skills/datascience/references/papers.md`](skills/datascience/references/papers.md) - paper reference library: every cited source downloads into `references/papers/` as a verified PDF plus a structured digest (overview, main findings, key takeaways, tags) whose `**Source**` is a resolvable online link, never a local path - a citation without both artifacts is a defect
- [`skills/datascience/references/research-plan.md`](skills/datascience/references/research-plan.md) - research plan page: lanes, time columns, yes/no gates, dead avenues with the way back to the goal, cost and approval notes, the critical path; an example page with an invented problem at [`skills/datascience/examples/research-plan.html`](skills/datascience/examples/research-plan.html)
- [copier-data-science](https://github.com/stellarshenson/copier-data-science) - project scaffolding template used by `/datascience:project`
