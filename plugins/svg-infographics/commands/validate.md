---
description: Use when SVG files have to be judged and nobody asked for a change - before they go to print, to a customer or into a document, after edits by hand, for an accessibility or overlap audit, for counts per file ("validate svg", "check svg", "audit svg", "are these good enough to ship"). To have the defects repaired use svg-infographics:fix. Not for checking numbers or claims in a text against its sources.
allowed-tools: [Read, Bash, Glob, Grep, Skill, TaskCreate, TaskUpdate]
argument-hint: "SVG file path or directory, e.g. 'docs/images/*.svg'"
---

# Validate SVG Infographics

Read this plugin's skill file `skills/validate/SKILL.md` and follow it exactly. It owns the whole procedure; this command only routes into it.

Pass the remainder of this invocation through unchanged as the skill's arguments.
