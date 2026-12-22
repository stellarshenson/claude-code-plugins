---
name: process
description: Use when a document that does not exist yet has to be written from source material and every fact must be traceable to it - "write a statement for the court", "put together one timeline", a report, catalogue or position paper out of letters, protocols, hearing records, interviews or the files in 1-input. To check a finished document, use validate; when it is already delivered and a new source or a correction arrives, use update; for single claims, use grounding
---

# Process - Structured Document Build

Builds a document from sources in five stages: objective (0), INSTRUCTIONS.md (1), BENCHMARK.md (2), folders (3), execution (4). Stage 4 runs the three phases that INSTRUCTIONS.md describes. No line of the document is written before the user has approved INSTRUCTIONS.md and BENCHMARK.md.

## Pre-flight install (MANDATORY - run every session, no asking)

Always run this single line BEFORE invoking `document-processing`. The upgrade always runs; a version mismatch blocks:

```bash
python3 -m pip install --user --upgrade stellars-claude-code-plugins 2>&1 | tail -1
LIB=$(python3 -c "import importlib.metadata as m;print(m.version('stellars-claude-code-plugins'))" 2>/dev/null) || { echo "FATAL: toolkit unavailable"; exit 1; }
PLUG=$(grep -m1 '"version"' "${CLAUDE_PLUGIN_ROOT}/.claude-plugin/plugin.json" 2>/dev/null | cut -d'"' -f4)
OLDER=$(printf '%s\n%s\n' "$LIB" "$PLUG" | sort -V | head -1)
[ -n "$PLUG" ] && [ "$LIB" != "$PLUG" ] && [ "$OLDER" = "$LIB" ] && { echo "STALE: library $LIB older than plugin $PLUG - refusing to run on an outdated CLI; re-run the upgrade"; exit 1; }
echo "toolkit $LIB"
```

**Run the CLI without touching the caller's project.** The gate above puts it on PATH, so the bare command name is the whole invocation. `uv run` instead resolves whatever project the working directory sits in and writes `uv.lock` and `.venv` into it, so if you reach for uv pass `--no-project` (`uv run --no-project <cli> ...`) - it skips project discovery, leaves the tree untouched and still finds the same PATH binary. `--no-sync` and `--frozen` are not substitutes; both still create `.venv`.

Never ask the user whether to install - just run the line.

## Stage 0: Objective

1. Read all files in `1-input/`, `4-references/` (examples and universal facts) and `.claude/CLAUDE.md`
2. Ask in one message for what the request leaves open:
   - **End state**: format, length, audience, language
   - **Source scope**: all input documents or specific ones
   - **Quality criteria**: what makes the result good or bad, dealbreakers
   - **Constraints**: what must not appear, tone, perspective
   - **Grounding priority**: how strictly claims must trace to a source
   - **Format rules**: date format, entry format, order of sections
3. Repeat until nothing is open, then summarize the objective for confirmation

## Stage 1: INSTRUCTIONS.md

Before you write the rules, read `references/UNIFORMIZATION.md` and the rule-sets in `${CLAUDE_PLUGIN_ROOT}/examples/`. Adapt their shape, not their content. Rules come from the quality criteria, the conventions of the domain, the output format and the standards in CLAUDE.md.

Write the file in the project root with every section of this template. It must work for somebody who does not know this skill: write the rules and commands out, never only a reference to another file.

```markdown
# <Task title>

## Context
<context from CLAUDE.md, refined objective>

## Directory structure
<1-input/ read-only, 2-wip/<task-name>/ for drafts and reports, 3-output/ for the final document>

## Source documents
<each file in 1-input/ that the task uses, what it holds, where the sources contradict each other>

## Uniformization rules
### R1: <name>
- Criterion: <word range, date pattern, word list - something a command can count or find>
- Violation: "<sentence that breaks the rule>"
### R2: ...

## Workflow

### Phase 1: Analyze & Draft
<steps of this task>, draft in `2-wip/<task-name>/<task-name>-draft-v1.md`
Gate 1: the user reviews the draft

### Phase 2: Verify & Ground
REQUIRED, with the real file names filled in:
- `document-processing extract-claims --document 2-wip/<task-name>/<task-name>-draft-v1.md --output 2-wip/<task-name>/claims.json`, then review claims.json
- `document-processing ground --manifest 2-wip/<task-name>/claims.json --source 1-input/<file> --source 1-input/<file> --output 2-wip/<task-name>/<task-name>-grounding-report.md`
- `document-processing check-consistency --document 2-wip/<task-name>/<task-name>-draft-v1.md --output 2-wip/<task-name>/<task-name>-consistency-report.md`
- corrections in `<task-name>-draft-v2.md`
Gate 2: the user reviews both reports and the corrections

### Phase 3: Uniformize & Deliver
<measure every rule, correct, measure again>, then `3-output/<file>.md` and both manifests
Gate 3: the user reviews the final document

## Execution mode
<A, B or C>
```

Present it for approval. Do not proceed until it is approved.

## Stage 2: BENCHMARK.md

Generate it from the approved INSTRUCTIONS.md:

1. **Scoring**: MINIMIZE a penalty score, target 0
2. **Programmatic checks**: word count in range, required sections present, date format consistent, forbidden patterns absent (found with grep)
3. **Grounding checks**: each HIGH-impact claim has a source reference
4. **Rule compliance**: one checklist item per uniformization rule
5. **Subjective quality**, sparingly: only what cannot be measured, with a rubric

Present it for approval. Do not proceed until it is approved.

## Stage 3: Folders

- Derive the task name from the objective in kebab-case, for example `timeline-reconstruction`
- Create `2-wip/<task-name>/` and its `README.md` manifest. Format and file names: `references/FOLDER-STRUCTURE.md`
- Ask for the execution mode, unless the user has already said it: A) Interactive, B) Semi-automated, C) Headless

## Stage 4: Execution

Read `references/WORKFLOW.md` first: the steps of each phase, the artifacts, the text at each gate, and the three modes. Then execute INSTRUCTIONS.md step by step.

- **Phase 2: REQUIRED SUB-SKILL: `grounding`.** It carries the semantic question, the verdicts and the OCR chain. `references/GROUNDING.md` says how the claims of the draft are classified
- At each phase gate, show the deliverables and wait for approval. Gates are MANDATORY in interactive and semi-automated mode
- After Phase 3, evaluate the document against BENCHMARK.md, then deliver it to `3-output/` and update both manifests

## Rules

- Never modify `1-input/`
- Intermediate artifacts in `2-wip/<task-name>/`, only final documents in `3-output/`
- `4-references/examples/` is guidance on format; never copy its content
- `4-references/facts/` holds grounding anchors (legal provisions, precedents)
- Every factual claim needs a source reference
<!-- improved 2026-12-20 | body 943→895w / 126→115L | quality 20/20 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 11/16 held-out (2 runs) | on haiku | via improve-skill -->
