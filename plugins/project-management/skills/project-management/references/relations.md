# Relations

Four line kinds: `related`, `blocked-by`, and the pair `overrides` / `overridden-by`.

```bash
pm-tools relate   docs/acc-crit-app.md --id ACC-AUTH-5-CODE --related "DEF-AUTH-18-PASTE - paste must work for this" --author @kj
pm-tools relate   docs/acc-crit-app.md --id ACC-AUTH-12-LENGTH --overrides "ACC-AUTH-1-PASSGEN - 20 chars since 2.0" --author @kj
pm-tools unrelate docs/acc-crit-app.md --id ACC-AUTH-5-CODE --related DEF-AUTH-14-PASTE --author @kj
```

- **Free text is welcome around the ids** - the parser anchors on the id shape `(ACC|DEF)-[A-Z]{2,}-<N>[-<CODE>]`, so `- related: DEF-LNCH-3-PARSER - the race this covers` reads as both a link and a sentence
- **`relate` writes the full id** - a base id in the value is written as the full id it names and the call prints the code it added (`DEF-LNCH-3 -> DEF-LNCH-3-PARSER, added code PARSER`); a full id and the text around the ids are written as typed
- **Cross-type** - a criterion may cite a defect and the other way round
- **One line per `relate` call** - lines are never merged, because a merge would bury a new id inside the previous line's prose; `check` and `refs` union them
- **Links, not mentions** - only a relation line is a link; an id in a log line is prose. `refs`, `--related-to` and `--blocked` read links; `--grep` and `search` read prose
- **`related` and `blocked-by` are one-way** - the line on A is the only record; the reverse is computed, never written back. Run `relate` on the other item too when both sides deserve to read well; `refs --id` prints both directions and the transitive blocked-by chain
- **A block warns, it never stops a close** - `check` warns whether the blocker is open or finished, and the blocked item stays closeable

## Overrides

- **An override means the other item no longer holds** - `overrides: B` on A says A states something that replaces what B states. Use it when a later item contradicts an earlier one; a defect may override a criterion and a criterion a defect. An item may override many and be overridden by many
- **An override is written on both items** - `relate FILE --id A --overrides B` writes `overrides: B` on A and `overridden-by: A` on B, in the tracker beside FILE when B lives there; `--overridden-by` is the same call made from B. Each item then shows the link in `list`, `pivot` and `--json` (fields `overrides`, `overridden-by`) without a scan. B must exist; a repeat call writes only a line that is missing
- **An overridden item that is still open** - reject it with the overriding id as the reason; `check` warns until then. A closed one stays closed with its evidence

## Cycles, removal and repair

- **No cycles; the newest link holds** - a `blocked-by` or override link that closes a cycle is written, and `relate` removes every older link into the item that takes it, from the item it now points at or from anything that item leads to. Each removal is logged on the item that lost the line, so that call needs `--author`; without it nothing is written. Links outside the cycle stay
- **`unrelate` removes a link** - `unrelate FILE --id A --related B --author @xx [--event E]` removes B from A's lines of that kind and logs the line it read; an override goes from both items. A link A does not carry is refused and nothing is written
- **`check` covers what `relate` did not write** - a relation to an id that is not in the scanned files is an error that `unrelate` removes, never state to reconcile; a cycle or a one-sided override left by a hand edit or a merge is an error naming the `relate` call that repairs it; a closed or rejected blocker is a warning on the open item
