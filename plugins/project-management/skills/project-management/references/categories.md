# Categories: notes and renames

`pm-tools describe` and `pm-tools rename-category`, beyond the one description line under a heading.

## Notes under the description

Every non-blank prose line after the description is one note, numbered from 1 in file order. Blank lines, category log lines and fenced code are not notes and keep their place. `report --category CODE` prints the numbered notes, then the category log lines. One `describe` call writes one note:

- **`--append TEXT`** - adds TEXT as the last note, after the last prose line; records `added note "TEXT"`
- **`--note N --text TEXT`** - replaces note N, keeping the leading whitespace of its line; records `changed note N "OLD" -> "NEW"`. TEXT equal to note N writes nothing and prints `note N unchanged`
- **`--note N --remove`** - removes the line of note N alone; records `removed note N "OLD"`
- **Refusals write nothing** - an unknown category code, `--append` on a category with no description line, N outside 1 to the note count, and a TEXT that is a heading, a checklist item or a `- log:` line

`describe --text` alone sets or replaces the description line. `describe --text-file F` replaces the prose from the heading down to the first item, for a list or notes under the description, read from F or with `-` from stdin, and refuses a text holding a `- log:` line. Every `describe` write keeps the category log.

## Renaming a category code

`rename-category FILE --category OLD --to NEW [--name NAME] --author @xx` renames a category code across the store: FILE and every tracker beside it.

- **Headings and ids** - in every tracker with FILE's prefix, each `##` heading with code OLD gets NEW, and NAME with `--name`; each id with FILE's prefix and segment OLD becomes `PREFIX-NEW-N[-CODE][-REGR]` under whichever heading it sits. Number, item code and ordinal are kept
- **Mentions** - every mention of a renamed id in every tracker of the store is rewritten, relation, item, sub-line and log lines alike; a full id stays a full id, a base id a base id. An id that names no item stays as written
- **Logs** - each renamed item logs `renamed category "OLD" -> "NEW"`, each renamed heading gets a category record, and each tracker written gets a tracker record with the item count, or the mention count where it holds no renamed heading or item
- **What still says OLD when the rename is complete** - three kinds of line, and a search for OLD finds all of them: an id inside a file path outside a relation line, every `attachment:` line (both listed on stderr as `file:line`), and the `renamed category "OLD" -> "NEW"` records the rename itself wrote on each item, heading and tracker. Name all three to whoever asks what is left
- **These lines keep their text and the files on disk keep their names** - say so, and propose no `git mv`, no second `attach` and no hand edit. No command changes the path in an `attachment:` line or removes the line from its item, so once its file has another name `check` warns that it is missing for good, also after `attach` of the new path
- **Rerun after a merge** - when no heading of FILE's prefix carries OLD, items still do and FILE's NEW heading holds the earlier rename's record, the same command finishes the rename: it renames those items, refused when an id one would take exists, rewrites every OLD mention of an id now carrying NEW, and words its category and tracker records `finished renaming category "OLD" -> "NEW"`. When the other branch created an OLD heading in a second tracker of the same prefix, no `pm-tools` command merges the two categories and a rerun is refused; run `pm-tools ack` on that tracker, change that heading's code from OLD to NEW by hand, rerun the same `rename-category`, then run `pm-tools check`
- **Refusals write nothing** - every check runs before the first write: OLD not a category code in FILE, NEW outside the code grammar or equal to OLD, NEW already a category code in a tracker of FILE's prefix, an id with FILE's prefix and segment NEW anywhere in the store, two renamed roots sharing a base id, and an `--author` missing from the roster of a tracker it would write
