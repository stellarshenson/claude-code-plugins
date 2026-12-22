# svg-infographics - stop fixing your AI's SVGs

You ask Claude for "an architecture diagram." It ships an SVG with text overlapping connectors, no dark mode, contrast failures, and a `<path d="M ...">` glued together by hand. You spend twice as long fixing the output as you would have spent drawing it.

This plugin makes that impossible. Every coordinate goes through a Python calculator. Every colour traces to an approved theme swatch with a `@media (prefers-color-scheme: dark)` block. Six independent validators block delivery on overlap / contrast / alignment / connector / CSS / pairwise-collision findings. A stop-and-think warning gate forces a conscious ack with terse reasoning per finding before any producer tool emits its primary output.

Read the full article: [Stop Fixing Your AI's SVGs](https://medium.com/towards-artificial-intelligence/stop-fixing-your-ai-svgs-715df70ccca0).

29 CLI subcommands (validators, calculators, workflow gates and catalogues), 60+ production examples in [`examples/`](examples/), and headless boolean / margin operations on path shapes (Inkscape Path menu plus one-step cutout-with-margin and outline-as-band).

## Production proof: declarative bar cutouts

Real session feedback after using the v1.4.14 boolean tool to cut 9 lightning-glyph holes (with a 10 px breathing-room margin) into a 9-bar chart - replacing ~25 manually-computed rect splits with 9 declarative cutout calls:

> "The boolean tool worked very well. Output was multipolygon paths (2 disconnected islands per bar) with curved edges that follow the lightning's actual silhouette - not approximated rectangular gaps. One-step cutout-with-margin (Inkscape / Illustrator need 2 steps). Deterministic warning tokens that block until acknowledged caught two intentional conditions and forced a conscious ack rather than silently producing weird output. In-place rewrite via `--replace-id` kept the SVG structure intact, just swapped each bar's `d=` attribute. Output validates clean (`svg-infographics validate` 0 issues, contrast AAA 6/6 text pass)."

## Installation

Run in a terminal, then restart Claude Code or run `/reload-plugins`:

```bash
claude plugin marketplace add https://github.com/stellarshenson/claude-code-plugins.git
claude plugin install svg-infographics@stellarshenson-marketplace
```

The validator and calculator CLI ships as a Python package and must also be installed:

```bash
pip install stellars-claude-code-plugins
svg-infographics --help
```

## Capabilities

The plugin is organised around five capabilities. Every command, skill, and CLI subcommand belongs to one of them.

### 1. Design Foundations

Grid-first layout, shape primitives, theme and CSS, dark mode, typography, the 6-phase mandatory workflow, and the Fusion-360-style geometry toolkit. Start here: everything else builds on top of approved theme colours, a defined grid, and exact-coordinate primitives.

Grid is defined before content is placed. Shape primitives (`rect`, `square`, `circle`, `ellipse`, `diamond`, `hexagon`, `star`, `arc`, `cube`, `cuboid`, `cylinder`, `sphere`, `plane`, `pyramid`, `gear`, `cloud`, `document`, `speech`, `thought`, `axis`, `spline`) return named anchor points and paste-ready SVG snippets so positions are never eyeballed. The grouped catalogue is one keystroke away: `svg-infographics primitives` (bare), `--list`, or `--caveman` for the ultra-terse register. Theme swatches define a palette with dark/light variants; the approved swatch then drives every subsequent deliverable via CSS classes and a `@media (prefers-color-scheme: dark)` block. Real objects come from a bundled catalogue of 1,254 CC0 meshes (thebasemesh.com): `svg-infographics mesh search` finds one by words and `svg-infographics wireframe` draws it as an unstyled edge fragment in a wire or hidden-line style. The geometry toolkit adds sketch-constraint math (midpoint, perpendicular, parallel, tangent, intersection, polar, evenly-spaced, concentric, bisector, attachment, offset, `contains`, `rect-edge`, `curve-midpoint`, `shape-midpoint`) used by every downstream capability.

Backing tools: `svg-infographics primitives`, `svg-infographics geom`, `svg-infographics mesh`, `svg-infographics wireframe`.
Commands: `/svg-infographics:theme`, `/svg-infographics:create`.
Skills: `svg-infographics:svg-infographics`, `svg-infographics:theme`.
Reference: `skills/svg-infographics/references/standards.md`, `skills/svg-infographics/references/workflow.md`, `examples/`.

### 2. Boolean and margin operations

Headless equivalent of Inkscape's Path menu. `svg-infographics boolean --op <op>` operates on existing SVG path / shape elements by `id` and emits a paste-ready `<path d="...">` (or, with `--replace-id ID`, rewrites that element's `d=` in place). Supported ops: `union` (A ∪ B), `intersection` (A ∩ B), `difference` (A \ B), `xor` (symmetric difference / Inkscape Exclusion), `buffer` (Inset / Outset by `--margin`), `cutout` (one-step "subtract B inflated by N units from A" - the breathing-room cut), and `outline` (one-step closed annulus of width N around a shape's boundary).

Cutout-with-margin and outline-as-band are not standard one-button ops in Inkscape, Illustrator, Affinity, Figma, Sketch, or CorelDRAW - each requires a 2-step workflow there. Bundling them as primitives is the main agentic value-add. Polygon-only via `shapely`: SVG Bezier and Arc segments flatten to polylines before the op (lossy round-trip surfaces a `CURVE-FLATTENED` warning through the gate; `--tolerance` controls simplification post-pass).

Examples:

```bash
# Merge two cards into one filled path
svg-infographics boolean --op union --svg scene.svg --ids card-a card-b

# Cut a hole around an icon with 4 px breathing room
svg-infographics boolean --op cutout --svg scene.svg --ids banner icon --margin 4

# Filled ring 6 px wide around a shape
svg-infographics boolean --op outline --svg scene.svg --ids hex --margin 6

# Inflate a hit-zone by 8 px (Inkscape Outset)
svg-infographics boolean --op buffer --svg scene.svg --ids button --margin 8

# In-place rewrite of the source element
svg-infographics boolean --op union --svg scene.svg --ids a b --replace-id a --out scene.svg
```

Backing tools: `svg-infographics boolean`.
Reference: `skills/svg-infographics/rules/shapes.md`.

### 3. Connectors

Every arrow, every flow line, every connection is generated by one tool with five routing modes: `straight`, `l` (axis-aligned right angle), `l-chamfer` (softened corner), `spline` (cubic Bezier via the `bezier` library when start/end directions are given, PCHIP through waypoints otherwise), and `manifold` (canonical Sankey bundle with single merge, single fork, and tension-controlled Bezier tangents). Auto-edge routing takes rect or polygon endpoints and snaps to edge midpoints so arrows meet cards perpendicular to the face, never at a centre. Output is world-space: trimmed path, arrowhead polygons, per-end tangent and angle, all paste-ready.

Backing tools: `svg-infographics connector`.
Reference: `skills/svg-infographics/rules/connector.md`.

### 4. Callouts and Empty Space

Joint callout placement via greedy solver plus SVG-native free-region detection. Never lands text inside occluded zones and never crosses leaders.

`svg-infographics callouts` is the primary path: one tool call, a JSON plan listing every callout, one optimised layout out. Supports both **leader callouts** (text-plus-line connecting target to label, standoff 20 px, scored on leader length sweet spot 55 px, diagonal angle, target distance) and **leaderless callouts** (text-only labels that sit close to their target, standoff 5 px, scored on bbox-centre-to-target distance so symmetric labels settle centred). Hard pairwise constraints on text-text overlap, leader-vs-text crossing, and leader-vs-leader crossing; soft scoring for preferred side, length, and angle. Returns best layout plus top-5 alternatives per callout with penalty breakdowns.

Every callout uses the `callout` namespace in three places so tooling can find, exclude, and audit them: wrap the group in `<g id="callout-<name>">`, set `class="callout-text"` on every `<text>` child, and set `class="callout-line"` on every leader `<line>` / `<path>` / `<polyline>`. The `callout-*` id prefix lets `empty-space` exclude placed callouts from the obstacle set, and lets `overlaps` run the cross-collisions audit. See `skills/svg-infographics/rules/callout.md` for the construction workflow, leader-vs-leaderless selection rules, audit gates, and a minimal example.

`empty-space` reads an SVG file directly via `svgelements`, rasterises every visible element (rects, circles, paths with adaptively sampled Beziers and arcs, text bboxes via Pillow font metrics, transforms composed for `<g>` groups), applies Euclidean distance erosion, runs connected-component labelling, and returns boundary polygons of every free island sorted by area. Used under the hood by `callouts`, and directly for legends, badges, logos, and any "where does X fit without overlapping Y" question.

Backing tools: `svg-infographics callouts`, `svg-infographics empty-space`, `svg-infographics geom contains`, `svg-infographics geom rect-edge`, `svg-infographics overlaps`.
Reference: Callout construction workflow in `skills/svg-infographics/rules/callout.md`.

### 5. Charts

Data visualisations via `pygal` with caller-provided palette args and a `@media (prefers-color-scheme: dark)` block injected post-render so the chart respects the host document theme. Line, bar, horizontal bar, area, radar, dot, histogram, and pie. No hardcoded colour scheme; the caller passes `--colors`, `--fg-light`, `--fg-dark`, `--grid-light`, `--grid-dark` to match the approved theme swatch.

Backing tools: `svg-infographics charts`.

### 6. Validation

Mandatory pre-delivery gate with five checkers plus a pairwise connector collision detector. A clean pass is the deterministic floor; the Phase 6 readback is still owed before delivery.

- **Overlap** detection draws the file in headless Chromium and reports where painted pixels collide - text on text, an edge across text, text half outside its shape, shapes partly overlapping - plus near-misses under 3 px. It also checks spacing rhythm and font-size floors, and surfaces a `CALLOUT CROSS-COLLISIONS` block that checks leader-vs-text, leader-vs-leader, and text-vs-text across every `<g id="callout-*">` group.
- **Contrast** enforces WCAG 2.1 AA/AAA for text AND object-vs-background in both light and dark mode.
- **Alignment** enforces grid snapping, vertical rhythm, and topology (x-alignment, rect alignment).
- **Connector quality** catches zero-length segments, edge-snap violations, missing chamfers, and dangling endpoints.
- **CSS compliance** catches inline fills that should be classes, forbidden colours, and missing dark mode overrides.
- **Collide** detects pairwise intersections across a set of connectors with tolerance-aware near-miss detection.

Backing tools: `svg-infographics overlaps`, `svg-infographics contrast`, `svg-infographics alignment`, `svg-infographics connectors`, `svg-infographics css`, `svg-infographics collide`.
Commands: `/svg-infographics:validate`, `/svg-infographics:fix`.
Skill: `svg-infographics:svg-infographics` (see `references/validation.md`).

### 7. Stop-and-think warning-ack gate

Every producer tool (`calc_connector`, `charts`, `drawio_shapes`, `empty-space`, `finalize`) blocks its primary output whenever any warning fires - WARNING, CONSIDER, HINT, contrast finding, stem-length, spine-offset, everything. The caller must acknowledge each warning explicitly with `--ack-warning TOKEN=reason`. Tokens are deterministic `sha256(canonical_argv, warning_text)[:8]` so reruns reproduce them. One flag per warning, one terse reason per warning; `--ack-class NAME=reason` covers the warnings of one named class with one reason, and no flag acknowledges every warning at once. Forces a conscious per-finding decision instead of letting warnings scroll past unread.

Fixing the input is always preferred over acking. A stack of vague acks ("known issue", "see ticket") fails review - reasons must name a specific constraint ("card column locked", "T-junction middle, desired visual", "palette anchored on brand spec").

See `references/validation.md` for the full gate matrix and workflow.

## Use cases

**Build a branded marketplace banner.** Generate and approve a theme swatch first. Scaffold the 6-phase workflow grid, drop cards via `primitives rect`, connect them with `connector --mode l-chamfer`, validate with all five checkers before shipping.

```bash
/svg-infographics:theme
/svg-infographics:create
svg-infographics validate --svg banner.svg
```

**Annotate a dense diagram with callouts.** Build a plan JSON listing every callout (id, target, text, optional `leader: false` for leaderless group labels), then call `svg-infographics callouts` for a joint placement. Gate on the `overlaps` cross-collision audit before and after. No manual coordinate hunting.

```bash
svg-infographics overlaps --svg diagram.svg
svg-infographics callouts --svg diagram.svg --plan callouts.json
svg-infographics overlaps --svg diagram.svg
```

**Draw a Sankey flow.** Use `connector --mode manifold` with N sources and M sinks. The tool produces canonical merge/fork topology with cubic Bezier tangents controlled by `--tension`. Paste the returned path and arrowhead polygons directly into the SVG.

**Port a foreign SVG to your theme.** Run `css` to find inline fills that should become classes, `contrast` to check object-vs-background in both modes, `alignment` to catch eyeballed positions, then `/svg-infographics:fix <file> style` and `/svg-infographics:fix <file> layout` to repair automatically.

```bash
/svg-infographics:validate
/svg-infographics:fix <file> style
```

**Place a legend on a populated canvas.** Call `empty-space` and let it find the largest island that fits the legend bbox. Drop the legend group there. Same tool as callouts, used for any "where does X go" problem.

## Commands

| Command | What it does |
|---------|--------------|
| `/svg-infographics:create` | Create SVG infographic(s) following the full grid-first workflow. Dispatches the `svg-infographics` umbrella skill - in-session fork, or one background agent per graphic - so user keeps working |
| `/svg-infographics:theme` | Generate or update a theme swatch SVG for brand colour approval |
| `/svg-infographics:validate` | Run all validation checks on one or more files |
| `/svg-infographics:fix` | Fix issues in existing SVGs (layout / style / contrast / connectors / geometry / all). Argument-driven. Dispatches the `svg-infographics` umbrella skill |
| `/svg-infographics:beautify` | Additive decoration pass on existing SVGs across 8 dimensions - colour variation, shape flourishes, per-item icons, embroidery, abstract particles, bg texture, glow, and **shader effects** (frosted-glass, water-ripple, iridescent, chromatic-aberration, embossed-metal, light-leak, bokeh, lens-flare, holographic-foil, paper-grain). 4 intensity levels (low/medium/high/absurd). Questionnaire-driven (19 questions, 5 batches), geometry-guarded, local directive at `./svg-infographics-beautify.md`. Shader effects auto-emit a print-stripped `<file>+_print.svg` variant for Word delivery. See [`skills/svg-infographics/rules/shaders.md`](skills/svg-infographics/rules/shaders.md) for the 10 canonical filter recipes |
| `/svg-infographics:export-png` | Render SVG to PNG (light/dark/both) via Playwright |

## Skills

Seven skills, each auto-triggered on context. `create`, `fix`, `validate`, `beautify` and `export-png` carry the commands of the same name above and trigger on requests such as "create svg", "fix svg" or "validate svg". The other two:

| Skill | Triggers when |
|-------|---------------|
| `svg-infographics:svg-infographics` | Questions about the CLI tools and rules themselves - exact arrow or card coordinates, routing around a box, free space, icons, a BLOCKED or ack-warning message, an SVG for Word - and a builder that receives a finished brief. Fork context — invoked via commands or `Skill(skill="svg-infographics:svg-infographics")`. Holds design rules, tool palette, 6-phase workflow, validation gates |
| `svg-infographics:theme` | Defining colour palettes, generating swatches, working with brand themes |

## Agents

One plugin agent builds, fixes and validates, and both dispatch planes route to it. The umbrella skill forks onto it (`context: fork`, `agent: svg-infographics:svg-builder`), and `/svg-infographics:create` dispatches one per graphic for a deck built in parallel: `Agent(subagent_type: "svg-infographics:svg-builder", prompt: "Build EXACTLY ONE graphic: ...")`. It declares eight tools - Read, Write, Edit, Bash, Glob, Grep, TaskCreate, TaskUpdate - and no MCP server, so a fork loads the skill and the task rather than every tool schema the session holds. It reads `skills/svg-infographics/SKILL.md` itself, so a prompt carries only the task, the absolute output directory and the theme.

- [`agents/svg-builder.md`](agents/svg-builder.md) - the builder agent definition

## Tool inventory

Every subcommand is invoked as `svg-infographics <subcommand> [args]`. Run `--help` on any subcommand for flags.

| Subcommand | Kind | What it gives you |
|------------|------|-------------------|
| `overlaps` | validator | Rendered-ink overlaps and near-misses, spacing rhythm, font-size floors, callout cross-collisions audit |
| `contrast` | validator | WCAG 2.1 contrast for text and objects vs background in both light and dark mode |
| `alignment` | validator | Grid snapping, vertical rhythm, x-alignment, rect alignment, layout topology |
| `connectors` | validator | Connector quality: zero-length segments, edge-snap, missing chamfer, dangling endpoints |
| `css` | validator | CSS compliance: inline fills, forbidden colours, missing dark mode overrides |
| `collide` | validator | Pairwise connector collision detection with tolerance-aware intersection |
| `primitives` | calculator | Named anchors and paste-ready SVG for 21 primitive shape types (2D / 3D / decorative / speech + thought bubbles / curves + axes). Run `primitives` (bare), `--list`, or `--caveman` for the grouped catalogue |
| `connector` | calculator | Trimmed path and arrowhead polygons for 5 connector modes with auto edge-snap |
| `geom` | calculator | Sketch constraints: midpoint, perpendicular, tangent, intersections, offset, contains, rect-edge, curve-midpoint |
| `charts` | calculator | Pygal SVG charts with caller-provided palette and injected dark mode |
| `empty-space` | calculator | SVG-native free-region detection, returns boundary polygons for callout/legend/badge placement |
| `callouts` | calculator | Joint placement for a list of leader + leaderless callouts via greedy solver with pairwise constraints |
| `mesh` | calculator | CC0 mesh catalogue, 1,254 props from thebasemesh.com: BM25 search with fuzzy tokens, list, categories, fetch into `~/.cache/svg-infographics/meshes/`, path, index |
| `wireframe` | calculator | A catalogue slug or an OBJ file as an unstyled `<g class="wireframe">` fragment - `wire` (every edge, depth-faded) or `hidden` (back faces culled, painted far to near); yaw, pitch, roll, fov, fit |
| `text-to-path` | on request | Render text as SVG `<path>` glyph outlines via fontTools |

## Examples

60+ production SVG examples in [`examples/`](examples/) covering card grids, timelines, flowcharts, header banners, stats panels, architecture diagrams, delivery models, manifold flows, theme swatches, and creative organic layouts. Read `examples/INDEX.md` and the one example closest to the target image type before creating each new SVG.

## Documentation

- [`skills/svg-infographics/SKILL.md`](skills/svg-infographics/SKILL.md) - main design skill (fork context). Links to reference files below
- [`skills/svg-infographics/references/tools.md`](skills/svg-infographics/references/tools.md) - full tool palette tree with quick lookup
- [`skills/svg-infographics/references/standards.md`](skills/svg-infographics/references/standards.md) - index of the standards: `standards-core.md` (grid-first rules, CSS theme classes) and the rule cards in `rules/` (arrow construction, callout construction workflow and more)
- [`skills/svg-infographics/references/workflow.md`](skills/svg-infographics/references/workflow.md) - sequential 6-phase workflow with gate checks + per-image checklist
- [`skills/svg-infographics/references/validation.md`](skills/svg-infographics/references/validation.md) - validator usage, severity ladder, classification rules, browser visual testing
- [`skills/theme/SKILL.md`](skills/theme/SKILL.md) - theme swatch generation and brand palette management
