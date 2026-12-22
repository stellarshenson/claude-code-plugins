---
name: standardize
description: Use when entries of the project journal have the wrong length for their marker and are to be put right in place - journal-tools check warns of entries over 150 words without [Extended] or marked [Extended] but short - or the user says "standardize journal", "fix journal entry tiers", "repair journal", "our entries are the wrong length". To move the text of one long entry into a page of its own use journal:article.
allowed-tools: [Read, Write, Edit, Bash, Glob]
---

# Standardize Journal Entries

`journal-tools standardize --all` repairs three of the findings of `journal-tools check`:

- **Standard over target** - body > 150 words, no `[Extended]` marker → either depth is real (add marker) or body is inflated (condense).
- **Extended over max** - body > 400 words even with `[Extended]` marker → condense, marker can stay.
- **Spurious marker** - `[Extended]` present but body < 150 words → marker is false advertising → drop it.

It leaves every other finding as it is; their repairs are in the table of journal:journal (`skills/journal/SKILL.md`).

## Pre-flight install (MANDATORY, no asking)

```bash
python3 -m pip install --user --upgrade stellars-claude-code-plugins 2>&1 | tail -1
LIB=$(python3 -c "import importlib.metadata as m;print(m.version('stellars-claude-code-plugins'))" 2>/dev/null) || { echo "FATAL: toolkit unavailable"; exit 1; }
PLUG=$(grep -m1 '"version"' "${CLAUDE_PLUGIN_ROOT}/.claude-plugin/plugin.json" 2>/dev/null | cut -d'"' -f4)
OLDER=$(printf '%s\n%s\n' "$LIB" "$PLUG" | sort -V | head -1)
[ -n "$PLUG" ] && [ "$LIB" != "$PLUG" ] && [ "$OLDER" = "$LIB" ] && { echo "STALE: library $LIB older than plugin $PLUG - refusing to run on an outdated CLI; re-run the upgrade"; exit 1; }
echo "toolkit $LIB"
```

**Run the CLI without touching the caller's project.** The gate above puts it on PATH, so the bare command name is the whole invocation. `uv run` instead resolves whatever project the working directory sits in and writes `uv.lock` and `.venv` into it, so if you reach for uv pass `--no-project` (`uv run --no-project <cli> ...`) - it skips project discovery, leaves the tree untouched and still finds the same PATH binary. `--no-sync` and `--frozen` are not substitutes; both still create `.venv`.

The upgrade always runs - a stale-but-importable install is exactly the failure this gate prevents, and the reinstall also repairs a stale shim on PATH whose package is uninstalled in the active Python. Never skip.

## Procedure

Default journal path is `.claude/JOURNAL.md` unless an argument is passed. Keep this order:

1. **An entry over 400 words whose detail must survive**: `/journal:article N` first, with the number the check printed. It extracts the body into `docs/<slug>.md` and slims the entry to a summary + link. `--all` condenses every entry that is still over 400 words, and the words it cuts are stored nowhere else.
2. **A gap in the numbers**: `journal-tools sort .claude/JOURNAL.md`. Every number after the gap changes, so an entry number from the old check output names another entry from here on.
3. The repair, one call for all flagged entries:

   ```bash
   journal-tools standardize .claude/JOURNAL.md --all
   ```

   It decides each entry in a `claude -p` subprocess of its own, applies the decision and runs the check at the end. A refused, timed-out or unparseable response leaves the entry as it was and prints `entry N: SKIP (...)`. On a fully clean check (zero errors AND zero warnings) it writes a `<!-- standardize-clean: YYYY-MM-DD -->` comment near the journal top.

   Flags: `--standard-target N` (default 150), `--extended-max N` (default 400), the same as in `check`.
4. **An entry is still flagged**: run step 3 once more. Still flagged after the second run: stop, show the user the entry, its warning and its line from the `--all` output, and let them decide. No third run: the rubric is deterministic enough that the body needs human review, not another model spin.

Never edit the text of an entry by hand, before, during or after the run - only via `journal-tools standardize`. The CLI handles the structural rewrite (preserving indentation, joining body onto a single Result line, dropping the marker when condense pushes back into Standard).

## Debugging one entry

When `--all` printed `SKIP` for an entry and the user wants to see the prompt or the response, or to step through that one decision, read `references/standardize-manual.md` before you start a `claude -p` subprocess yourself.
<!-- improved 2026-12-21 | body 987→632w / 61→48L | quality 33/35 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 7/8 held-out | on haiku | via improve-skill -->
