# Many documents in one run

`document-processing validate` runs the whole chain for each document: extract the claims, ground them, check the document against itself. Use it instead of a loop over `ground`.

Send the semantic question from SKILL.md, word for word, before the first run. An unattended run cannot ask it.

## source_map.yaml

```yaml
clients:
  actone:
    sources:
      - clients/actone/transcript.md
      - clients/actone/research_doc.md
    document: clients/actone/opportunity_brief.md
    primary_source: clients/actone/transcript.md   # optional; marks claims that only another source supports
  arelion:
    sources: [clients/arelion/transcript.md]
    document: clients/arelion/opportunity_brief.md
```

- `sources` and `document` are required for every client
- Paths are relative to the folder of `source_map.yaml`
- `validate` reads sources and documents as UTF-8 text only. `ground` also reads PDF, DOCX and the other formats, `validate` does not: with such a source the client fails with `UnicodeDecodeError`. Save the text as `.txt` or `.md` first (`pdftotext`, `pandoc`) and name that file

## Command

```bash
document-processing validate --manifest source_map.yaml --output-dir validation/
```

Add `--semantic` only after a yes. For several documents that share the same sources, `--document FILE` (repeatable) with `--source FILE` (repeatable) replaces `--manifest`.

## Output

For every client:

- `validation/<client>/claims.json`
- `validation/<client>/grounding-report.md`
- `validation/<client>/consistency-report.md`
- `validation/<client>/error.log`, only when that client failed. The batch continues with the next client, unless `--stop-on-error` is given

## Exit codes

- `0` every client succeeded, with no unconfirmed claims and no consistency findings
- `1` at least one client has unconfirmed or contradicted claims, consistency findings, or an error
- `2` nothing was checked: `source_map.yaml` is malformed, or a part that `--semantic` needs is missing
