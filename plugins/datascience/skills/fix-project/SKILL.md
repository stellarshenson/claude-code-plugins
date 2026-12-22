---
name: fix-project
description: Use when an existing data science or ML repo has to be reorganised, migrated or ported to the standard layout of the copier-data-science template, or a newer template release has to come into it - an inherited, hand-made or legacy repo, notebooks and data files mixed together, no Makefile, data/ or src/, a .copier-answers.yml, a copier update. For a project that does not exist yet use datascience:new-project.
allowed-tools: [Read, Write, Edit, Glob, Grep, Bash, AskUserQuestion]
---

# Fix Project Structure

Port an existing data science project to the copier-data-science template standards, or update an already-templated project to the latest version.

## Step 1: Detect project state

Check the project root for:
- `.copier-answers.yml` -> project was created with copier (can update)
- `Makefile` with known targets -> partial copier structure
- Neither -> legacy/manual project (needs full port)

Report the detected state and ASK user to confirm.

## Mode A: Update existing copier project

If `.copier-answers.yml` exists:

```bash
copier update --trust
```

This pulls the latest template changes while preserving user modifications. Review the diff and resolve any conflicts. `--trust` is needed for `copier copy` too: the template runs a task, and copier refuses it without the flag.

If `copier` is not installed: `pip install copier` or `uv tool install copier`.

## Mode B: Port legacy project to copier

No `.copier-answers.yml` and the user wants the full port: before you plan the first move, read `references/port-legacy.md` - the copier command with its answer names, the moves, the copy of the scaffold's own files, the merges.

## Mode C: Fix specific structure issues

If user doesn't want a full port, fix individual issues:
- Missing `data/raw/` -> create it, move raw data there
- Notebooks at root -> move to `notebooks/`
- No `src/` modules -> extract reusable code from notebooks
- No Makefile -> create from template
- Missing `.gitignore` entries -> add standard DS ignores (`data/`, `models/`); `.ipynb` is tracked, not ignored - see the `datascience:datascience` skill File Format rule

## Critical questions (ASK before proceeding)

- **Port mode**: "This is a legacy project without copier. Full port to copier-data-science, or fix specific issues only?"
- **Directory moves**: "Moving notebooks/ to match copier structure. These files will move: [list]. Any that should stay?"
- **Makefile merge**: "Your Makefile has custom targets. Merge with copier Makefile? I'll keep all your targets and add missing ones."
- **Dependencies**: "Your requirements.txt will merge into pyproject.toml. Review the merged deps?"
- **CI/CD paths**: "This project has CI/CD. Moving directories will break workflow paths. Update them?"

## Rules

- Use `git mv` to preserve history where possible
- User confirms each significant change through normal tool approval flow
- If project has CI/CD, warn and fix paths after restructuring: every step that ran before still runs, with its new path
- If `git ls-files` lists data or model files, they stay tracked after the move, also when `.gitignore` names their directory; a CI step or a colleague may need them. Ask before you untrack one
- Archive replaced config files to `@archive/` (old Makefile, old setup.py)
<!-- improved 2026-12-21 | body 528→436w / 90→54L | quality 20/20 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 7/8 held-out | on haiku | via improve-skill -->
