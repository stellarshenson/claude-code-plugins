---
name: create
description: Use when a project has no .claude/JOURNAL.md and no .agents/JOURNAL.md yet and the user wants a journal, or says "create journal", "init journal", "start journal", "new journal", "set up a journal for this repo". When one of the two files exists use journal:update.
allowed-tools: [Read, Write, Bash, Glob]
---

# Create Journal

**Init-only.** Scaffolds a new journal and backfills entries from the current conversation.

## Steps

1. Read first, with the Read and Glob tools:
   - whether `.claude/JOURNAL.md` or `.agents/JOURNAL.md` exists. If one does, stop and tell the user to use `/journal:update` instead. No merge, no overwrite
   - the project version in `pyproject.toml` / `package.json` / `Cargo.toml`
   - **REQUIRED BACKGROUND:** journal:journal, the file `skills/journal/SKILL.md` of this plugin. Its table "What to log, and at which level" decides the marker and the length of each entry; its Style section says what a Result keeps
2. Scan the current conversation for substantive work units (feature, refactor, bug fix, doc set, design decision). Skip git ops, trivial cleanup, conversational queries. Never invent work: only log what actually happened in the visible conversation.
3. **Pre-flight install (MANDATORY, no asking)**:

   ```bash
   python3 -m pip install --user --upgrade stellars-claude-code-plugins 2>&1 | tail -1
   LIB=$(python3 -c "import importlib.metadata as m;print(m.version('stellars-claude-code-plugins'))" 2>/dev/null) || { echo "FATAL: toolkit unavailable"; exit 1; }
   PLUG=$(grep -m1 '"version"' "${CLAUDE_PLUGIN_ROOT}/.claude-plugin/plugin.json" 2>/dev/null | cut -d'"' -f4)
   OLDER=$(printf '%s\n%s\n' "$LIB" "$PLUG" | sort -V | head -1)
   [ -n "$PLUG" ] && [ "$LIB" != "$PLUG" ] && [ "$OLDER" = "$LIB" ] && { echo "STALE: library $LIB older than plugin $PLUG - refusing to run on an outdated CLI; re-run the upgrade"; exit 1; }
   echo "toolkit $LIB"
   ```

   **Run the CLI without touching the caller's project.** The gate above puts it on PATH, so the bare command name is the whole invocation. `uv run` instead resolves whatever project the working directory sits in and writes `uv.lock` and `.venv` into it, so if you reach for uv pass `--no-project` (`uv run --no-project <cli> ...`) - it skips project discovery, leaves the tree untouched and still finds the same PATH binary. `--no-sync` and `--frozen` are not substitutes; both still create `.venv`.

   The upgrade always runs - a stale-but-importable install is exactly the failure this gate prevents, and the reinstall also repairs a stale shim on PATH whose package is uninstalled in the active Python.

4. Run `journal-tools layout .claude/JOURNAL.md` before writing: it creates `.agents/` and makes `.claude/JOURNAL.md` a link to `.agents/JOURNAL.md`, the real file, which does not exist yet. On a refusal, ask the user how to proceed and show them its message; write nothing until they answer.
5. Write the header and one entry per work unit, numbered from `1`, in chronological order, into `.agents/JOURNAL.md` - never into the link, also when the user names `.claude/JOURNAL.md`. Fill every slot:

   ```markdown
   # Claude Code Journal

   This journal tracks substantive work on documents, diagrams, and documentation content.

   ---

   1. **Task - <short depiction>** (v<version read in step 1>): <one-line summary><br>
       **Result**: <one dense paragraph, 50-150 words: problem, solution and why this one, files/libraries, and last the test or run that verified it, or "not verified">
   ```

   A project without a version drops the parentheses. What step 2 skips stands in no Result either: not "committed", not "pushed". Count the words of every Result before you save: under 50 the heading is `**Task [Short] - ...**`, from 150 to 400 `**Task [Extended] - ...**`.
6. **MUST run `journal-tools check .claude/JOURNAL.md`**. Exit 0 = clean. Any error → fix and re-run.
<!-- improved 2026-12-20 | body 697→535w / 77→43L | quality 25/25 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 31/40 held-out (5 runs) | on haiku | via improve-skill -->
