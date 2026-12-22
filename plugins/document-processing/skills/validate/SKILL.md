---
name: validate
description: Use when a finished document has to be checked against its sources and against writing rules in one go - "can I send this", validate or audit a report, statement or essay, facts plus word count, tone, style, length, format, forbidden words or a client's rules, a compliance check. For the facts alone, use grounding; to work a correction into a delivered document, use update; to write a new one, use process
---

# Validate Skill

Two layers:

1. **Grounding** - every load-bearing claim verified against the sources, and the document checked against itself. The `grounding` skill holds the procedure
2. **Compliance** - tone, style, length, format, focus, custom rules (project criteria). The part that `grounding` does *not* do

## Output style (MANDATORY for all generated artefacts)

Every file this skill writes (`grounding-report.md`, `consistency-report.md`, `compliance-checklist.md`, `validation-summary.md`, `criteria.md`) uses telegram-style: short clauses, drop articles/copulas where meaning stays clear, one fact per line, bullets not paragraphs, concrete numbers over adjectives, no hedging ("may"/"might"), imperative actions. Reviewers skim for verdicts - prose costs attention.

## Pre-flight install (MANDATORY - run every session, no asking)

```bash
python3 -m pip install --user --upgrade stellars-claude-code-plugins 2>&1 | tail -1
LIB=$(python3 -c "import importlib.metadata as m;print(m.version('stellars-claude-code-plugins'))" 2>/dev/null) || { echo "FATAL: toolkit unavailable"; exit 1; }
PLUG=$(grep -m1 '"version"' "${CLAUDE_PLUGIN_ROOT}/.claude-plugin/plugin.json" 2>/dev/null | cut -d'"' -f4)
OLDER=$(printf '%s\n%s\n' "$LIB" "$PLUG" | sort -V | head -1)
[ -n "$PLUG" ] && [ "$LIB" != "$PLUG" ] && [ "$OLDER" = "$LIB" ] && { echo "STALE: library $LIB older than plugin $PLUG - refusing to run on an outdated CLI; re-run the upgrade"; exit 1; }
echo "toolkit $LIB"
```

**Run the CLI without touching the caller's project.** The gate above puts it on PATH, so the bare command name is the whole invocation. `uv run` instead resolves whatever project the working directory sits in and writes `uv.lock` and `.venv` into it, so if you reach for uv pass `--no-project` (`uv run --no-project <cli> ...`) - it skips project discovery, leaves the tree untouched and still finds the same PATH binary. `--no-sync` and `--frozen` are not substitutes; both still create `.venv`.

The upgrade always runs - a stale-but-importable install is exactly the failure this gate prevents, and the reinstall also repairs a stale shim on PATH whose package is uninstalled in the active Python. Never ask - just run the line. The CLI is mandatory for the grounding layer; without it, say so and stop rather than degrade to manual search.

## Phase 0: Gather Criteria

Ask if not provided.

**Required:**
- **Document to validate**: path
- **Source document(s)**: path(s) for grounding

**Optional (offer defaults):**
- **Word count range**: min-max (default: no constraint)
- **Tone**: first-person / formal / technical / conversational (default: infer)
- **Style rules**: patterns to enforce or prohibit (default: none)
- **Target audience**: default general
- **Section format rules**: bullets, section lengths, heading structure (default: none)
- **Focus rules**: excluded or prioritised content (default: none)
- **Format rules**: encoding, spacing, links (default: UTF-8, single spacing, no links)
- **Custom rules**: key-value pairs

If the user is unsure how to phrase rules, load the real rule-set examples in `${CLAUDE_PLUGIN_ROOT}/examples/` and use them to draft concrete, measurable criteria - word ranges with a preferred band, exclusion lists with example quotes, a falsifiable "does this sentence change what the reader knows" test. Adapt the shape, not the content.

## Phase 1: Setup

Create `validation/` in project root. All artifacts here - single directory = one place to delete, diff, archive.

```
validation/
├── criteria.md              <- collected criteria summary
├── claims.json              <- extracted claims (grounding layer)
├── grounding-report.md      <- grounding layer output
├── consistency-report.md    <- self-consistency check output
├── compliance-checklist.md  <- compliance layer output
├── validation-summary.md    <- final verdict
└── <filename>_corrected.<ext> <- best-effort corrected copy
```

Write all criteria to `criteria.md`.

## Phase 2: Grounding layer

REQUIRED SUB-SKILL: `grounding`. Ask the user its semantic question before the first run; `--semantic` is added only when the user agrees. Apply its repair for each kind of source, its review of `claims.json` and its verdicts verbatim; do not write a parallel ruleset here. The commands with the paths of this skill:

```bash
document-processing extract-claims --document <doc> --output validation/claims.json
# review validation/claims.json, then:
document-processing ground \
  --manifest validation/claims.json \
  --source <source> [--source <other>] [--primary-source <source>] \
  --output validation/grounding-report.md

document-processing check-consistency --document <doc> --output validation/consistency-report.md
```

Do not skip the third command; a validated document must be both grounded against its source AND internally consistent. For a batch of documents, the `grounding` skill says how to run them with one `source_map.yaml` instead.

Carry the grounding score, the list of UNCONFIRMED / CONTRADICTED items and the consistency findings forward into Phases 3-5.

## Phase 3: Compliance Checklist

Check against all criteria. Generate `compliance-checklist.md`:

```markdown
# Compliance Checklist

- document: <path>
- date: <date>

## word_count
- count: XXX
- range: [min, max]
- pass: yes/no
- action: trim N / expand N / ok

## tone
- expected: <tone>
- violations: [quotes] / none
- action: rephrase N passages / ok

## style_rules
(per rule)
- rule: <desc>
- status: pass/fail
- violations: [quotes] / none
- action: fix / ok

## focus_rules
- prohibited found: [quotes] / none
- required present: [list] / yes/no
- action: remove N / add N / ok

## format
- encoding: UTF-8 yes/no
- spacing: correct yes/no
- links: N / none
- action: fix / ok

## section_format
(per rule)
- rule: <desc>
- status: pass/fail
- details: [measurements]
- action: fix / ok

## custom_rules
(per rule)
- rule: <desc>
- status: pass/fail
- evidence: [details]
- action: fix / ok
```

Python scripts for measurable checks (word count, point length, links) - never eyeball; human counting on long docs is unreliable, off-by-N errors cascade into wrong verdicts.

## Phase 4: Validation Summary

Generate `validation-summary.md`:

```markdown
# Validation Summary

- document: <path>
- sources: <path(s)>
- date: <date>

## grounding
- claims: X
- score: X/Y (Z%)
- issues: [list] / none

## consistency
- findings: X / none
- issues: [list] / none

## compliance
- rules: X
- passed: X
- failed: X
- issues: [list] / none

## verdict
PASS / PASS WITH WARNINGS / FAIL

## required_actions
1. <fix>
2. <fix>
...
(or "none - document passes all checks")
```

## Phase 5: Apply Corrections (best effort)

Always produce corrected copy - separate file so original stays reviewable; overwrite the original only on explicit request:

1. Copy original → `validation/<filename>_corrected.<ext>`
2. Apply corrections:
   - UNCONFIRMED: rephrase to align with source or remove
   - CONTRADICTED: fix to match source
   - Consistency findings: reconcile the conflicting values
   - Compliance failures: fix formatting, trim, adjust tone
3. Re-run all three commands of Phase 2 and the compliance checks against the corrected version. `ground` reads only `claims.json`, so without a new `extract-claims` it checks the old text
4. Update `validation-summary.md` with post-correction status
5. Present diff to user

## Rules

- Never modify source document(s) - read-only; source integrity is the whole basis of grounding
- Quote evidence - actual text, not "confirmed"; verdict without quote is assertion
- Be specific - violations cite exact offending text + location
<!-- improved 2026-12-20 | body 1317→1121w / 205→194L | quality 25/25 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 5/8 held-out | on haiku | via improve-skill -->
