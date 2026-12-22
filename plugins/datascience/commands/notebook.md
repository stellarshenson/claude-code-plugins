---
description: Use when the deliverable is a Jupyter notebook (.ipynb or Jupytext .py) that does not exist yet and has to be written, started or put together - an exploratory data analysis to share, a notebook that loads data and plots it, the next numbered notebook in a series, a baseline or calibration analysis, a notebook that trains, fine-tunes or compares models. Not for an existing notebook (datascience:fix-notebook, datascience:review), one cell or notebook rules (datascience:notebook-standards).
allowed-tools: [Read, Write, Edit, Bash, Glob, Grep, AskUserQuestion, Skill, TaskCreate, TaskUpdate]
argument-hint: "notebook purpose, e.g. 'train YOLOv8 on custom dataset'"
---

# Create New Notebook

Read this plugin's skill file `skills/notebook/SKILL.md` and follow it exactly. It owns the whole procedure; this command only routes into it.

Pass the remainder of this invocation through unchanged as the skill's arguments.
