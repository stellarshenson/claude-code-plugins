---
description: Use when somebody wants to know which data science rules a notebook or Python script breaks, or what passes and what does not, and the file must stay as it is - "go over this notebook before I show it", "check this script against our conventions", "only the list, do not touch it". To repair the faults use datascience:fix-notebook; for what a rule says use datascience:notebook-standards; for an attack on method and results use datascience:adversarial-review.
allowed-tools: [Read, Glob, Grep, Bash, Skill, TaskCreate, TaskUpdate]
argument-hint: "path to notebook or script to review"
---

# Review for Standards Compliance

Read this plugin's skill file `skills/review/SKILL.md` and follow it exactly. It owns the whole procedure; this command only routes into it.

Pass the remainder of this invocation through unchanged as the skill's arguments.
