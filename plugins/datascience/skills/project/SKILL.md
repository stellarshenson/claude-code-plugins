---
name: project
description: Use when a data science or ML project repo has to be created from the team's copier-data-science template, brought to its standard or updated with changes of the template - start, set up or scaffold a new project, "I only have an idea"; an inherited, hand-made or legacy repo to reorganise, migrate or port, notebooks and data mixed at the root, no Makefile, data/ or src/; a .copier-answers.yml, copier update.
allowed-tools: [Read, Write, Edit, Bash, Glob, Grep, AskUserQuestion]
---

# Data Science Project

Create a project from the copier-data-science template, adopt an existing project to it, or bring a newer template release into a templated project.

- Template: `https://github.com/stellarshenson/copier-data-science`
- `copier` must be installed: `pip install copier` or `uv tool install copier`
- `--trust` is required on `copier copy` and `copier update`: the template runs a task, and copier refuses it without the flag

## Step 1: Pick the mode from the working directory

Look at the target directory (the current directory unless the user names a path) before anything else.

| The directory holds | Mode |
|---|---|
| `.copier-answers.yml` | Update (Mode C) |
| the project's own files: notebooks, data, code, `requirements.txt`, a Makefile, a README of that work | Adopt (Mode B), in this directory |
| nothing, or only other projects, each in its own folder | Create (Mode A), in a new subfolder |

- "this repo", "the work in this directory", "follow our standard from now on" mean Adopt, also when the request says "set up" or "new". Never scaffold an empty project beside files that are the project: the user then has two copies and the old files stay outside the layout
- Unclear (loose files that may not belong to the project, or a new project asked for inside a directory that is one) - ask with AskUserQuestion. When the user cannot answer, take the mode the directory supports and state it in the first line of the reply

## Mode A: Create

1. Ask for what the request does not give: project name, one-line description, author name and email, Python version (default 3.12), location (default: a new folder in the current directory)
2. Run copier:
   ```bash
   copier copy --trust --defaults \
     --data project_name=<project-name> \
     --data 'description=<one line>' \
     --data 'author_name=<Full Name> <email>' \
     --data python_version_choice=<3.12|3.13|3.14> \
     https://github.com/stellarshenson/copier-data-science <project-name>
   ```
   Use these names: copier drops an unknown one (`python_version`, `author_email`) without a message and takes the default. The other questions are in the template's `copier.yml`
3. Seed the project `.claude/CLAUDE.md`. Read `references/project-claude.md` before you write it: that file is the text. The template may have written a CLAUDE.md of its own; keep its text and add below it:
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
4. Finish: `git init && git add -A && git commit -m "initial scaffold from copier-data-science"`, then `make create_environment` and `make requirements`
5. Report the directory structure and the Makefile targets

Do not run copier without the user's confirmation, and do not overwrite the template's own files.

## Mode B: Adopt an existing project

Full port (the default when the user asks for the standard or the template): before you plan the first move, read `references/port-legacy.md` - the copier command with its answer names, the moves, the copy of the scaffold's own files, the merges.

When the user wants only some issues fixed:
- Missing `data/raw/` → create it, move raw data there
- Notebooks at root → move to `notebooks/`
- No `src/` modules → extract reusable code from notebooks
- No Makefile → create it from the template
- Missing `.gitignore` entries → add `data/`, `models/`; `.ipynb` is tracked, not ignored (the `datascience:datascience` skill File Format rule)

Ask before you act, when the user can answer: full port or some issues; the files that move and any that stay; the Makefile merge (all custom targets kept); the merge of `requirements.txt` into `pyproject.toml`; the CI paths.

Rules:
- Move a file git tracks with `git mv`, to keep its history; move any other file, also every file outside a git repository, with `mv`
- Archive each replaced config file (old Makefile, `requirements.txt`, `setup.py`) to `@archive/`, never delete it
- If the project has CI, fix its paths after the moves: every step that ran before still runs, with its new path
- If `git ls-files` lists data or model files, they stay tracked after the move, also when `.gitignore` names their directory; a CI step or a colleague may need them. Ask before you untrack one

## Mode C: Update a templated project

In the project root:

```bash
copier update --trust
```

copier merges the new template release with the project's own changes. Then review `git diff`, resolve every conflict (`*.rej` files and `<<<<<<<` markers) so the project's own targets and settings stay, run `make test`, and commit only after that.
