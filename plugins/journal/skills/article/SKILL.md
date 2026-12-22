---
name: article
description: Use when the detail behind one project-journal entry (.claude/JOURNAL.md or .agents/JOURNAL.md) should live in a document of its own under docs/ - a numbered, named or the longest entry is too long for the journal, its story or reasoning deserves a standalone write-up, or journal-tools check reports "over extended max". When several entries have the wrong length use journal:standardize; for an article without a journal entry as its source use datascience:popular-science.
allowed-tools: [Read, Write, Edit, Bash, Glob, AskUserQuestion]
---

# Extract a journal entry into a `docs/` article

**Anything over 400 words means the entry has outgrown the journal.** Move the depth into a standalone article under the project's `docs/` folder and leave the journal entry as a Standard-tier summary that links to the article.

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

## Procedure

### 1. Locate and inspect the entry

```bash
journal-tools standardize .claude/JOURNAL.md --prompt <N>
```

This renders the per-entry prompt (full task line + body). Read the body and identify the load-bearing rationale segments - those are the article's natural structure.

If no entry number is provided, find candidates by running `journal-tools standardize .claude/JOURNAL.md --list` and filtering for `action_needed == "condense"` - that's the validator's signal for over-Extended-max entries.

### 2. Ask the user (MANDATORY)

Use `AskUserQuestion` to confirm the extraction and gather article metadata. **Do not skip this** - the user owns the title, scope, and location decisions:

| Question | Default suggestion |
|----------|---------------------|
| Create article from entry N? | yes |
| Article title? | derive a punchy title from the entry's `**Task -` line (drop the verb noise, keep the noun phrase) |
| Article filename + location? | `docs/<kebab-case-slug>.md` derived from the title; warn if the path exists and offer a date suffix |
| Article scope? | "verbatim copy of the entry body, lightly edited for flow" / "rewritten with section headers and code blocks" / "I'll pick - prompt me again at draft time" |
| Condense the journal entry to a summary + link? | yes (recommended; the point of extraction is to slim the entry) |
| Target summary length? | Standard (50-150 words) |

Bundle these into 2-4 `AskUserQuestion` calls (no more than 4 questions per call per the tool's cap). Use multi-select where natural.

### 3. Create the article

Write `docs/<slug>.md` with:

- H1 title (the user-approved title)
- A 1-2 sentence opening that states the article's purpose
- The entry body, restructured per the user's scope choice
- A footer line linking back to the journal entry: `*Originally from `.claude/JOURNAL.md` entry <N>.*`

Follow the markdown rules of the project. Cross-link to other `docs/` articles or source files where relevant.

### 4. Rewrite the journal entry through the CLI

**NEVER edit the journal directly.** `/journal:update` only appends or extends the last entry, so an older entry N goes through the deterministic path: write the new Result text to a file and apply it.

```bash
journal-tools standardize --apply N --decision condense --body-file <file> .claude/JOURNAL.md
```

The finished entry is:

```
N. **Task - <the same title>** (<the same version stamp, if there was one>): <the same summary><br>
    **Result**: <the new text, 50-150 words>. See [`docs/<slug>.md`](../docs/<slug>.md) for the full architectural rationale.
```

- The `[Extended]` marker is gone: the command removes it when the new text is under 150 words
- The link starts with `../` because the journal is the file `.agents/JOURNAL.md`, one folder below the project root
- Match the user's approved summary length

### 5. Validate

```bash
journal-tools check .claude/JOURNAL.md
```

The over-Extended-max warning on entry N should be gone. If new warnings appear (e.g. the condensed body fell below the Standard min 50), apply a corrected body the same way.

### 6. Report

Print one summary line:

```
entry N: extracted -> docs/<slug>.md (X words article + Y words journal summary)
```

## Rules

- One entry per invocation. If multiple entries are over-max, run it per-entry: each article needs its own title + scope decision.
- The article path is always under `docs/`. Refuse if the project has no `docs/` folder - prompt the user to create it first.
- Never delete the journal entry; only its `**Result**:` body shrinks.
- Never silently overwrite an existing article file. Warn the user, suggest a date suffix or alternate slug.
- If the user declines the extraction, exit cleanly.
<!-- improved 2026-12-20 | body 891→817w / 92→98L | quality 25/25 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 33/40 held-out (5 runs) | on haiku | via improve-skill -->
