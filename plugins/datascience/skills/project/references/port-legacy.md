# Port a legacy project to copier

Mode B (Adopt) of the `project` skill: a project without `.copier-answers.yml` that gets the full copier-data-science structure in its own directory.

1. **Audit current structure**:
   - List all directories and their contents
   - Identify: data directories, notebooks, source modules, model artifacts, configs, CI steps
   - Map existing structure to copier-data-science conventions

2. **ASK user**:
   - Project name (for copier)
   - Author name and email
   - What to preserve vs what to reorganize
   - Any directories that should NOT be moved

3. **Create copier scaffold alongside**:
   ```bash
   copier copy --trust --defaults \
     --data project_name=<name> \
     --data 'author_name=<Full Name> <email>' \
     --data python_version_choice=<3.12|3.13|3.14> \
     --data git_init=No \
     https://github.com/stellarshenson/copier-data-science .copier-temp
   ```
   Use these names: copier drops an unknown one (`python_version`, `author_email`) without a message and takes the default. Without `git_init=No` the scaffold carries a `.git` directory of its own. The other questions are in the template's `copier.yml`.

4. **Move existing files** with `git mv` (`mv` for a file git does not track):
   - Move notebooks (`*.ipynb`, `*.py`) to `notebooks/` (if not already there)
   - Move data files to `data/{raw,processed,interim}/` based on content
   - Move model artifacts to `models/`
   - Move source modules to `src/<module_name>/` (the project name with `_` for `-`), tests to `tests/`
   - Move each config file that the scaffold has too (`Makefile`, `pyproject.toml`, `setup.py`, `requirements.txt`) to `@archive/`

5. **Copy the scaffold into the project, then remove it**:
   ```bash
   cat .copier-temp/.gitignore >> .gitignore   # union of both
   cp -rn .copier-temp/. .                     # every scaffold file the project does not have, .copier-answers.yml included
   rm -rf .copier-temp
   ```
   Without this copy the answers file names a template whose files are missing, and every later `copier update` starts from a false base.

6. **Merge the archived config files into the scaffold's files**:
   - `Makefile` - add the project's own targets, keep the scaffold's
   - `pyproject.toml` - add the project's dependencies, keep the scaffold's structure
   - CI workflow - each step that ran before runs again, with its new path

7. **Verify**:
   - `make install` or equivalent works
   - `make test` passes (if tests exist)
   - All notebooks still run
   - git status shows the reorganization

Later template changes arrive with `copier update --trust`.
