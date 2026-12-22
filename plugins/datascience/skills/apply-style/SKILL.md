---
name: apply-style
description: Use when the text a notebook or .py script prints has to follow the house colours and print conventions - hex codes or ad-hoc colours in rich prints, status colours that are wrong or swapped, colours that differ between files, rich tags shown as literal text, plain print calls for results, one print per value. For matplotlib figures use datascience:notebook-standards; to bring a whole notebook up to the standards use datascience:fix-notebook; for a report without changes use datascience:review.
allowed-tools: [Read, Write, Edit, Glob, Grep, Bash, Skill, TaskCreate, TaskUpdate]
---

# Apply Rich Styling

Fix all rich output of a file to comply with the palette of the `datascience:notebook-standards` skill.

**REQUIRED BACKGROUND:** read `../notebook-standards/references/rich-output.md` (path from this skill's folder) first. It is the single source of truth for colors, patterns, and rules.

## What to fix

1. **Multiple individual prints → single multiline print**
2. **Wrong colors → semantic colors**
3. **Missing rich formatting** - plain `print()` for structured output → `rprint()`
4. **Import fixes** - missing `from rich import print as rprint`
5. **Hex colors in rich output → standard named colors**; a matplotlib figure keeps the hex values of the palette

## Process

1. Read the file
2. List violations with line numbers, each as `L10-17: fault → fix` - lines of the file, not cell numbers
3. Apply fixes directly
4. Show summary
<!-- improved 2026-12-20 | body 133→136w / 24→21L | quality 20/20 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 7/8 held-out | on haiku | via improve-skill -->
