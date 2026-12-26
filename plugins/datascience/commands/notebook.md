---
description: Use when a Jupyter notebook (.ipynb, Jupytext .py), a Python script or a markdown file needs the house rules - write, tidy or check a notebook, list what breaks the rules; a long loop that shows nothing, a tqdm or rich bar that is missing, stops at 999/1000 or shows no JupyterLab widget; prints in our colour names, not hex codes; clickable numbered footnotes to sources at the end of the page, [^1] shown as plain text. For an attack on method and results use datascience:adversarial-review.
allowed-tools: [Read, Write, Edit, Bash, Glob, Grep, AskUserQuestion, Skill, TaskCreate, TaskUpdate]
argument-hint: "what to do and the notebook, e.g. 'fix notebooks/02-kj-churn.py' or 'new: train YOLOv8 on custom dataset'"
---

# Notebook

Read this plugin's skill file `skills/notebook/SKILL.md` and follow it exactly. It owns the whole procedure; this command only routes into it.

When the request does not say whether to create a new notebook, fix an existing one or review one, ask the user with `AskUserQuestion` (create, fix or review) before acting.

Pass the remainder of this invocation through unchanged as the skill's arguments.
