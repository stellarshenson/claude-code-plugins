---
name: update-prompt
description: Use when an existing prompt, system instruction or agent definition has to be improved - improve this prompt, it is sloppy, it misses half of the problems, it ignores the instructions, make it reason step by step before it answers. To write a new prompt, or to find out which technique fits a symptom, use datascience:prompt-engineering.
allowed-tools: [Read, Write, Edit, Glob, Grep, Skill, AskUserQuestion]
---

# Update Prompt

**REQUIRED SUB-SKILL:** `datascience:prompt-engineering` - its table holds the seven techniques, the symptom each one is for, what the finished prompt must hold and the reference with the template. Read it before step 1.

## Step 1: ASK the user

Present the available techniques:

"Which prompt engineering technique should I apply?

1. **<technique>** - <what it does> (best for <symptom or situation>)
2. ... one line for each of the seven techniques of that table
8. **Stack multiple** - combine techniques

Which technique(s)? (number or name, can pick multiple)"

## Step 2: Read the reference

Read the reference document of every chosen technique.

## Step 3: Apply

Take the user's prompt/task and restructure it using the selected technique's template. Show the before and after.

If stacking: apply techniques in the order that the sub-skill gives.

## Step 4: Iterate

Ask: "Does this capture your intent? Adjust anything?"
<!-- improved 2026-12-20 | body 217→149w / 35→30L | quality 15/15 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 4/8 held-out | on haiku | via improve-skill -->
