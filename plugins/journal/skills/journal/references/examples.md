# Journal Entry Examples

Specimens for the three tiers of an entry: Short (1-49 words, `[Short]` marker), Standard (50-150), Extended (150-400, `[Extended]` marker). Every specimen below passes `journal-tools check`.

---

## Short entry (`[Short]`, under 50 words)

For a change with no WHY to preserve - a pin, a URL, a typo, a dead link. The marker tells the validator the brevity is deliberate.

```
3. **Task [Short] - Pin ruff to 0.6.9** (v0.1.8): lint step failed on a rule added in 0.7<br>
   **Result**: Pinned `ruff==0.6.9` in `pyproject.toml`; lint green again.
```

## Standard entry (50-150 words)

The default. One dense paragraph: problem -> finding -> fix -> verification, with file names and error text. Two shapes, a focused fix and a multi-file feature:

```
4. **Task - CI URL fixes** (v0.1.9): Fixed malformed GitHub URLs in package.json causing CI check-npm failure<br>
   **Result**: CI `check-release.yml` workflow failed at check-npm step with ValueError indicating repository.url doesn't match cloned repository. Found three malformed URLs in `package.json`: homepage had trailing `.git`, bugs.url had `.git/issues` path, and repository.url had duplicate `.git.git` suffix. Fixed all three URLs - homepage and bugs.url now use bare GitHub URLs without `.git`, repository.url uses single `.git` suffix. Build and tests pass.
```

```
6. **Task - CLI implementation** (v1.0.5): Created command-line tool for listing and culling resources from terminal<br>
   **Result**: Created `cli.py` with `jupyterlab_kernel_terminal_workspace_culler` command supporting two subcommands: `list` (displays all resources with idle times, culler settings, and terminal connection status) and `cull` (executes culling with optional `--dry-run` simulation). Added `--json` flag for machine-readable output. Implemented `JupyterClient` class for REST API communication with auto-detection of running Jupyter servers via `jupyter server list --json`. Token priority follows JupyterHub pattern: `JUPYTERHUB_API_TOKEN` -> `JPY_API_TOKEN` -> `JUPYTER_TOKEN` -> token from server list. Added `get_terminals_connection_status()` method to `culler.py` exposing terminal WebSocket connection status. Created `TerminalsConnectionHandler` in `routes.py` for `/terminals-connection` endpoint. CLI output shows culler settings first, then kernels with execution_state and idle time, terminals with connected/disconnected flag and idle time. Added entry point in `pyproject.toml` and `requests>=2.20.0` dependency. Updated `README.md` with CLI documentation section.
```

**Characteristics**: single paragraph; the trigger first; specific file names, error messages and numbers; every file modified named; dependencies added mentioned.

## Extended entry (`[Extended]`, 150-400 words)

For an architectural decision, a platform migration or a multi-iteration debug. Still ONE paragraph - the marker widens the word band, not the shape. Without the marker the validator warns at 150.

```
83. **Task [Extended] - Callout tool chain: cross-collision check, geom contains/rect-edge, empty-space speedup** (v1.0.12, plugins v1.3.1): svg-infographics callout workflow hardened with new validation tools, failure-mode detection, and 28x empty-space speedup<br>
    **Result**: Identified failure mode where the first callout placement pass did not check the leader path against shapes - the "auto-edge routing" leader sliced straight through Shape B - fixed by adding a leader-vs-hard-shapes intersection check that allows the origin shape but blocks transit through any other shape. Added a `CALLOUT CROSS-COLLISIONS` block to `check_overlaps` that parses `<g id="callout-*">` groups and pairwise-tests leader-vs-text-bbox, leader-vs-leader, and text-vs-text via shapely LineString/box intersection, wired into the CLI summary line. New `geom contains` subcommand in `calc_geometry.py` checks whether a point, bbox, line, polyline, or polygon sits inside an outer polygon, reporting both `contained` (shapely.covers) and `convex_safe` (convex hull also covered, catching concave notch re-entry) plus an `exit_segments` debug list. New `geom rect-edge` subcommand clips the ray from a rect centre toward an external point at the rect perimeter, used for callout leader-anchor computation by inflating the text bbox by the standoff and intersecting the target-ray. Performance optimisation in `calc_empty_space.find_empty_regions`: pre-split shapes into plain AABB tuples and shapely polygon geometries once up front, then run pure-Python AABB overlap in the quadtree hot path instead of constructing a shapely box per cell per shape - drops one empty-space call from 8815 ms to 318 ms, a 28x speedup, while the grid-search placement loop stays at ~335 ms and ~0.06 ms per candidate. `calc_empty_space` also gained `--tolerance` (default 20 px, the callout minimum) that shrinks each island inward via `shapely.buffer(-tolerance, join_style=2)`, and `--min-area` (default 500 px²) that drops slivers too small to fit a callout text bbox. Skill docs hardened: `svg-standards/SKILL.md` callout workflow grew from 5 to 7 steps with explicit pre-audit and post-audit `overlaps` gates, step 4 mandates `geom contains --polygon <island> --bbox <text-bbox>` with `contained=YES convex-safe=YES` as the pass condition, rule 6 added to placement rules requiring the leader anchor to come from `offset-rect` + `rect-edge` at a 3 px standoff, iterative-placement rule added (each placed callout's bbox must feed back into the obstacle list before the next placement), strand-bbox-tightness rule added to avoid over-erosion under the 20 px tolerance. `workflow/SKILL.md` tool inventory updated with the two new geom subcommands and the callout cross-collision block in `overlaps`. Rebuilt `docs/medium/images_article_02/06-manifold-showcase.svg` via the iterative tool chain, producing five clean callouts with leader lengths 22-68 px and zero cross-collisions. Tests: 517 passing (+17 across `TestCalloutCollision`, `TestGeometryContains`, `TestCalcEmptySpace`). Commit `c3d7650` pushed, PyPI `v1.0.12` published, marketplace bumped to v1.3.1.
```

**Characteristics**: ~390 words, one paragraph; failure mode first, fix second; each topic separated by a period and a fresh clause, never a heading or a bullet; concrete numbers (`8815 ms -> 318 ms`, `28x`, `+17 tests`); file paths, functions, commit SHA and version in backticks; the release stamp at the end. When tempted to add headings, bullets or code blocks - resist.
