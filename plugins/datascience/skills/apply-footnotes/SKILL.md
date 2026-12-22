---
name: apply-footnotes
description: Use when a markdown file or Jupyter notebook the user names needs one or more notes or sources a reader can click from the text - a paper added under the next free number, a source put at a number or a table, a term or abbreviation that needs an explanation, plain [1] or [^1] markers, superscripts that do nothing or jump to the wrong entry, sources run together on one line. For the anchor syntax use datascience:footnotes; to check that a source supports a claim use document-processing:grounding.
allowed-tools: [Read, Write, Edit, Glob, Grep, Skill, TaskCreate, TaskUpdate]
---

# Apply Footnotes

**REQUIRED SUB-SKILL:** read `datascience:footnotes` first - it is the single source of truth for the footnote pattern.

## What to do

1. Read the target file
2. Identify what needs footnotes based on user's request:
   - Paper references mentioned in prose
   - Technical claims that need sources
   - Acronyms or terms that need definition
   - Data sources that need attribution
   - User-specified items

3. Number by what the file holds, ids `fn1`, `fn2`, `fn3`:
   - it has footnotes, broken ones included → every existing number stays, and a new footnote takes the highest existing number plus one, also where it stands earlier in the text
   - it has none → number in order of appearance

4. For each footnote, insert the inline reference at the reference point in text and its target bullet in the footnote section

5. If no footnote section exists, create one:
   - In notebooks: add `## Footnotes` markdown cell at the end, or `---` separator in the same cell
   - In markdown: add `---` separator + footnotes at the bottom

## Fixing existing footnotes

If the file has broken footnotes:
- Missing `id` on spans → add them
- Mismatched numbers (sup says 3 but id says fn5) → the number the reader sees stays, the id follows it: `fn5` becomes `fn3`
- Plain `[1]` references → convert to the pattern
- Footnotes separated by `<br>` or bare lines → one bullet per footnote, no `<br>`
- Standard markdown `[^1]` syntax (not supported in Jupyter) → convert to the pattern
<!-- improved 2026-12-20 | body 254→257w / 36→33L | quality 15/15 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 6/8 held-out | on haiku | via improve-skill -->
