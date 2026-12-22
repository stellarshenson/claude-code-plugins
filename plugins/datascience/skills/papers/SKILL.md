---
name: papers
description: Use when a published source on the subject of the project - a paper, arXiv link, DOI, article, blog or vendor post, report, book, course or slide deck, also only its title or author - is wanted in the project's paper library under references/papers/, when a project document cites a source that has no local copy, or when a digest there is broken, mislabelled or cites a local file as its source.
allowed-tools: Read, Write, Edit, Glob, Grep, WebFetch, Bash
---

# Papers - reference and digest workflow

Every source cited in a project document (design docs, experiment registrations, hypothesis groundings, research notes) gets TWO artifacts in the project's `references/papers/` directory. A cited source that is not downloaded and digested is a defect - no citation without both.

- `[<type>] <short name>, <year>.pdf` - the downloaded PDF
- `[<type> digest] <short name>.md` - the structured digest

`<type>` states what the source actually is, and the digest carries the same type as its PDF:

| Source | PDF prefix | Digest prefix |
|--------|-----------|---------------|
| paper, preprint, technical report | `[paper]` | `[paper digest]` |
| book, ebook, book chapter | `[book]` | `[book digest]` |
| article, blog post, vendor post, newsletter | `[article]` | `[article digest]` |
| course, lecture notes, syllabus | `[course]` | `[course digest]` |
| slide deck | `[presentation]` | `[presentation digest]` |

Classify before naming - a work with an ISBN, publisher imprint or book length is a book; prose published on a site under a byline is an article; an abstract with numbered sections is a paper.

`<short name>` is a compact human-readable title (not the arXiv id), identical between the two files - e.g. `[book] the rust programming language, 2019.pdf` and `[book digest] the rust programming language.md`.

A digest already written under the wrong prefix is renamed to match its source; the short name and the file body do not change. When several digests are mislabelled, rename them in one pass and report the count.

## Provenance link - hard requirement

The digest's `**Source**` section carries the online provenance link: the actual downloadable or access URL for the original. Never a local filename, never a path.

- A digest outlives its PDF: a local path resolves for exactly one reader, a URL resolves for every reader
- Durability order: DOI URL (`https://doi.org/<doi>`) > arXiv abs page > publisher OA / PMC / OpenReview / ACL Anthology landing page > direct PDF URL. Prefer the landing page over a CDN link that rots
- Verify the URL resolves before writing it - a fabricated or dead DOI is worse than no link
- Paywalled - link the DOI anyway and add one line: `- Access: paywalled; digest written from abstract and published summaries`
- Books - link the publisher page, DOI, or a stable catalogue record (worldcat, openlibrary); an ISBN alone is not a link
- The PDF is still downloaded under the naming rule above; it simply never appears inside the digest

## Getting the source
- Prefer arXiv - `https://arxiv.org/pdf/<id>` serves the PDF directly; for other venues use the open-access PDF (OpenReview, ACL Anthology, PMLR, PMC, publisher OA)
- Verify the download is a real PDF - check the `%PDF` magic header or `file` output, never trust the extension; an HTML error page saved as `.pdf` is a recurring failure
- Paywalled with no open version - write the digest anyway from the abstract / public material and mark the access caveat; the digest is still mandatory
- A research agent recommending a source returns a verified PDF URL plus digest-ready content in the format below, so the main session only downloads and saves

## Digest prompt - the authoring contract

Apply this verbatim to produce the body of every `[<type> digest] <short name>.md`. It governs papers, articles, reports, and books alike. Before you write the first digest of a session, read `examples/digest-automem.md`, a whole digest at target quality.

**Form** - the file holds three kinds of line and no other: bold titles, the overview paragraph, and bullets that open with an ASCII hyphen and end without a full stop, also when the bullet is a whole sentence. A table, a numbered list or a divider of the source becomes bullets, so the digest survives being quoted, diffed, and grounded against by tooling that does not render tables or Unicode decoration (Unicode bullets, em dashes, icons, emojis). Around 500-900 words across all sections; extend it if the source warrants more detail. The tone is factual, professional, technically precise, and free of hype or FOMO.

**Structure** - these titles in this order and no other title, all of them REQUIRED except Relevance. The first bullet under a title below is a filled-in one in the required form; the others say what the section holds.

---

**[Full title of source] ([year])**

Overview paragraph of no more than 200 words explaining:
- what the work studies
- the main problem it addresses
- the proposed method or framework
- why the result matters

**Key mechanism**
- `- The task model stays frozen while the memory specialist trains, so memory behavior improves without catastrophic forgetting on the task policy`
- Provide 3-6 bullets on how it actually works: the algorithm, the loop structure, the training
  signal, or the mathematical object
- Enough detail to sketch a reimplementation, not a restatement of the abstract
- Name the components and how they interact, including what is held fixed and what is learned
- For a non-technical source, use the causal mechanism the work argues for and how it was measured

**Main findings**
- `- Scaffold optimization alone roughly doubles or triples success: Crafter 25.0 to 47.3%, MiniHack 7.5 to 27.5%, NetHack 0.42 to 1.57%`
- Provide 5-10 substantive findings
- Include concrete numbers, benchmarks, model names, datasets, costs, latency, token counts, accuracy, confidence intervals, or effect sizes when available
- Explain important mechanisms, not only headline results
- Distinguish measured results from modeled estimates, hypotheses, qualitative claims, or vendor assertions
- Mention meaningful limitations, caveats, conflicts of interest, or sample-size weaknesses when relevant
- Preserve critical methodological details needed to interpret the results
- Use nested hyphen points only when necessary for numerical breakdowns

**Key takeaways**
- `- Budget scaffold optimization before parameter scaling - on these benchmarks a 32B model plus memory optimization outperformed a 72B model without it, which is the cheaper axis`
- Provide 5-10 actionable conclusions for an engineering or data science team
- Translate the findings into architecture, experimentation, deployment, governance, evaluation, security, or cost implications
- State what the team should consider adopting, testing, measuring, avoiding, or validating
- Separate generalizable lessons from claims that depend on a specific benchmark or architecture
- Highlight the strongest practical insight from the source
- Avoid repeating the Main findings verbatim

**Relevance**
- `- Benchmarks are synthetic game environments, so the multiples do not transfer to our document workflows without our own measurement`
- Provide 1-3 bullets on honest relevance to THIS project, or omit the section entirely when the
  source was not read against a specific project
- Negative verdicts are the point - "scale-inappropriate for our graph", "baseline too weak to
  transfer", "supersedes the approach in <doc>" - a digest that only ever says yes is not a filter
- Name the project artifact the source bears on (design doc, experiment, hypothesis) where one exists

**Tags**
- `- #LLMAgents`
- 1-3 tags, one per bullet

**Source**
- `- https://arxiv.org/abs/<id>`
- The online provenance link, per the provenance rule above

---

Analysis requirements:
- Base the summary strictly on the supplied source; do not infer unsupported facts and do not exaggerate conclusions
- Read tables, charts, diagrams, appendices, and footnotes where relevant
- If the source is promotional, vendor-authored, a preprint, or not peer-reviewed, state this briefly and explain how it affects confidence
- If results are based on a small sample, observational data, modeled estimates, synthetic tasks, or a narrow domain, state that clearly
- When the work compares methods, identify whether the baseline is strong, weak, naive, or incomplete
- When a metric is relative, preserve the original baseline and absolute values
- Prefer exact figures over vague phrases such as "significantly better"
- Preserve technical terminology where useful, but explain uncommon concepts briefly
- Avoid marketing phrases such as "game-changing", "revolutionary", "must-read", or "paradigm shift" unless directly quoting and critically qualifying the source

## Batch workflow (research rounds)
When a round cites several sources (e.g. a hypothesis slate grounded in a literature sweep):
1. Collect all (title, year, provenance URL, PDF URL, digest content) tuples - from research agents or your own reading
2. Download all PDFs in one pass, verify each is a real PDF
3. Write all digests in one pass using the prompt above
4. Only then finalize the citing document - the citation and the library land together
<!-- improved 2026-12-21 | body 1357→1401w / 134→121L | quality 24/25 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 5/8 held-out | on haiku | via improve-skill -->
