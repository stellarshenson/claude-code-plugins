---
name: report
description: "Use when the user wants a status, triage or test-coverage report on the project's acceptance criteria, ACC- items, defects, DEF- items or bug list, before anybody opens or searches acc-crit*.md or defects*.md: counts of done and open items, which ones are open, critical, untested, locked, blocked by another item, closed in a period or back again, who filed or owns them, whether an item on a topic exists. To file or change an item use defect or acc-crit; to judge the items use review"
allowed-tools: [Read, Bash, Skill]
---

# Report

**REQUIRED BACKGROUND:** before the first command read `../project-management/references/reports.md` (sections, filters, fields, the command for each kind of question). Before any write, a lock included, read `../project-management/SKILL.md` (the `project-management` skill) too. Both paths start at this file's directory.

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

1. Read `../project-management/references/reports.md`
2. **Run `pm-tools report`** on the store - `docs` scans for both disciplines, a path narrows to one
3. **Map a filtered ask onto flags; never filter by hand.** "The open defects only" is `--status open`, "what @kj has left in AUTH" is `--author @kj --category AUTH`; the flag for every other ask is in the table under Filters in `reports.md`. Flags combine. Every filter narrows the whole report except `--status`, which narrows ITEMS alone; `--detail` swaps the ITEMS tables for one block per item. Reading the document and filtering inside the answer is the failure this tool exists to prevent
4. **Asked about test coverage, run `pm-tools coverage`** - the grid of categories by tags (`UNIT`, `INTEGRATION`, `FUNCTIONAL`, `E2E`, `MANUAL`, any other tag, `NO-TEST` last), counting open and closed items alike; it takes the same filters
5. **Asked whether an item about X exists, run `pm-tools search docs "X"`** and paste its table, also when a report on hand already shows one: a report lists open items only, so an X that was filed and closed is missing from it
6. **Any other question no report section answers is a `list` or a `pivot`, still a table.** Who owns what by severity is `pivot --rows author --cols severity --status open`: without `--status open` both count closed and rejected items too. The ask-to-command table and the FIELDS vocabulary are in `reports.md`. Never tabulate by hand from the document - shape the table with the tools and paste it. A table of your own with a note that it is your count is still tabulated by hand: while the command has not run, give the command with every flag the question needs, and no table
7. **Asked for a summary, run `--summary`** - it prints the counts line, the status grid, the line `Open by severity` or `Open by importance`, and the level grid. Asked for something plain or short of a full report, `--plain` gives the grids and the queue with no icons and no CATEGORIES
8. **Paste the tables verbatim** - they are the deliverable. Do not re-type them, do not restate them in prose beside the table, do not summarise a table the user can read. A collection of items is always a table, never a bulleted list. The answer, and any text written for posting, is one block per question and consists of these blocks alone:

   ```
   <the question, two to six words>
   <the output of its command as markdown, outside a code fence, from the counts line to the last row of the last table>
   <or, when the command has not run yet: the command>
   ```

   The question line names no number, level or item: the output under it holds them
9. **Asked for the full report, add at most one line of your own**: what the reader should do next, if anything is obvious from the queue
10. **A `wip @xx until <stamp>` on an ITEMS row is a soft lock** - @xx is likely working on that item. Ask before picking a locked item up; lock one you pick up yourself with `pm-tools lock FILE --id ID --author @xx` and `unlock` it when you stop
11. **Audit mode** - asked to audit rather than report, run `pm-tools check docs --strict` first and lead with its errors and warnings; the report follows underneath. `check` reports, it does not repair: a dangling relation is an error `unrelate` removes, a blocked-by or override cycle and a one-sided override are errors that name the `relate` call which repairs them
<!-- improved 2026-12-21 | body 1008→884w / 34→43L | quality 20/20 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 4/8 held-out (fresh queries) | on haiku | via improve-skill -->
