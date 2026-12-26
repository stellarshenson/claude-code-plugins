# Progress bars

Resource for the `notebook` skill, for notebooks and plain Python scripts alike.

## Selection rule

- **New bar** - ask the user which style, classic (tqdm) or modern (rich), before implementing, unless the request names one. Never assume
- **Existing bar to repair** - it keeps the library it uses; send the repair without asking

## Classic (tqdm)

Works everywhere - terminals, Jupyter, IDE. Renders native ipywidgets in Jupyter when `ipywidgets` is installed.

**Deps** in `pyproject.toml`: `tqdm` in `dependencies`, `ipywidgets` (Jupyter widgets) in the `dev` extra

**Import**: always `tqdm.auto`, not `tqdm.tqdm` - `.auto` picks the backend.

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

## Modern (rich)

Spinners, elapsed time, ETA. Terminals and Jupyter.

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

## Rich completion fixes

- **N-1 issue (stops one short)**: common with parallel execution. After the loop: `progress.update(task, completed=total)` then `progress.refresh()`. Defensive for sequential loops too
- **Bar disappears**: `transient=True` clears on context exit. `transient=False` (default) keeps it visible
- **Stuck below 100%**: `total=` does not match the `advance()` count. Advance every iteration, even when skipping
- **Spinner does not stop**: all tasks must reach `completed == total`. Check that the total matches the iteration count
- **Bar frozen**: default refresh 10/sec. `refresh_per_second=10` or call `progress.refresh()`
- **Multiple bars overwrite**: create tasks before the loop, use `progress.reset(task, total=...)` per batch

## Jupyter output ordering (rich)

`logger.info()` and `print()` bypass the Jupyter display (stderr/stdout), so their messages appear below or inside the rich Progress. Use `rich.print()` instead, before and during the bar - it shares the Progress pipeline:

```python
from rich import print as rprint

rprint(f"found {len(items)} items")  # correct ordering guaranteed
with Progress(...) as progress:
    task = progress.add_task("Processing", total=len(items))
    ...
```

## Adding bars to a whole file

1. Settle the style per the selection rule
2. Scan the file for loops to instrument (large collections, executors, training, file processing)
3. Wrap them per the patterns above; repair existing broken bars per the completion fixes
4. In Jupyter: the setup prints stand in a cell of their own before the cell with the bar
5. Add the deps of the chosen style to `pyproject.toml`; never remove an existing entry
6. Show the summary
