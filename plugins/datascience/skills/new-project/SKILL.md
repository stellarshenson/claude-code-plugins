---
name: new-project
description: Use when a data science project does not exist yet and the user wants its repo - start, set up, create or scaffold a new or empty project, "I only have an idea", the standard Makefile, folders and environment, the copier-data-science template. For a repo that already holds notebooks, data or a .copier-answers.yml use datascience:fix-project.
allowed-tools: [Read, Write, Edit, Bash, Glob, Grep, AskUserQuestion]
---

# Create New Data Science Project

Scaffold a new data science project using the copier-data-science template.

## Prerequisites

- `copier` must be installed: `pip install copier` or `uv tool install copier`
- Template: `https://github.com/stellarshenson/copier-data-science`

## Steps

1. ASK the user:
   - **Project name** (e.g. `my-analysis`)
   - **Description** (one line)
   - **Author** (name and email)
   - **Python version** (default: 3.12)
   - **Location** (default: current directory)

2. Run copier:
   ```bash
   copier copy --trust --defaults \
     --data project_name=<project-name> \
     --data 'description=<one line>' \
     --data 'author_name=<Full Name> <email>' \
     --data python_version_choice=<3.12|3.13|3.14> \
     https://github.com/stellarshenson/copier-data-science <project-name>
   ```
   `--trust` is required: the template runs a task, and copier refuses it without the flag. Use these names: copier drops an unknown one (`python_version`, `author_email`) without a message and takes the default. The other questions are in the template's `copier.yml`.

3. Seed the project `.claude/CLAUDE.md`. Read `references/project-claude.md` before you write it: that file is the text. The template may have written a CLAUDE.md of its own; this command keeps its text and adds below it:
   ```bash
   cd <project-name> && mkdir -p .claude
   if [ -e .claude/CLAUDE.md ]; then
     printf '\n## Project working rules\n\n' >> .claude/CLAUDE.md
   else
     printf '# Project: <project-name>\n\nData science project scaffolded from copier-data-science. Extends the workspace / global configuration with the conventions this project runs by.\n\n' > .claude/CLAUDE.md
   fi
   cat >> .claude/CLAUDE.md <<'EOF'
   <the text of references/project-claude.md, its two <project-name> paths filled in>
   EOF
   ```

   Then finish setup:
   - Initialize git: `git init && git add -A && git commit -m "initial scaffold from copier-data-science"`
   - Create venv: `make create_environment` (if Makefile exists)
   - Install deps: `make requirements`

4. Report what was created:
   - List the directory structure
   - Show the Makefile targets
   - Confirm the project is ready

## Do NOT

- Run copier without user confirmation
- Overwrite the template's own files (it follows all datascience standards already)
<!-- improved 2026-12-21 | body 597→303w / 75→57L | quality 25/25 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 6/8 held-out | on haiku | via improve-skill -->
