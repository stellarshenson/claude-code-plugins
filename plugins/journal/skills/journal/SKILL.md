---
name: journal
description: Use when the user asks about or repairs the project journal (.claude/JOURNAL.md or .agents/JOURNAL.md) - what gets logged, what a Result holds, how long an entry may be, the [Short] and [Extended] markers, why the file is a link, entry numbers, a journal-tools error like "both exist; nothing changed". To write an entry use journal:update, to start a journal journal:create, to move old entries out journal:archive, to repair entry lengths journal:standardize, for one long entry journal:article.
allowed-tools: [Read, Write, Edit, Bash, Glob]
---

# Journal

Project audit trail. Every substantive task = one entry. Append at END. Last entry = newest.

## Pre-flight install (MANDATORY - run every session, no asking)

Always run this single line BEFORE invoking any `journal-tools` subcommand. The upgrade always runs - a stale-but-importable install is exactly the failure this gate prevents, and the reinstall also repairs a stale shim on PATH whose package is uninstalled in the active Python:

```bash
python3 -m pip install --user --upgrade stellars-claude-code-plugins 2>&1 | tail -1
LIB=$(python3 -c "import importlib.metadata as m;print(m.version('stellars-claude-code-plugins'))" 2>/dev/null) || { echo "FATAL: toolkit unavailable"; exit 1; }
PLUG=$(grep -m1 '"version"' "${CLAUDE_PLUGIN_ROOT}/.claude-plugin/plugin.json" 2>/dev/null | cut -d'"' -f4)
OLDER=$(printf '%s\n%s\n' "$LIB" "$PLUG" | sort -V | head -1)
[ -n "$PLUG" ] && [ "$LIB" != "$PLUG" ] && [ "$OLDER" = "$LIB" ] && { echo "STALE: library $LIB older than plugin $PLUG - refusing to run on an outdated CLI; re-run the upgrade"; exit 1; }
echo "toolkit $LIB"
```

**Run the CLI without touching the caller's project.** The gate above puts it on PATH, so the bare command name is the whole invocation. `uv run` instead resolves whatever project the working directory sits in and writes `uv.lock` and `.venv` into it, so if you reach for uv pass `--no-project` (`uv run --no-project <cli> ...`) - it skips project discovery, leaves the tree untouched and still finds the same PATH binary. `--no-sync` and `--frozen` are not substitutes; both still create `.venv`.

Ships `journal-tools` CLI (`check`, `sort`, `archive`, `layout`, `standardize`). Verify: `journal-tools --help`. Never skip this step. Never ask the user whether to install - just run the line.

## Commands

| Command | Use |
|---------|-----|
| `/journal:create` | INIT empty journal. Backfill from conversation context. Refuses if file exists. |
| `/journal:update` | DEFAULT. Append new entry. Extend last entry only if same task, pre-release. |
| `/journal:archive` | Move old entries to `JOURNAL_ARCHIVE.md`. Triggered >40 entries. |
| `/journal:standardize` | REPAIR. Use after `journal-tools check` reports entries over 150 words or a wrong `[Extended]` marker - never inline-edit oversized entries by hand. |
| `/journal:article` | EXTRACT. For entries over the Extended max (>400 words), pull the depth into a standalone article under `docs/` and condense the entry to a Standard-tier summary linking to the article. |

## Layout

The real journal is `.agents/JOURNAL.md`; `.claude/JOURNAL.md` is the relative link `../.agents/JOURNAL.md`. `JOURNAL_ARCHIVE.md` follows the same pattern once it exists. This holds in every directory whose `.claude/` holds the journal, the home directory included (`~/.claude/JOURNAL.md` → `~/.agents/JOURNAL.md`); a journal at any other path stays where it is.

`journal-tools layout .claude/JOURNAL.md` makes the layout. It moves a real `.claude/JOURNAL.md` and `.claude/JOURNAL_ARCHIVE.md` to `.agents/` byte for byte and leaves the links, adds the link for an `.agents/` file that has none, and for a journal not yet created makes the link, so the journal is written in `.agents/`. `archive`, `sort`, `standardize --all` and `standardize --apply` run it before they write; `check`, `sort --dry-run`, `standardize --list` and `standardize --prompt` move nothing. A real file on both sides, or a `.claude/` link that points anywhere else, is refused: exit 1, both paths named, nothing changed.

Write and edit the real file `.agents/JOURNAL.md`, never the link: an editor that saves by replacing the file turns the link into a second real file, and the next run refuses.

**On a refusal** ("both exist; nothing changed", "links to ... not to ...") never delete, merge or move either file yourself, and give the user no command that does it: first the user decides, entry by entry. Before you answer the user, read `references/refusal.md` and both files. Treat neither file as the stale copy: the one with the newer last entry can lack a correction that only the other one holds.

## Append-only

Never insert between entries. Never renumber by hand. Never reorder. Numbers monotonic.

`journal-tools sort .claude/JOURNAL.md` is the one way to close a gap or repair an order. It re-numbers sequentially from the lowest entry number, so an archived journal keeps its numbering, and every number after a gap changes (1,2,5 → 1,2,3). `--dry-run` previews. Flag: `--start-from N` to start elsewhere.

## What to log, and at which level

Take the first row that fits the work:

| The work | Level | Marker | Result |
|----------|-------|--------|--------|
| Only a git commit, version bump, tag, file cleanup or conversational query | no entry. State: "Not logging to journal: <reason>" | - | - |
| One line or one file, and no WHY to preserve - the diff IS the WHY: typo fix, one-line URL bump, dependency pin, dead-link patch | Short | `[Short]` | 1 - 49 words |
| Architectural decision, platform migration, multi-iteration debug, novel algorithm, or the user asks for an extended entry | Extended | `[Extended]` | 150 - 400 words |
| Everything else: feature, fix, document or diagram change, change in many files, investigation with findings - also when nothing was decided or nothing was changed | Standard, the DEFAULT | none | 50 - 150 words |

Over 400 words: move the depth into a standalone `docs/<slug>.md` via `/journal:article N`; the entry becomes a Standard summary + link.

Match the user's own summary length. 5-bullet summary -> not 400 words. "I touched lots of files" = not Extended. "This was hard" = not Extended.

## Entry format

```
<N>. **Task - <short depiction>** (v1.2.3): one-line summary<br>
    **Result**: dense paragraph - problem, solution, files/libraries, verification
```

A marker stands after `Task`, inside the bold: `**Task [Short] - <short depiction>**`.

Version tag only if project versioned: the version in `package.json` / `pyproject.toml` / `Cargo.toml`.

The Result is ONE paragraph at every level: no sub-headers, no bullet lists. Before you write an Extended entry, read the specimen in `references/examples.md`.

## Style

Telegram-style terse language by default - drop articles ("the" / "a"), drop copulas ("is" / "are" / "was"), dense paragraphs over multi-bullet structure, file paths and function names in backticks.

**Always keep the WHY.** Future-you (or another agent) reading this entry six months later needs to understand WHY the implementation or work was done, not just WHAT was done. The code itself shows what changed; the journal carries the rationale that does NOT survive in `git log` / `git blame` / the file content. Specifically keep:

- **Trigger** - what prompted the work (a user report, a forensic finding, a CI failure, a benchmark regression)
- **Why this approach over alternatives** - the design decision and its constraint ("picked A over B because of C")
- **Gotchas / non-obvious constraints** - things that surprised you and will surprise the next reader if undocumented
- **Cause-and-effect chains** - "X required Y because Z" - so the reader can reconstruct the reasoning when the code alone is insufficient

Drop ceremonial connective tissue, hedging, restated obvious context, and bullet-list expansions of single ideas. Keep load-bearing reasoning - especially the trigger and the why-this-approach.

## journal-tools check

```bash
journal-tools check .claude/JOURNAL.md
```

MANDATORY after write. Run BEFORE commit. Exit 1 = at least one error; warnings alone exit 0.

| Finding | Severity | Repair |
|---------|----------|--------|
| A Task without a `**Result**:` line, or with two or more | error | exactly ONE per Task: merge the bodies into one paragraph, or give the second part its own numbered Task |
| `**Result**:` outside any Task | error | its Task line is missing or mistyped; write it in the format above |
| Duplicate number, out of order | error | `journal-tools sort` |
| No title after `Task -` | error | add the title |
| Gap in the numbers | warning | `journal-tools sort` |
| `**Result**:` with an empty body | warning | write the body |
| Under 50 words, no marker | warning | add `[Short]`, or expand with the WHY |
| `[Short]` on 50 words or more | warning | drop the marker |
| Over 150 words, no marker | warning | the entry you just wrote: condense it, or add `[Extended]` if the depth is real. Older entries: `/journal:standardize` |
| `[Extended]` under 150 words | warning | `/journal:standardize` |
| Over 400 words, with or without a marker | warning | `/journal:article N` |
<!-- improved 2026-12-20 | body 1787→1376w / 184→110L | quality 57/60 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 5/8 held-out | on haiku | via improve-skill -->
<!-- improved 2026-12-22 | body 1787→1376w / 184→110L | quality 60/60 assertions, old text 34/60, 1 grader, blind, uncalibrated, n=5/cell | trigger 5/8 held-out | on haiku | via improve-skill -->
