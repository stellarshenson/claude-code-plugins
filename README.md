# stellars-claude-code-plugins

[![GitHub Actions](https://github.com/stellarshenson/claude-code-plugins/actions/workflows/ci.yml/badge.svg)](https://github.com/stellarshenson/claude-code-plugins/actions/workflows/ci.yml)
[![PyPI version](https://img.shields.io/pypi/v/stellars-claude-code-plugins.svg)](https://pypi.org/project/stellars-claude-code-plugins/)
[![Total PyPI downloads](https://static.pepy.tech/badge/stellars-claude-code-plugins)](https://pepy.tech/project/stellars-claude-code-plugins)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/downloads/)

## Overview

This repository is a Claude Code plugin marketplace. It contains the plugins and a Python library, `stellars-claude-code-plugins`, whose command-line tools the plugins call. Each plugin gives Claude a set procedure for one kind of work, with checks it has to pass before it reports the work as done. The plugins cover acceptance criteria and defects, data science projects, SVG diagrams, code and document review, grounding claims in their sources, and a project journal.

It is also packaged as a Codex plugin marketplace. Each plugin keeps its existing `skills/` directory and adds a `.codex-plugin/plugin.json` manifest. The local Codex marketplace index is [`.agents/plugins/marketplace.json`](.agents/plugins/marketplace.json); add that marketplace in Codex to install the plugins individually. Claude Code manifests and command files remain unchanged.

<img alt="stellars-claude-code-plugins marketplace overview - six plugins grouped by category" src=".resources/svg/01_marketplace_overview.svg" width="100%">

From a terminal, add the marketplace and install the plugins:

```bash
claude plugin marketplace add https://github.com/stellarshenson/claude-code-plugins.git
claude plugin install project-management@stellarshenson-marketplace
claude plugin install devils-advocate@stellarshenson-marketplace
claude plugin install svg-infographics@stellarshenson-marketplace
claude plugin install datascience@stellarshenson-marketplace
claude plugin install document-processing@stellarshenson-marketplace
claude plugin install journal@stellarshenson-marketplace
```

Restart Claude Code, or run `/reload-plugins` inside it, to load the plugins. Inside Claude Code, use the `/plugin` slash commands instead: `/plugin marketplace add ...`, then `/plugin install <plugin>@stellarshenson-marketplace`.

```bash
# Example: file a defect; the agent assigns its id and severity as it files
/project-management:defect auth token empty on the first turn after a fork
```

An article describes the SVG approach: [Stop Fixing Your AI's SVGs](https://medium.com/towards-artificial-intelligence/stop-fixing-your-ai-svgs-715df70ccca0). Worked examples are in [`showcase/`](docs/showcase/): 60+ production SVGs, 4 devils-advocate analyses and a grounding run with a cross-validated mean accuracy of 1.0.

## Plugins

The table lists what each plugin does. [Install](#install) adds the marketplace first, then the plugins.

| Plugin | What it solves |
|--------|---------------|
| [project-management](plugins/project-management/) | Tracks acceptance criteria and defects inside the repository as markdown checklists - permanent ids, mandatory triage, append-only authored logs, and reports computed on read by the `pm-tools` CLI |
| [devils-advocate](plugins/devils-advocate/) | Hostile adversarial review of code, artefacts and documents - fresh context-free reviewer subagents, pluggable expert adversaries, an adjudicator that turns findings into one change plan, multi-round until a confirming pass is clean. Also runs a document scorecard workflow - quantified critique with Fibonacci risk scoring and per-iteration residual measurement |
| [svg-infographics](plugins/svg-infographics/) | Creates validated SVG infographics and diagrams - grid-first layout, themed light/dark styling, connector routing, callout placement and charts, checked by six validators before delivery |
| [datascience](plugins/datascience/) | Data science project and notebook standards - project scaffolding from a copier template, notebook structure and rich output styling, hypothesis logs, paper and dataset records, popular-science explainers, and prompt engineering |
| [document-processing](plugins/document-processing/) | Builds document deliverables grounded in their sources - source tracing, compliance validation, PDF tools, and a deterministic grounding CLI |
| [journal](plugins/journal/) | Append-only project journal - continuous entry numbers, format and word-count checks, archiving, and article extraction for oversized entries through `/journal:article` |

## project-management

Acceptance criteria and defects live in the repository as markdown checklists that git can merge and anyone can read. It is sized for a repository, a personal project or a small team, not a replacement for a hosted tracker.

**Skill**: `project-management` (auto-triggered on tracker repairs and changes across items - a git conflict, an id to rename, links, overrides, locks, category notes, a refused hand edit - and on what the ids and boxes mean). Requests such as "acceptance criteria", "file a bug" or "what is still open" go to the same-named skills of the commands below

The design goal is that nothing is recorded twice, so nothing can drift out of step. The item text, its checkbox and its category are stored once each; the next free id, the backlinks, the category index and the test-coverage table are computed on read. There is deliberately no contents table, no Open / Fixed sections and no reverse links - each would be a second copy of something the file already knows.

- **Permanent ids** - `ACC-AUTH-102-LOGIN`, `DEF-LNCH-3-TOKEN`. Type prefix, category code, number and item code; unique across the document, never renumbered, never recycled; an item that moves category keeps the code it was born with, and `add --code` is required. An existing document gains codes with the idempotent `migrate-codes` from a `BASE-ID CODE` mapping, and `rename-code` corrects a code and rewrites the relation lines that name the old full id; `rename-category` renames a category code in its headings, ids and the mentions outside file paths and attachment lines, the one change to an assigned id
- **Three states** - `[ ]` open, `[x]` closed, `[-]` rejected with a mandatory reason. A defect nobody will fix is a close; a report that was never a defect is a reject, so it does not come back next quarter as news
- **Mandatory triage** - `CRITICAL` / `MAJOR` / `MEDIUM` / `MINOR`, assigned by the agent as the defect is filed. `add` refuses an untriaged defect and `check` errors on one
- **Authored append-only logs** - ISO 8601 UTC, then the handle, then the event, including the attempts that FAILED and why. That record of what is already ruled out is the reason the file is worth keeping. A change to a whole category or file is logged once, under the category description or in the preamble
- **`check` is a gate** - non-zero exit on a duplicate id, an untriaged defect, a hand-kept contents table or the wrong hint line; `--strict` also fails on warnings
- **Relations and search** - `relate` records related, blocking and overriding items, writes an override on both items and removes the older link when a new one closes a cycle; `unrelate` removes a link and logs it; `refs` prints what points at an id and its blocker chain, `search` ranks items by BM25 relevance, and `list` / `pivot` build ad-hoc tables; `check` errors on a relation to a missing id, on a blocked-by or override cycle and on an override written on one item only
- **Category notes** - `describe --append`, `--note N --text` and `--note N --remove` add, change and remove the numbered prose lines under a category's description, each write recorded in the category log; `report --category` prints them with the category log
- **Regressions, locks and attachments** - `reopen` on a closed defect opens a numbered regression (`DEF-LNCH-3-TOKEN-1`) and keeps the closure's proof; `lock` marks an item as being worked on; `attach` records a file with its checksum
- **Hand edits are logged** - the guard hook stops a hand edit of a tracker until `pm-tools ack` logs its reason in `pm-hand-edits.md`

### Usage

```bash
# Add or work a criterion
/project-management:acc-crit add a criterion that the session times out after 30 idle minutes

# File a defect - the agent triages it as it files
/project-management:defect auth token empty on the first turn after a fork

# The tables the user reads: SUMMARY, coverage, and the open fix queue
/project-management:report where do the defects stand

# Hostile review - analyst on criteria, qa-engineer on defects
/project-management:review the acc-crit doc before the sprint starts

# Migrate a legacy document to the schema (dry run first, always)
/project-management:upgrade docs/acceptance-criteria.md

# Direct CLI
pm-tools report docs --category AUTH --detail
pm-tools check docs --strict
```

See [plugins/project-management/README.md](plugins/project-management/) for the item format, the CLI surface, and the report semantics.

## devils-advocate

<img alt="devils-advocate adversarial review rounds (review, adjudicate, fix, confirm), then the document scorecard (persona and facts, score, correct and rescore, versioned file)" src=".resources/svg/03_devils_advocate_scoring.svg" width="100%">

Adversarial review is the plugin's primary workflow. It spawns fresh, context-free reviewer subagents, or `claude -p` subprocesses where tools must be denied - Mode 1 hunts bugs inside a diff (no tools, one turn); Mode 2 audits the whole repo with tools on for the rot that lives between files (hardcodings, config drift, broken separation of concerns). Pluggable adversaries supply the expert lens - `architect`, `bug-hunter`, `qa-engineer`, `analyst`, `ux-designer`, `tui`, `data-scientist`, `methodologist`, `popular-science`, `devops`, `slop-hunter`, `ai-engineer`, `digital-marketer` - and any adversary runs in either mode. Reviews are multi-round: find, fix, then re-confirm clean, and the panel caps at 3 lenses unless you ask for more. The `adjudicator` turns each round's findings into one change plan grouped by root cause, and the shipped `adversarial-loop.js` workflow runs the rounds until a confirming round is clean.

**Skills**: `adversarial-review` (hostile review of code and artefacts), `improve-artefact` (the document scorecard: persona and facts, baseline score, corrections and new score in one call). **Agents**: `adversarial-reviewer`, `adjudicator`. **CLI**: `review-tools` - reviewer dossier, merged findings table, per-round cost, adversary research cache

### Advantages over ad hoc review

This section compares `adversarial-review` with an ad hoc adversarial review, where the session or a generic subagent is asked to attack a change and continue until nothing is left.

| Area | Plugin | Ad hoc review |
|---|---|---|
| Reviewer | A fresh agent with one of 13 expert lenses. Each lens has its own method and a file of rules with their sources. The reviewer never sees the author's reasoning for the change | The author's own session, or a generic agent told to be critical |
| Findings | Each finding carries a severity, `file:line`, the input that reproduces it, who is harmed and the smallest fix. Findings from all lenses merge into one table | Prose reports, merged by hand |
| Scope | A bar states the product's purpose, its inputs and its main use path. The script caps a finding outside the bar at MINOR | No stated scope, so every input counts |
| Fixes | An adjudicator turns the findings into one change plan grouped by root cause. It removes a fix that caused new findings before it refines it, and it flags each fix that adds a new mechanism so the user can reject it | Every reviewer suggestion becomes code |
| Repeat rounds | A confirming round reads only the applied patches. The script discards taste, findings outside the fix and findings already ruled | Every round reviews the whole target again |
| Target | Nothing edits the code during a round. The main session applies the plan between rounds | The code changes while it is reviewed |
| End | The loop ends on one clean round, an adjudicator stop, a round cap, or when the adjudicator judges the loop spiralling in two of the last three rounds. After a clean round the user decides whether to run one confirmation round. A round whose reviewers all died is reported, never counted as clean | The loop ends when someone stops it |
| Discovery | `review-tools dossier` builds the Python file, symbol and CLI inventory by AST in seconds, and a code graph answers callers and dependents | Each reviewer finds the same facts with its own reads and searches |
| Cost | `review-tools cost` reports turns, tokens and time per lens and per round | The cost is unknown |

Real review runs measured these effects:

- **Scope** - without a bar, one loop rated a `<select>` pasted into a notebook cell MAJOR and spent most of a 1.41M-token run refining a fix that the user then deleted
- **Fixes** - a manual 8-round loop without adjudication grew its target from 302 to 537 lines, and the user stopped it at round 8. In two recent reviews of this repository the adjudicator refuted 6 and 8 findings as immaterial
- **Repeat rounds** - confirming rounds took 13-15 turns, whole-repo reviews 67-115. Before the ruled-finding filter, 34 of 80 confirming findings repeated an earlier ruling
- **Target** - the manual 8-round loop rewrote its target during the review
- **End** - two recent reviews of this repository ended clean at round 3, with 10, 3, 1 and 9, 2, 0 findings per round
- **Discovery** - across 69 whole-repo reviews, each reviewer spent 40-60 of its 67-115 turns rediscovering the same inventory
- **Cost** - the same 69 reviews used 9-16M cached tokens each, and file content was 1-2% of that, so the number of turns sets the cost

### Usage

```bash
# Review a change with named adversaries
/devils-advocate:adversarial-review architect and bug-hunter on the auth middleware change before I merge
```

### Document scorecard

Systematically critiques documents from the perspective of their toughest audience. Builds a devil persona, harvests verifiable facts, generates a risk-scored concern catalogue, and iterates corrections until residual risk is acceptable.

Risk scoring uses a Fibonacci scale (1-8) for likelihood and impact, producing risk scores from 1-64. Each concern is scored 0-100% on how well the document addresses it, and the residual risk (what remains unaddressed) drives iteration priority.

```bash
# Score and improve a document for its toughest reader
/devils-advocate:improve-artefact proposal.md for the finance director
```

See [plugins/devils-advocate/README.md](plugins/devils-advocate/) for the adversary roster, the review modes, the loop details, the document scorecard methodology, scoring formula details, artefact format and the full concern catalogue methodology.

## svg-infographics

<img alt="svg-infographics 6-phase workflow and 8 of its 29 CLI tools (validators + calculators)" src=".resources/svg/04_svg_infographics_workflow.svg" width="100%">

Creates validated SVG infographics with a mandatory 6-phase workflow (research, grid, structure, content, finishing, validation). Every coordinate is calculated by the Python CLI, every colour traces to an approved theme swatch, and six validators check overlaps, WCAG contrast, alignment, connectors, CSS compliance and connector collisions before delivery.

Five connector routing modes (`straight`, `l`, `l-chamfer`, `spline`, `manifold`) with grid A* auto-routing around obstacles, container-scoped routing within specific shapes, straight-line collapse for near-aligned endpoints, and stem preservation guaranteeing clean cardinal segments behind arrowheads. Callout placement via greedy solver with leader and leaderless modes. Charts via pygal with dual light/dark palette and WCAG contrast audit.

**Boolean / margin operations** on path shapes (`boolean` calculator): headless Inkscape Path menu - `union`, `intersection`, `difference`, `xor` (Exclusion) plus one-step `buffer` (Inset / Outset), `cutout` (cut-with-margin: subtract B inflated by N units from A), and `outline` (closed annulus of width N around a shape's boundary). The cutout-with-margin and outline-as-band ops are not exposed as one-button operations by Inkscape, Illustrator, Affinity, Figma, Sketch, or CorelDRAW - bundling them as primitives is the main agentic value-add. Operates polygon-only via `shapely`; Bezier / Arc inputs flatten to polylines, with the lossy round-trip surfaced as a CURVE-FLATTENED warning through the gate. Supports `--replace-id ID` for in-place rewrite of a named element's `d=` attribute.

**Stop-and-think warning-ack gate**: every producer tool (`calc_connector`, `charts`, `drawio_shapes`, `empty-space`, `finalize`) blocks its primary output whenever any warning fires. The caller must acknowledge each warning explicitly with `--ack-warning TOKEN=reason` - one flag per warning, terse reasoning required; `--ack-class NAME=reason` covers the warnings of one named class with one reason, and no flag acknowledges every warning at once. Tokens are deterministic per invocation so reruns reproduce them. Forces a conscious per-finding decision instead of letting warnings scroll past unread.

**Skills**: `svg-infographics` (fork-context design agent with tool palette, 6-phase workflow, design rules, validation gates), `theme` (palette approval + swatch generation), and `create`, `fix`, `validate`, `beautify`, `export-png` behind their same-named commands. **Agent**: `svg-builder` - builds, fixes and validates one graphic; `create` dispatches one per graphic to build a deck in parallel

The standalone validators `overlaps`, `contrast`, `alignment` and `connectors` exit 0 when they report findings; `--strict` makes them exit 1 for a script that gates on the result.

### Usage

```bash
# Describe the graphic
/svg-infographics:create card grid showing 4 platform modules

# Or name the document the graphics are for
/svg-infographics:create docs/architecture.md

# Add decoration to an existing graphic (low, medium, high or absurd)
/svg-infographics:beautify docs/images/overview.svg medium
```

Includes 60+ production SVG examples, the `svg-infographics` CLI with 29 subcommands (workflow gates, validators, calculators including the boolean / margin ops, draw.io shapes, icons and backgrounds), and theme swatches. See [plugins/svg-infographics/README.md](plugins/svg-infographics/) for the capability groups and workflow details.

## datascience

<img alt="datascience project scaffold and notebook section pipeline (header, GPU, imports, config, data, model, eval)" src=".resources/svg/05_datascience_pipeline.svg" width="100%">

Enforces data science project and notebook standards. Its skills auto-trigger when working with notebooks, datasets, rich output, prompts, progress bars, footnotes, hypotheses or cited papers. Fifteen commands scaffold projects and notebooks, review and fix existing code, record experiments, papers and datasets, write explainers, and apply prompt engineering techniques.

**Skills**: `datascience` (project conventions), `notebook-standards` (section order, GPU-first, rich colours + equation references), `prompt-engineering` (7 research-backed techniques), `progressbars` (tqdm/rich), `hypothesis` (experiments log + SOTA doc, pre-registered fanout of the next round via persona generators), `footnotes` (Jupyter-compatible anchor footnotes), `papers` (download each cited source and write its digest into `references/papers/`), `dataset` (acquire a dataset with a licence and provenance record), `popular-science` (explainers for a non-specialist reader). **CLI**: `hypothesis-tools` - ids, registration, results, verdicts and checks for the experiments log

### Usage

```bash
# Create a new project from copier template
/datascience:new-project

# Fix an existing notebook to comply with standards
/datascience:fix-notebook notebooks/01-kj-analysis.py

# Apply rich styling fixes (wrong colors, multiple prints)
/datascience:apply-style notebooks/02-kj-train.py

# Add or fix progress bars (choose tqdm or rich)
/datascience:apply-progressbar notebooks/02-kj-train.py

# Update a prompt by applying a technique (CoT, CoD, ToT, few-shot, etc.)
/datascience:update-prompt

# Full psychological prompting stack for hard problems
/datascience:challenge

# Port legacy project to copier-data-science template
/datascience:fix-project

# Create a notebook with the standard structure, or review one against the standards
/datascience:notebook
/datascience:review notebooks/02-kj-train.py

# Add or fix footnotes
/datascience:apply-footnotes notebooks/02-kj-train.py

# Record a hypothesis, its experiment and its verdict
/datascience:hypothesis

# Download a cited paper and write its digest
/datascience:papers

# Acquire a dataset with its licence and provenance record
/datascience:dataset

# Write a popular-science explainer from a result
/datascience:popular-science

# Hostile review with the adversary a data science project needs
/datascience:adversarial-review
```

See [plugins/datascience/README.md](plugins/datascience/) for the full list of standards enforced.

## journal

<img alt="journal append-only timeline with archive and continuous numbering" src=".resources/svg/07_journal_audit.svg" width="100%">

Append-only project journal in `.claude/JOURNAL.md`: one entry format, continuous numbering, archiving and word-count checks. It auto-triggers on journal phrases (see below) and on finished work the user wants on record. The `journal-tools` CLI validates, sorts, lays out and enforces word counts. Its four pure-string subcommands run with no generative AI in the loop, and `standardize` runs one focused `claude -p` subprocess per offender to repair word-count drift on entries `check` warned on.

**Skill**: `journal` (auto-triggered by questions about the journal - what gets logged, entry length, the markers, entry numbers, a `journal-tools` error); the phrases below go to the same-named skills of the commands

### Auto-trigger phrases

| Command | Triggers on |
|---------|-------------|
| `/journal:update` | "update journal", "add journal entry", "add entry", "log this", "journal this", "record this in the journal" |
| `/journal:create` | "create journal", "init journal", "start journal", "new journal" (refuses if file already exists) |
| `/journal:archive` | "archive journal", "prune journal", "compact journal" (auto-suggests when >40 entries) |
| `/journal:standardize` | "standardize journal", "fix journal entry tiers", "repair journal" (run after `journal-tools check` reports word-count warnings) |
| `/journal:article` | "create article from entry", "extract journal entry to article", "make article from journal" (run when an entry is over 400 words) |

Clear split: `create` = scaffold-from-empty one-time, `update` = every write after that (append new entry or extend the last one), `archive` = runs the CLI archiver, `standardize` = ACP-driven word-count repair (oversized Standard → mark Extended or condense; oversized Extended → condense; spurious marker → drop), `article` = moves an oversized entry's depth into a `docs/` article and leaves a Standard summary that links to it.

### Usage

```bash
# Add a new entry — use this for 99% of journal writes
/journal:update added retry logic to API client

# Initialise a fresh journal (only when JOURNAL.md does not yet exist)
/journal:create backfill from this session

# Archive older entries (keeps last 20 in main, appends rest to JOURNAL_ARCHIVE.md)
/journal:archive

# Validate format, numbering, and word counts (deterministic CLI)
journal-tools check .claude/JOURNAL.md

# Re-number entries sequentially (fixes gaps or reorders)
journal-tools sort .claude/JOURNAL.md --dry-run

# Repair word-count drift via an ACP `claude -p` subprocess per offender
/journal:standardize    # chains: list -> per-entry prompt -> apply decision

# Move an entry over 400 words into a docs/ article
/journal:article 42
```

Four tiers: **Short** (under 50 words, marked `[Short]`, for trivial changes), **Standard** (50-150 words, the default), **Extended** (150-400 words, marked `[Extended]`, ONLY when the user explicitly asks or the work is an architectural decision / platform migration / multi-iteration debug) and **Article** (over 400 words - `/journal:article` moves the depth to `docs/`). The checker emits warnings (not errors) when entries exceed the standard target or the extended max — length is a nudge, never a block.

See [plugins/journal/README.md](plugins/journal/) for entry format, CLI tools, and archiving rules.

## document-processing

<img alt="document-processing 3-stage flow: sources, grounding, compliant cited output" src=".resources/svg/06_document_processing_grounding.svg" width="100%">

Builds document deliverables from raw sources, with every factual claim traceable to source material. Input documents go through a verified workflow (analyze, draft, ground, uniformize) and end as quality-controlled outputs.

**Skills** (each pairs with a same-named command): `process` (build a deliverable from sources - 3-phase workflow), `grounding` (the one verification flow - runs the CLI; single claim / one document / batch via `source_map.yaml`; no compliance), `validate` (grounding + tone/style/length/format compliance), `update` (update an existing output, with a mandatory CLI-grounding closing pass), `pdf` (toolkit - extract / merge / split / forms / OCR / batch). Grounding is delegated, not duplicated: `validate`, `process`'s verify phase, and `update`'s closing step all call the `grounding` skill.

**CLI**: ships the `document-processing` command with lexical-mode grounding (default, CPU-only, torch-free): a frozen-weight logistic over 13-18 signals selected by effort tier (low / medium / high, default high). Validated macro-F1 0.817 on private RAG / 0.691 on VitaminC; ~165 ms/claim warm CPU. Every hit returns line / column / paragraph / page / context snippet — the agent cites without rereading. **Saves tokens: measured 64-86% reduction vs batched generative grounding** on real sources. Semantic retrieval + NLI entailment are opt-in via `pip install 'stellars-claude-code-plugins[semantic]'` + `document-processing setup --semantic`. The toolkit installs its engine (`groundrails`) only on **Python 3.12**; on any other interpreter every `document-processing` subcommand, lexical included, stops with `ModuleNotFoundError` until `pip install groundrails` (`'groundrails[all]'` for `--semantic`) has run, and below Python 3.11 it cannot run. The other six CLIs run across the toolkit's full **Python 3.10+** band.

**Native source format support** (Release F+): `.txt`, `.md`, `.rst`, `.pdf` (text), `.docx`, `.odt`, `.rtf`, `.html` extracted directly via pypdf / python-docx / odfpy / striprtf. Scanned PDFs go through a deterministic fallback chain: same-stem sibling lookup (`.ocr.txt` > `.txt` > `.docx` > ...) → built-in offline auto-OCR (OnnxTR, no extras and no system tesseract; agent supplies `--ocr-lang`) → vision-OCR by Claude via the Read tool with `<stem>.ocr.txt` save convention. Auto-OCR results are quality-banded (good / candidate / failed) with a deterministic stop-and-think gate that surfaces per-source warnings the agent must ack with reasoning before grounding consumes the text.

**Data-science validated**: the shipped lexical manifold was validated on a held-out private RAG dataset (macro-F1 0.817, 2752 gold) and VitaminC (0.691), with 0.808 zero-shot on the Liu 2023 / Ye 2024 / Han 2024 academic fixtures. For the deterministic cascade archive (six-iteration improvement cycle, CV mean accuracy 1.0, same three academic papers), see [`references/grounding-results/`](references/grounding-results/) and [`references/README.md`](references/README.md). Current lexical manifold experiment results: [`docs/experiments/lexical-grounding-sota.md`](docs/experiments/lexical-grounding-sota.md).

### Usage

```bash
# Build a deliverable from input documents
/document-processing:process synthesize expert opinions into position paper

# Update existing output with new source material (re-grounds the changed content)
/document-processing:update add new hearing transcript to timeline

# Validate a document against rules and against its sources
/document-processing:validate

# Bare grounding - single claim, one document, or a batch via source_map.yaml
/document-processing:grounding

# PDF toolkit - extract text and tables, merge, split, fill forms, OCR, batch
/document-processing:pdf merge the three hearing transcripts into one PDF

# First run: initialise the grounding engine offline; --semantic also fetches the semantic models (~1.4 GB)
document-processing setup

# Direct CLI: ground a single claim (all four layers when semantic enabled)
document-processing ground \
  --claim "Kubernetes runs on 12 nodes" \
  --source docs/source.md \
  --threshold 0.85 --bm25-threshold 0.5 --semantic-threshold 0.85 --json

# Batch ground N claims from JSON, force semantic on for this call
document-processing ground \
  --manifest validation/claims.json \
  --source docs/source.md \
  --output validation/grounding-report.md \
  --semantic
```

See [plugins/document-processing/README.md](plugins/document-processing/) for the grounding methodology, folder structure, and PDF processing details.

## Install

Run these commands in a terminal. The HTTPS URL clones without a GitHub SSH key. The first command adds the marketplace, and each `claude plugin install` installs one plugin:

```bash
claude plugin marketplace add https://github.com/stellarshenson/claude-code-plugins.git
claude plugin install project-management@stellarshenson-marketplace
claude plugin install devils-advocate@stellarshenson-marketplace
claude plugin install svg-infographics@stellarshenson-marketplace
claude plugin install datascience@stellarshenson-marketplace
claude plugin install document-processing@stellarshenson-marketplace
claude plugin install journal@stellarshenson-marketplace
```

Restart Claude Code, or run `/reload-plugins` inside it, to load the new plugins.

Inside Claude Code, use the same commands as slash commands: `/plugin marketplace add https://github.com/stellarshenson/claude-code-plugins.git`, then `/plugin install <plugin>@stellarshenson-marketplace` for each plugin you want. To add the marketplace and install one plugin in a single terminal command:

```bash
claude plugin install devils-advocate --marketplace https://github.com/stellarshenson/claude-code-plugins.git
```

The plugins drive the deterministic CLIs in the library. Each skill that calls one installs or upgrades the library first; without it the skills fall back to manual work. To install it yourself:

```bash
pip install stellars-claude-code-plugins
```

Provides these binaries:

| Binary | Used by |
|--------|---------|
| `svg-infographics` | `svg-infographics`, `devils-advocate` (visuals) |
| `render-png` | `svg-infographics` (Playwright-based SVG → PNG) |
| `journal-tools` | `journal` (check / sort / archive / layout / standardize) |
| `pm-tools` | `project-management` (report / list / pivot / search / refs / check / add / edit / close / reject / reopen / relate / ack / upgrade) |
| `hypothesis-tools` | `datascience` (`hypothesis` - experiments log ids, results, verdicts, check) |
| `review-tools` | `devils-advocate` (`adversarial-review` - dossier / findings / cost / research / prompt) |
| `document-processing` | `document-processing` (ground / validate / extract-claims / check-consistency / setup / calibrate / config / train-lexical) |

## Building a new plugin

Plugins are pure configuration - no Python code required. Create a directory with skills and register it in the marketplace:

```
my-plugin/
  .claude-plugin/plugin.json           # Plugin registration and skill triggers
  .codex-plugin/plugin.json            # Codex plugin registration
  skills/
    my-skill/SKILL.md                  # Skill definition with description and instructions
```

The `plugin.json` registers your skills with Claude Code, defining when they trigger and what tools they have access to. Each `SKILL.md` contains the instructions Claude follows when the skill is invoked.

Register your plugin in the marketplace by adding an entry to `.claude-plugin/marketplace.json`.
For Codex, use `.agents/plugins/marketplace.json`; each plugin is exposed through its `.codex-plugin/plugin.json` manifest.

## Development

```bash
make install          # create venv, install deps, editable install
make test             # run tests
make lint             # ruff format + check
make format           # auto-fix formatting
make build            # clean, test, bump version, build wheel
make publish          # build + twine upload to PyPI
python scripts/sync_plugin_versions.py --bump  # bump and sync Claude, Kimi, and Codex descriptors
```

## License

MIT License

<!-- marks:settings panel=hidden -->
