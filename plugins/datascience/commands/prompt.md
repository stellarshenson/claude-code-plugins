---
description: Use when a prompt, system prompt, agent definition, judge or classifier prompt or claude -p call is to be written or improved - it is sloppy, misses half of the problems, ignores its instructions, answers in a different form each time, breaks a parser, costs too much, or should reason step by step before it answers - or when the prompt inside a DSPy program should get better automatically against a metric and labelled examples (GEPA, MIPROv2).
allowed-tools: [Read, Write, Edit, Glob, Grep, Bash, AskUserQuestion]
argument-hint: "the prompt to write or improve, or the DSPy program to optimise"
---

# Prompt

Read this plugin's skill file `skills/prompt/SKILL.md` and follow it exactly. It owns the whole procedure; this command only routes into it.

Pass the remainder of this invocation through unchanged as the skill's arguments.
