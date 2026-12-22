---
description: Use when an existing data science or ML repo has to be reorganised, migrated or ported to the standard layout of the copier-data-science template, or a newer template release has to come into it - an inherited, hand-made or legacy repo, notebooks and data files mixed together, no Makefile, data/ or src/, a .copier-answers.yml, a copier update. For a project that does not exist yet use datascience:new-project.
allowed-tools: [Read, Write, Edit, Glob, Grep, Bash, AskUserQuestion, Skill]
argument-hint: "path to project root (default: current directory)"
---

# Fix Project Structure

Read this plugin's skill file `skills/fix-project/SKILL.md` and follow it exactly. It owns the whole procedure; this command only routes into it.

Pass the remainder of this invocation through unchanged as the skill's arguments.
