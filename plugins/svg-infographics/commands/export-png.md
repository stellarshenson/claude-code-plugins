---
description: Use when a picture file has to be made from an existing SVG - somebody cannot open SVG, the PNG beside an SVG is out of date, a light and a dark version, a transparent or coloured ground or a given pixel width is wanted, for Word, a slide, a mail, a chat or a web page - also when the request says only picture, image or bitmap ("export to png", "convert svg to png", "rasterise"). Not for saving matplotlib figures of a notebook.
allowed-tools: [Read, Bash, Glob, Grep, Skill]
argument-hint: "SVG file or glob, e.g. 'docs/images/01-diagram.svg' or 'docs/images/*.svg'"
---

# Export SVG to PNG

Read this plugin's skill file `skills/export-png/SKILL.md` and follow it exactly. It owns the whole procedure; this command only routes into it.

Pass the remainder of this invocation through unchanged as the skill's arguments.
