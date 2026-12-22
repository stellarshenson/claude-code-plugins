---
description: Use when work is done, settled or decided - a feature, fix, investigation, document change or design decision - and the user wants it in the project journal (.claude/JOURNAL.md or .agents/JOURNAL.md), on record or not lost, or says "update journal", "add journal entry", "add entry", "log this", "journal this", "write that down". When the project has no journal yet use journal:create; to track a bug that is still open use project-management:defect.
allowed-tools: [Read, Edit, Write, Bash, Glob, Skill]
argument-hint: "(optional) work description - otherwise infer from context"
---

# Update Journal

Read this plugin's skill file `skills/update/SKILL.md` and follow it exactly. It owns the whole procedure; this command only routes into it.

Pass the remainder of this invocation through unchanged as the skill's arguments.
