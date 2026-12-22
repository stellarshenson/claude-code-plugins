# Beautify dimensions 1 to 7

Read the section of each dimension whose answer is not `off` / `none`. Dimension 8, shader effects: `rules/shaders.md` of the `svg-infographics` skill.

## 1. Colour variation

Be creative with colour per card / pillar / phase / tool-tile. Every repeating element gets its own hue variant on body + stroke + accent bar. Hue, saturation, lightness all in play. In-family only (teal → cyan/blue-teal OK, teal → green FORBIDDEN; amber → ochre/copper OK, amber → red FORBIDDEN). Rhythm, not coded categories.

Apply to BOTH fills AND strokes, as CSS rules on the ids of the cards with `@media (prefers-color-scheme: dark)` overrides:

```css
#card-1 { fill: #0e8a9c; stroke: #0e8a9c; }
#card-2 { fill: #0c7fa6; stroke: #0c7fa6; }
@media (prefers-color-scheme: dark) {
  #card-1 { fill: #4fc3d3; stroke: #4fc3d3; }
  #card-2 { fill: #58b7e0; stroke: #58b7e0; }
}
```

Push the hue harder: wide in-family hue range (up to ~25°), focal stronger than neighbours.

| Level | Character |
|-------|-----------|
| **low** | Per-card opacity + tiny hue shifts on accents |
| **medium** | Per-card body + stroke + accent-bar hue variants. Focal card a stronger variant |
| **high** | Multi-stop gradients, several variants per card, colour-coded groups within family |
| **absurd** | Iridescent overlays, every element its own shade |

## 2. Shape and creative elements

Visual hierarchy, depth cues, compositional interest. From **medium** up, a real object from the mesh catalogue can stand in whitespace as a ghosted illustration - `svg-infographics mesh search "<object>"` then `wireframe --model <slug> --style wire`, low opacity, inside `beautify-decorations`; a `--style hidden` object beside a focal card is a **high** move (`${CLAUDE_PLUGIN_ROOT}/skills/svg-infographics/rules/shapes.md`).

| Level | Character |
|-------|-----------|
| **low** | Gentle. Rounded corners, thin accent bars, slight size variation |
| **medium** | Layered. Card shadows for depth, decorative dividers, staggered elements |
| **high** | Bold. Overlapping edges, isometric hints, background plates, corner brackets |
| **absurd** | Experimental. Irregular polygons, translucent layers, perspective distortion |

## 3. Icons and symbols

Detailed multi-stroke iconic glyphs (Lucide / Feather style) reinforcing element meaning. NOT simple silhouettes - each icon should be a small but complete drawing with visible internal detail.

| Level | Character |
|-------|-----------|
| **low** | Few. Geometric icons in key headers, monochrome |
| **medium** | Contextual. Icons per section, mixed stroke weights and fill/outline |
| **high** | Comprehensive. Unique icon per card, accent-coloured, badge icons at junctions |
| **absurd** | Pervasive. Icon patterns as backgrounds, floating particles, inline glyphs on labels |

## 4. Decorative embroidery

Futuristic flourishes, tech-line accents, ornamental detail. Choose a domain theme from the embroidery gallery that matches SVG content.

**Styles** (questionnaire "Embroidery style"; `auto` picks by creative brief and SVG content). The sheets are `${CLAUDE_PLUGIN_ROOT}/examples/<sheet>.svg`:

- `tech` - gallery sheet `65_embroidery_basic_tier`: plain stroke glyphs for electronics, AI, science
- `sci-fi` - gallery sheet `66_embroidery_midtier_scifi`: intricate cyberpunk HUD and sci-fi abstract glyphs with glow and gradients
- `victorian` - gallery sheet `68_embroidery_victorian_flourishes`: calligraphic flourishes, scrolls, lace and filigree corners, laurel wreaths, tassels
- `gothic` - gallery sheet `69_embroidery_gothic_grimdark`: grimdark gothic motifs (winged skull, pointed arches, censer, chained tome, spiked corners, studded shield), no Warhammer 40k trademarks

**Organic circuitry**: faded circuit-trace paths that grow organically across the background - branching lines with node dots at intersections, like PCB traces or neural dendrites. Density scales with level.

| Level | Character |
|-------|-----------|
| **low** | Sparse. Corner marks on focal cards, dash accents. One or two faded organic circuit traces in background |
| **medium** | Textured. Tech-line fragments, angular bracket decorations, micro geometric patterns. Several organic circuit branches |
| **high** | Intricate. Pattern fills, alternating motifs, filigree corners. Organic circuitry network spanning background |
| **absurd** | Dense. Full textile overlays, woven backgrounds, themed border systems. Dense organic circuitry everywhere |

## 5. Abstract graphics

Non-representational shapes creating visual energy.

| Level | Character |
|-------|-----------|
| **low** | Minimal. Few accent particles in whitespace, one subtle background sweep |
| **medium** | Atmospheric. Scattered particles with varied opacity, background arcs, ring fragments |
| **high** | Energetic. Particle clouds, wave undulations, constellation lines, radial bursts |
| **absurd** | Dense. Particle fields, ribbon paths, voronoi outlines, orbital rings, fractal branching |

## 6. Background texture

Faded organic patterns behind content adding visual depth.

**Texture themes** (questionnaire "Bg texture"):
- Circuit / PCB traces - branching paths with node dots at intersections
- Neural / dendritic - organic branching like neurons or root systems
- Geographic / topographic - contour lines, map-like undulations
- Grid / technical - faded engineering grid, coordinate markers
- Organic / natural - flowing curves, leaf veins, water ripples
- Dot sea - a perspective field of dots (or hexagons) rolling to a hazy horizon, fading into the distance; `svg-infographics background --type dotsea` with `--waviness calm|moderate|rough`, `--fade-rate`, `--opacity`, `--connections` for a faint mesh (a grid for dots, hexagon outlines for hexagons; off by default), `--shape hex` for the honeycomb variant. Covers, hero banners, slide plates
- None - skip this dimension

| Level | Character |
|-------|-----------|
| **low** | One or two faded traces, very sparse |
| **medium** | Several branching paths, subtle network |
| **high** | Full background network, clearly visible texture |
| **absurd** | Dense texture covering entire background |

## 7. Glow effects

Luminous highlights via SVG filters. Apply selectively where it reinforces visual hierarchy. On an element of the original the filter goes on through a CSS rule on its id.

| Level | Character |
|-------|-----------|
| **low** | Restrained. Glow on one or two focal elements only |
| **medium** | Warm. Dual-tone glow on connectors and key borders, title halos |
| **high** | Dramatic. Multi-layer glow, connectors and accent bars, background radial glow |
| **absurd** | Full bloom. Everything glows, neon double-glow, light leak edges |
