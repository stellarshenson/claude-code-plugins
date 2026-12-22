---
description: Use when a script or notebook the user names runs for a long time and shows nothing - "I never know whether it hangs", "show how far it is", "add a progress bar" - or when its tqdm or rich bar is broken, for example stops one short, prints a new line per step, freezes or disappears. For the choice between tqdm and rich and for the bar code itself use datascience:progressbars; for saving and restoring a long run use datascience:notebook-standards.
allowed-tools: [Read, Write, Edit, Glob, Grep, Bash, AskUserQuestion, Skill, TaskCreate, TaskUpdate]
argument-hint: "path to file to add progress bars to"
---

# Apply Progress Bars

Read this plugin's skill file `skills/apply-progressbar/SKILL.md` and follow it exactly. It owns the whole procedure; this command only routes into it.

Pass the remainder of this invocation through unchanged as the skill's arguments.
