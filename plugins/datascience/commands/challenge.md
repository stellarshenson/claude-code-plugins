---
description: Use when the user dares the assistant or puts stakes on its answer - a bet, a reward in money, the prediction that it fails like everybody before it, rivalry with other assistants, "prove me wrong" - or names this treatment ("challenge me", "apply the challenge", high stakes, competitive framing). The dare is the trigger, whatever the task is. To put such a technique into a prompt or agent file use datascience:update-prompt.
allowed-tools: [Read, Write, Edit, Glob, Grep, Bash, Skill, Agent, AskUserQuestion]
argument-hint: "describe the problem that needs solving"
---

# Challenge Mode

Read this plugin's skill file `skills/challenge/SKILL.md` and follow it exactly. It owns the whole procedure; this command only routes into it.

Pass the remainder of this invocation through unchanged as the skill's arguments.
