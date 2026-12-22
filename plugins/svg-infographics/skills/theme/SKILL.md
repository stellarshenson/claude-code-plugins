---
name: theme
description: Use when SVG graphics need a colour palette or the palette has to change - brand colours, hex values or only a mood are given, no approved theme_swatch.svg exists yet, a colour is missing from the swatch, dark-mode values are missing, graphics are to be re-themed to another brand, or the user wants to see and sign off the colours first ("theme swatch", "colour palette", "brand colours"). For unreadable text in one finished SVG use svg-infographics:fix. Not for notebook or matplotlib colours.
---

# SVG Theme Management

Themes define the colour palette for all SVG infographics. Every project needs approved theme before deliverables.

## Task Tracking

**MANDATORY**: TaskCreate/TaskUpdate when generating themes. Tasks for gathering requirements, swatch generation, user approval, documentation.

## Theme Approval Workflow

1. **Ask user** for brand colours, hex values or mood, reference materials or existing brand guidelines, colour constraints
2. **Read** one reference swatch (table at the end) and `${CLAUDE_PLUGIN_ROOT}/skills/svg-infographics/references/standards-core.md` - CSS classes, dark mode, contrast rules
3. **Generate `theme_swatch.svg`** in the folder of the graphics it is for (`<output-dir>/theme_swatch.svg`), showing all colours in context:
   - Primary, secondary, tertiary text colours with sample text
   - Accent colours with sample strokes and fills
   - Card background fills at intended opacity
   - Icon stroke colour samples
   - Mini timeline or flowchart demonstrating palette
4. **Present to user** for approval before any deliverable SVGs: no graphic is started until the approval is there. Mark a colour that fails on the dark strip with "FAIL?"
5. **Rejected** → adjust based on feedback, regenerate, re-present
6. **Approved** → document the palette in project `CLAUDE.md` or `theme.md`

Only in a run of `/svg-infographics:create` for which the user chose headless → write the swatch, let the graphics use it, document nothing, and name the swatch as NOT APPROVED in the report. An owner who has not answered yet is not this case: the graphics wait.

### When to Skip

- Modifying existing SVGs with established palette
- User provided and confirmed hex codes
- Single quick SVG with clear direction

## Theme Structure

Numbered shade grades in four roles:

| Role | Grade | Purpose |
|------|-------|---------|
| **fg-1** | Most contrastive | Headings, primary labels, hero stats |
| **fg-2** | High contrast | Card titles, phase subtitles |
| **fg-3** | Medium contrast | Descriptions, sublabels |
| **fg-4** | Least contrastive | Metadata, tertiary text |
| **accent-1** | Primary | Strokes, icons, borders |
| **accent-2** | Secondary | Lighter strokes, later-phase |
| **bg-1** | Card fill | Accent-1 at fill-opacity 0.04-0.06 |
| **bg-2** | Track fill | Accent-1 at opacity 0.3 |

fg-4 MUST remain readable at 9-10px.

## Theme Definition Format

Both columns, every role. Text colours (fg-1 to fg-4) reach 4.5:1 on their background in both modes.

```
fg-1:       #103d82 | dark: #e3ecf8   (headings, primary labels)
fg-2:       #2a5f9e | dark: #b9cfea   (card titles, stat numbers)
fg-3:       #41709b | dark: #9bb8d6   (descriptions, sublabels)
fg-4:       #56749a | dark: #8aa5c4   (metadata, tertiary text)
accent-1:   #00a6ff | dark: #33b8ff   (primary strokes, icons, borders)
accent-2:   #66ccff | dark: #8ad9ff   (secondary strokes, later-phase)
bg-1:       accent-1 at fill-opacity 0.04-0.06
bg-2:       accent-1 at opacity 0.3
```

## Theme Swatch SVG

Three sections: palette reference (transparent bg), light background strip, dark background strip. Each strip demonstrates: card, stats, timeline, arrows, coverage bar.

### Swatch Requirements

- `=== COLOUR RULES ===` comment block documenting all hex values, dark mode mappings, accent usage guidance, hierarchy
- No hex values in label text - reference by name only
- Semantic colour labels use own colour as fill
- Demonstration strips may use inline fills intentionally

## Colour Naming and Swatch Completeness

**MANDATORY**: Every hex colour in any SVG MUST have a named entry in the theme swatch.

Named categories:
- **Foreground shades** (fg-1..fg-4): via CSS classes
- **Accent shades** (accent-1, accent-2): via CSS classes
- **Background fills** (bg-1, bg-2): semi-transparent tints
- **Semantic data colours**: domain-specific, inline fills OK
- **Annotation colours** (err-text, on-fill): via CSS classes

New colour procedure:
1. Add to swatch palette reference with chip and role name
2. Dark mode variant needed? Add CSS class
3. Document in project theme section

## Reference Swatches

In `${CLAUDE_PLUGIN_ROOT}/examples/`.

| File | Brand |
|------|-------|
| `theme_swatch_1_kolomolo.svg` | Kolomolo (deep blue/violet) |
| `theme_swatch_3_meridian.svg` | Meridian (blue palette) |
| `theme_swatch_5_optima_manufacturing.svg` | Optima Manufacturing (burgundy + gray) |
| `theme_swatch_6_stackrails.svg` | StackRails (emerald + hue-228 near-black; dark-only brand, light mode derived) |
<!-- improved 2026-12-20 | body 507→653w / 92→100L | quality 24/25 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 5/8 held-out | on haiku | via improve-skill -->
