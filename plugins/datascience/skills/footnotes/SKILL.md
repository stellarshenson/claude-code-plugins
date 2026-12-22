---
name: footnotes
description: Use when writing markdown or notebook text that needs a clickable pointer from a statement to its source at the end of the page - citations, footnotes, evidence documents of a case file, data sources - and it must work in JupyterLab, or when the [^1] caret syntax shows as plain text there. To add or repair footnotes in an existing file use datascience:apply-footnotes; to check that a source supports a claim use document-processing:grounding.
---

# Footnotes in Markdown

Standard `[^1]` footnotes unsupported in Jupyter. Use HTML anchor pattern. It works in JupyterLab, GitHub and standard markdown.

## How it works in JupyterLab

1. Markdown writes `<span id="D005">`
2. JupyterLab sanitizer renames `id` to `data-jupyter-id="D005"` (not deleted)
3. User clicks blue superscript link `[<sup>D005</sup>](#D005)`
4. JupyterLab click handler matches `#D005` against `data-jupyter-id="D005"`
5. Calls `scrollIntoView()` on target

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

- Target MUST use `<span id="...">`. Not `<div>`, not heading - sanitizer handles span reliably
- Inline link MUST use `(#D005)` hash. Not relative path and not `(D005)` without the `#` - both do not scroll
- No `<br>` between entries - bullets handle spacing
- `<sup>` inside link optional. NOT inside target span - makes label superscript at target
- IDs unique across document

## Numbering Schemes

| Context | Pattern | Example |
|---------|---------|---------|
| Evidence/documents | `D001`, `D002` | `[<sup>D005</sup>](#D005)` |
| General footnotes | `fn1`, `fn2` | `[<sup>1</sup>](#fn1)` |
| Paper citations | `ref1`, `ref2` | `[<sup>ref3</sup>](#ref3)` |
| Named references | `fn_dataset`, `fn_paper` | `[<sup>*</sup>](#fn_dataset)` |
<!-- improved 2026-12-20 | body 344→254w / 82→54L | quality 15/15 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 5/8 held-out | on haiku | via improve-skill -->
