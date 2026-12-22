# Mechanism and root cause

One registered explanation per item, named by the discipline: `mechanism:` on a criterion says how it is meant to work, `root-cause:` on a defect says why it happens. Unlike the hint, `test-tags:` and `evidence:` lines, of which an item has one each, this one stacks.

```markdown
- [ ] `DEF-LNCH-3-SPLASH` **Splash never closes** - MAJOR; the window stays up after the app is ready
  - root-cause: 2026-08-31T14:02:10Z @kj the splash waits on a timer the loader stopped setting
  - root-cause: 2026-08-30T09:41:55Z @kj the loader holds the lock the splash waits on
```

- **The newest record is on top and is the current one** - every query reports that one; the records under it are what was believed before
- **A second write overrides by default** - `pm-tools root-cause FILE --id ID --text "..." --author @xx` puts a new record above the old one and keeps it, so a theory that was disproved stays readable and nobody tests it again
- **`--update` replaces instead** - the same call with `--update` rewrites the newest record in place, for a rewording of a theory that has not changed. It refuses when there is no record to update
- **Written at filing time too** - `add --mechanism` on a criterion, `add --root-cause` on a defect
- **One discipline each** - `mechanism` on a defect and `root-cause` on a criterion are both refused, and `check` errors on either line in the wrong document
- **Logged for what it would lose** - the record carries its own stamp and author, so `--update` logs the record it replaced, and a new record above the old one is logged only when `--reason` is given
- **A full study is still a document** - the record is one line. Where the reasoning needs pages, it goes in `docs/<discipline>/<ID>-<slug>.md` and the record names the conclusion
