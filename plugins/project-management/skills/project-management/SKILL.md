---
name: project-management
description: "Use when the tracker files acc-crit*.md and defects*.md, kept with the pm-tools CLI, need repair or a change across items, before anybody opens them: git conflicts or two items with one id, any part of an ACC- or DEF- id to rename, items to link, block, override or lock, a category note, the author handle of a new contributor, a refused hand edit or pm-tools call, what the ids and boxes in them mean, or whether such files can hold the criteria and defects of a team"
allowed-tools: Read, Write, Bash
---

# Project Management

Two tracking disciplines over one design: the markdown file is the whole store, `pm-tools` is the only way in, nothing is written down twice. Sized for a repository, a personal project or a small team - not a replacement for Jira.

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

## Read the reference before you act

This file holds what both disciplines share. The level rubrics and the working `add` commands are in the references, so reading the one that matches is a step of the work:

- **Before you write to a defects file** (`docs/defects*.md`, ids `DEF-<CAT>-<N>-<CODE>`) - read `references/defect-tracking.md`
- **Before you write to a criteria file** (`docs/acc-crit*.md`, ids `ACC-<CAT>-<N>-<CODE>`) - read `references/acceptance-criteria.md`
- **Before you answer a question about the items** (status, counts, coverage, who owns what, is X already filed) - read `references/reports.md`
- **Before you run `relate` or `unrelate`, and when `check` errors on a relation** - read `references/relations.md`
- **Before you run `rename-category` or change the notes under a category description, and when a merge brings back ids with a renamed code** - read `references/categories.md`
- **When the file holds git conflict markers, or two items carry one id after a merge** - read `references/conflicts.md`
- **Before you run `upgrade`, and when items have no ids** - read `references/upgrade.md`
- **Before you run `migrate-codes` or `rename-code`, and when `check` says an id has no code** - read `references/codes.md`
- **Before you write or read a `mechanism:` or `root-cause:` record** (`pm-tools mechanism`, `pm-tools root-cause`, `add --mechanism`, `add --root-cause`) - read `references/mechanism-and-root-cause.md`

## One place per fact

The item's text, its checkbox, its category and its log are each stored exactly once, on the line itself. Everything else - next free number, backlinks, index, counts, coverage - is computed on read.

- **No `## Contents`** - a hand-kept table of contents is a second index that drifts; `check` rejects one
- **No Open / Fixed sections** - status lives in the checkbox, so an item never moves
- **`check` reports, it does not repair**

## Ids

`ACC-SVG-1-CONSTRUCT`, `DEF-LNCH-3-PARSER`. Type prefix, category code, number, then the item code.

- **Category code** - uppercase mnemonic, declared once as inline code at the end of the `##` heading, never re-derived per item. Three to five letters recommended, six the usual ceiling; longer is accepted with a warning when the user chooses it, and `check` warns on it while it stands, so `--strict` fails; rename it only when the user asks. It must read as a word, so lengthen the tool's proposal whenever a letter or two spells the actual thing - `FRONT` over `FRON`, `GUARD` over `GUAR` - and never shrink it to bare initials
- **Number** - unique across the whole document, not per category; `add` takes one past the highest in the file or in a sibling tracker for the same prefix and category
- **Item code** - one or two hyphen-separated uppercase segments, each starting with a letter, naming what the item is about (`PARSER`, `RETRY-LOOP`, never `RETRY-30`), required on `add --code`
- **Permanent once assigned** - an item that moves category keeps its id, and `edit` / `amend` never drop the code. The category segment records where it was born; the `##` section it sits under is the live truth. `check` deliberately does not compare the two. The one exception is `rename-category`, which renames a category code in every id that carries it
- **Never reused** - no renumbering, no recycling from a closed item
- **Write the full id** - a base id (`DEF-LNCH-3`) resolves to the item in every link and `--id`, but `check` warns on one written on an item's line or any sub-line except `log:` and `attachment:`

## Line format

One item is one top-level checklist line plus indented sub-lines. No sub-checkboxes: anything worth its own state gets its own id.

```markdown
## <Category name> `<CODE>`

<one-line category description>

- log: 2026-08-26T08:40:12Z @kj category created

- [ ] `<ID>` **<title>** - <body>
  - <hint>: <the discipline's one-line hint>
  - test-tags: UNIT, FUNCTIONAL
  - <mechanism|root-cause>: 2026-08-31T09:12:44Z @kj <how it works, or why it breaks>
  - evidence: <the proof it is done - written by close, present only while closed>
  - related: <ID>, <ID> - free text around the ids
  - blocked-by: <ID>
  - overrides: <ID>
  - overridden-by: <ID>
  - lock: 2026-08-30T10:11:29Z @kj optional note
  - log: 2026-08-26T08:41:03Z @kj added
```

- Id first as inline code, then the `**bold title**`, then ` - ` and the body
- **Category** - the heading carries the full name and the code, the line under it the description, set with `describe --text`; `check` warns when a category has none
- **Log every event** - `- log: <stamp> <@handle> <event>`; append, never rewrite or delete. A failed attempt is logged, not erased
- **Tracker and category logs** - the same line without indent records a change wider than one item, written by the command that makes the change. The tracker log sits in the preamble, after the `# Title` line and its prose, before the first `##` heading; a category log sits after the description line, before the first item
- **Stamps are ISO 8601 UTC** - `2026-08-27T15:59:12Z`, always Zulu, never local and never a bare date: one unambiguous instant across zones, and it sorts as plain text
- Terse and factual; no emojis, no em-dashes, no unicode arrows (`-` and `->` are ASCII and legal), no trailing full stop
- **Details doc is the exception** - most items never need one. Where an item genuinely carries a root-cause study or a design argument, put it in `docs/<discipline>/<ID>-<slug>.md` and link it from the body

## Writing the text

Every free-text field is written in plain language: title, body, the `repro:` / `test:` hint, `evidence:`, `root-cause:` / `mechanism:`, the log event, the category description and its notes.

**Take the facts over first, then cut.** Before you shorten a report, put these into the body, in this order:

1. **What happens, with its qualifier** - `not`, `never`, `only`, `except`, `sometimes` stay whatever they cost
2. **Every message it quotes, whole and in quotes** - `"E_DISK: volume 2 is full"`, not `E_DISK`
3. **Numbers, units, ids, paths, symbol names** - copied exactly: never paraphrased, never rounded, never shortened
4. **The cause** - `cause: ...` when it is known, `likely cause: ...` for a guess, `cause unknown` for neither; a guess is never written as a finding

The bar is laconic for everything else: the shortest wording a reader who was not there acts on correctly, first read, and nothing past it.

- **Everyday words** - `stops`, not `terminates`; `two tokens issued`, not `duplicate credential emission`. Call each thing what the code calls it, so the reader can search for it; define a term where you use it (`a mark is broken when ...`)
- **One reading only** - a sentence with a second possible meaning is rewritten, not clarified later. `refresh fails after logout` says neither which refresh nor whose logout
- **Compression is welcome** - drop articles and filler, fragments are fine: `auth token sometimes empty on first turn after fork` is a whole body. This store is the exception to the rule that ticket text is written in full prose; it sits next to the code and is read by whoever works the code, agent or person
- **Nothing past the minimum** - a clause earns its place by naming a mechanism, a site, a number or the harm. Everything else goes: the reasoning behind the item, what the title already said, why it matters, how the fix was arrived at. Delete it, do not shorten it. Past roughly 40 words a body is usually explaining itself - run the test again on each clause
- **Short is the default; stop once it is enough** - a title is a few words, a body one or two sentences, a log event one line. `pm-tools` refuses a free-text argument over 50 words unless `--reason` says why it needs the length; the reason is kept on the item's log line. `describe --text`, `describe --append`, `relate`, `lock` and `author` take no `--reason` and refuse a text over 50 words; `describe --text-file` writes a prose block and has no word limit. A long writeup almost always needs deleting, not a reason
- **Compression that does not compress is not compression** - invented short forms (`cfg`, `impl`, `req`) and mangled grammar cost the same as the plain words and make the reader decode; well-known acronyms (`API`, `HTTP`, `UUID`) are already plain. Where the plain phrasing is already the shortest, that is the wording

| Instead of | Write |
|------------|-------|
| The authentication token is intermittently empty on the first turn following a session fork | auth token sometimes empty on first turn after fork |
| Fixed the issue by addressing the underlying race condition | token awaited before first turn; 79 pytest green |

The register, on filed items:

```markdown
- [ ] `ACC-ANIM-143-DEFAULT` **Typing animation default** - MEDIUM; typing animation on by default, 25 characters per second instead of 10; saved settings keep their value
- [ ] `DEF-CUE-68-TAB` **Tab marker does not turn** - MEDIUM; likely cause: the stylesheet obeys the operating system's reduced-motion flag, which Windows sets when show-animations is off; fix: the marker turns regardless, only the extension's own settings stop it
```

## Three states

| Box     | Status   | Means                                                                          |
|---------|----------|--------------------------------------------------------------------------------|
| `- [ ]` | open     | still to do; in progress stays open and says so in the newest `log:` line       |
| `- [x]` | closed   | met, fixed, or decided and done - and the `evidence:` line says how that is known |
| `- [-]` | rejected | dropped without being done, for a reason the discipline defines |

`reject` demands a reason and writes it to the log. `reopen` returns a rejected item or a closed criterion to open. Reopening a **closed defect** does not reverse the closure - it files a regression: the parent stays closed with its evidence intact and `DEF-LNCH-3-PARSER-1` opens (`references/defect-tracking.md`, Regressions).

## Hint, tags and evidence

Three sub-lines, one line each, one per item.

- **The hint line** - one shortest-possible instruction, `repro:` on a defect, `test:` on a criterion. The wrong hint for the discipline is an error, two of either is an error, a missing one is a warning
- **`- test-tags:`** - which kinds of test cover the item, comma separated: `UNIT`, `INTEGRATION`, `FUNCTIONAL`, `E2E`, `MANUAL`. Free vocabulary, always written upper-case, but reuse the words: `coverage` counts them into its grid, which is how "how many items are covered by unit tests" gets answered. An item with no tags line lands in the grid's `NO-TEST` column, and `check` warns on it
- **`- evidence:`** - one line proving the item is actually done: the test that passes, the run that was observed, the commit. `close` demands it and writes the line, so a closure with no proof cannot be recorded. Reopening a criterion, or rejecting a closed item, retires it and the log keeps what it said. Never write it by hand and never on an open item - it is the closure's proof, not a plan

## Authoring

Every entry is authored. The handle sits on the log line between the stamp and the event, so each event is attributed and an item's author is the handle on its first log line. The roster is a `## Authors` section, one `- \`@kj\` Konrad Jelen` line per contributor.

- **Ask the user for their handle** at the start of any session that will write, then pass it as `--author` on every write. Ask once and reuse; never invent one and never infer it from the git config
- **A handle is `@` plus two to four lowercase letters**, normally initials
- **A handle writes only once it is on the roster** - `author` puts it there; the tool refuses an unknown handle rather than inventing an entry

## Soft lock

An open item may carry one `- lock: <stamp> @xx [note]` sub-line: @xx is likely working on it until the stamp. The lock is a courtesy signal, never a gate.

**Default - lock what you are about to work on.** Do this unasked, one call per id you intend to touch, before the first write to an item - a criterion you are about to satisfy, a defect you are about to fix, a finding you are about to act on - and unlock when you stop. Read the item's sub-lines first; its `lock:` line decides:

- **It has none, or the stamp is past** - lock it: `pm-tools lock FILE --id ID --author @xx`, 24 hours unless `--hours N` or `--until STAMP` says otherwise. The lock blocks nobody and expires on its own, so holding one costs nothing, while not holding one costs two agents writing the same item without either seeing the other
- **It names another handle and the stamp is still ahead** - that person is mid-change: ask them before continuing. Until they answer, leave the item alone, lock included: a `lock` call would take it over and print `TRANSFER`

Then:

- **The lock never blocks a write** - a write on an item locked by another author prints one warning on stderr and proceeds. A lock is refused only on a closed or rejected item, and locking is never logged
- **A read names the items in flight** - `report`, `list`, `search` and `refs` print `N item(s) currently worked on: DEF-X by @xx until <stamp>` on stderr; read it before you choose what to pick up
- **Clearing** - `pm-tools unlock FILE --author @xx` with `--id ID`, `--all` or `--expired`. `close` and `reject` clear the item's lock, and any write but `upgrade` removes every expired one

## Commands

`pm-tools <command>` - the console script shipped by the `stellars-claude-code-plugins` package, gated above. `pm-tools <command> --help` has the exact flags and the rules of each command.

Read - `[paths]` are files or directories, `./docs` when left out:

| Command | Answers |
|---------|---------|
| `report [paths]`, `report [paths] --summary` | where does the work stand |
| `coverage [paths]` | which tests cover the work |
| `list [paths]` | which items, one table with the columns you choose |
| `pivot [paths] --rows F [--cols F]` | how many of what by what |
| `search [paths] "QUERY"` | is there already an item about this |
| `refs [paths] --id ID` | what points at `ID`, what `ID` points at, its blocker chain |
| `list-categories [paths]` | code, name, open / closed / rejected per category |
| `check [paths] [--strict]` | does the file conform; non-zero exit on errors, with `--strict` also on warnings |

Every collection of items the user is shown is a markdown table, computed by `pm-tools` and pasted verbatim - never a bulleted list, never prose, never re-typed.

Write - every call is `pm-tools <command> FILE --author @xx` plus:

| Command | Flags |
|---------|-------|
| `add` | `--category AUTH --code PASSGEN --title "..." --text "<body>"`; a defect also `--severity S --repro "..."`, a criterion `--importance I --test "..."`; a new category also `--name N --description D`. `add` prefixes the level to the body |
| `edit` | `--id ID` and what is wrong: `--title`, `--text`, `--severity`, `--importance`, `--repro`, `--test`, `--test-tags`, `--evidence`; the log line keeps each value it replaced |
| `amend` | `--id ID` and `--title` or `--text`, for a rewording; the log line keeps the old wording |
| `log` | `--id ID --event "..."` |
| `close` | `--id ID --evidence "<proof>" [--event "..."]` |
| `reject` | `--id ID --event "<reason>"` |
| `reopen` | `--id ID [--event "..."]` |
| `mechanism`, `root-cause` | `--id ID --text "..." [--update]` |
| `relate`, `unrelate` | `--id A` and one of `--related B`, `--blocked-by B`, `--overrides B`, `--overridden-by B` |
| `lock`, `unlock` | `--id ID` |
| `attach` | `--id ID --path P`, for a screenshot, a document or a log; attach it again after it changed - `check` warns when it differs from the one that was assessed or is missing |
| `describe` | `--category CODE --text "<one line>"` |
| `rename-category` | `--category OLD --to NEW [--name NAME]` |
| `remove` | `--id ID`; refuses while anything still cites it |
| `author` | `--handle @xx --name "Full Name"` in place of `--author` |
| `ack` | see Rules |

`relate`, `unrelate`, `migrate-codes`, `rename-code` and `rename-category` can also write the trackers beside FILE; every other command writes FILE alone.

Run `pm-tools check docs` after every edit session. It is the only gate.

## Rules

- **Ask before the first file** - one consolidated doc per project is the default; a scoped `acc-crit-<scope>.md` or `defects-<scope>.md` only when the user asks. Never a file per item
- **Edit through `pm-tools`** - hand-editing is legal markdown but loses the id assignment and the log line; use the tool, then `check`. A plugin hook denies an Edit, Write or in-place shell write on an existing `acc-crit*.md` or `defects*.md` and names the pm-tools way. With a good reason - a repair pm-tools cannot make - run `pm-tools ack FILE` for the token of the file as it is now, log why with `pm-tools ack FILE --token TOKEN --author @xx --reason "<why>"`, and send the call again; the next hand edit needs a new token. A new file, a file holding git conflict markers, and `PM_TOOLS_HAND_EDIT=1` in Claude Code's environment pass at once
- **`remove` is for mistakes and duplicates only** - never as a way to resolve something. An item that turned out to be invalid is rejected with a reason, so the trail survives
- **Set the level yourself** - the severity of a defect, the importance of a criterion, as you file it: never ask the user for it and never leave it out. There is no unset: `add` refuses one and `check` errors on one. The rubric is in the discipline's reference
- **In doubt, ask** - a criterion, an expected behaviour, an edge case, which category something belongs in, how a merge should resolve. A wrong entry reads exactly like a right one, so nothing downstream catches it. Three exceptions, all decided by you: a defect's severity, a criterion's importance, and a merge case `references/conflicts.md` already settles
<!-- improved 2026-08-31 | body 3763w / 235L unchanged, references 3403->3263w (the record's shared rules deduped from both references into SKILL.md) | description 945->991 chars, mechanism/root-cause trigger added | quality n/a (benchmark skipped by request) | trigger n/a (benchmark skipped by request) | quick_validate pass on all three skills, 1207 library tests green | via improve-skill -->
<!-- improved 2026-12-21 | body 6794→3561w / 317→227L | quality 80/80 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 7/8 held-out | on haiku | via improve-skill -->
