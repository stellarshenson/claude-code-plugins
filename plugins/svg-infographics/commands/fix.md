---
description: Use when an existing SVG has something wrong that has to be repaired in the file - text runs out of its box or over a line, an arrow hits a card or ends in empty space, uneven spacing, text too pale or unreadable in dark mode, or a checker printed HARD or SOFT findings ("fix svg", "fix layout", "fix contrast", "fix connectors"). To only learn what is wrong use svg-infographics:validate, to make a correct graphic richer svg-infographics:beautify, for a new one svg-infographics:create.
allowed-tools: [Read, Write, Edit, Bash, Glob, Grep, Agent, AskUserQuestion, Skill, TaskCreate, TaskUpdate]
argument-hint: "SVG file path + optional intent (e.g. 'docs/fig.svg overlaps' or 'docs/*.svg style')"
---

# Fix SVG

Read this plugin's skill file `skills/fix/SKILL.md` and follow it exactly. It owns the whole procedure; this command only routes into it.

Pass the remainder of this invocation through unchanged as the skill's arguments.
