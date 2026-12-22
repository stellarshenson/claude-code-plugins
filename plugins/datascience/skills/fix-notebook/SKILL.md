---
name: fix-notebook
description: Use when an existing Jupyter notebook (.ipynb or Jupytext .py) is messy, inherited or hard to read and has to be tidied, cleaned up, restructured or brought in line with the notebook rules without changing what it computes - scattered imports, no headers or intro text, bare prints, no config cell. For a list of violations without edits use datascience:review, for a new notebook use datascience:notebook.
allowed-tools: [Read, Write, Edit, Glob, Grep, Bash, AskUserQuestion, Skill, TaskCreate, TaskUpdate]
---

# Fix Notebook

Read a notebook and fix it to comply with ALL standards. Applies changes directly.

## Skills to apply

Read both before making changes. They are the source of truth for every colour, pattern and structure rule - do not invent or hardcode one.

- **REQUIRED SUB-SKILL: `datascience:notebook-standards`** - section order, GPU selection, imports, config cell, the Post-write checklist; its `references/rich-output.md` (colour palette, print patterns) and `references/equations.md` (unicode inline + display math)
- **REQUIRED SUB-SKILL: `datascience:progressbars`** - progress bar style and patterns, when the notebook has a loop

## What to fix

Every box of the Post-write checklist that the notebook does not meet, and:

- Missing or sparse header -> add/rewrite with flowing prose (purpose, method, rationale)
- Bullet-list-only approach -> numbered phases with "what AND why"
- Missing output description -> add an `## Outputs` list per `notebook-standards` `references/header.md`
- Configuration cell on a GPU notebook without the Device sub-section -> add the Device block per `notebook-standards` `references/gpu-setup.md` section 5
- Markdown cell containing equations as plain text (e.g. `P(A|B) = P(B|A) * P(A) / P(B)`) -> rewrite per `notebook-standards` `references/equations.md`
- Markdown cell with odd number of unescaped `$` (heuristic for stray dollar amounts that MathJax will eat) -> surface the cell number and ask the user whether each `$` is a price (escape as `\$`) or a math delimiter (leave + verify pairs match)
- Broken bars (N-1, disappeared, frozen) -> apply fixes from `progressbars`
- `rich` not in pyproject.toml -> add; `tqdm`/`ipywidgets` missing if used -> add

## Critical questions (ASK before proceeding)

- **Author**: "What are your initials and full name?" (if not obvious from existing header)
- **Header rewrite**: show proposed narrative, ask "Does this capture the purpose?"
- **Import consolidation**: if scattered across 5+ cells, show proposed consolidated cell
- **Progress bar style**: "Classic (tqdm) or modern (rich)?" (if adding new progress bars)

## Process

1. Read the file and pyproject.toml
2. List all violations by category
3. Apply fixes - user confirms via tool approval
4. Update pyproject.toml if deps missing
5. Fill in the Post-write checklist from `notebook-standards/SKILL.md`; fix every unticked box before reporting
6. Show summary of changes plus the filled-in checklist

## Rules

- Restructure aggressively - move cells, add sections, consolidate imports
- NEVER change logic - only structure, formatting, and styling
- NEVER rename files or convert formats unless user explicitly asks
<!-- improved 2026-12-20 | body 585→398w / 68→46L | quality 25/25 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 7/8 held-out | on haiku | via improve-skill -->
