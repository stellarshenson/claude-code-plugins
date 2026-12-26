---
description: Use when a data science result is in doubt and independent data science reviewers must attack it - a metric that looks too good, a suspected leak, the split or evaluation design, the verdicts of an experiments log, a model comparison, a notebook conclusion, a feature pipeline, the figures or the story about a model; "red-team the experiment", "before I trust the numbers". Outside data science use devils-advocate:adversarial-review; to tick a notebook against the rules use datascience:notebook.
allowed-tools: [Read, Write, Edit, Glob, Grep, Bash, Agent, TaskCreate, TaskUpdate, Skill]
argument-hint: "what to review, e.g. 'the E12 experiments log before I trust it' or 'the architecture of the pipeline' or 'the article for a generalist reader'"
---

# Adversarial Review

Read this plugin's skill file `skills/adversarial-review/SKILL.md` and follow it exactly. It owns the whole procedure; this command only routes into it.

Pass the remainder of this invocation through unchanged as the skill's arguments.
