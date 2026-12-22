---
name: notebook
description: Use when the deliverable is a Jupyter notebook (.ipynb or Jupytext .py) that does not exist yet and has to be written, started or put together - an exploratory data analysis to share, a notebook that loads data and plots it, the next numbered notebook in a series, a baseline or calibration analysis, a notebook that trains, fine-tunes or compares models. Not for an existing notebook (datascience:fix-notebook, datascience:review), one cell or notebook rules (datascience:notebook-standards).
allowed-tools: [Read, Write, Edit, Bash, Glob, Grep, AskUserQuestion, Skill, TaskCreate, TaskUpdate]
---

# Create New Notebook

Scaffold a properly structured notebook.

## Skills to apply

Read these skills before generating the notebook. They are the source of truth for structure, colors, and patterns - this file does not repeat their rules.

- **REQUIRED SUB-SKILL: `datascience:notebook-standards`** - section order, GPU selection, imports, config cell, figures, the Post-write checklist; its `references/rich-output.md` (colour palette, print patterns) and `references/equations.md` (unicode inline + display math)
- **REQUIRED SUB-SKILL: `datascience:progressbars`** - progress bar style and patterns (if long-running ops)

## Steps

1. ASK the user:
   - **Purpose** (what the notebook does - used for header narrative)
   - **Author initials** (default: the rule under Notebook Naming in `datascience:datascience`, REQUIRED BACKGROUND)
   - **GPU needed?** (yes/no) - if yes, **GPU selection**: pin a specific GPU by UUID (default, reproducible) or auto-pick the freest GPU at runtime? See `notebook-standards/references/gpu-setup.md`
   - **Libraries needed** (torch, polars, sklearn, transformers, etc.)
   - **Long-running operations?** (yes/no - if yes, ask classic tqdm or modern rich per `progressbars` skill)

2. Determine next notebook number by scanning existing `NN-*.ipynb` or `NN-*.py` files.

3. Check `pyproject.toml` - ensure `rich` in dependencies. If progress bars needed, ensure `tqdm` or `rich` per chosen style. Add if missing.

4. Create `<NN>-<initials>-<description>.ipynb` (default) or `.py` if user prefers.

5. **Header**: purpose, method, rationale in flowing prose, not bullets. Approach section with numbered phases explaining "what AND why". Outputs section listing specific artifacts.

6. **Cells**: follow `notebook-standards` exactly - its section order, an overview under every `## Section Name` header, the config cell with its Rich render (Device sub-section when a GPU is used), equations, colours, inline figures with no file export. Long-running ops follow `progressbars` for the chosen style.

7. **Verify**: fill in the Post-write checklist from `notebook-standards/SKILL.md` and fix every unticked box before reporting. A box ticked without the notebook actually satisfying it is worse than an honest fail.

8. Report: filename created, pyproject.toml changes, the filled-in checklist, next steps.
<!-- improved 2026-12-20 | body 466→317w / 44→34L | quality 60/60 assertions, 1 blinded grader (n=10/cell, uncalibrated) | trigger 5/8 held-out | on haiku | via improve-skill -->
