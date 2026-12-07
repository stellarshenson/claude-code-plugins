---
name: project-management
description: "Acceptance criteria and defects for a repository, a personal project or a small team - one markdown tracker per discipline (acc-crit*.md, defects*.md), each item with a permanent id (ACC-AUTH-102, DEF-LNCH-3) and an author handle (@kj), every read and write through the pm-tools CLI, never a hand edit. Use whenever the user mentions acceptance criteria, acc crit, a criterion, a defect, defects, a bug to file or track, a bug or issue tracker, or an ACC-/DEF- id, and before any read or write of an acc-crit or defects file: to add, log, close, reject, reopen, relate, lock or audit a criterion or defect; to record a root cause or a mechanism; for a status, triage or test-coverage report, filtered or summary - the critical defects, what is open, what closed last month; for any table or pivot - who owns what, open work by age, regressions per defect; to upgrade an old-style document; and when a shared acc-crit or defects file hits a git merge conflict."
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

## Disciplines - load only the one in play

| Discipline          | Load                                | Store               | Ids                        |
|---------------------|-------------------------------------|---------------------|----------------------------|
| Acceptance criteria | `references/acceptance-criteria.md` | `docs/acc-crit*.md` | `ACC-<CAT>-<N>-<CODE>`     |
| Defects             | `references/defect-tracking.md`     | `docs/defects*.md`  | `DEF-<CAT>-<N>-<CODE>`     |
| Legacy doc upgrade  | `references/upgrade.md`             | either              | assigned by `upgrade`      |
| Merge conflicts     | `references/conflicts.md`           | either              | resolved, never renumbered |

Everything below is shared. Read one discipline file, not both. `references/reports.md` carries the report shapes, loaded when a report is asked for.

## No sync problem

Nothing is recorded in two places, so nothing drifts. The item's text, its checkbox, its category and its log are each stored exactly once, on the line itself. Everything else is computed on read:

| Derived fact           | Computed by                |
|------------------------|----------------------------|
| Next free number       | one past the highest in the file or in a sibling tracker for the same prefix and category |
| Backlinks, outbound links, blocker chain | `pm-tools refs --id` |
| Index, contents, counts| `pm-tools list-categories` |
| Test coverage per tag  | `pm-tools coverage`        |

Consequences, stated once:

- **No `## Contents`** - a hand-kept table of contents is a second index that drifts; `check` rejects one
- **No Open / Fixed sections** - status lives in the checkbox, so an item never moves
- **`related` and `blocked-by` are one-way** - the line on A is the only record; the reverse is computed, never written back
- **An override is the one link stored on both items** - `relate` writes the pair and `check` fails a pair with one line missing, so the two lines cannot drift unseen
- **`check` reports, it does not repair** - a relation to an id that is not in the scanned files is an error that `unrelate` removes, never state to reconcile; a cycle or a one-sided override is an error that names the `relate` call which repairs it; scan the directory so cross-file links resolve

## Ids

`ACC-SVG-1-CONSTRUCT`, `DEF-LNCH-3-PARSER`. Type prefix, category code, number, then the item code.

- **Type prefix** - `ACC` criterion, `DEF` defect; fixed by the discipline
- **Category code** - uppercase mnemonic, declared once as inline code at the end of the `##` heading, never re-derived per item. Three to five letters recommended, six the usual ceiling; longer is accepted with a warning when the user chooses it, and `check` warns on it while it stands, so `--strict` fails; rename it only when the user asks. It must read as a word, so lengthen the tool's proposal whenever a letter or two spells the actual thing - `FRONT` over `FRON`, `GUARD` over `GUAR` - and never shrink it to bare initials
- **Number** - unique across the whole document, not per category; `add` takes one past the highest in the file or in a sibling tracker for the same prefix and category
- **Item code** - one or two hyphen-separated uppercase segments naming what the item is about (`PARSER`, `RETRY-LOOP`), required on `add --code` and read from the id everywhere. It names the item's subject at the id, and it is what `--code`, the `code` column and `pivot --rows code` read
- **Permanent once assigned** - an item that moves category keeps its id, and `edit` / `amend` never drop the code. The category segment records where it was born; the `##` section it sits under is the live truth. `check` deliberately does not compare the two. The one exception is `rename-category`, which renames a category code in every id that carries it (Category)
- **Never reused** - no renumbering, no recycling from a closed item
- **Resolution by base id** - a link or `--id` may name `DEF-LNCH-3` without the code; every reader resolves it to the item, and the full id always wins when both shapes exist. `check` warns on an item whose id carries no code
- **Write the full id** - `check` warns on a base id written on an item's line or any sub-line except `log:` and `attachment:`, naming the full id: `DEF-LNCH-3 has no code; write DEF-LNCH-3-PARSER`. A base id plus ordinal (`DEF-LNCH-3-1`) names the coded regression; an id inside a file path or naming no item is not flagged
- **One root per base id** - a base id names one family: its root and every regression. Two roots claiming the same base with different full ids make a base-id link ambiguous, so `check` errors and names both files and ids; a regression shares its root's base and is not a second root
- **Migration and correction** - an existing document gains codes with `migrate-codes`; a wrong code is corrected with `rename-code`, which rewrites every relation line that names the old full id. Mapping format, order of operations and checks: `references/codes.md`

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
- **Log every event** - `- log: <stamp> <@handle> <event>`; append, never rewrite or delete. A failed attempt is logged, not erased
- **Tracker and category logs** - the same line without indent records a change wider than one item. The tracker log sits in the preamble, after the `# Title` line and its prose, before the first `##` heading; a category log sits after the description line, before the first item. `add` creating a category and `describe` write a category record; `migrate-codes` coding an item and `upgrade --apply` changing the file with `--author` on the roster write a tracker record; `rename-category` writes both. A command that changes nothing writes no record. `check` validates the stamp and the handle as on an item log line, and a log line is never the description
- **Stamps are ISO 8601 UTC** - `2026-08-27T15:59:12Z`, always Zulu, never local and never a bare date: one unambiguous instant across zones, and it sorts as plain text
- Terse and factual; no emojis, no em-dashes, no unicode arrows (`-` and `->` are ASCII and legal), no trailing full stop
- **Details doc is the exception** - most items never need one. Where an item genuinely carries a root-cause study or a design argument, put it in `docs/<discipline>/<ID>-<slug>.md` and link it from the body

A filled-in item, and what belongs in its body, is in the discipline's own reference.

## Writing the text

Every free-text field is written in plain language: title, body, the `repro:` / `test:` hint, `evidence:`, `root-cause:` / `mechanism:`, the log event, the category description and its notes. The bar is laconic: the shortest wording a reader who was not there acts on correctly, first read, and nothing past it.

- **Everyday words** - `stops`, not `terminates`; `two tokens issued`, not `duplicate credential emission`. Call each thing what the code calls it, so the reader can search for it
- **One reading only** - a sentence with a second possible meaning is rewritten, not clarified later. `refresh fails after logout` says neither which refresh nor whose logout
- **Compression is welcome** - drop articles and filler, fragments are fine: `auth token sometimes empty on first turn after fork` is a whole body. This store is the exception to the rule that ticket text is written in full prose; it sits next to the code and is read by whoever works the code, agent or person
- **Nothing past the minimum** - a clause earns its place by naming a mechanism, a site, a number or the harm. Everything else goes: the reasoning behind the item, what the title already said, why it matters, how the fix was arrived at. Delete it, do not shorten it. Past roughly 40 words a body is usually explaining itself - run the test again on each clause
- **Short is the default; stop once it is enough** - a title is a few words, a body one or two sentences, a log event one line. `pm-tools` refuses a free-text argument over 50 words unless `--reason` says why it needs the length; the reason is kept on the item's log line. `describe --text`, `describe --append`, `lock` and `author` take no `--reason` and refuse a text over 50 words; `describe --text-file` writes a prose block and has no word limit. A long writeup almost always needs deleting, not a reason
- **Compression never touches meaning** - `not`, `never`, `only`, `except`, `sometimes` stay whatever they cost. Numbers, units, ids, paths, symbol names and quoted error strings are copied exactly: never paraphrased, never rounded, never shortened
- **Compression that does not compress is not compression** - invented short forms (`cfg`, `impl`, `req`) and mangled grammar cost the same as the plain words and make the reader decode; well-known acronyms (`API`, `HTTP`, `UUID`) are already plain. Where the plain phrasing is already the shortest, that is the wording

| Instead of | Write |
|------------|-------|
| The authentication token is intermittently empty on the first turn following a session fork | auth token sometimes empty on first turn after fork |
| Ensure the password generation functionality produces compliant passwords | generated password: 16 chars, 3 character classes |
| Fixed the issue by addressing the underlying race condition | token awaited before first turn; 79 pytest green |
| The workflow script gives every reviewer the bar, the graph when one is set, and in a confirming round the closure list with patch paths; none of that reaches a reviewer spawned outside the script, so without the bar a reviewer has no basis to call a finding immaterial | hand spawns get no bar, graph or closure list; nothing rates materiality |

The register, on filed items:

```markdown
- [ ] `ACC-ANIM-143` **Typing animation default** - MEDIUM; typing animation on by default, 25 characters per second instead of 10; saved settings keep their value
- [ ] `ACC-NOTES-144` **Broken marks are removed** - HIGH; a mark is broken when a rewrite removed one marker, both markers, or the whole passage between them; a broken mark is not listed, has no tick, is not painted, and its leftover marker is deleted from the file on next read; a mark whose passage text merely changed stays
- [ ] `DEF-CUE-68` **Tab marker does not turn** - MEDIUM; likely cause: the stylesheet obeys the operating system's reduced-motion flag, which Windows sets when show-animations is off; fix: the marker turns regardless, only the extension's own settings stop it
- [ ] `DEF-NOTES-66` **Tick on a document note** - MINOR; a document note shows a tick on the minimap; cause unknown, the source already skips document notes; reproduce first
```

Four things those show: everyday words for the behaviour, exact numbers and setting names, the term defined at the point it is used (`a mark is broken when ...`), and a cause marked as a guess for as long as it is one - `likely cause:` and `cause unknown` are both legitimate values, and neither is dressed up as a finding

## Three states

| Box     | Status   | Means                                                                          |
|---------|----------|--------------------------------------------------------------------------------|
| `- [ ]` | open     | still to do; in progress stays open and says so in the newest `log:` line       |
| `- [x]` | closed   | met, fixed, or decided and done - and the `evidence:` line says how that is known |
| `- [-]` | rejected | dropped without being done, for a reason the discipline defines |

`reject` demands a reason and writes it to the log. `check` warns on a rejected item with no reason; `report` puts every reason in its own table. `reopen` returns a rejected item to open.

Reopening a **closed defect** does not reverse the closure - it files a regression. `reopen DEF-LNCH-3-PARSER` leaves the parent closed with its evidence intact and opens `DEF-LNCH-3-PARSER-1`, carrying the same title and severity; the next time, `-2`. Ordinals are flat, so reopening `DEF-LNCH-3-PARSER-1` gives `DEF-LNCH-3-PARSER-2`, never `-1-1`, and the highest ordinal is the number of times that defect has come back. `report` prints the total above the SUMMARY grid, which is how the file answers how regression-prone the system is. A rejected defect reopens normally - nothing was fixed, so nothing regressed - and criteria are unaffected.

## Category

The `##` heading carries the full name and the code (`## Authentication \`AUTH\``); the line under it carries the description. Reports expand the code to the full name, so `AUTH` never has to be decoded by the reader. `describe --text` sets or replaces that line; `describe --text-file F` replaces the prose from the heading down to the first item, for a list or notes under the description, read from F or with `-` from stdin, and refuses a text holding a `- log:` line. Every `describe` write keeps the category log. `check` warns when a category has no description.

Every non-blank prose line after the description is one note, numbered from 1 in file order. Blank lines, category log lines and fenced code are not notes and keep their place. One `describe` call writes one note:

- **`--append TEXT`** - adds TEXT as the last note, after the last prose line; records `added note "TEXT"`
- **`--note N --text TEXT`** - replaces note N, keeping the leading whitespace of its line; records `changed note N "OLD" -> "NEW"`. TEXT equal to note N writes nothing and prints `note N unchanged`
- **`--note N --remove`** - removes the line of note N alone; records `removed note N "OLD"`
- **Refusals write nothing** - an unknown category code, `--append` on a category with no description line, N outside 1 to the note count, and a TEXT that is a heading, a checklist item or a `- log:` line
- **The category report** - `report --category CODE` prints the numbered notes, then the category log lines, under the category's name and description; `references/reports.md`

`rename-category FILE --category OLD --to NEW [--name NAME] --author @xx` renames a category code across the store: FILE and every tracker beside it.

- **Headings and ids** - in every tracker with FILE's prefix, each `##` heading with code OLD gets NEW, and NAME with `--name`; each id with FILE's prefix and segment OLD becomes `PREFIX-NEW-N[-CODE][-REGR]` under whichever heading it sits. Number, item code and ordinal are kept
- **Mentions** - every mention of a renamed id in every tracker of the store is rewritten, relation, item, sub-line and log lines alike; a full id stays a full id, a base id a base id. An id that names no item stays as written
- **Left as written, listed on stderr as `file:line`** - an id inside a file path outside a relation line and every `attachment:` line
- **Logs** - each renamed item logs `renamed category "OLD" -> "NEW"`, each renamed heading gets a category record, and each tracker written gets a tracker record with the item count, or the mention count where it holds no renamed heading or item
- **Rerun after a merge** - when no heading of FILE's prefix carries OLD, items still do and FILE's NEW heading holds the earlier rename's record, the same command finishes the rename: it renames those items, refused when an id one would take exists, rewrites every OLD mention of an id now carrying NEW, and words its category and tracker records `finished renaming category "OLD" -> "NEW"`. When the other branch created an OLD heading in a second tracker of the same prefix, no `pm-tools` command merges the two categories and a rerun is refused; run `pm-tools ack` on that tracker, change that heading's code from OLD to NEW by hand, rerun the same `rename-category`, then run `pm-tools check`
- **Refusals write nothing** - every check runs before the first write: OLD not a category code in FILE, NEW outside the code grammar or equal to OLD, NEW already a category code in a tracker of FILE's prefix, an id with FILE's prefix and segment NEW anywhere in the store, two renamed roots sharing a base id, and an `--author` missing from the roster of a tracker it would write

## Hint, tags and evidence

Three sub-lines, one line each, one per item.

- **The hint line** - one shortest-possible instruction, named by the discipline (`repro:` or `test:`); which one, and how to write it, is in that discipline's reference. The wrong hint for the discipline is an error, two of either is an error, a missing one is a warning
- **`- test-tags:`** - which kinds of test cover the item, comma separated: `UNIT`, `INTEGRATION`, `FUNCTIONAL`, `E2E`, `MANUAL`. Free vocabulary, always written upper-case - the tool upper-cases whatever `--test-tags` is given and reads any case back off the file - but reuse the words: `coverage` counts them into its grid, which is how "how many items are covered by unit tests" gets answered. An item with no tags line lands in the grid's `NO-TEST` column
- **`- evidence:`** - one line proving the item is actually done: the test that passes, the run that was observed, the commit. `close` demands it and writes the line, so a closure with no proof cannot be recorded. Reopening a criterion, or rejecting a closed item, retires it and the log keeps what it said; a reopened closed defect keeps it, because the regression is a new item and the old fix really was proven. Never write it by hand and never on an open item - it is the closure's proof, not a plan

## Attachments

Any number of `- attachment: <path> sha256:<16 hex> edited:<stamp>` lines under an item - a screenshot, a document, a log - written by `pm-tools attach FILE --id ID --path P [--path P]... --author @xx`.

- **The path is relative to the tracker's directory**, so the file and its artefacts move together; the tool computes it from whatever path it is given
- **The checksum and the last-edit stamp are the artefact's at attach time** - `check` recomputes both and warns when the artefact changed (`sha256 <old> is now <new>`) or is missing, so a screenshot replaced after the item was assessed does not pass as the one that was assessed
- **The same path again refreshes the line** and logs `refreshed attachment <path> sha256:<old> -> sha256:<new>`; an unchanged artefact is reported and nothing is written. The log is therefore the checksum history
- **`list --columns attachments`** shows the paths; `--json` carries them under `attachments` and each path's checksum and stamp under `fingerprints`

## Mechanism and root cause

One registered explanation per item, named by the discipline: `mechanism:` on a criterion says how it is meant to work, `root-cause:` on a defect says why it happens. Unlike the three lines above it, this one stacks.

```markdown
- [ ] `DEF-LNCH-3` **Splash never closes** - MAJOR; the window stays up after the app is ready
  - root-cause: 2026-08-31T14:02:10Z @kj the splash waits on a timer the loader stopped setting
  - root-cause: 2026-08-30T09:41:55Z @kj the loader holds the lock the splash waits on
```

- **The newest record is on top and is the current one** - every query reports that one; the records under it are what was believed before
- **A second write overrides by default** - `pm-tools root-cause FILE --id ID --text "..." --author @xx` puts a new record above the old one and keeps it. On a hunt that runs for days this is the whole value: the theory that was disproved on Tuesday is still readable on Friday, so nobody tests it again
- **`--update` replaces instead** - the same call with `--update` rewrites the newest record in place, for a rewording of a theory that has not changed. It refuses when there is no record to update
- **Written at filing time too** - `add --mechanism` on a criterion, `add --root-cause` on a defect
- **Logged for what it would lose** - the record carries its own stamp and author, so `--update` logs the record it replaced, and a new record above the old one is logged only when `--reason` is given
- **One discipline each** - `mechanism` on a defect and `root-cause` on a criterion are both refused, and `check` errors on either line in the wrong document
- **A full study is still a document** - the record is one line. Where the reasoning needs pages, it goes in `docs/<discipline>/<ID>-<slug>.md` and the record names the conclusion

## Authoring

Every entry is authored. The handle sits on the log line between the stamp and the event, so each event is attributed and an item's author is the handle on its first log line - nothing recorded twice. The roster is a `## Authors` section, one `- \`@kj\` Konrad Jelen` line per contributor.

- **Ask the user for their handle** at the start of any session that will write, then pass it as `--author` on every write. Ask once and reuse; never invent one and never infer it from the git config
- **A handle is `@` plus two to four lowercase letters**, normally initials
- **The roster is stored data, not a derived index** - handle to name maps to nothing else in the file, which is why `## Authors` is allowed where `## Contents` is not
- **A handle writes only once it is on the roster** - `author` puts it there; the tool refuses an unknown handle rather than inventing an entry
- **Authorship is what makes a shared file mergeable** - who decided what, and when. See `references/conflicts.md`

## Relations

Four line kinds: `related`, `blocked-by`, and the pair `overrides` / `overridden-by`.

- **Free text is welcome around the ids** - the parser anchors on the id shape `(ACC|DEF)-[A-Z]{2,}-<N>[-<CODE>]`, so `- related: DEF-LNCH-3 - the race this covers` reads as both a link and a sentence; a base id resolves to the coded item
- **`relate` writes the full id** - a base id in the value is written as the full id it names and the call prints the code it added (`DEF-LNCH-3 -> DEF-LNCH-3-PARSER, added code PARSER`); a full id and the text around the ids are written as typed
- **Cross-type** - a criterion may cite a defect and the other way round
- **One line per `relate` call** - lines are never merged, because a merge would bury a new id inside the previous line's prose; `check` and `refs` union them
- **Links, not mentions** - only a relation line is a link; an id in a log line is prose. `refs`, `--related-to` and `--blocked` read links; `--grep` and `search` read prose
- **`related` and `blocked-by` are written on one item** - run `relate` on the other item too when both sides deserve to read well; `refs --id` prints both directions and the transitive blocked-by chain
- **A block warns, it never stops a close** - `check` warns whether the blocker is open or finished, and the blocked item stays closeable
- **An override means the other item no longer holds** - `overrides: B` on A says A states something that replaces what B states. Use it when a later item contradicts an earlier one; a defect may override a criterion and a criterion a defect. An item may override many and be overridden by many
- **An override is written on both items** - `relate FILE --id A --overrides B` writes `overrides: B` on A and `overridden-by: A` on B, in the tracker beside FILE when B lives there; `--overridden-by` is the same call made from B. Each item then shows the link in `list`, `pivot` and `--json` (fields `overrides`, `overridden-by`) without a scan. B must exist; a repeat call writes only a line that is missing
- **An overridden item that is still open** - reject it with the overriding id as the reason; `check` warns until then. A closed one stays closed with its evidence
- **No cycles; the newest link holds** - a `blocked-by` or override link that closes a cycle is written, and `relate` removes every older link into the item that takes it, from the item it now points at or from anything that item leads to. Each removal is logged on the item that lost the line, so that call needs `--author`; without it nothing is written. Links outside the cycle stay
- **`unrelate` removes a link** - `unrelate FILE --id A --related B --author @xx [--event E]` removes B from A's lines of that kind and logs the line it read; an override goes from both items. A link A does not carry is refused and nothing is written
- **`check` covers what `relate` did not write** - a cycle or a one-sided override left by a hand edit or a merge is an error naming the `relate` call that repairs it; a closed or rejected blocker is a warning on the open item

## Soft lock

An open item may carry one `- lock: <stamp> @xx [note]` sub-line: @xx is likely working on it until the stamp. The lock is a courtesy signal, never a gate.

**Default - lock what you are about to work on.** Before the first write to an item - a criterion you are about to satisfy, a defect you are about to fix, a finding you are about to act on - lock it under your handle, and unlock when you stop. Do this unasked: the lock blocks nobody and expires on its own, so holding one costs nothing, while not holding one costs two agents writing the same item without either seeing the other. Lock the ids you intend to touch, one call each, not the file.

- **A read names the items in flight** - `report`, `list`, `search` and `refs` print one stderr line, `N item(s) currently worked on: DEF-X by @xx until <stamp>` (ten ids at most, then `+M more`), whenever an item they show holds an active lock, so the choice of what to pick up is informed before the work starts; `--json` prints no notice
- **The call** - `pm-tools lock FILE --id ID --author @xx`, 24 hours by default; `--hours N` or `--until STAMP` sets another span, locking again as the same author extends it
- **Ask before working on an item locked by someone else** - a lock held by another handle is a person mid-change; ask them before continuing
- **The lock never blocks a write** - a write on an item locked by another author prints one warning on stderr naming the holder and the expiry, then proceeds; exit code and file result are those of the unlocked case. A lock is refused only on a closed or rejected item
- **Every command names an expired lock, and the next write removes it** - before any command runs, stderr carries one line per expired lock in the trackers beside the file it names or in the directory it names, `<file>:<line>: DEF-X lock by @xx expired <stamp> without closure`, with `without closure` only when the item is open or rejected; a read leaves the lock line in place. Any write command but `upgrade` then removes every lock whose stamp is past, unlogged; `close` and `reject` clear the item's lock whatever its expiry. `check` is read-only and reports an expired lock as a warning naming the holder and the stamp
- **Unlock at will** - `pm-tools unlock FILE --author @xx --id ID`, or `--all`, or `--expired`; clearing another author's active lock warns once and proceeds
- **Taking or clearing someone else's active lock is a transfer** - `lock` and `unlock` say so on stderr, `TRANSFER: DEF-X was locked by @yy until <stamp> - you are taking it over; ask @yy`, and proceed; a takeover with no `--note` records `taken over from @yy` on the new lock line, so the previous holder stays visible on the item

Locking is never logged. `report` marks a locked item `wip @xx until <stamp>` and counts open locked items in a `Worked on` column; `--locked` and `--locked-by @xx` filter on an active lock, and `lock` is a field.

## Reports and tables

Every collection of items the user is shown is a markdown table, computed by `pm-tools` and pasted verbatim - never a bulleted list, never prose, never re-typed. Four query surfaces, one filter vocabulary:

| Surface | Answers | Shape |
|---------|---------|-------|
| `report` | where does the work stand | SUMMARY, CATEGORIES, ITEMS, REJECTED |
| `coverage` | which tests cover the work | categories down, tags across, `NO-TEST` last, open and closed counted alike |
| `list` | which items | one table, `--columns` and `--sort` chosen to fit the question |
| `pivot` | how many of what by what | any field down, any field across, a count or the ids per cell |

Three rules carry the design:

- **A narrowed ask is a flag, never a reading** - "the open defects" is `report --status open`, "what @kj still has in AUTH" is `--author @kj --category AUTH`, "the critical ones filed since the release" is `--severity CRITICAL --since <date>`. Every filter narrows the whole report except `--status`, which narrows ITEMS alone, so a filtered report still says where the whole scope stands. Filtering in the answer, or adding prose under a summary, puts back what the flag removed
- **A question no report answers is still a table** - who owns what by severity, how old the open work is, regressions per defect: shape it with `list --columns` or `pivot`, and paste what comes back. Tabulating by hand from the document is the failure the tools exist to prevent - the counts stop being computed and nothing tells the reader. `--json` on any query gives the same facts as data, for the rare table that has to be assembled from two queries
- **SUMMARY answers two questions, one grid each** - how much is left, and how bad. Status first: `| Category | Open | Fixed | Rejected | Total |` on defects, `Done` on criteria, a `Worked on` column after Open when an item is locked. Then the open items by level under `Open by severity` (`| Category | CRITICAL | MAJOR | MEDIUM | MINOR | Open |`) or `Open by importance` (CRITICAL, HIGH, MEDIUM, LOW) - a breakdown of the Open column alone, printed only when something is open, with an `UNTRIAGED` / `UNRATED` column only when an open item lacks a level. Each grid closes with a Total row. ITEMS is a fix queue, not an inventory - OPEN items only, grouped by category and worst level first inside each category; closed and rejected work is counted, not enumerated

Section shapes, the ask-to-flag table, FIELDS, the short forms and `--detail`: `references/reports.md`.

## Tooling

`pm-tools <command>` - the console script shipped by the `stellars-claude-code-plugins` package, gated above. Query paths are files or directories (a directory is scanned for `acc-crit*.md` and `defects*.md`); no path means `./docs`. Run `pm-tools <command> --help` for the exact flags rather than trusting a spelling written here.

Read:

| Command | Does |
|---------|------|
| `report` | the standing analysis; filters and short forms in `references/reports.md` |
| `coverage` | the test-coverage grid: categories down, occurring tags across, `NO-TEST` last, Total row |
| `list` | one table of items; `--columns` and `--sort=` pick the shape, the shared filters pick the rows |
| `pivot --rows F [--cols F]` | an ad-hoc count grid over any two fields; `--values ids` names the items instead |
| `list-categories` | the derived index: code, name, open / closed / rejected |
| `search QUERY [--top N]` | the items most relevant to `QUERY`, best first - BM25 with fuzzy tokens; the shared filters narrow first |
| `refs --id ID` | what points at `ID`, what `ID` points at, and its blocker chain |
| `check` | conformity gate; non-zero exit on errors, `--strict` also fails on warnings |

`--json` on any of the first seven returns the same facts as data. The filters `--category`, `--code`, `--severity`, `--importance`, `--status`, `--author`, `--tag` (any case), `--regressions`, `--grep`, `--blocked`, `--related-to`, `--locked`, `--locked-by` and the `--dates` / `--since` / `--until` window are the same on `report`, `coverage`, `list`, `pivot` and `search`.

Write - `--author` on every one of them. Each writes FILE alone, except: `relate` and `unrelate` write the other line of an override, or the older link of a cycle `relate` breaks, in the tracker beside; `migrate-codes` and `rename-code` rewrite links in the trackers beside; `rename-category` writes every tracker it renames or rewrites a mention in:

| Command | Does |
|---------|------|
| `add` | next id, appended under the category; `--category` names the section, `--code` is required and becomes the last segment of the id; creates the category when named; `--severity` mandatory on a defect, `--importance` mandatory on a criterion, each refused on the other |
| `edit` | correct title, body, severity, importance, hint, tags or evidence; the log line keeps each value it replaced (`edited severity "MAJOR" -> "CRITICAL"`) |
| `amend` | reword title or body; the log line keeps the old wording (`amended title "old" -> "new"`), so an item renamed three times shows three lines under the current one; report, list and search read the current wording |
| `author` | add or update a roster entry; required before that handle can write |
| `describe` | `--text` sets or replaces the category description line; `--text-file` replaces the prose block under the heading; `--append`, `--note N --text` and `--note N --remove` add, change and remove one note; each keeps the category log and writes a category record; Category |
| `relate` | add one `related:` or `blocked-by:` line, or an override on both items (`--overrides`, `--overridden-by`); breaks the cycle a new link closes |
| `unrelate` | remove a link and log the line it read; an override from both items |
| `attach` | one `attachment:` line per artefact with its checksum and last-edit stamp; the same path again refreshes the line and the log keeps the old checksum; `check` warns when an artefact changed or is missing |
| `mechanism` / `root-cause` | write the discipline's explanation; a new record above the previous one, or `--update` to replace the newest, logging the record it replaced; a new record is logged only with `--reason` |
| `log` | append an event to the item's log |
| `close` / `reopen` | `close` demands `--evidence`; `reopen` retires it on a criterion, and on a closed defect files `<id>-<n>` instead |
| `reject` | mark `[-]`; the reason is required; on a closed item the `evidence:` line is retired into the log |
| `remove` | delete an item created in error; refuses while anything still cites it |
| `lock` / `unlock` | write or remove the `lock:` line; `lock` refuses only on a closed or rejected item, neither is logged |
| `ack` | a hand edit of a tracker: without `--token`, print the token for the file as it is now; with it, log the reason in `pm-hand-edits.md` beside the file, which the guard hook reads |
| `upgrade` | rebuild a legacy doc to this schema, dry run first; `--apply` always applies the safe rewrites, exits 0, and prints one `HINT` with the exact command per content problem; `references/upgrade.md` |
| `migrate-codes` | append the code each `BASE-ID CODE` mapping line names to that item's id, before any regression ordinal, logging one `coded CODE` line per changed item; idempotent; reports uncovered items, mapping ids that match no item and items carrying a different code; `references/codes.md` |
| `rename-code` | replace an item's code and rewrite every `related`, `blocked-by`, `overrides` and `overridden-by` line in the scanned trackers that names the old full id; `references/codes.md` |
| `rename-category` | rename a category code in its headings and ids across the trackers of FILE's prefix, and every mention of a renamed id in the store; Category |

Every free-text argument is one line of the file; a real line break inside one is written as the two characters `\n`, never dropped.

Run `check` after every edit session. It is the only gate. Every other command runs the same check after it runs, over the trackers beside the file it names or in the directory it names, and prints on stderr each error (ten at most, then `+N more`) and one line `check: E error(s), W warning(s) - run pm-tools check <dir>`; nothing when both are 0. That summary never changes the command's exit code, stdout or the file it writes.

## Rules

- **Ask before the first file** - one consolidated doc per project is the default; a scoped `acc-crit-<scope>.md` or `defects-<scope>.md` only when the user asks. Never a file per item
- **Edit through `pm-tools`** - hand-editing is legal markdown but loses the id assignment and the log line; use the tool, then `check`. A plugin hook denies an Edit, Write or in-place shell write on an existing `acc-crit*.md` or `defects*.md` and names the pm-tools way. With a good reason - a repair pm-tools cannot make - run `pm-tools ack FILE` for the token of the file as it is now, log why with `pm-tools ack FILE --token TOKEN --author @xx --reason "<why>"`, and send the call again; the next hand edit needs a new token. A new file, a file holding git conflict markers, and `PM_TOOLS_HAND_EDIT=1` in Claude Code's environment pass at once
- **`remove` is for mistakes and duplicates only** - never as a way to resolve something. An item that turned out to be invalid is rejected with a reason, so the trail survives
- **Triage every defect yourself** - assign the severity as you file it, never ask the user for it and never leave it out. There is no unset: `add` refuses one and `check` errors on one. The four levels and their rubric are in `references/defect-tracking.md`
- **Rate every criterion yourself** - assign the `--importance` (`CRITICAL` / `HIGH` / `MEDIUM` / `LOW`) as you file it, the same way: never ask the user, never leave it out, `add` refuses one and `check` errors on one. The rubric is in `references/acceptance-criteria.md`
- **In doubt, ask** - a criterion, an expected behaviour, an edge case, which category something belongs in, how a merge should resolve. A wrong entry reads exactly like a right one, so nothing downstream catches it. Three exceptions, all decided by you: a defect's severity, a criterion's importance, and a merge case `references/conflicts.md` already settles

<!-- improved 2026-08-31 | body 3763w / 235L unchanged, references 3403->3263w (the record's shared rules deduped from both references into SKILL.md) | description 945->991 chars, mechanism/root-cause trigger added | quality n/a (benchmark skipped by request) | trigger n/a (benchmark skipped by request) | quick_validate pass on all three skills, 1207 library tests green | via improve-skill -->
