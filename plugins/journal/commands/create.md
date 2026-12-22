---
description: Use when a project has no .claude/JOURNAL.md and no .agents/JOURNAL.md yet and the user wants a journal, or says "create journal", "init journal", "start journal", "new journal", "set up a journal for this repo". When one of the two files exists use journal:update.
allowed-tools: [Read, Write, Bash, Glob, Skill]
argument-hint: "(optional) extra context about what to log from the current conversation"
---

# Create Journal

Read this plugin's skill file `skills/create/SKILL.md` and follow it exactly. It owns the whole procedure; this command only routes into it.

Pass the remainder of this invocation through unchanged as the skill's arguments.
