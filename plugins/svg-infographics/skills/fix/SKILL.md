---
name: fix
description: Use when an existing SVG has something wrong that has to be repaired in the file - text runs out of its box or over a line, an arrow hits a card or ends in empty space, uneven spacing, text too pale or unreadable in dark mode, or a checker printed HARD or SOFT findings ("fix svg", "fix layout", "fix contrast", "fix connectors"). To only learn what is wrong use svg-infographics:validate, to make a correct graphic richer svg-infographics:beautify, for a new one svg-infographics:create.
allowed-tools: [Read, Write, Edit, Bash, Glob, Grep, Agent, AskUserQuestion, Skill, TaskCreate, TaskUpdate]
---

# Fix SVG

## Toolchain gate (refuse only if the library is unavailable)

Before anything else run:

```bash
python3 -m pip install --user --upgrade stellars-claude-code-plugins 2>&1 | tail -1
LIB=$(python3 -c "import importlib.metadata as m;print(m.version('stellars-claude-code-plugins'))" 2>/dev/null) || { echo "FATAL: toolkit unavailable"; exit 1; }
PLUG=$(grep -m1 '"version"' "${CLAUDE_PLUGIN_ROOT}/.claude-plugin/plugin.json" 2>/dev/null | cut -d'"' -f4)
OLDER=$(printf '%s\n%s\n' "$LIB" "$PLUG" | sort -V | head -1)
[ -n "$PLUG" ] && [ "$LIB" != "$PLUG" ] && [ "$OLDER" = "$LIB" ] && { echo "STALE: library $LIB older than plugin $PLUG - refusing to run on an outdated CLI; re-run the upgrade"; exit 1; }
echo "toolkit $LIB"
```

**Run the CLI without touching the caller's project.** The gate above puts it on PATH, so the bare command name is the whole invocation. `uv run` instead resolves whatever project the working directory sits in and writes `uv.lock` and `.venv` into it, so if you reach for uv pass `--no-project` (`uv run --no-project <cli> ...`) - it skips project discovery, leaves the tree untouched and still finds the same PATH binary. `--no-sync` and `--frozen` are not substitutes; both still create `.venv`.

Verify the CLI runs: `svg-infographics --help`. **The gate above blocks on both failures** - an absent library (`FATAL`) and a version mismatch (`STALE`) each exit non-zero. Neither is advisory: this command documents the current plugin's flags, so a mismatched CLI may reject them and anything it does produce is unverified. Report the line and stop. No fallback, no hand-built output.


Diagnose and fix issues in existing SVG infographics. Argument is free-text — user describes the file and what to fix.

## Argument parsing

Extract from the argument:

- **File(s)** — explicit path, glob, or directory
- **Intent** — what to fix. Categories below. If user says "fix svg" without intent, run full diagnostics and fix everything flagged

Common intents:

| Intent | What it fixes |
|--------|---------------|
| `layout` / `overlaps` / `alignment` | Element overlaps, alignment drift, spacing violations, grid snap, card padding, rhythm |
| `style` / `css` / `dark mode` | Inline fills on text, missing dark-mode overrides, forbidden colours (`#000000`/`#ffffff`), CSS class compliance |
| `contrast` / `wcag` | WCAG 2.1 failures, text contrast, object contrast vs background |
| `connectors` / `arrows` / `routing` | Dead ends, edge-snap issues, missing chamfers, hand-coded paths, `--standoff` drift |
| `geometry` / `baseline` | Geometry preservation vs original (beautify guard), `--baseline` compare |
| `all` / unspecified | Run every checker, classify findings, apply fixes across all categories |

## Task tracking

MANDATORY: create tasks for diagnosis, each fix category, and validation re-run. The builder owns its own task list.

## Steps

1. **Classify intent** from argument. If ambiguous, ask user one clarifying question via `AskUserQuestion` before spawning
2. **Dispatch the builder.** Default: `Skill(skill="svg-infographics:svg-infographics", args="<intent + file + instructions>")` - forks out-of-band, user keeps working. For several files at once, or when the user wants each fix visible and individually stoppable, dispatch one background `Agent` per file instead (call shape: `${CLAUDE_PLUGIN_ROOT}/skills/create/references/background-agents.md`)
3. **Builder follows the fix workflow** (see below). On completion, reports findings + fixes back to parent

## Builder fix workflow

The dispatched builder runs this workflow; the parent command does not execute these steps directly. REQUIRED BACKGROUND: svg-infographics:svg-infographics - grid, CSS classes, contrast, connector and ack rules.

Every intent starts with the file: read SVG + grid comment to understand intended layout. Coordinates, class names and the rectangles of the cards come from there. Two faults that no checker reports, so look for them in the file: a text whose x OR y differs from the grid comment, and `width`/`height` on the `<svg>` element.

### Layout / overlaps / alignment intent

1. Run diagnostics:
   - `svg-infographics overlaps --svg <file>` — overlaps of the rendered ink (HARD), near-misses under 3 px (SOFT), container overflow
   - `svg-infographics alignment --svg <file>` — grid snap, rhythm, topology
   - `svg-infographics connectors --svg <file>` — connector quality
2. Apply fixes directly:
   - Reposition overlapping elements using grid coordinates
   - Fix vertical rhythm (consistent y-increments)
   - Fix horizontal alignment (shared x values)
   - Adjust card padding (10px+ from edges)
   - Recalculate arrow geometry with the command of the connectors intent
   - Use `svg-infographics primitives <shape>` for exact anchor coordinates when repositioning
   - Update grid comment to match actual positions
3. Optional: `svg-infographics overlaps --overlay out.png` boxes each finding on the render; `--inject-bounds` / `--strip-bounds` draw the parsed element boxes

### Style / css / dark mode intent

1. Run diagnostics: `overlaps` and `alignment` as above, and
   - `svg-infographics css --svg <file>` — inline fills, forbidden colours, missing dark mode
   - `svg-infographics contrast --svg <file> --show-all` — FAIL + warn entries
2. Apply fixes directly:
   - Replace inline `fill="#hex"` on text with CSS classes (`class="fg-1"`)
   - Add missing `@media (prefers-color-scheme: dark)` overrides
   - Remove `opacity` from `<text>` elements
   - Replace `#000000` / `#ffffff` with theme colours
   - Fix `<tspan>` mixed styling → separate `<text>` elements
   - Add missing `font-family` attributes
   - Ensure transparent background (no full-viewport rect fill)
   - Fix ViewBox: remove `width`/`height` from `<svg>`, keep `viewBox`

Contrast intent: the same, scoped to `svg-infographics contrast` findings only.

### Connectors intent

1. Run `svg-infographics connectors --svg <file>` + `svg-infographics collide --connectors-d '[...]'` (it takes the connector path `d` strings, not the file)
2. Find hand-coded `<path d="M...">` arrows (greppable: `<path [^>]*d="M[^"]*" [^>]*arrow`)
3. Regenerate each from the rectangles of the two cards in the file (`x,y,width,height`), with every flag of this call:

   ```bash
   # leaves the right edge of the source (E), arrives on the top edge of the target (S), soft elbow
   svg-infographics connector --mode l-chamfer --direction forward --standoff 2 \
     --src-rect "70,90,60,40" --start-dir E --tgt-rect "370,160,60,40" --end-dir S
   ```

   `--mode`: `l-chamfer` = one bend with a soft corner (house style), `l` = one bend with a hard corner, `straight` = no bend, `spline` = curve, `manifold` = several arrows that share a source or a target. `--start-dir` / `--end-dir` = the way the arrow travels there (N, E, S, W). `--standoff 2` is the project standard
4. Replace the old `<path>` and its arrowhead with the whole `SVG Snippet` the tool prints: the trimmed path and the arrowhead polygon
5. Re-run connectors + collide checkers

### Geometry intent (beautify guard)

1. Run `svg-infographics validate <file> --baseline <original>` to detect dropped geometry
2. For each missing element, copy back from original into the `+` file (injection-only, preserve beautify decorations)
3. Re-run validate to confirm zero drops

### All / unspecified intent

Run every intent workflow in order: geometry → layout → connectors → style → contrast.

## Completion gate

A run ends in one of exactly two states, per finding: the file was **edited** so the checker no longer reports it, or the finding is **still present and carries a written justification comment adjacent to the element in the SVG**. Nothing else counts as finished. A run that ends with findings, no edits and no written justifications has failed, whatever its summary said.

The user says that a colour stays as it is, because the brand or somebody else has locked it: its contrast finding takes the second state. The element stays unchanged and the comment beside it names the ratio and who locked the colour. A chip, plate or outline behind it is a new visible part of the graphic: name it in the report as an option, do not put it into the file.

Re-run the checkers after every fix cycle and compare counts against the diagnosis. A count that did not move means no fix landed - keep working, do not report. Classify every finding (Fixed / Accepted / Checker limitation), no bulk dismissals. Classifying a finding "Accepted" without writing the justification into the file is the same as leaving it unhandled, because the next run re-reports it and the reason is gone.

The report, and every handover note about the file:

```
before: HARD <n>, SOFT <n>
after:  HARD <n>, SOFT <n>  (or: check not repeated yet - the file is not finished)
- <finding>: edited - <what changed> (or: edited, check not repeated yet)
- <finding>: accepted - <reason>, comment in the SVG beside <element>
- <finding>: open - <what it still needs>
```

## Rules

- **Destructive** — modifies files in place. The builder backs up nothing; rely on git
- **No hand-coded paths** — every connector regenerated via tool
- **Unicode glyphs** — fix any `->` / `<-` / `...` / `--` / `x` / `*` inside `<text>` nodes to proper Unicode
<!-- improved 2026-12-20 | body 1246→1414w / 139→139L | quality 50/50 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 6/8 held-out | on haiku | via improve-skill -->
