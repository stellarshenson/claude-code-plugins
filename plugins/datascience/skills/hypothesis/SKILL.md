---
name: hypothesis
description: Use when an experiments log (*-experiments.md) or its final design document (*-sota.md) is to be written or changed, or the next experiments planned - document this experiment, record this round, which approach won and whether to keep it, correct an old result or verdict, ablation study, the winner written up in the SOTA document, hypothesis-tools, ids like E12-H37. For readers outside the field use datascience:popular-science; for finished work that was no experiment use journal:update.
allowed-tools: Read, Write, Edit, Glob, Grep, Bash, WebFetch
---

# Hypothesis

Maintain two research docs: a canonical **experiments log** (every hypothesis with setup, prediction, result, verdict) and a **SOTA document** (survivors distilled into a final design). Log is append-only and grows across runs; SOTA is rewritten when the arc converges.

> **Style** - terse technical-documentation: 1-2 overview sentences then factual bullets; one fact per bullet; numbers inline; no full stop ending a bullet; no em-dashes (use ` - `), unicode arrows (→), escape `\$`. Prose only where an argument needs it.

## Toolchain gate (MANDATORY - run before anything else)

Run this first, every session, before any other work. The upgrade always runs; a version mismatch blocks.

```bash
python3 -m pip install --user --upgrade stellars-claude-code-plugins 2>&1 | tail -1
LIB=$(python3 -c "import importlib.metadata as m;print(m.version('stellars-claude-code-plugins'))" 2>/dev/null) || { echo "FATAL: toolkit unavailable"; exit 1; }
PLUG=$(grep -m1 '"version"' "${CLAUDE_PLUGIN_ROOT}/.claude-plugin/plugin.json" 2>/dev/null | cut -d'"' -f4)
OLDER=$(printf '%s\n%s\n' "$LIB" "$PLUG" | sort -V | head -1)
[ -n "$PLUG" ] && [ "$LIB" != "$PLUG" ] && [ "$OLDER" = "$LIB" ] && { echo "STALE: library $LIB older than plugin $PLUG - refusing to run on an outdated CLI; re-run the upgrade"; exit 1; }
echo "toolkit $LIB"
```

**Run the CLI without touching the caller's project.** The gate above puts it on PATH, so the bare command name is the whole invocation. `uv run` instead resolves whatever project the working directory sits in and writes `uv.lock` and `.venv` into it, so if you reach for uv pass `--no-project` (`uv run --no-project <cli> ...`) - it skips project discovery, leaves the tree untouched and still finds the same PATH binary. `--no-sync` and `--frozen` are not substitutes; both still create `.venv`.

Both branches exit non-zero and neither is advisory: an absent library (`FATAL`) and a version mismatch (`STALE`). A mismatch means the CLI is not the one this file was written against, so its documented flags and rules are unverified. Report the line and stop; do not work around it.

## A recorded verdict stays

A recorded Result and Verdict stay as written, in the hypothesis's block and in its row of the research-at-a-glance table, also when they turn out to be wrong. A re-run, a fix or a changed threshold that changes the verdict is a new hypothesis in a new `E<batch>`. The whole sequence, for a re-run of E02-H5 in a log whose last hypothesis is E03-H7:

```bash
L=docs/experiments/<project>-experiments.md
hypothesis-tools register  $L --author @xx --new-batch --slug <slug> \
    --field "Supersedes=E02-H5 (<cause>)" --field "Hypothesis=<claim>" --field "Lever=<lever>" \
    --field "Mechanism=<mechanism>" --field "Prediction=<prediction>" --field "Acceptance bar=<the bar of E02-H5>"
# prints the new id, here E04-H8
hypothesis-tools result    $L E04-H8 --author @xx --text "<new numbers>"
hypothesis-tools verdict   $L E04-H8 --author @xx --text "Kept; <number against the bar>"
hypothesis-tools result    $L E02-H5 --author @xx --qualifier "re-run <date>" --text "<new numbers>"
hypothesis-tools log-event $L E02-H5 --author @xx --event "<cause>, re-run <numbers>; superseded by E04-H8"
```

Then add one row for E04-H8 to the table. The row of E02-H5 keeps its result and its verdict. A re-run that leaves the verdict standing needs only the last two commands.

| thought | fact |
|---|---|
| "The old numbers came from a bug, nobody needs them" | Whoever read them needs the reason they changed, and only the old entry with its log line gives it |
| "The user asked to correct the entry" | The new hypothesis is the correction; give it, and say in one sentence why the old entry stays |
| "The summary table is not the record" | A row that says Kept under an id whose block says Refuted is a false record |
| "There is no time for a new round" | It is five commands |
| "I have no shell, so I give a text to paste" | Give the user the commands; a Result, a Verdict, a log line and an id are never edited by hand |

## Ledger queries and appends - `hypothesis-tools`

Work the ledger through the CLI, never by re-reading or free-editing the file. Writes are append-only: nothing rewrites recorded text. Edit writes only the prose around a block - the overview paragraph and the tables. Read `references/ledger-queries.md` before you use a flag that this table does not show or repair what `check` reports.

Without a shell in the session neither the gate nor the CLI can run. Say that in one sentence and do the rest: read the log, write the tables and the text, and give the user the commands, the gate first.

| command | does |
|---|---|
| `hypothesis-tools next-id <log>` | next free global `H<n>` + next `E<batch>` - the fanout dedupe number |
| `hypothesis-tools list <log> [--verdict V] [--batch E12] [--json]` | every id, slug, verdict + the tally; `--verdict none` for unverdicted |
| `hypothesis-tools show <log> E12-H33` | one hypothesis verbatim, instead of the whole log |
| `hypothesis-tools report <log>` | batches down, verdict labels across - the round state as one paste-ready table |
| `hypothesis-tools values <log> <quantity>` | every reading of one measured quantity (`DR`, `gold_full`) with id, line and context |
| `hypothesis-tools author <log> --handle @xx --name N` | add or update a `## Authors` roster entry - do this once before the first write |
| `hypothesis-tools register <log> --slug S --field N=V ... --author @xx` | append a pre-registered hypothesis at the next free ordinal; `--new-batch` opens the next round; a `Result` or `Verdict` field is refused |
| `hypothesis-tools result <log> <id> --text T --author @xx` | record the Result - immutable, a second reading needs `--qualifier Q` |
| `hypothesis-tools verdict <log> <id> --text "Label; number" --author @xx` | record the one Verdict - a flip is a new round |
| `hypothesis-tools log-event <log> <id> --event E --author @xx` | append one dated log line |
| `hypothesis-tools field <log> <id> --name N --text V [--update] --author @xx` | add a field the template does not name, or replace one already recorded |
| `hypothesis-tools lock / unlock <log> <id> --author @xx` | mark a hypothesis as being worked on, 24 hours by default; `unlock` releases it, `list --locked` shows who holds what |
| `hypothesis-tools attach <log> <id> --path P [--path P]... --author @xx` | attach a plot, a run log or a document with its checksum; `check` warns when the artefact changed or went missing |
| `hypothesis-tools check <log>` | validates the ledger; exit 1 on any error |

- **Every write is authored** - `--author @xx` must already be on the `## Authors` roster; ask for the handle once and reuse it for every write in the session
- **Lock what you pick up, unasked** - `lock` before the first write to a hypothesis without a verdict, `unlock` when you stop; the tool refuses a lock on a hypothesis that carries a Verdict. Two agents that hold no lock write the same hypothesis without either seeing the other. The lock is never a gate: a write by another author warns once and lands, expired locks clear themselves, and `verdict` clears the one it finds. `list`, `show` and `report` open with `N hypothesis(es) currently worked on: ...` on stderr - read that before choosing, and ask the holder before working on a hypothesis somebody else holds

## Workflow

- Pick the doc - experiments log (recording work) or SOTA doc (concluding once the arc converges)
- Open the canonical doc before writing - `hypothesis-tools list` for the round state, `next-id` for the next ordinal, append after the last round
- Before a run, open the files the log names: data, scripts, harness. If they answer the question, no run starts; record the Result `reading of saved records: <files>`
- Generating hypotheses (single or fanout batch) - pre-register before anything lands or runs; see Fanout
- Before a hypothesis or an ablation runs - read `references/execution-and-ablation.md`; a spawned agent runs it, never the writing session. The brief opens with these words: "Later rounds and baselines read this run; missing values cost a new run. Score a few items from saved files first. Keep per item and arm, baseline included: raw output, metrics, time, cost, error reason, what the log's Next steps need. Record versions and lots." Scripts do the same
  - For large or private values, the brief adds: "A disk too small for text takes binary or parquet (float32: 4 bytes, text: up to 20). Never fewer values. Private content: start, end and counts."
- Draft, then re-read; cut any sentence a table or number carries faster

## Canonical documents across runs
One durable file many runs append to - the system of record, not a fresh writeup each session.
- **One log and one SOTA per track** - `docs/experiments/<project>-experiments.md`, `docs/<project>-sota.md`, named for the track not the date
- **Secondary-title marker** - under the H1, every canonical doc carries `**Canonical Experiments Document**` (log) or `**Canonical SOTA Document**` (design); marks the system of record beyond the filename
- **Find it first** - `Glob docs/**/*experiments*.md` and `*sota*.md`, confirm by the marker (a marked doc is canonical even if the filename misses the glob); append to it, never start a parallel doc for the track
- **Append-only** - each run adds its round at the end (`E<batch>` / `R<round>`), monotonic numbering; never renumber or rewrite an old round
- **SOTA on convergence** - rewrite only when the winning design changes; carries surviving components only
- **Cross-link the pair** - SOTA states the design, log proves it; each names the other by path
- **Sanitise every run** - no client/customer name (use "private dataset"); private data paths stay git-ignored

## User-facing summary tables
Two tables in the conversation - pre-registration (planned hypotheses, signed off before any run) and finding (same rows plus a Verdict column with its number). Distinct from the in-doc research-at-a-glance table.
- **Always show both** - before table = what the user signs off, after table = what was learned; surface in the reply, not only in the doc
- **The pre-registration table has these columns**, read `references/summary-tables.md` before you fill them:
  `| ID | Attacks (contrarian round only: id of the Kept or Confirmed finding) | Hypothesis under test (claim) | Lever (one knob) | Prediction | Falsifier (acceptance bar) |`
- **Render 2+ hypotheses as a markdown pipe table** - one row per hypothesis, never `label: value` stanzas or `────` blocks; adapt only when the render genuinely needs otherwise (single hypothesis, one-number answer)

## Writing a hypothesis
Read `references/per-hypothesis-template.md` before you register one: the field set, the verdict labels, what a reader needs to re-run it, how to set a bar.
- **Hypothesis form** - `because <mechanism>, <intervention> will <outcome ≥ threshold> while <guardrail>`; guardrails the whole batch shares are declared once in the batch's opening line, never restated per block
- **Id** - `E<batch>|R<round>-H<n>`, one global ascending `<n>` never reset; a 2-3 part slug aids memory but the numeric id is the identity; the batch/round token groups 2-5 hypotheses

## Fanout - generating the next round
Generate hypotheses from the campaign's kernel instead of waiting for them.
1. Read `references/fanout.md` before you write the first hypothesis - scale, persona choice, kernel, dedupe. Ask the user for scale and persona, unless the request states them
2. Read `generators/<persona>.md` of the chosen persona - what each hypothesis of that round must name stands only there. Tests against the project's own results are the contrarian round
3. Propose every hypothesis in the pre-registration table and get it signed off BEFORE it is appended or executed
4. Land each signed-off hypothesis with `hypothesis-tools register`

## SOTA document
Conclusion doc; carries surviving components only, cross-links the log as evidence.
1. Read `references/sota-document.md` before you write the first line - section order and each section's must-have. Drop a section only when the design has nothing for it
2. Write `not recorded in the log` for every hardware name, model, version, parameter and command that the log does not state, and ask the author for it in your reply
3. Under Performance, name the metric that improved and the one that got worse against the naive baseline, with the reason why that loss is accepted
4. When the log holds no ablation round, the first sentence of your reply says that the design is not concluded yet and proposes that round - the strongest hypothesis or all survivors, one component removed at a time, to measure each component's marginal worth; the document proposes it too, under Conclusions

## Examples
Before you create a document, a section or a code file, read `references/experiments-log-structure.md` (log, file layout, code names), then the closest match here, and mirror its section order; do not invent structure.
- `quantized-inference-experiments.md` - **primary reference**; per-hypothesis-regime shape, each hypothesis owning its models / harness: overview → lever-detail → Lever → `<br>`-labelled Experiment → Result
- `wmd-docdistance-experiments.md` - compact / shared-Setup variety; one batch, five one-toggle levers
- `wmd-docdistance-sota.md` - canonical SOTA, maths-heavy Mechanism (LaTeX, why-not-cosine)
- `lexical-grounding-experiments.md` - long multi-round arc, 12 rounds across data growth and ship decisions
- `lexical-grounding-sota.md` - deterministic-track SOTA, no maths-heavy mechanism

## Rules
- **Reasonable, not rigid** - fit the structure to the problem the document solves; record what a reader needs to reproduce and understand, skip what does not apply; templates are a checklist to judge against, never a blank form to fill
- **Tables for sweeps** - hypothesis × lever × result; never prose where a table scans faster
- **Numbers inline** on every claim; a verdict label on every hypothesis
- **Naive baseline mandatory** - defined and described in Methodology with its numbers on every metric; every result is a delta against it; beating it is the minimum bar for a Kept / Ships verdict
- **Reproducibility** - a reader re-runs every hypothesis FROM THE DOC ALONE, without the transcript or the code; `references/per-hypothesis-template.md` names what to record
- **Source paper → invoke `datascience:papers`** - when a hypothesis derives from a paper (arXiv, DOI), download the PDF and write its structured digest into `references/papers/` (`[paper] <name>, <year>.pdf` + `[paper digest] <name>.md`); point the Experiment `source:` line at BOTH the local digest and the original URL; a cited-but-undigested paper is a defect - the digest is what a reader consults without re-fetching
- **Ask the author, don't guess their regime** - in the log and in the SOTA doc; when the hypothesis is the user's and they hold the knowledge of how they mean to test it, ask for the Experiment detail you cannot verify from the repo (exact identities, parameters, materials, environment, intended notebook, prior work) rather than filling it with a plausible guess - a fabricated regime reads as recorded fact. Where the agent proposes the hypothesis or the setup is standard, fill it reasonably and move on
- **Maths** - equations liberally, never prose where a formula is exact; unicode glyphs inline for copy-paste (`τ(i) = Σⱼ Tᵢⱼ·posⱼ / Σⱼ Tᵢⱼ`, `√(2 − 2cos)`); every full/display equation as a separated `$$…$$` block on its own line (blank line above/below) in Mechanism - these are rasterised to images for surfaces without MathJax (Medium, DOCX); never `$…$` inline in a sentence, never a standalone maths section
<!-- improved 2026-08-05 | body 2522→2059w / 97→98L | quality structure-parity vs pre-edit arm (7/7 required elements, identical section order), n=1/cell, no blinded graders, uncalibrated | trigger 4/8 held-out (description unchanged this pass; optimizer beat it in 0 of 3 iterations) | via improve-skill -->
<!-- improved 2026-12-21 | body 3093→2415w / 138→137L | quality 85/85 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 5/8 held-out | on haiku | via improve-skill -->
<!-- improved 2026-12-21 | body 2415→2474w / 137→137L | quality 7/24 execution-records checks at ≥8/10 (n=10/cell), 17/17 prior checks held at 5/5 (n=5/cell), 1 unblinded grader (the editor), uncalibrated | trigger not measured (description unchanged) | on haiku | via hypothesis-telemetry edit -->
<!-- improved 2026-12-21 | body 2474→2714w / 137→140L | quality 17/24 execution-records checks at ≥8/10 (n=10/cell), 17/17 prior checks held at ≥4/5 (n=5/cell), 1 unblinded grader (the editor), uncalibrated | trigger not measured (description unchanged) | on haiku | via hypothesis-telemetry repair -->
<!-- improved 2026-12-22 | body 2714→2535w / 140→139L | quality 12/24 execution-records checks at ≥8/10 (n=10/cell; 9 of the 17 the long hint passed), 17/17 prior checks held at ≥4/5 (n=5/cell), 1 unblinded grader (the editor), uncalibrated | trigger not measured (description unchanged) | on haiku | via hypothesis-telemetry cut -->
