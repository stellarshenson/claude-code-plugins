---
description: Use when a published source on the subject of the project - a paper, arXiv link, DOI, article, blog or vendor post, report, book, course or slide deck, also only its title or author - is wanted in the project's paper library under references/papers/, when a project document cites a source that has no local copy, or when a digest there is broken, mislabelled or cites a local file as its source.
allowed-tools: [Read, Write, Edit, Glob, Grep, WebFetch, Bash]
argument-hint: "the paper(s) to reference, e.g. 'arxiv 2401.12345' or 'the EAGLE-3 speculative decoding paper cited in R7'"
---

# Papers

Read this plugin's skill file `skills/datascience/SKILL.md`, then its reference `skills/datascience/references/papers.md`, and follow them exactly. The reference is the single source of truth for the artifact naming, the digest format, and the download / verify rules.

## What to do

1. Classify each source by the type table of the reference - paper, book, article, course, presentation; the type is the prefix of both files
2. Download each source under the reference's naming rule into `references/papers/` and verify that it is a real PDF
3. Write the digest with the reference's digest prompt, with the online provenance link under `**Source**`
4. Cite the digest from the calling document by its local filename; a citation without both artifacts is a defect
5. Several sources in one round - follow the reference's batch workflow
