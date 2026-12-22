---
description: Use when a document in 3-output, produced from the sources in 1-input and already delivered, has to change - a further letter or other source arrived for it, a date, number or name in it is wrong, the writing rules changed, or the sources were updated and the document must still hold. To write a new document from sources, use process; to check a document without changing the delivered one, use validate
allowed-tools: [Read, Write, Edit, Glob, Grep, Bash, Agent, AskUserQuestion, Skill]
argument-hint: "what to update and why, e.g. 'add new hearing transcript to timeline'"
---

# Document Processing - Update

Read this plugin's skill file `skills/update/SKILL.md` and follow it. The argument says what to update and why.

## When NOT to use this

- Building new deliverable from scratch -> use `/document-processing:process`
- Validating document you did not produce here -> use `/document-processing:validate`
- Bare claim grounding -> use `/document-processing:grounding`
