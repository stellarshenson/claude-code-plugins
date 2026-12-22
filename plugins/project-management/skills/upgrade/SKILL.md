---
name: upgrade
description: "Use when an acceptance-criteria document or a bug list was written before the tracked format: items without ids or with bare ones such as DEF-3, headings without a category code, dated notes, P1 or URGENT as severity, a hand-kept contents table, or pm-tools check or report fails on most of its lines. For one new or changed item use acc-crit or defect"
allowed-tools: [Read, Write, Bash, Skill]
---

# Upgrade

**REQUIRED BACKGROUND:** `../project-management/SKILL.md` (the `project-management` skill) for the target schema, and `../project-management/references/upgrade.md` for the upgrade order and what the dry run refuses to guess. Both paths start at this file's directory.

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

## What to do

1. Read the two files named above, and the rubric of the discipline: `../project-management/references/acceptance-criteria.md` for importance, `../project-management/references/defect-tracking.md` for severity
2. **Follow the numbered procedure in `upgrade.md` literally, all six steps** - name, dry run, apply, every hinted command, a code for every item, gate. The hints are the work; the item codes are work no hint asks for
3. **Done** when `pm-tools check FILE` exits 0 and prints no `id has no code` warning. Missing hint lines and tags are warnings too and may take several passes on a large file
<!-- improved 2026-12-20 | body 508→375w / 31→27L | quality 25/25 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 10/16 held-out (2 runs) | on haiku | via improve-skill -->
