---
description: Use when entries of the project journal have the wrong length for their marker and are to be put right in place - journal-tools check warns of entries over 150 words without [Extended] or marked [Extended] but short - or the user says "standardize journal", "fix journal entry tiers", "repair journal", "our entries are the wrong length". To move the text of one long entry into a page of its own use journal:article.
allowed-tools: [Read, Write, Edit, Bash, Glob, Skill]
argument-hint: "(optional) <journal-path>  -- default .claude/JOURNAL.md"
---

# Standardize Journal Entries

Read this plugin's skill file `skills/standardize/SKILL.md` and follow it exactly. It owns the whole procedure; this command only routes into it.

Pass the remainder of this invocation through unchanged as the skill's arguments.
