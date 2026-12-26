---
name: adversarial-review
description: Use when a data science result is in doubt and independent data science reviewers must attack it - a metric that looks too good, a suspected leak, the split or evaluation design, the verdicts of an experiments log, a model comparison, a notebook conclusion, a feature pipeline, the figures or the story about a model; "red-team the experiment", "before I trust the numbers". Outside data science use devils-advocate:adversarial-review; to tick a notebook against the rules use datascience:notebook.
allowed-tools: [Read, Write, Edit, Glob, Grep, Bash, Agent, Skill, TaskCreate, TaskUpdate]
---

# Adversarial Review

**REQUIRED SUB-SKILL:** invoke `devils-advocate:adversarial-review` first - it is the single source of truth for the two modes (diff bug-hunt vs whole-repo audit), the rounds protocol, the spawn mechanics, the gotchas, and every adversary persona beside it in `adversaries/<name>.md`. This skill is only the data-science entry point into it.

Requires the `devils-advocate` plugin installed - the skill and its adversaries live there.

## Choose the adversaries and the mode

- **No adversary named? ASK before spawning** - state the inferred target, list the fitting candidates with their lens, recommend one, wait. Wrong lens = fluent review of a risk the target lacks. Skip only when the prompt names it
- **Cap at 3** unless the user explicitly asks for more - your triage, not the spawn, is the bottleneck
- Pick by where the risk lives - the four that earn their keep in a data science project:
  - **data-scientist** → an experiments log, notebook, data-prep pipeline, or metric/eval design, before trusting a conclusion
  - **architect** → the project / pipeline architecture, config, repo structure
  - **popular-science** → the article, story, or README, before publishing for non-specialists
  - **ux-designer** → notebook visuals, figures, dashboards
  - each is also fully generalist - use it on any target that fits its lens. The skill's roster carries more (`bug-hunter`, `qa-engineer`, `methodologist`, `tui`, `devops`, `analyst`) - reach for them when the risk is there: `methodologist` on an experiment's verdict ladder, `qa-engineer` on the test suite, `analyst` on a spec or acceptance-criteria doc
- Pick the mode: Mode 1 (inline diff, no tools) for a specific change; Mode 2 (whole-repo, tools ON) for systemic rot

## Run the review

Every review has these five steps in this order, and so has any plan or list of steps you write for it. With the Workflow tool, the sub-skill's workflow runs steps 2 to 5; without it, run them by hand.

1. **`TaskCreate` the review** - one task per review, not per lens; untracked, the re-confirm round never runs. `TaskUpdate` it each round - `completed` on a clean round the user accepts
2. **Spawn the `devils-advocate:adversarial-reviewer` subagent** - one per lens; a panel goes in a single message so the lenses run concurrently and the user can watch each. The prompt is these five lines, for a process that knows nothing but what you typed; from round 2 on, add each applied fix as site, summary and path of its diff file:

   ```
   Adversary: <lens>, Mode <1 or 2>
   Target: <the file, directory or diff>
   Scope: <what to read, what is excluded>
   Bar: <purpose - what the target is for and for whom; inputs - what it is fed; primary path - the use that must not fail>
   Locked: <decisions the user called locked or settled, or "none">
   ```

   The reviewer stops on a prompt with no bar. Every other sentence about the change - why it was made this way, why it should hold, what another way would cost - is the thing under review and stays with you; a choice the user gave a reason for is not locked
3. **Adjudicate before fixing** - for a panel, or any round past 3, spawn `devils-advocate:adjudicator` with every lens's findings plus anything you know (a blast radius you already have, a locked decision, domain insight, the previous round's findings and the fixes since). It returns one change plan grouped by root cause, with each change's radius and what it could break. Skip only for a single lens with one or two findings you can verify yourself
4. Triage what the adjudicator left UNPROVEN and spot-check its confirmed and refuted calls - you still own the final call - then fix the real ones
5. **The round decides what comes next**:
   - it had findings → fix, then run another round. Never call the review clean on this round, and do not ask whether to run the next one
   - it had none → the review is clean. Ask the user whether to run one extra round, and recommend an answer from the complexity of the campaign

Drop to `claude -p` (the sub-skill's mechanics - `env -u CLAUDECODE`, `< /dev/null`, `--no-session-persistence`) only for what a subagent cannot do - genuinely deny tools in Mode 1, or pin a different model
<!-- improved 2026-12-21 | body 582→714w / 23→42L | quality 24/25 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 7/8 held-out | on haiku | via improve-skill -->
