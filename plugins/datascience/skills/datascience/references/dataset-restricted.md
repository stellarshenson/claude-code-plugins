# Private and restricted datasets

Same two artifacts, three extra bullets in the sidecar. A restriction that lives only in the fetch code is a restriction that gets relaxed by the next person to touch it.

- **Restriction** - the filter clauses, stated as clauses, with `both clauses, no relaxation` where they are conjunctive
- **Reason for the restriction** - what admitting the unrestricted corpus would break
- **The exclusion mechanism** - the list, its source, and how identifiers were resolved, with the count that survived and the count that did not

The skeleton `examples/fetch_datasets.py` has no field for these three: before the dry run add for each a spec key, the same key in `FIELDS` and a `SIDECAR` line. A `SIDECAR` line whose key is missing from `FIELDS` ends the dry run with a `KeyError`. If the script cannot run in this session, the answer carries the spec entry and the complete text the dry run will write, these three bullets included.

Credentials never enter the sidecar, the spec, the script, or the repo. Read them from the environment or the vault at fetch time; the sidecar records that access is gated and how it is obtained, never the token.

Where restricted access forbids redistribution, the archive is not built at all - only the sidecar is, and it says so. The fetched files stay as an extracted tree in a gitignored folder beside it.

`SIDECAR` closes the Provenance section with a sentence that says, for every corpus, that an archive exists. Change `write_sidecar` so that a corpus without one closes with this sentence instead:

```
No archive: <the term that forbids it>. The extracted tree `<name>/` is gitignored; this sidecar is tracked.
```

Mirror `examples/dataset-edgar-restricted.md` for shape.
