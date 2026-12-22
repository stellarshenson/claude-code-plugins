---
name: beautify
description: Use when an existing SVG is correct but looks flat, plain, dead or boring and has to look richer without a change to its content - "give it some life", "make it look premium", "beautify this", glow, texture, icons, embroidery, grain, foil or shader effects on a finished graphic - or when a project holds svg-infographics-beautify.md. For defects such as overlaps, low contrast or misplaced arrows use svg-infographics:fix, for a new graphic svg-infographics:create.
allowed-tools: [Read, Write, Edit, Bash, Glob, Grep, Agent, AskUserQuestion, Skill, TaskCreate, TaskUpdate]
---

# Add Life

**First action of every run: a Read call on `./svg-infographics-beautify.md` (CURRENT project root).** The project keeps its own defaults in that file; a questionnaire with the shipped defaults is wrong for this project. The call and your message are one turn: call Read, get the result, then write the message. It needs no shell and no write access, and it also comes first when the user asks for nothing but a message.

## Toolchain gate (refuse only if the library is unavailable)

Before any `svg-infographics` command run:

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

Decoration pass on existing SVG. NOT a redesign - additive overlays, filters, fills. Positions, text, connectors stay unchanged. Order of work: steps 1 to 7 below.

**REQUIRED BACKGROUND**: svg-infographics:svg-infographics - its tools, CSS classes with dark mode, topology and grouping apply here. Palette and placement rules: `${CLAUDE_PLUGIN_ROOT}/skills/svg-infographics/references/standards-core.md`.

## HARD RULE (absolute, non-negotiable)

**UNDER NO CIRCUMSTANCES CHANGE GEOMETRY unless the user explicitly asks for it.** A change the user asks for ("widen the spine", "move the fork 20px east") is scoped to what they asked for, nothing else.

No existing `<path>`, `<line>`, `<rect>`, `<circle>`, `<polygon>`, `<text>`, `<g>` or connector may be moved, resized, rewritten, restructured, deleted or replaced with a "better" version. Below the style block every line of the original stays byte-for-byte identical.

| What you add | How |
|---|---|
| Something behind the cards (texture, particles, circuit traces, background plates) | `<g id="beautify-decorations">`, inserted directly BEFORE the first group that holds cards (`<g id="nodes">`) and after `<g id="background">`: what stands first in the file is painted behind |
| Something seen on a card (icon, corner mark, accent bar) | `<g id="beautify-icons">`, inserted directly after `<g id="content">`: behind the card its fill hides it |
| A sheet over everything (paper grain) | last child of the `<svg>` |
| A new look of an existing element (hue, glow, foil, colour fringe) | a CSS rule on its id in `<style>`: `#sec-1 { filter: url(#glow); }`. The element is drawn once - never a second copy of it as a carrier for the effect. No id on it → a selector by position (`#nodes > rect:nth-of-type(2)`) |

## Step 1: Read

| File | When |
|---|---|
| `./svg-infographics-beautify.md` | every run, first |
| each target SVG, completely | every run: the XML comment block gives intent and theme, the `<style>` the theme classes, the palette and the dark-mode overrides |
| `${CLAUDE_PLUGIN_ROOT}/skills/beautify/references/dimensions.md` | before you draw or write a generator command, also one that somebody else runs, when one of colour variation, shapes, icons, embroidery, abstract graphics, bg texture or glow is on: the section of each one that is on says what its level holds and names its commands and gallery sheets |
| `${CLAUDE_PLUGIN_ROOT}/skills/svg-infographics/rules/shaders.md`, completely | before you write a filter for a shader effect: foil, grain, colour fringe, frosted glass, ripple, iridescence, emboss, light leak, bokeh, lens flare |

The directive file is LOCAL to the user's project, NOT shipped with the plugin. It holds standing-directive overrides, the creative brief, the resolved pattern of the last run and the history. Missing → write this template:

```markdown
# svg-infographics-beautify directive (project-local)

## Standing directive overrides (optional; defaults in this skill)

(Leave empty to use shipped defaults; or list overrides here.)

## Creative brief (rewritten each run, free-text from user)

(empty)

## Resolved pattern (rewritten by this skill each run)

(empty)

## History (append-only)

(empty)
```

A builder whose prompt names this file and its files to decorate skips steps 2 and 3: the questions were asked once for the run.

## Step 2: Run the questionnaire (MANDATORY every run)

Do NOT shortcut, do NOT use previous runs' answers. Every run re-asks. This is the guard against silent drift.

```
Overrides in ./svg-infographics-beautify.md: <each one as it stands there, or "none", or "no such file">

0. Describe in your own words what this beautifying pass is about, the mood or theme you want, and anything else I should know.

Batch 1 - scope and intensity
- Target files: <paths or glob> (default: current article folder)
- Output suffix: + / _live / in-place (default: +)
- Intensity: low / medium / high / absurd (default: medium)
- Shader mode: off / subtle / moderate / wild (default: off)
Batch 2 - structure
- Colour variation: off / subtle / moderate / free (default: moderate)
- Shapes: off / subtle / moderate / bold (default: moderate)
- Icons mode: per-item / per-header / off (default: per-item)
- Icon library: lucide / feather / custom (default: lucide)
Batch 3 - decoration
- Embroidery: off / sparse / moderate / dense (default: moderate)
- Embroidery style: auto / tech / sci-fi / victorian / gothic (default: auto, the brief and the SVG content decide)
- Abstract graphics: off / sparse / moderate / rich (default: moderate)
- Bg texture: none / circuit / neural / topo / grid / organic / constellation / dotsea (default: match article domain)
Batch 4 - glow and validation
- Bg opacity cap: 0.05 / 0.08 / 0.10 (default: <the cap in the directive file, else 0.10>)
- Glow mode: off / focal-only / connectors+titles / everywhere (default: connectors+titles)
- Glow palette: cool / warm / dual (default: dual)
- Validation strictness: strict / strict-errors-only (default: strict-errors-only)
```

Before you send it:

- The first line is filled from the file. "Not read yet" is not an answer to it: make the Read call now, then write the message
- Every line keeps all its options next to its default, so the user can choose without asking back
- Each override also replaces the default on its own line (`Glow mode off` there → `default: off`)
- An answer the user already gave in this request is marked on its line (`Intensity: medium, as you said`). Still SHOW the full questionnaire so the user sees every decision being made

Sending it:

- With `AskUserQuestion`: question 0 alone and first as a plain message, then one call per batch (up to 4 questions per call)
- Without it: one message with question 0 and every line of batches 1 to 4, each with its options and its default as above, then wait for all answers

Reading the answers: "default" or empty = the default. "Skip" = that dimension is off for this run. Custom values are copied verbatim. Question 0 goes verbatim into **Creative brief**; empty → "no user brief provided; infer from SVG content". The brief picks domain-appropriate icons, bg textures, embroidery motifs, and breaks ties when the structured answers leave room.

Shader mode not `off` → ask the three questions of Batch 5 in `${CLAUDE_PLUGIN_ROOT}/skills/svg-infographics/rules/shaders.md` as well. Shader mode `off` → they are not asked. Off is the default because shader effects add file size and Word / LibreOffice drop SVG filters entirely.

## Step 3: Rewrite the Resolved pattern

After all answers are collected, rewrite the **Resolved pattern** section in `./svg-infographics-beautify.md` with the current run's concrete choices. Timestamp the update. This becomes the single source of truth that sub-agents will read.

## Step 4: Apply

Single file: apply the dimensions per the resolved pattern directly. One task per dimension.

Multiple files: dispatch one builder per file (or per 2 files) - see *Dispatch the builder* in `/svg-infographics:create` for both call shapes. Every builder's prompt starts with:

> Read `${CLAUDE_PLUGIN_ROOT}/skills/beautify/SKILL.md` and `./svg-infographics-beautify.md` first. Follow every standing directive and the resolved pattern.

Then list the specific file(s) and any per-file domain targeting (icon picks, texture theme) that vary between files.

From the two reference files of step 1, the part that every run needs:

- **Colour variation**: every repeating element (card, pillar, phase, tile) gets its own hue variant on body + stroke + accent bar, in light and in dark. Spread the hues evenly over the in-family range of up to ~25°, at least 8° between neighbours (three elements: start, start + 10°, start + 20°); a lighter or darker shade of the same hue is not a new hue
- **Shader effects**: paste the chosen recipe's `<defs>` block verbatim, the gradient of the recipe included. Yours to set: the filter region (the box of the target), the stop colours (in-family) and a value inside a range the recipe gives. Do NOT invent filter chains - noise-based effects need specific parameter ranges to look right
- **Print**: with `strip-on-export` there are two files: `<file>+.svg` with the filters for the web, `<file>+_print.svg` without them for Word

### Standing directives (apply unless overridden in the directive file)

1. **Output** to `+` variant or user-chosen suffix; the original file is untouched. SVG only, no PNG assets
2. **Colour in-family.** Teal → cyan/blue-teal OK; teal → green FORBIDDEN. Amber → ochre/copper OK; amber → red FORBIDDEN
3. **Background strokes: thick + ghost-transparent.** `stroke-width: 2.5-4` with `opacity: 0.04-0.06`. Atmospheric, not line-art. Reduce stroke width only if it would visibly overpower content at 3x render. The opacity never exceeds the answer to "Bg opacity cap", and no answer goes above 0.10
4. **Every new colour or gradient** is a CSS class or id rule with a `@media (prefers-color-scheme: dark)` override
5. **Placement validated.** Before placing ANY element, find the free regions and place only inside them; inside a specific card add `--container-id <card-id>`. The tool asks for an acknowledgement below a tolerance of 20, which is the value for callout leaders:
   ```bash
   svg-infographics empty-space --svg <file> --edges-only --tolerance 8 --min-area 100 \
     --ack-warning W-65bd160d='decoration, no leader line'
   ```
6. **Topology alignment.** Elements sharing a role across containers are aligned via `geom align`: icons in a row of cards share the same y, corner marks sit at the same relative position in each card
7. `<defs>` after `<style>` for filters, gradients, patterns. Filter regions tight (`filterUnits="userSpaceOnUse"`). Max 3 blur passes per chain
8. **Text stays legible.** Decoration interferes with contrast = reduce or remove
9. **Size budget.** Low < 15KB, medium < 50KB, high < 100KB, absurd unlimited

### Documentation comment (MANDATORY)

Append an `<!-- beautify -->` XML comment block inside the SVG (after the existing file description comment) documenting what was done, one line for each dimension that is on:

```xml
<!-- beautify: medium
  colour: card-1 teal #0e8a9c / dark #4fc3d3, card-2 cyan #0c7fa6 / dark #58b7e0 (every repeated element with its own pair)
  shapes: card shadows at 0.06 opacity, accent bars 3px
  icons: 6 contextual icons (grid, connector, palette, align, check, chart)
  embroidery: dot backgrounds 8px spacing, decorative end-caps on dividers
  abstract: 15 accent particles, 2 background arcs
  glow: cool accent-1 stdDev=3 on connectors, warm accent-2 stdDev=2 on focal cards
  shaders: frosted-glass on card bodies, paper-grain overlay alpha 0.05 (print variant emitted as `<file>+_print.svg`)
-->
```

This comment allows future agents to understand what decorations were applied, at what level, and whether to preserve or replace them during rework.

## Step 5: Verify

```bash
diff <original> <file> | grep '^<'                          # prints nothing: every line of the original is still there
svg-infographics validate <file> --baseline <original>      # 0 errors: no element missing, XML well-formed
svg-infographics overlaps --svg <file>                      # 0 container overflow (text escaping its parent = hard fail)
svg-infographics contrast --svg <file>                      # WCAG AA preserved
```

`validate --baseline` counts elements and does not see a moved one; `diff` does. A line of the original that is missing or changed: copy it back from the original into the output file. A decoration that causes a finding is repositioned or removed. Do NOT revert the whole pass; keep the valid decorations.

## Step 6: Log the run

Append a one-line history entry to the directive file's History section:

```
# <YYYY-MM-DD HH:MM> - <files> - <level> - <OK | FAIL: reason>
```

## Step 7: Report

Report to the user:
- Files produced (paths with + suffix or equivalent)
- Per-dimension summary (what was added)
- Validator results
- Final file sizes
<!-- improved 2026-12-20 | body 3837→2167w / 380→199L | quality 90/95 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 7/8 held-out | on haiku | via improve-skill -->
<!-- improved 2026-12-22 | body 3837→2207w / 380→199L | quality 95/95 assertions, old text 71/95, 1 grader, blind, uncalibrated, n=5/cell | trigger 7/8 held-out | on haiku | via improve-skill -->
