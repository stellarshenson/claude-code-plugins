---
name: apply-progressbar
description: Use when a script or notebook the user names runs for a long time and shows nothing - "I never know whether it hangs", "show how far it is", "add a progress bar" - or when its tqdm or rich bar is broken, for example stops one short, prints a new line per step, freezes or disappears. For the choice between tqdm and rich and for the bar code itself use datascience:progressbars; for saving and restoring a long run use datascience:notebook-standards.
allowed-tools: [Read, Write, Edit, Glob, Grep, Bash, AskUserQuestion, Skill, TaskCreate, TaskUpdate]
---

# Apply Progress Bars

**REQUIRED SUB-SKILL:** read `datascience:progressbars` first - it is the single source of truth for the choice of style, patterns, imports, completion fixes and dependencies.

## Steps

1. Settle the style, classic (tqdm) or modern (rich), per the skill's selection rule
2. Scan file for loops to instrument (large collections, executors, training, file processing)
3. Apply wrappers per the skill's patterns
4. Fix existing broken bars per the skill's Completion Fixes
5. In Jupyter: split progress cell from setup text - the setup prints stand in a cell of their own before the cell with the bar
6. Update `pyproject.toml` with the Deps of the chosen style. Add missing, do NOT remove existing
7. Show summary
<!-- improved 2026-12-20 | body 135→119w / 22→14L | quality 15/15 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 4/8 held-out | on haiku | via improve-skill -->
