---
description: Use when technical work has to be written for readers outside the field - a company blog post, an article, an explainer, a story or a README for the general public, made from an experiment, a finding, a design or notes - or when somebody asks for a text that everybody, a journalist or a relative without the background can follow. Not for a specification, API reference or engineering document; for the log or the final design document of an experiment use datascience:hypothesis.
allowed-tools: [Read, Write, Edit, Glob, Grep, WebFetch, WebSearch, Bash, Skill]
argument-hint: "what to write or update, e.g. 'an article from the E12 experiment results' or 'rewrite README.md as an explainer' or 'update article.md - the kicker does not land'"
---

# Popular science

Read this plugin's skill file `skills/popular-science/SKILL.md` first - it is the single source of truth for the spine, the visual standard, the workflow and the report that goes with the article.

## What to do

Decide create vs update from the argument:

- **Create** - no target file yet: follow the skill's workflow from step 1
- **Update** - a target article exists: read it, apply the requested change (or, if none is named, run it through the `popular-science` adversary and fix what the review surfaces), and re-confirm the spine end to end (step 7 of the workflow)
