---
description: Use when an experiments log (*-experiments.md) or its final design document (*-sota.md) is to be written or changed, or the next experiments planned - document this experiment, record this round, which approach won and whether to keep it, correct an old result or verdict, ablation study, the winner written up in the SOTA document, hypothesis-tools, ids like E12-H37. For readers outside the field use datascience:popular-science; for finished work that was no experiment use journal:update.
allowed-tools: [Read, Write, Edit, Glob, Grep, Bash, Skill]
argument-hint: "what to document, e.g. 'record round R12: synthetic-retrained weights, single global cut, TNR 0.78' or 'conclude the SOTA doc for the docdistance track'"
---

# Hypothesis

Read this plugin's skill file `skills/hypothesis/SKILL.md` and follow it exactly. It owns the whole procedure: the two documents, the templates, the ledger CLI and the rules for a recorded verdict.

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

## Before the first write

Lock each hypothesis without a verdict before its first write, unasked - `hypothesis-tools lock LOG ID --author @xx`, 24 hours by default - and `unlock` when you stop. `list`, `show` and `report` name the hypotheses currently worked on before their table, so read that first and ask before writing to one another author holds. The lock never blocks a write: a foreign write warns once and lands, expired locks clear themselves, and `verdict` clears the lock it finds.

Pass the remainder of this invocation through unchanged as the skill's arguments. Without one, ask whether to record a round (the experiments log, the default) or to conclude the design (the SOTA document).
