# Footnotes in markdown

Resource for the `notebook` skill, for notebook markdown cells and `.md` files alike. Standard `[^1]` footnotes do not work in Jupyter. Use the HTML anchor pattern; it works in JupyterLab, GitHub and standard markdown.

## How it works in JupyterLab

1. Markdown writes `<span id="D005">`
2. The JupyterLab sanitizer renames `id` to `data-jupyter-id="D005"` (not deleted)
3. The user clicks the superscript link `[<sup>D005</sup>](#D005)`
4. The JupyterLab click handler matches `#D005` against `data-jupyter-id="D005"`
5. It calls `scrollIntoView()` on the target

## Pattern

**Inline reference**, a clickable superscript: `[<sup>D001</sup>](#D001)`. **Target anchor**, a bullet in the references section: `- <span id="D001">D001 ...</span>`

```markdown
## Timeline

- **2023-01-15 - Author submits proposal to committee**
  - source: email
  - evidence: [<sup>D001</sup>](#D001) documents/2023-01-15 proposal submission.pdf
  - category: Submissions

- **2023-02-20 - Committee responds with revision request**
  - source: letter
  - evidence: [<sup>D002</sup>](#D002) documents/2023-02-20 revision request.pdf
  - category: Responses

---

## References

- <span id="D001">D001 `documents/2023-01-15 proposal submission.pdf`</span>
- <span id="D002">D002 `documents/2023-02-20 revision request.pdf`</span>
```

## Requirements

- The target MUST be `<span id="...">`. Not `<div>`, not an anchor tag, not a heading - the sanitizer handles span reliably
- The inline link MUST use the `(#D005)` hash. A relative path or `(D005)` without the `#` does not scroll
- No `<br>` between entries - bullets handle spacing
- `<sup>` inside the link is optional. Never inside the target span - it makes the label superscript at the target
- IDs unique across the document

## Numbering schemes

| Context | Pattern | Example |
|---------|---------|---------|
| Evidence: papers or documents that prove an event or fact (a case file, a timeline of a dispute) | `D001`, `D002` | `[<sup>D005</sup>](#D005)` |
| General footnotes | `fn1`, `fn2` | `[<sup>1</sup>](#fn1)` |
| Literature a method builds on | `ref1`, `ref2` | `[<sup>ref3</sup>](#ref3)` |
| Named references | `fn_dataset`, `fn_paper` | `[<sup>*</sup>](#fn_dataset)` |

## Adding footnotes to a file

1. Read the target file
2. Find what needs a footnote: papers named in prose, technical claims that need a source, acronyms or terms that need a definition, data sources, items the user names
3. Take the id scheme from the table above (`D001` for evidence, `fn1` for general footnotes), and number by what the file holds:
   - it has footnotes, broken ones included → every existing number stays, and a new footnote takes the highest existing number plus one, also where it stands earlier in the text
   - it has none → number in order of appearance
4. For each footnote, insert the inline reference at its point in the text and its target bullet in the footnote section
5. No footnote section yet: in a notebook add a `## Footnotes` markdown cell at the end (or a `---` separator in the same cell); in markdown add a `---` separator and the footnotes at the bottom

## Repairing existing footnotes

- Missing `id` on spans → add them
- Mismatched numbers (sup says 3 but id says fn5) → the number the reader sees stays, the id follows it: `fn5` becomes `fn3`
- Plain `[1]` references → convert to the pattern
- Footnotes separated by `<br>` or bare lines → one bullet per footnote, no `<br>`
- Standard markdown `[^1]` syntax → convert to the pattern
