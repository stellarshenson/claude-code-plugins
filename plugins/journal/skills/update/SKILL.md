---
name: update
description: Use when work is done, settled or decided - a feature, fix, investigation, document change or design decision - and the user wants it in the project journal (.claude/JOURNAL.md or .agents/JOURNAL.md), on record or not lost, or says "update journal", "add journal entry", "add entry", "log this", "journal this", "write that down". When the project has no journal yet use journal:create; to track a bug that is still open use project-management:defect.
allowed-tools: [Read, Edit, Write, Bash, Glob]
---

# Update Journal

Two modes: **append** (default) or **update the last entry in place** (narrow case).

If neither `.claude/JOURNAL.md` nor `.agents/JOURNAL.md` exists, stop and tell the user to run `/journal:create` first.

## Mode decision

Read the last entry. Then pick:

- **Append** (default) — new work is a distinct task from the last entry. New number, new paragraph.
- **Update** — new work is a small continuation of the last entry (a minor follow-up fix, one more file touched, a clarification). Edit the last entry's Result paragraph in place **without inflating it**. Add one short sentence at most. If the continuation would push the entry past the Standard target (150 words), **append a new entry instead**.

Never update an entry whose version is already released (a git tag or a dated changelog section names it) — always append after a release.

When in doubt: append.

## Steps

1. **Pre-flight install (MANDATORY, no asking)**: before invoking `journal-tools`, always run:

   ```bash
   python3 -m pip install --user --upgrade stellars-claude-code-plugins 2>&1 | tail -1
   LIB=$(python3 -c "import importlib.metadata as m;print(m.version('stellars-claude-code-plugins'))" 2>/dev/null) || { echo "FATAL: toolkit unavailable"; exit 1; }
   PLUG=$(grep -m1 '"version"' "${CLAUDE_PLUGIN_ROOT}/.claude-plugin/plugin.json" 2>/dev/null | cut -d'"' -f4)
   OLDER=$(printf '%s\n%s\n' "$LIB" "$PLUG" | sort -V | head -1)
   [ -n "$PLUG" ] && [ "$LIB" != "$PLUG" ] && [ "$OLDER" = "$LIB" ] && { echo "STALE: library $LIB older than plugin $PLUG - refusing to run on an outdated CLI; re-run the upgrade"; exit 1; }
   echo "toolkit $LIB"
   ```

   **Run the CLI without touching the caller's project.** The gate above puts it on PATH, so the bare command name is the whole invocation. `uv run` instead resolves whatever project the working directory sits in and writes `uv.lock` and `.venv` into it, so if you reach for uv pass `--no-project` (`uv run --no-project <cli> ...`) - it skips project discovery, leaves the tree untouched and still finds the same PATH binary. `--no-sync` and `--frozen` are not substitutes; both still create `.venv`.

   The upgrade always runs - a stale-but-importable install is exactly the failure this gate prevents, and the reinstall also repairs a stale shim on PATH whose package is uninstalled in the active Python. Never skip. Never ask the user.

2. Run `journal-tools layout .claude/JOURNAL.md` before writing: it moves the journal to `.agents/JOURNAL.md` and leaves `.claude/JOURNAL.md` as a link to it. On a refusal, ask the user how to proceed and show them its message; write nothing until they answer.
3. **REQUIRED BACKGROUND:** read journal:journal, the file `skills/journal/SKILL.md` of this plugin. Its table "What to log, and at which level" decides for each piece of work whether it gets an entry, with which marker and how many words; its Style section says what a Result keeps.
4. Read the last entry. Note its number and task. Read the project version in `pyproject.toml` / `package.json` / `Cargo.toml`.
5. Pick mode (append vs update) per the rule above.
6. Write the entry at the end, into `.agents/JOURNAL.md` - the real file, never the link. Fill every slot:

   ```markdown
   <N>. **Task - <short depiction>** (v<version read in step 4>): <one-line summary><br>
       **Result**: <one dense paragraph, 50-150 words: what prompted the work, why this approach over the alternatives, files and functions, verification>
   ```

   The version is the one the project file carries now, released or not; a project without a version drops the parentheses. A Result under 50 words takes the marker `**Task [Short] - ...**`, one of 150-400 words `**Task [Extended] - ...**`.
7. **MUST run `journal-tools check .claude/JOURNAL.md`** after writing. Exit 0 = clean. Any error → fix and re-run.
8. Verify by reading the last 10 lines.

## Rules

- Append-only file. Numbers monotonic. Never renumber or reorder.
- Match the user's own summary length; never inflate. Never invent work.
- To rewrite an older entry N, use `journal-tools standardize --apply N --decision condense --body-file F .claude/JOURNAL.md` - the update mode here only touches the last entry.
<!-- improved 2026-12-20 | body 1168→655w / 104→55L | quality 34/35 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 7/8 held-out | on haiku | via improve-skill -->
