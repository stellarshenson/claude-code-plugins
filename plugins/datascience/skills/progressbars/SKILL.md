---
name: progressbars
description: Use when Python code gets a progress bar, or when a bar misbehaves - it stops at 999 of 1000, freezes, disappears, the spinner does not stop, log lines appear below or inside it, the tqdm widget does not show in JupyterLab - and when the choice is between tqdm and rich. To work through a whole file the user names use datascience:apply-progressbar.
---

# Progress Bars

## Selection Rule

- **New bar** - MANDATORY: ASK user which style (classic or modern) before implementing. Never assume
- **Existing bar to repair** - it keeps the library it uses; send the repair without asking

## Quick Reference

### Classic (tqdm)

Works everywhere - terminals, Jupyter, IDE. Renders native ipywidgets in Jupyter when `ipywidgets` installed.

**Deps** in `pyproject.toml`: `tqdm` in `dependencies`, `ipywidgets` (Jupyter widgets) in the `dev` extra

**Import**: always `tqdm.auto`, not `tqdm.tqdm` - `.auto` auto-selects backend.

```python
from tqdm.auto import tqdm

# determinate
for item in tqdm(items, desc="Processing", unit="file"):
    process(item)

# with ThreadPoolExecutor
from concurrent.futures import ThreadPoolExecutor, as_completed

with ThreadPoolExecutor(max_workers=16) as executor:
    futures = {executor.submit(fn, item): item for item in items}
    for future in tqdm(as_completed(futures), total=len(futures), desc="Loading", unit="item"):
        result = future.result()
```

### Modern (rich)

Spinners, elapsed time, ETA. Terminals + Jupyter.

**Deps** in `pyproject.toml`: `rich` in `dependencies`

```python
from rich.progress import (
    BarColumn, MofNCompleteColumn, Progress,
    SpinnerColumn, TextColumn, TimeElapsedColumn,
)

with Progress(
    SpinnerColumn(),
    TextColumn("[steel_blue]{task.description}"),
    BarColumn(bar_width=40),
    MofNCompleteColumn(),
    TimeElapsedColumn(),
    refresh_per_second=10,
) as progress:
    task = progress.add_task("Processing", total=len(items))
    for item in items:
        process(item)
        progress.advance(task)
    # force completion (prevents N-1 issue)
    progress.update(task, completed=len(items))
    progress.refresh()
```

## Modern (rich) - Completion Fixes

- **N-1 issue (stops one short)**: common with parallel execution. After loop: `progress.update(task, completed=total)` then `progress.refresh()`. Defensive for sequential too
- **Bar disappears**: `transient=True` clears on context exit. `transient=False` (default) keeps visible
- **Stuck below 100%**: `total=` doesn't match `advance()` count. Advance every iteration, even when skipping
- **Spinner won't stop**: all tasks must reach `completed == total`. Verify total matches iteration count
- **Bar frozen**: default refresh 10/sec. `refresh_per_second=10` or call `progress.refresh()`
- **Multiple bars overwrite**: create tasks before loop, use `progress.reset(task, total=...)` per batch

## Jupyter Output Ordering (rich)

`logger.info()` and `print()` bypass Jupyter display (stderr/stdout), causing messages to appear below or interleaved with rich Progress. Use `rich.print()` instead - shares Progress pipeline:

```python
from rich import print as rprint

rprint(f"found {len(items)} items")  # correct ordering guaranteed
with Progress(...) as progress:
    task = progress.add_task("Processing", total=len(items))
    ...
```
<!-- improved 2026-12-20 | body 364→331w / 107→84L | quality 15/15 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 4/8 held-out | on haiku | via improve-skill -->
