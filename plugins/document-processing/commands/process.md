---
description: Use when a document that does not exist yet has to be written from source material and every fact must be traceable to it - "write a statement for the court", "put together one timeline", a report, catalogue or position paper out of letters, protocols, hearing records, interviews or the files in 1-input. To check a finished document, use validate; when it is already delivered and a new source or a correction arrives, use update; for single claims, use grounding
allowed-tools: [Read, Write, Edit, Glob, Grep, Bash, Agent, AskUserQuestion, Skill]
argument-hint: "describe what to produce from the input documents"
---

# Document Processing - Process

Read this plugin's skill file `skills/process/SKILL.md` and follow it. The argument is the objective.

## Prerequisites

- `1-input/` directory with source documents
- Optionally `4-references/` with examples and facts

## When NOT to use this

- Validating finished document against its source -> use `/document-processing:validate`
- Bare claim grounding (single claim or batch) -> use `/document-processing:grounding`
- Updating existing `3-output/` document -> use `/document-processing:update`

## Examples

```
/document-processing:process reconstruct complete timeline from all court documents
/document-processing:process extract and categorize all findings by topic with source citations
/document-processing:process synthesize expert opinions into unified position paper
```
