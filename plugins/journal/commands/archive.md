---
description: Use when the user wants to file away, move or split off older entries of a project journal (.claude/JOURNAL.md or .agents/JOURNAL.md) into an archive or history file of any name while the newest entries stay - those of one year or period, all but a given count, or because the journal is slow to read or has grown again - or says "archive journal", "prune journal", "compact journal", "shorten the journal". When a single entry is too long use journal:article.
allowed-tools: [Read, Write, Edit, Bash, Glob, Skill]
argument-hint: "(optional) --keep-last N, --threshold N"
---

# Archive Journal

Read this plugin's skill file `skills/archive/SKILL.md` and follow it exactly. It owns the whole procedure; this command only routes into it.

Pass the remainder of this invocation through unchanged as the skill's arguments.
