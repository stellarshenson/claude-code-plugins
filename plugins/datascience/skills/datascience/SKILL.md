---
name: datascience
description: Use when a data science project needs a name or a place for one of its own things - the next numbered notebook, a PyTorch model and its earlier versions, a dataframe, a raw or processed table - or a house rule for Polars, sklearn and PyTorch code, for kept or cleared notebook outputs, or for the first look at a new table before modelling. For rules inside a notebook use datascience:notebook-standards, for a downloaded dataset datascience:dataset, for a new repository datascience:new-project.
---

# Data Science Standards

## Notebook Naming

Pattern: `NN-initials-description.ipynb`
- Two-digit execution order: `01`, `02`, `03`
- Initials of the person who writes this notebook - from the user's name, else `git config user.name` - also when the other notebooks carry someone else's
- Brief description: `data-exploration`, `train-yolov8m`
- Examples: `01-kj-data-exploration.ipynb`, `04-mw-train-yolov8m.ipynb`

Sequential numbering within groupings. Archive obsolete to `@archive/`. Never delete. `temp_` prefix for temporary notebooks excluded from Git.

## File Format

`.ipynb` = source of truth, committed WITH its outputs - inline figures, rich renders and tables are part of what gets reviewed and shared. Do not gitignore `.ipynb`, and do not keep the source in a paired Jupytext `.py`.

## Project Structure (cookiecutter-data-science)

```
data/raw/          # Original immutable datasets (never modify)
data/interim/      # Intermediate transformed data
data/processed/    # Final canonical datasets
data/external/     # Third-party data
notebooks/         # Jupyter notebooks
src/               # Reusable Python modules extracted from notebooks
models/            # Trained model artifacts
reports/           # Generated analysis and figures
```

## PyTorch Model Artifacts

```
models/<model_name>/
  model.pt        # TorchScript (torch.jit.load, no class needed, for inference)
  checkpoint.pt   # State dict (needs class definition, for retraining)
```

Folder rolling: current → `-1` → `-2`, up to 5 versions.

## Code Standards

- **Imports**: never into `__init__.py`. Always explicit module imports
- **Docstrings**: Google format, type hints for params and returns
- **DataFrames**: `purpose_df` for DataFrames, `purpose_lf` for LazyFrames
- **Rich output**: `from rich import print as rprint` - the form every notebook-standards template uses
- **Polars**: lazy (`pl.LazyFrame` + `collect()`) for large datasets
- **Prefer builtins**: `sklearn.model_selection.train_test_split` over manual
- **Plots**: matplotlib + seaborn; sizes per purpose in the notebook-standards `references/matplotlib.md`

## EDA First

Start thorough: data types, missing values, basic statistics, visual exploration (histograms, scatter, box plots), testable hypotheses. High-dimensional: try UMAP/t-SNE.
<!-- improved 2026-12-21 | body 290→293w / 55→53L | quality 25/25 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 6/8 held-out | on haiku | via improve-skill -->
