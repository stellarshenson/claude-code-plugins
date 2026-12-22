---
description: Use when an existing Jupyter notebook (.ipynb or Jupytext .py) is messy, inherited or hard to read and has to be tidied, cleaned up, restructured or brought in line with the notebook rules without changing what it computes - scattered imports, no headers or intro text, bare prints, no config cell. For a list of violations without edits use datascience:review, for a new notebook use datascience:notebook.
allowed-tools: [Read, Write, Edit, Glob, Grep, Bash, AskUserQuestion, Skill, TaskCreate, TaskUpdate]
argument-hint: "path to notebook to fix, e.g. 'notebooks/01-kj-analysis.py'"
---

# Fix Notebook

Read this plugin's skill file `skills/fix-notebook/SKILL.md` and follow it exactly. It owns the whole procedure; this command only routes into it.

Pass the remainder of this invocation through unchanged as the skill's arguments.
