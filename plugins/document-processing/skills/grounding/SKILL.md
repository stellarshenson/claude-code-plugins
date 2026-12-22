---
name: grounding
description: Use when someone wants to know whether a statement, or every statement in a document, is really in its source - fact-check, ground, verify claims, "is this backed by the report", "where does it say that", a hallucination check, a missing or wrong citation, claims against a transcript, a PDF or a scan, many documents each against their own sources. For tone, length, style or format checks as well, use validate
---

# Grounding Skill

Check claims against their sources with the `document-processing` CLI. A document run produces `grounding-report.md` (claims against sources) and `consistency-report.md` (the document against itself).

| You have | Run |
|---|---|
| One claim | Step 2 of the chain in its `--claim` form |
| One document | All three steps of the chain |
| Several documents, or a run that nobody watches | One `document-processing validate` with a `source_map.yaml`, never a loop over `ground` |

**Open the reference first, then plan, answer or run a command.** It is not a later step of the plan, because the plan follows from it:

- Several documents, or an unattended run: `references/batch.md` holds the file format, the exit codes and the place of the errors
- A source that is not plain text (PDF, scan, DOCX, ODT, RTF, HTML), or a warning that starts with `OCR-` or `SOURCE-`: `references/source-formats.md` holds the repair for each warning
- A question about effort tiers, thresholds, the NLI model or calibration on labelled evidence: `references/tuning.md`

## Pre-flight install (MANDATORY - run every session, no asking)

Run this block before the first `document-processing` command:

```bash
python3 -m pip install --user --upgrade stellars-claude-code-plugins 2>&1 | tail -1
LIB=$(python3 -c "import importlib.metadata as m;print(m.version('stellars-claude-code-plugins'))" 2>/dev/null) || { echo "FATAL: toolkit unavailable"; exit 1; }
PLUG=$(grep -m1 '"version"' "${CLAUDE_PLUGIN_ROOT}/.claude-plugin/plugin.json" 2>/dev/null | cut -d'"' -f4)
OLDER=$(printf '%s\n%s\n' "$LIB" "$PLUG" | sort -V | head -1)
[ -n "$PLUG" ] && [ "$LIB" != "$PLUG" ] && [ "$OLDER" = "$LIB" ] && { echo "STALE: library $LIB older than plugin $PLUG - refusing to run on an outdated CLI; re-run the upgrade"; exit 1; }
echo "toolkit $LIB"
```

**Run the CLI without touching the caller's project.** The gate above puts it on PATH, so the bare command name is the whole invocation. `uv run` instead resolves whatever project the working directory sits in and writes `uv.lock` and `.venv` into it, so if you reach for uv pass `--no-project` (`uv run --no-project <cli> ...`) - it skips project discovery, leaves the tree untouched and still finds the same PATH binary. `--no-sync` and `--frozen` are not substitutes; both still create `.venv`.

The pip line installs the grounding engine `groundrails` only on Python 3.12. On any other version, `document-processing` stops with `ModuleNotFoundError` until `python3 -m pip install --user groundrails` has run (`'groundrails[all]'` for `--semantic`). Below Python 3.11 it cannot run.

**The CLI is mandatory.** If it cannot be installed, say so and stop; do not replace it with a manual search.

## The semantic question

`--semantic` adds an embedding search and an entailment model. It is off by default, and only the user switches it on. Send this question word for word, on its own line. Do not shorten it or work it into a list of other questions, because the recommendation and the setup are what the user decides on:

> Shall I switch on `--semantic`? I recommend it: only these layers find a passage that means a claim, or contradicts it, in other words. One-time setup: `pip install 'stellars-claude-code-plugins[semantic]'` and `document-processing setup --semantic` (about 1.4 GB).

- **Before the first run** for a document or a batch, unless the user has already answered
- **Once more after a run without `--semantic`** when more than 25% of the claims are UNCONFIRMED, or when an UNCONFIRMED claim has fuzzy 0.50-0.85 and bm25 0.20-0.50. Put the count in front: "N of M claims stayed UNCONFIRMED."
- **The user declines**: lexical layers only for this session

With `--semantic`, exit 2 names the missing parts and the command that installs each one. It means that the engine did not run. It is never a grounding result.

## The chain

```bash
# 1 - list the claims, then review claims.json
document-processing extract-claims --document docs/brief.md --output validation/claims.json

# 2 - check every claim against the sources (add --semantic only after a yes)
document-processing ground --manifest validation/claims.json \
  --source docs/transcript.md --source docs/research.md \
  --primary-source docs/transcript.md \
  --output validation/grounding-report.md

# 3 - check the document against itself
document-processing check-consistency --document docs/brief.md --output validation/consistency-report.md
```

1. **Review `claims.json`.** The extraction is a heuristic and drops short sentences and bullets. Claims are the statements a document rests on: facts, attributions ("X said Y"), numbers, dates, named entities, every direct quote, and inferences presented as established. Add the ones that are missing, reword ambiguous ones, split compound ones, and remove headings, transitions and editorial sentences.
2. **Ground.** `--primary-source` names the one source that should support the claims; a claim found elsewhere is marked `[NON-PRIMARY]`. For one claim, use `document-processing ground --claim "TEXT" --source FILE --json`. Exit 0: all grounded. Exit 1: at least one claim is unconfirmed or contradicted. Exit 2: no result, read the message.
3. **Check consistency.** Grounding cannot see that a document contradicts itself: "42 users" on line 10 and "50 users" on line 80, or `dev/test/staging` on one page and `dev/staging/prod` on another. Exit 1 means that there are findings. Resolve each one before you call the document grounded.

When you run alone, write to `validation/`. When `validate`, `process` or `update` called you, write where the caller says.

## Verdicts

The status is what the tool printed. Your own reading, or the word of the user or a colleague, can lower a status and never raises it: the report records a check that anyone can repeat. An UNCONFIRMED claim becomes CONFIRMED only through a new run, with the claim reworded to the passage or with `--semantic`.

| The report says | A `--claim` run prints, also `match_type` in `--json` | Status in the report | Action |
|---|---|---|---|
| CONFIRMED, CONFIRMED (fuzzy), CONFIRMED (bm25 / topical), CONFIRMED (semantic) | EXACT, FUZZY, BM25, SEMANTIC | The form in the first column | Read the quoted passage, then quote it with its location |
| One of these with `VERIFY` | One of these with `"verification_needed": true`, shown only with `--json` | The same, with VERIFY | Open the source yourself and read the lines around the pointer before you write the status. The flag is a cue, not a verdict |
| UNCONFIRMED | NONE | UNCONFIRMED, also when you find a passage that supports it | Quote the closest passage. Reword the claim to it and ground again, or remove the claim |
| CONTRADICTED | CONTRADICTED | CONTRADICTED | Final: never promote it, never leave it out. Give the correction |

You add two statuses yourself:

- **INFERRED** - the tool printed UNCONFIRMED or NONE, and the claim is a summary, a synthesis or an inference across passages. Name the passages it rests on and say that no single passage states it. Never for a number, a date, a name, a quote or any other single fact
- **NOT APPLICABLE** - structural or editorial text

**Scores are signals.** Confidence is how many layers agree (`agreement` in the output), not the highest score of one layer. Open the source at the pointer (line, column, paragraph, page), not the whole file, when:

- the claim holds a number, a date or a name: "3-6 hours" and "36 hours" score almost the same
- one layer is high and the others are low: the passage often shares the topic and not the statement
- the pointer is far from the place where the claim should be, or `Source file` is not the file you expected
- the claim sounds invented: reject it unless its named entity is in the passage

When the passage contradicts a claim that the tool confirmed, the status becomes CONTRADICTED; quote the passage.

## Report

Complete the report that the tool wrote, and give the same fields when the user wants the list in the chat. Short clauses, one fact per line, numbers instead of adjectives, no hedging.

```markdown
# Source Grounding Report

- document: <path>
- sources: <path(s)>
- date: <date>

## Claims

### 1. <id>
- claim: "<exact text>"
- status: UNCONFIRMED
- scores: exact 0.00 / fuzzy 0.62 / bm25 0.20
- source: "<closest passage>" @ `docs/source.md:L88:C5 ¶5 pg2`
- reading: supports / contradicts / topical only, in one clause
- action: none, or the exact correction

## Summary

- total X, confirmed X, unconfirmed X, contradicted X, inferred X, n/a X
- grounding score: X/Y (confirmed / total factual)
- unconfirmed share: X%
- semantic: on / declined / not asked yet, question sent with this report
- consistency: X findings / not run yet, command given
```

## Rules

- Never modify a source document. Grounding rests on the sources staying as they are
- Run the CLI first, every time
- A verdict without a quoted passage and its location is an assertion, not evidence
- Every UNCONFIRMED or CONTRADICTED entry carries the exact text, the location and a concrete correction
<!-- improved 2026-12-20 | body 4035→1464w / 399→131L | quality 79/80 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 5/8 held-out | on haiku | via improve-skill -->
