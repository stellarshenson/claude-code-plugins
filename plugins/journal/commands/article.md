---
description: Use when the detail behind one project-journal entry (.claude/JOURNAL.md or .agents/JOURNAL.md) should live in a document of its own under docs/ - a numbered, named or the longest entry is too long for the journal, its story or reasoning deserves a standalone write-up, or journal-tools check reports "over extended max". When several entries have the wrong length use journal:standardize; for an article without a journal entry as its source use datascience:popular-science.
allowed-tools: [Read, Write, Edit, Bash, Glob, AskUserQuestion, Skill]
argument-hint: "<entry-number>  -- entry to extract into an article"
---

# Extract a journal entry into a `docs/` article

Read this plugin's skill file `skills/article/SKILL.md` and follow it exactly. It owns the whole procedure; this command only routes into it.

Pass the remainder of this invocation through unchanged as the skill's arguments.
