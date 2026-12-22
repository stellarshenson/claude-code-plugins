---
name: review
description: "Use when the project's acceptance-criteria or defects document, acc-crit*.md or defects*.md, is to be judged critically as a whole, before anybody opens it: a second opinion, a sceptic or an outside reader, doubt that items are testable, reproducible, rated right, complete or free of contradictions, or a look before a release. For counts, status or a format check use report; to review code, a plan or any other document use devils-advocate:adversarial-review"
allowed-tools: [Read, Write, Bash, Agent, TaskCreate, TaskUpdate, Skill]
---

# Review

**REQUIRED BACKGROUND:** `../project-management/SKILL.md` (the `project-management` skill; the path starts at this file's directory) - the document's own rules and the flags of every `pm-tools` command.

**REQUIRED SUB-SKILL:** `devils-advocate:adversarial-review` - the two modes, the rounds, how a reviewer is spawned, the parts of its prompt, the adversary personas. It ships in the `devils-advocate` plugin, which must be installed. This skill adds what is specific to the two documents. For any other target, `/devils-advocate:adversarial-review` is the same skill with the full roster up front.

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

## Adversary per discipline - fixed, not inferred

| Target                        | Adversary      | Lens |
|-------------------------------|----------------|------|
| `docs/acc-crit*.md`           | `analyst`      | coverage gaps, unverifiable criteria, silos, spec-vs-code drift |
| `docs/defects*.md`            | `qa-engineer`  | risk-based coverage, can-each-test-fail, triage honesty, regression tests that keep a fix fixed |

Both documents in one ask: spawn both, one lens each, in a single message so they run concurrently. This is the one review where the adversary is not asked for - the discipline picks it. A named adversary from the user overrides the table.

## What to do

1. Read the one, invoke the other
2. **`TaskCreate` the review before spawning**, `TaskUpdate` it each round; `completed` on a clean round the user accepts. One task per review, not per lens and not per document
3. **Spawn the reviewers, one per document** - the first line of the prompt names the adversary from the table, `Adversary: analyst` or `Adversary: qa-engineer`; a reviewer without that name stops. The sub-skill decides how it is spawned: its workflow, or the `devils-advocate:adversarial-reviewer` subagent started by hand when there is no Workflow tool. Write the prompt as if for a process that knows nothing but what you typed: the adversary, the file, the discipline's rules that bind it (ids permanent, three states, severity mandatory on a defect, importance mandatory on a criterion, the log append-only), and what is locked. Never your own reasoning about the items - that is the thing under review
4. **Mode 2** (tools ON) is the default here - the document is read whole, and the reviewer needs the code to test a criterion's claim against reality
5. **Triage every finding against the document yourself.** Correctness findings (a criterion that cannot be verified, a defect with no repro, a severity or importance that does not match the item, a dangling relation) get fixed. Taste findings (wording, length, ordering, "this could be leaner") get a stated reason for declining, not an edit: one `log --event "review: declined, <reason>"`, and the item keeps its text even where a better one comes to mind
6. **Fix through `pm-tools`, never by hand** - lock each item before you write to it (`pm-tools lock FILE --id ID --author @xx`) and unlock when you leave it, then `amend --text` to reword, `edit --severity`, `--importance`, `--repro` or `--test` for any other field, `log --event` to record what the review found, `reject --event` with the reason for an item the review killed; every one of them takes `FILE --id ID --author @xx`. Before the first command, read each `ID` from the file: the full id on the item's line (`DEF-LNCH-3-PARSER`), also when the user or the reviewer names only `DEF-LNCH-3`, and never a placeholder. The review is itself an event worth logging on the items it touched
7. **The result of the last round decides the next step**
   - It had findings → fix them, then run another round. This round is part of the review: announce it, do not ask for it. Until a round comes back clean the document is not reviewed
   - It was clean → ask the user whether to accept it or to run one confirmation round, and recommend one of the two from the complexity of the campaign. A round run past that bar manufactures defects
8. **Gate** - `pm-tools check docs --strict` after the fixes
<!-- improved 2026-12-21 | body 764→858w / 43→45L | quality 23/25 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 5/8 held-out (fresh queries) | on haiku | via improve-skill -->
<!-- improved 2026-12-22 | body 764→890w / 43→45L | quality 24/25 assertions, old text 18/25, 1 grader, blind, uncalibrated, n=5/cell | trigger 5/8 held-out (fresh queries) | on haiku | via improve-skill -->
