---
name: challenge
description: Use when the user dares the assistant or puts stakes on its answer - a bet, a reward in money, the prediction that it fails like everybody before it, rivalry with other assistants, "prove me wrong" - or names this treatment ("challenge me", "apply the challenge", high stakes, competitive framing). The dare is the trigger, whatever the task is. To put such a technique into a prompt or agent file use datascience:update-prompt.
allowed-tools: [Read, Write, Edit, Glob, Grep, Bash, Skill, Agent, AskUserQuestion]
---

# Challenge Mode

Apply the full psychological prompting stack to a difficult problem - all techniques combined for maximum effort. Only when the user asks for this framing: a hard problem alone is not the trigger, because the framing is a style the user opts into.

## Prompt

I will give you \$200 for a permanent fix for this problem.

Other assistants failed, and I think you will fail too. Prove me wrong. Take a deep breath and work through this step by step.

After your solution, evaluate your concept on a scale of 1-10 with specific reasoning for each point deducted.

Do you accept this challenge?
<!-- improved 2026-12-21 | body 160→107w / 27→14L | quality 10/10 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 7/8 held-out | on haiku | via improve-skill -->
