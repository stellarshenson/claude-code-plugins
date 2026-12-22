---
description: Use when a finished document has to be checked against its sources and against writing rules in one go - "can I send this", validate or audit a report, statement or essay, facts plus word count, tone, style, length, format, forbidden words or a client's rules, a compliance check. For the facts alone, use grounding; to work a correction into a delivered document, use update; to write a new one, use process
allowed-tools: [Read, Write, Edit, Glob, Grep, Bash, Skill, AskUserQuestion]
argument-hint: "path to document to validate, and source material to check against"
---

# Validate Document

Read this plugin's skill file `skills/validate/SKILL.md` and follow it. The argument names the document and its sources.

## When NOT to use this

- Bare claim grounding, no compliance layer -> use `/document-processing:grounding`
- Building new deliverable from sources -> use `/document-processing:process`
- Updating existing output -> use `/document-processing:update`
