---
name: review
description: Use when somebody wants to know which data science rules a notebook or Python script breaks, or what passes and what does not, and the file must stay as it is - "go over this notebook before I show it", "check this script against our conventions", "only the list, do not touch it". To repair the faults use datascience:fix-notebook; for what a rule says use datascience:notebook-standards; for an attack on method and results use datascience:adversarial-review.
allowed-tools: [Read, Glob, Grep, Bash, Skill, TaskCreate, TaskUpdate]
---

# Review for Standards Compliance

Review a notebook or Python script against all datascience, notebook structure, and rich output standards. Produces an actionable checklist of violations.

## What to check

Read the target file, then evaluate it in two parts.

### 1. Notebook standards (if `.ipynb` or Jupytext `.py`)

Read `../notebook-standards/SKILL.md`, relative to this skill's folder, and tick its **Post-write checklist** against the file - structure, output, long runs, evidence. That checklist is the single source of truth for those boxes; do not restate or fork it here, or the two copies drift apart and a reviewer enforces the stale one.

### 2. Project conventions (every file)

What the notebook checklist does not cover; `datascience:datascience` explains the naming, Polars, sklearn, `__init__.py` and docstring boxes:

- [ ] Naming: `NN-initials-description.ipynb` pattern
- [ ] DataFrame naming: `purpose_df` / `purpose_lf`
- [ ] Polars lazy (`scan_*` / `LazyFrame`) for large data
- [ ] Sklearn builtins preferred over custom implementations
- [ ] No imports in `__init__.py`
- [ ] Google docstrings with type hints
- [ ] No hardcoded paths - `Path` objects
- [ ] Consistent figure sizes across the file
- [ ] Rich uses standard colour names, no hex; `[dim]` for secondary text

## Output

Exactly these four headings, in this order, with no sub-headings and nothing but the numbers in the brackets. The boxes of both parts go into the same two lists, one line per box:

```
## Review: <file name>

### Passing (N/M)
- [x] Box that passes
- [x] Box that does not apply - n/a, with the reason

### Violations (V)
- [ ] Box that fails, with the line numbers - **what to fix**

### Suggestions
- Optional improvements, and faults that belong to no box
```

- **M** - all boxes of the parts that apply: 26 for a notebook (17 of the Post-write checklist, 9 project conventions), 9 for a script
- **A box with several faults is one line** that names all of them
- **Numbers last** - write both lists, count their lines, then fill in N and V. N + V = M; if not, a box is missing or listed twice
<!-- improved 2026-12-20 | body 232→365w / 42→48L | quality 20/20 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 8/8 held-out | on haiku | via improve-skill -->
