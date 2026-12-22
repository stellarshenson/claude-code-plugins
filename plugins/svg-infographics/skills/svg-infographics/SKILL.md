---
name: svg-infographics
description: Use when an SVG graphic is drawn or changed with the svg-infographics CLI and the question is about the tools or rules themselves - exact arrow or card coordinates, routing around a box, free space, icons, a BLOCKED or ack-warning message, an SVG for Word - or when a builder receives a finished brief. For a new graphic use svg-infographics:create, for a defective one svg-infographics:fix, for a check without changes svg-infographics:validate. Not for Mermaid or draw.io.
context: fork
agent: svg-infographics:svg-builder
model: sonnet
allowed-tools: [Read, Write, Edit, Bash, Glob, Grep, TaskCreate, TaskUpdate]
---

# SVG Infographics

Design app for AI agents. Agent = designer, CLI = drawing surface. Every coordinate from a tool call, every colour from a CSS class, every arrow from `connector`. Hand-writing paths / coords / hex values = workflow violation.

## Workflow (mandatory, every build)

Preflight → scaffold → author → check → finalize → readback. Skipping a phase is the #1 failure mode - hasty `<rect>`s cost more redo time than the phases themselves. Dual-theme always ships (no flag - just do it).

**Output path** - write every `--out` file into the exact directory named in your args, verbatim (`<output-dir>/<NN-name>.svg`). When given an absolute `<output-dir>`, use it as-is - never prepend the working directory, `cd` into a subdir first, or repeat the directory's own relative path inside itself (that nests `.../slug/slug/images_slug`).

1. **Preflight** - declare components via flags; tool returns the rule cards + warnings + tool recommendations THIS image needs. No authoring before it returns.

   ```bash
   svg-infographics preflight --cards 4 --backgrounds 1 --headers 1 \
     --connectors 1 --connector-mode manifold --connector-direction sources-to-sinks \
     --rules-dir "${CLAUDE_PLUGIN_ROOT}/skills/svg-infographics/rules"
   ```

   Without `--rules-dir` the installed CLI answers `Missing rule cards` and returns none. Arrows that share a source or a target are ONE manifold, and it counts as ONE connector, whatever its number of strands. Filled bands without arrowheads are ribbons: `--ribbons N --connector-mode ribbon`, N = number of bands. Connectors / ribbons without `--connector-direction` fail the declaration - direction cannot be inferred from geometry.

2. **Scaffold - via the tool, not by hand.** `svg-infographics scaffold --format <preset> --cols C --rows R --cards N --out <file>` generates the skeleton in one call: viewBox, 5px-snapped grid comments, topology stub, theme CSS + dark mode, hidden `guide-grid` + `grid-100/20/5` inspection layers, the five canonical layers, placeholder cards (`data-placeholder="true"`; doc-header gets slot anatomy instead). A fresh scaffold passes `finalize` with ZERO findings. Re-theme the CSS against the approved swatch, then replace placeholders keeping the `card-N` ids.

   The canvas of the concept draft picks the preset, not the preset's name: doc-stats 1800x200, doc-timeline 1800x280, doc-flow 1800x320, doc-header 1800x400, doc-grid 1800x700, slide-16x9 1280x720, slide-4x3 1020x765, square 1080x1080.

3. **Author** following the rule bundle. Every tool call passes explicit direction / geometry flags. Run `svg-infographics map --svg <file>` before placing anything new.

   **Arrows**: before you write a `connector` command, also one that somebody else runs or one that came back BLOCKED, make a Read call on `rules/connector.md`; it needs no shell. The complete elbow and manifold commands, the route gates and what goes from the output into the file stand only there.

4. **Check + finalize.** `check` takes the component flags of step 1, every one (component counts, dark mode, layer discipline, free-floating primitives). `finalize` is the deterministic floor: exit 2 while a finding has no ack, exit 1 on any HARD finding. The floor alone is not the delivery gate. Several files of one deck go into one `finalize` call, which then compares them with each other too. Fix ALL findings in one editing pass, then run it again; after 3 runs report what is left.

   ```bash
   svg-infographics check --svg <file> --cards 4 --backgrounds 1 --headers 1 \
     --connectors 1 --connector-mode manifold --connector-direction sources-to-sinks
   svg-infographics finalize <file>
   ```

5. **Readback - the delivery gate** (Phase 6 in `references/workflow.md`), owed for every file that goes out, also one that somebody calls finished. Render both PNGs at the concept draft's canvas width. `render-png` is a command of its own, not an `svg-infographics` subcommand:

   ```bash
   render-png <file> out.png --mode both --width <width>   # out.light.png + out.dark.png, transparent
   ```

   Read both PNGs. Every report about the file - a delivery, a review, a list of what is still open - carries these four lines, each with its result or the word `owed`. The file waits while one is owed:

   ```
   source:     <each figure = its value in the data source, or the mismatch>
   legibility: <labels not readable in the light PNG / in the dark PNG, or none>
   hypothesis: <the claim the graphic must show> - <shown, or what is missing>
   example:    <the closest reference SVG rendered at the same width> - <the gaps, or none>
   ```

Resuming or unsure what remains? `svg-infographics workflow --svg <file>` infers the phase from the file and prints unmet gates + next actions - never redo a gate it reports as met.

## Toolchain gate (reinstall every session, refuse only if the library is unavailable - no asking)

Run BEFORE anything else, and ALWAYS upgrade: an old CLI silently runs old validators. An `import ... || install` guard never upgrades a version that already imports, so force the reinstall unconditionally:

```bash
python3 -m pip install --user --upgrade stellars-claude-code-plugins 2>&1 | tail -1
LIB=$(python3 -c "import importlib.metadata as m;print(m.version('stellars-claude-code-plugins'))" 2>/dev/null) || { echo "FATAL: toolkit unavailable"; exit 1; }
PLUG=$(grep -m1 '"version"' "${CLAUDE_PLUGIN_ROOT}/.claude-plugin/plugin.json" 2>/dev/null | cut -d'"' -f4)
OLDER=$(printf '%s\n%s\n' "$LIB" "$PLUG" | sort -V | head -1)
[ -n "$PLUG" ] && [ "$LIB" != "$PLUG" ] && [ "$OLDER" = "$LIB" ] && { echo "STALE: library $LIB older than plugin $PLUG - refusing to run on an outdated CLI; re-run the upgrade"; exit 1; }
echo "toolkit $LIB"
```

**Run the CLI without touching the caller's project.** The gate above puts it on PATH, so the bare command name is the whole invocation. `uv run` instead resolves whatever project the working directory sits in and writes `uv.lock` and `.venv` into it, so if you reach for uv pass `--no-project` (`uv run --no-project <cli> ...`) - it skips project discovery, leaves the tree untouched and still finds the same PATH binary. `--no-sync` and `--frozen` are not substitutes; both still create `.venv`.

Then verify the CLI runs: `svg-infographics --help`.

- **The upgrade always runs** - every session reinstalls to the latest so the validators match the current rules; never skip it because the package is already present, that is how a stale checker survives
- **The version compare is the real gate** - `--help` exits 0 on an ancient CLI, so a green `--help` proves nothing. Only `LIB == PLUG` proves the CLI carries the flags this skill documents
- **The gate blocks; it does not warn.** Both failure branches exit non-zero: an absent library (`FATAL`) and a version mismatch (`STALE`). Neither is advisory. A mismatch means the CLI you are about to drive is not the one this skill was written against, so every flag and every validator rule below is unverified - proceeding on it produces work that looks checked and is not. Report the line and stop
- **Do not work around a blocked gate** - no hand-built SVG, no "run it anyway and see", no substituting your own geometry. Every rule here assumes the CLI, and skipping it is exactly the defect class the toolchain exists to prevent
- **If the upgrade itself could not run** (offline, PyPI unreachable) the gate still decides on the versions it can read: matching means proceed, mismatched means stop. An unreachable index is a reason the mismatch cannot be fixed here, not a reason to ignore it

## First steps (every session)

Context is the budget - mandatory reads only:

1. `references/standards-core.md` - CSS classes, contrast, grid, structure, z-order (≤8KB)
2. `${CLAUDE_PLUGIN_ROOT}/examples/INDEX.md` (geometry recipes per pattern) + ONE example closest to the target type
3. Theme: `theme_swatch.svg` or an existing SVG's palette

On demand, not up front:

- `rules/<component>.md` - printed by `preflight` per declared type
- `references/tools.md` - which tool does X, with its flags (`svg-infographics --help` lists the subcommands)
- `references/workflow.md` - phase gates + per-image checklist
- `references/validation.md` - an unclear finalize finding, the severity ladder, ack rules
- `${CLAUDE_PLUGIN_ROOT}/examples/concept_draft_deck.md` - concept-draft shape
- Beautify task: `${CLAUDE_PLUGIN_ROOT}/skills/beautify/SKILL.md`, then the project's `./svg-infographics-beautify.md`

## Key principles

1. **Tool first** - coords from `primitives`, a curve through known points from `primitives spline --points "..." --samples 200` (a hand-written `C` / `Q` bezier for a data curve = violation), arrows from `connector`, placement from `geom` / `callouts` / `empty-space` / `place`. Never eyeball
2. **Place via empty-space** - before dropping inside a container, `empty-space --edges-only --container-id <id>`. Text / strokes / outlines = obstacles, fills ≠ obstacles
3. **Symmetry by default** - corner elements equidistant from BOTH adjacent edges; connector standoff equal both ends; equal gaps between cards; equal margins around centred headers. Asymmetry must be intentional and justified against a specific visual rule. When in doubt: equal
4. **Theme first** - approve `theme_swatch.svg` before deliverables. A brief marked `headless` has nobody who could approve: build with the draft and the swatch it names, stop for no approval, and name both as not approved in the last message
5. **Group everything** - every visual unit = a `<g>`; topology comment declares relationships; no loose elements
6. **CSS classes only** - `<style>` + `prefers-color-scheme`; `class=`, never inline `fill=`
7. **File description comment** before `<svg>`: filename, shows, intent, theme
8. **Five named layers** - `background`, `nodes`, `connectors`, `content`, `callouts`; document order = render order
9. **Transparent backplate**; contrast via theme - no `#000000`, no `#ffffff`
10. **Unicode glyphs in `<text>`** - `→` not `->`, `←` not `<-`, `↔` not `<->`, `…` not `...`, `—` not `--`, `×` not `x`, `•` not `*`. ASCII arrow in any text node = FAIL
11. **Validate before delivery** - `finalize` runs every checker, and the step 5 readback is still owed. No finalize run and no readback = no ship
12. **MS Word scaling compat** - every SVG renders cleanly inserted + scaled in Word. A file that goes into Word is read against each of these lines, and every miss is named:
    - common fonts only (Segoe UI / Arial / Calibri)
    - every `stroke-width` ≥ 0.5, the classes in `<style>` included
    - no gradient with more than 4 stops, no textPath
    - no `filter` / `mask` / `foreignObject` / animation in the Word-targeted variant
    - light-mode fills stand alone (Word ignores dark `@media`)
    - explicit `viewBox` + `preserveAspectRatio="xMidYMid meet"`

    A file that has a `filter`, from a shader effect or any other source, ships as two files: `<name>_print.svg` (filters stripped) for Word, the file with the filter for web. A beautified `<name>+.svg` keeps its plus sign: `<name>+_print.svg`

## Warning-ack gate (stop and think)

Producer tools block output on exit 2 whenever any warning fires; output resumes only with `--ack-warning TOKEN=reason` per warning - one flag, one terse reason each. `--ack-class NAME='reason'` covers all warnings that open with the same hyphenated class name (`SOFT-ALIGNMENT`); HARD, WARNING and HINT lines have no class and need a token each. Tokens hash the warning text, so fixing other flags keeps outstanding tokens valid. Fixing the input ALWAYS beats acking; a stack of acks means the input needs rework. Reasons like "known issue" fail review - name the constraint ("card column locked"). Full gate matrix: `references/validation.md`; per-tool specifics in each rule card.

## Alignment checklist (quick)

- Same row: `geom align --rects "[...]" --edge top`
- Equal gaps: `geom distribute --rects "[...]" --axis h --mode gap`
- Sequential: `geom stack --rects "[...]" --axis v --gap 12`
- Centre: `geom align --edge h-center` then `--edge v-center`

## Task tracking

Create tasks at start (one per phase), update as you progress - prevents skipped steps.
<!-- improved 2026-12-20 | body 2067→1857w / 141→131L | quality 90/90 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 4/8 held-out | on haiku | via improve-skill -->
