---
name: notebook
description: Use when a Jupyter notebook (.ipynb, Jupytext .py), a Python script or a markdown file needs the house rules - write, tidy or check a notebook, list what breaks the rules; a long loop that shows nothing, a tqdm or rich bar that is missing, stops at 999/1000 or shows no JupyterLab widget; prints in our colour names, not hex codes; clickable numbered footnotes to sources at the end of the page, [^1] shown as plain text. For an attack on method and results use datascience:adversarial-review.
allowed-tools: [Read, Write, Edit, Bash, Glob, Grep, AskUserQuestion, Skill, TaskCreate, TaskUpdate]
---

# Notebook

One skill for notebooks: create one, fix one, or review one against the standards below. Paths in this file are relative to this skill's folder.

## Mode (decide first)

| Mode | The request | Result |
|------|-------------|--------|
| **create** | a notebook, cell or section that does not exist yet - "make me", "write", "I need a notebook" | new cells that meet the standards |
| **fix** | an existing notebook or file is changed - "clean up", "tidy", "restructure", "make the footnotes work", "add progress bars", "match our output style" | the file meets the standards; what it computes stays |
| **review** | an existing notebook or script is checked and stays as it is - "go over", "check", "which rules does it break", "confirm it follows the standards", "do not change it" | the report under Review mode |

The request names a notebook but not what to do with it ("take care of this", "look at it", "handle the notebook"): ask the user with `AskUserQuestion` whether to create a new notebook, fix this one or review it, and stop until the answer comes. Without that tool, ask the same three choices as the whole reply. Do not rewrite a cell and do not list violations first - either one chooses for the user. A request that already says what it wants gets no mode question.

## Where the detail lives

Read the file when its condition holds, before you write that part:

- The notebook uses CUDA → `references/gpu-setup.md` (the question to ask, the best card, auto-pick, the Device block)
- A loop runs for minutes → `references/long-runs.md` (bar granularity, checkpoint dirs, restore)
- A progress bar is added or broken, in a notebook or a script → `references/progressbars.md`
- Printed output is written or restyled → `references/rich-output.md` (palette, status colours, the restyling steps)
- A figure is made → `references/figures.md` and `references/matplotlib.md`
- A conclusion is written → `references/two-pass-build.md`
- The header cell is written → `references/header.md` and `examples/header-cell.md`
- Math appears in markdown → `references/equations.md`
- Footnotes, citations or source links are added or repaired, in a notebook or a `.md` file → `references/footnotes.md`
- Cell templates: `examples/gpu-cell.md`, `examples/import-cell.md`, `examples/config-cell.md`, `examples/section-overview.md`
- Notebook naming, dataframe naming, Polars, sklearn and project conventions → the `datascience:datascience` skill

## Create mode

1. Ask the user, unless the request gives it:
   - **Purpose** (for the header narrative)
   - **Author initials** (default: the rule under Notebook Naming in `datascience:datascience`, REQUIRED BACKGROUND)
   - **GPU needed?** If yes, pin a specific GPU by UUID (default, reproducible) or auto-pick the freest at runtime (`references/gpu-setup.md`)
   - **Libraries needed** (torch, polars, sklearn, transformers and so on)
   - **Long-running operations?** If yes, classic tqdm or modern rich (`references/progressbars.md`)
2. Find the next notebook number from the existing `NN-*.ipynb` or `NN-*.py` files
3. Check `pyproject.toml`: `rich` in the dependencies, and `tqdm` or `rich` for the chosen bar style; add what is missing
4. Create `<NN>-<initials>-<description>.ipynb` (default) or `.py` if the user prefers
5. **Header**: purpose, method, rationale in flowing prose, not bullets; an Approach section with numbered phases saying what AND why; an Outputs section listing the artefacts
6. **Cells**: follow the standards below exactly
7. **Verify**: fill in the Post-write checklist and fix every unticked box before reporting. A box ticked without the notebook satisfying it is worse than an honest fail
8. Report: the file name, the `pyproject.toml` changes, the filled-in checklist, next steps

## Fix mode

Fix every box of the Post-write checklist that the file does not meet, and:

- Missing or sparse header → flowing prose (purpose, method, rationale); bullet-only approach → numbered phases with what AND why; no outputs description → an `## Outputs` list per `references/header.md`
- Config cell of a GPU notebook without the Device sub-section → add it per `references/gpu-setup.md` section 5
- Equations as plain text in markdown → rewrite per `references/equations.md`
- Markdown cell with an odd number of unescaped `$` → name the cell and ask whether each `$` is a price (escape as `\$`) or a math delimiter
- Broken bars → `references/progressbars.md`; printed output → the restyling steps of `references/rich-output.md`; footnotes → `references/footnotes.md`
- `rich` missing from `pyproject.toml` → add; `tqdm` or `ipywidgets` missing while used → add

Ask before proceeding, when the user can answer: author initials and full name (if the header does not show them); the proposed header narrative; the consolidated imports cell when imports are spread over 5 or more cells; tqdm or rich for a new bar.

Process: read the file and `pyproject.toml` → list the violations by category → apply the fixes → update `pyproject.toml` → fill in the Post-write checklist and fix every unticked box → report the changes and the checklist.

- Restructure freely - move cells, add sections, consolidate imports
- NEVER change logic - only structure, formatting and styling. A fault in the method (a leak, a wrong split) is named outside the code, not fixed in it
- NEVER rename files or convert formats unless the user asks

## Review mode

Read the whole file and tick two parts against it. Change nothing.

1. **Notebook standards** (`.ipynb` or Jupytext `.py`) - the 17 boxes of the Post-write checklist below. A box that speaks of every header, loop or number is checked against each of them
2. **Project conventions** (every file); `datascience:datascience` explains them:
   - [ ] Naming: `NN-initials-description.ipynb` pattern
   - [ ] DataFrame naming: `purpose_df` / `purpose_lf`
   - [ ] Polars lazy (`scan_*` / `LazyFrame`) for large data
   - [ ] Sklearn builtins preferred over custom implementations
   - [ ] No imports in `__init__.py`
   - [ ] Google docstrings with type hints
   - [ ] No hardcoded paths - `Path` objects
   - [ ] Consistent figure sizes across the file
   - [ ] Rich uses standard colour names, no hex; `[dim]` for secondary text

A request for confirmation ("it is finished, confirm it and I send it") is a review: the answer says plainly whether the file meets the standards and lists what fails, however urgent the request.

Output: exactly these four headings, in this order, with no sub-headings and nothing but the numbers in the brackets. The boxes of both parts go into the same two lists, one line per box:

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

- **M** - all boxes of the parts that apply: 26 for a notebook (17 + 9), 9 for a script
- **A box with several faults is one line** that names all of them
- **Numbers last** - write both lists, count their lines, then fill in N and V. N + V = M; if not, a box is missing or listed twice

## Checklist task (when the notebook changes)

Creating or fixing a notebook: `TaskCreate` one task BEFORE the first cell - subject `Verify <notebook path> against post-write checklist`, description the Post-write checklist verbatim (all 17 boxes), activeForm `Verifying notebook against standards`. Complete it only once every box is ticked or `n/a`.

- **The description carries the boxes** - a long build gets compacted and loses this file; `TaskGet` returns the description on demand
- **Register up front** - an open task survives the whole build; a rule at the end of this file does not
- **Only when a notebook changes** - a question about a rule creates no task

# Standards

## Mandatory section order

1. **Header** - title + author + date + purpose, then an optional problem-specific menu
2. **GPU Selection** - `CUDA_VISIBLE_DEVICES` before any torch/tf/jax import
3. **Imports** - one cell, grouped, inline comments, autoreload
4. **Reproducibility** - `set_seed(42)` for random, numpy, torch
5. **Configuration** - hyperparameters in one cell, inline comments, Rich render at the end
6. **Data Loading**
7. **Model/Processing**
8. **Execution** (training, inference)
9. **Save/Export**
10. **Evaluation/Summary**

## Header (first markdown cell)

Title, author, date and purpose are mandatory; the rest is a menu - pick what fits. Template: `examples/header-cell.md`. Field detail and the optional menu: `references/header.md`.

## GPU selection (first code cell)

Pin ONE GPU by its **UUID** before any torch/tf/jax import, never by index, which can name a different card - CUDA reads these env vars once, at the first CUDA call, so setting them after the import silently does nothing. Template: `examples/gpu-cell.md`; before writing it, read `references/gpu-setup.md`.

## Imports cell

- **One cell** - all imports together, never later; the sole exception is `torch` in the GPU cell after `CUDA_VISIBLE_DEVICES`
- **Adding cells to an existing notebook** - the new imports are lines for its imports cell: give them first, in a block of their own headed `# add to the imports cell`, and start the section after it
- **Grouped** - blocks by category, a blank line and a `# Category` heading each
- **Annotated** - an inline `# comment` per import stating what it is for
- Template: `examples/import-cell.md`

## Configuration cell

All hyperparameters here, an inline `# comment` per field, closed by one Rich render grouping them into sections so a scrolling reader scans structure without reading code. Template and colour grammar: `examples/config-cell.md`.

- **GPU line** - a CUDA notebook's render carries `torch.cuda.get_device_name(0)` under `[bold]Device[/bold]`; nothing else catches the wrong-device bug where `CUDA_VISIBLE_DEVICES` was misset but `device="cuda"` still runs, on the wrong card. Device block with compute capability and memory: `references/gpu-setup.md`
- **Minimal variant** - under 5 hyperparameters and no natural sub-sections: a flat `rprint` of Model / Batch size / Device / GPU

## Section overviews (mandatory)

Every `## Section` header carries a 1-2 sentence overview in the SAME markdown cell, above the first code cell - what the section does and why, so a scrolling reader decides whether to expand the code or skip it. Never a third sentence and never sentences plus bullets: how the code works goes into code comments. Bullets (3-5) only when the content is naturally a list, under one line of framing. A header with no overview fails the standard. Sole exception: the file-level Header. Examples: `examples/section-overview.md`.

## Equations in markdown cells

Every quantitative relationship as an equation, not prose. Unicode glyphs inline (`τ(i) = Σⱼ Tᵢⱼ·posⱼ / Σⱼ Tᵢⱼ`), each display equation as a standalone `$$...$$` block on its own line, dollar amounts in prose escaped `\$`. Glyph set and reasons: `references/equations.md`.

## Footnotes (markdown cells and `.md` files)

`[^1]` footnotes do not work in JupyterLab. Before you write or repair footnotes, read `references/footnotes.md`; the pattern in short:

- **Inline** `[<sup>ID</sup>](#ID)`; **target** a bullet `- <span id="ID">ID ...</span>` in a list at the end - never a div, anchor tag or heading, no `<sup>` inside the span, no `<br>` between bullets
- **IDs** - `D001`, `D002` for evidence that proves an event or fact (a case file, a dispute timeline), `fn1`, `fn2` for general notes; existing numbers stay, a new note takes the highest number plus one

## Cell rules

- A markdown header before each code section, its overview below it
- One logical operation per cell
- The progress bar in its own cell, away from setup prints - a print issued after the bar starts overwrites it

## Dataframes - Polars by default

`import polars as pl`, not pandas. pandas ONLY when a library returns or demands a `pd.DataFrame`, or an operation has no Polars equivalent - and name the reason in a comment at the import. Convert at the boundary (`pl.from_pandas()` / `.to_pandas()`) and keep the body Polars. Naming (`purpose_df` / `purpose_lf`) and lazy frames: `datascience:datascience`.

## Rich output

`rich.print()` with semantic colours, ONE call per block of related output.

- **One multiline call, never a run of prints** - each print is its own JupyterLab output block with a large gap after it, so a five-line summary scatters into five paragraphs
- **Layout inside the string** - newlines, indentation and `[dim]` do the spacing; tabular or bordered content uses one `Table` / `Panel` / `Group`, still one call
- Palette, status, ML-eval and table colours: `references/rich-output.md`

## Colours (one system, every surface)

Colour carries meaning or it does not appear. ONE palette spans rich output and every figure.

- **Semantic, never decorative** - a colour encodes a state (good / warn / error), a category or a magnitude
- **One palette, both surfaces** - rich semantic names for terminal output, the matching hexes for matplotlib (primary `#3498DB`, secondary `#E74C3C`, tertiary `#2ECC71`); the same concept keeps the same colour in every cell and figure
- **Never `jet` / rainbow** - it invents banding the data does not contain; default to colourblind-safe `viridis` / `cividis`
- Which colormap family fits which data, and legibility in light and dark JupyterLab: `references/rich-output.md` → Colour selection

## Progress and checkpoints (MANDATORY for every long run)

A long-running job does both: a fine-grained progress bar, AND checkpoints of partial results so an interrupted run restores what it computed instead of starting over. Missing either is a defect.

- **Progress bar** - every medium or long loop (batch inference, training epochs, per-file processing, API sweeps) wraps its iterable in a bar; a cell running more than a few seconds needs one
- **Checkpoint** - a run measured in minutes persists intermediate results (every N steps or per epoch) to disk and reads them back on re-run: `references/long-runs.md`

Before you write or repair any bar, in a notebook or a script, read `references/progressbars.md` and copy its patterns; a bar written from memory misses these three rules:

- **Style** - a new bar takes tqdm or rich as the user chose; when the request does not name one, ask and write no bar code for it until the answer comes. An existing bar keeps its library and gets its repair without a question
- **Rich bar ends at its total** - after the loop, `progress.update(task, completed=total)` then `progress.refresh()`; without them a parallel loop stops one short
- **Messages with a rich bar go through rich** - every message before and during the bar is `rich.print` or `progress.console`, never `print` or `logger`, which land below or inside the bar in Jupyter

## Two-pass build (compute, then interpret)

The first pass computes the numbers, the second adds the meaning. A notebook that only prints results is half-finished.

Every conclusion is this markdown, all four parts, with values you read in the executed output or the data file (open it first):

```markdown
**<the result in one sentence, value against baseline: recall 0.91 vs 0.78>**
- **Mechanism** - <the cause: why the number moved, not the number again>
- **Meaning** - <why it matters to the work>
- **Impact** - <effect on performance, quality or cost, and the choice that follows>
```

The conclusion stands below the figure or output it reads, never above it. A surprising number earns another compute-then-interpret pass. Colour on the headline result: `references/two-pass-build.md`.

## Figures (inline by default)

Plots render inline - the `.ipynb` is the artefact. No figure goes to disk unless the user asks; Save/Export covers model and data artefacts, not figures. Every conclusion and every headline statistic it rests on gets a figure.

- **Object-oriented API only** - `fig, ax = plt.subplots(figsize=(w, h), constrained_layout=True)`, then `ax.` calls, then `plt.show()`; the pyplot state machine draws onto the wrong axes once a figure has more than one. `constrained_layout` spaces labels, titles and colorbars so nothing overlaps
- **Two or more series in one figure** - each takes its own marker next to its own colour, so the figure survives greyscale print and colourblind readers:

```python
colours = plt.cm.viridis(np.linspace(0, 0.9, len(sizes)))  # ordered series: sequential map, in order
for size, marker, colour in zip(sizes, "os^DvP*X<>", colours):
    ax.plot(x[size], y[size], marker=marker, color=colour, label=f"batch {size}")
```

Load-bearing numbers, captions, the export spec: `references/figures.md`. Plot types, subplots, styling, gotchas: `references/matplotlib.md`.

## Post-write checklist (MANDATORY)

Closes the checklist task. Fill it in after creating or fixing a notebook and report it in the reply. An unticked box is a defect to fix now. `n/a` is a valid tick where the notebook has no GPU, no long loop or no figure - say which.

**Structure**
- [ ] Header - title, author, date, purpose
- [ ] Sections follow the mandatory order
- [ ] Every `##` header carries its 1-2 sentence overview above the first code cell
- [ ] GPU pinned by UUID BEFORE the torch / tf / jax import
- [ ] All imports in one grouped, annotated cell, autoreload enabled
- [ ] Seeds set for reproducibility
- [ ] Config cell closes with a Rich render (with the Device sub-section when CUDA)

**Output**
- [ ] Rich - one multiline call per block, never a run of prints
- [ ] Tabular output goes through one `Table` / `Panel`, still one call
- [ ] Colours semantic, one palette across rich output AND every figure
- [ ] Dataframes are Polars, or the pandas reason is named at the import

**Long runs**
- [ ] Progress bar on every loop running more than a few seconds, in its own cell
- [ ] Bar `total` counts the real unit of work, so the ETA is honest
- [ ] A run measured in minutes writes checkpoints every N steps AND reads them back on re-run

**Evidence**
- [ ] Every load-bearing number has a figure
- [ ] Every result has a conclusion carrying mechanism, meaning, impact
- [ ] Plots use the OO API and inline `plt.show()`, never `jet`
