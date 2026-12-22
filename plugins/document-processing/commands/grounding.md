---
description: Use when someone wants to know whether a statement, or every statement in a document, is really in its source - fact-check, ground, verify claims, "is this backed by the report", "where does it say that", a hallucination check, a missing or wrong citation, claims against a transcript, a PDF or a scan, many documents each against their own sources. For tone, length, style or format checks as well, use validate
allowed-tools: [Read, Write, Edit, Glob, Grep, Bash, Skill, AskUserQuestion]
argument-hint: "a claim + source, OR a document + source(s), OR a path to source_map.yaml"
---

# Grounding

Read this plugin's skill file `skills/grounding/SKILL.md` and follow it. The argument says which run it is: a claim with a source, one document with its sources, or a `source_map.yaml` with many documents.

## When NOT to use this

- You also need tone/style/length/format compliance checks -> use `/document-processing:validate`
- You are building a new deliverable from sources -> use `/document-processing:process`
- You are updating an existing output -> use `/document-processing:update`
