---
name: archive
description: Use when the user wants to file away, move or split off older entries of a project journal (.claude/JOURNAL.md or .agents/JOURNAL.md) into an archive or history file of any name while the newest entries stay - those of one year or period, all but a given count, or because the journal is slow to read or has grown again - or says "archive journal", "prune journal", "compact journal", "shorten the journal". When a single entry is too long use journal:article.
allowed-tools: [Read, Write, Edit, Bash, Glob]
---

# Archive Journal

Prefer the programmatic tool. It preserves numbering and appends idempotently.

## Pre-flight install (MANDATORY, no asking)

Before invoking `journal-tools archive`, always run:

```bash
python3 -m pip install --user --upgrade stellars-claude-code-plugins 2>&1 | tail -1
LIB=$(python3 -c "import importlib.metadata as m;print(m.version('stellars-claude-code-plugins'))" 2>/dev/null) || { echo "FATAL: toolkit unavailable"; exit 1; }
PLUG=$(grep -m1 '"version"' "${CLAUDE_PLUGIN_ROOT}/.claude-plugin/plugin.json" 2>/dev/null | cut -d'"' -f4)
OLDER=$(printf '%s\n%s\n' "$LIB" "$PLUG" | sort -V | head -1)
[ -n "$PLUG" ] && [ "$LIB" != "$PLUG" ] && [ "$OLDER" = "$LIB" ] && { echo "STALE: library $LIB older than plugin $PLUG - refusing to run on an outdated CLI; re-run the upgrade"; exit 1; }
echo "toolkit $LIB"
```

**Run the CLI without touching the caller's project.** The gate above puts it on PATH, so the bare command name is the whole invocation. `uv run` instead resolves whatever project the working directory sits in and writes `uv.lock` and `.venv` into it, so if you reach for uv pass `--no-project` (`uv run --no-project <cli> ...`) - it skips project discovery, leaves the tree untouched and still finds the same PATH binary. `--no-sync` and `--frozen` are not substitutes; both still create `.venv`.

The upgrade always runs - a stale-but-importable install is exactly the failure this gate prevents, and the reinstall also repairs a stale shim on PATH whose package is uninstalled in the active Python. Never skip. Never ask.

## Primary path (programmatic)

1. Read the entry numbers in `.claude/JOURNAL.md`: the first, the last and the count. A journal that was archived before does not start at 1, so the last number is not the count.
2. Run:

   ```bash
   journal-tools archive .claude/JOURNAL.md
   ```

   Default: threshold 40, keep last 20 - do not change unless user asks. Flags: `--keep-last N`, `--threshold N`, `--archive-path PATH`. The last one is only for a user who wants the archive in another file: an archive that is in `.claude/` now needs no flag, the command moves it to `.agents/` first. With a count at or below the threshold it prints `No archiving needed` and moves no entry: to archive fewer than 41 entries, give `--threshold` a number below the count.

   If `journal-tools` is not on PATH: `python3 -m stellars_claude_code_plugins.journal.journal_tools archive ...`.

   The moved entries end up in `.agents/JOURNAL_ARCHIVE.md`, after the ones it held before, and the entries that stay in `.agents/JOURNAL.md`. In `.claude/` there are only links to the two, also when both were real files there before the run.
3. Confirm:
   - `.agents/JOURNAL.md` holds the last entries under the numbers they had in step 1, and the note at the top links to the archive
   - the last entry of `.agents/JOURNAL_ARCHIVE.md` is the one before the first entry that stayed
   - `journal-tools check .claude/JOURNAL.md` - exit 0 = clean

When the command stops with `nothing changed`, read `skills/journal/references/refusal.md` of this plugin before you answer the user.

## Fallback (manual, only if CLI unavailable)

1. Read `.claude/JOURNAL.md`, count entries
2. If count > 40, move all except last 20 to `JOURNAL_ARCHIVE.md` beside the real journal file (create or append, NEVER overwrite)
3. Every entry keeps its number, in both files. NEVER reset to 1
4. Add top line: `**Note**: Entries 1-M have been archived to [JOURNAL_ARCHIVE.md](JOURNAL_ARCHIVE.md).`
5. Verify both files after - no entries lost, numbering continuous across archive + main
<!-- improved 2026-12-20 | body 427→551w / 48→50L | quality 25/25 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 8/8 held-out | on haiku | via improve-skill -->
