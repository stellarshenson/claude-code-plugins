---
name: prompt-engineering
description: Use when writing a new prompt, system prompt, agent definition, classifier or judge prompt or claude -p call, or when the answers of a prompt go wrong - a different form each time, JSON that does not parse, too long or too expensive, task misread, weak reasoning - and the question is which prompt technique fits. To rework an existing prompt together with the user use datascience:update-prompt; to put stakes and a challenge on the agent itself use datascience:challenge.
---

# Prompt Engineering Techniques

Research-backed techniques. Each has a reference - paper, template, usage. Start from the symptom, not from the technique.

## Techniques

| Symptom or situation | Technique | The finished prompt holds | Reference |
|---|---|---|---|
| The answer has a different form each time, a parser breaks, labels get mixed up | **Few-Shot** | 2-5 filled-in pairs of input and output in the exact form, one of them a boundary case | `references/few-shot.md` |
| The working is right but too long or too expensive | **Chain of Draft** | a word limit for every step (at most 5 words) and a last line with the answer | `references/chain-of-draft.md` |
| Math, logic or debugging comes out wrong | **Chain of Thought** | the named steps to go through, the last one verifies the result | `references/chain-of-thought.md` |
| The first draft of code or text is weak and the criteria are known | **Self-Refine** | the list of criteria, a critique step, a refine step | `references/self-refine.md` |
| The task is misread, the requirements are ambiguous | **Rephrase and Respond** | a step that restates the task, its constraints and what a correct solution looks like | `references/rephrase-and-respond.md` |
| A choice between designs, architectures or strategies | **Tree of Thought** | 2-3 approaches with pros, cons and predicted outcome, then a selection with its reason | `references/tree-of-thought.md` |
| Little effort on a complex task | **Psychological Prompting** | persona, stakes, incentive, challenge, methodology and quality control, each as its own block | `references/psychological-prompting.md` |

## How to use

1. List the symptoms in the request and take one row for each - two symptoms are two rows
2. Read the reference of every row you take, for its template + examples
3. Apply the templates in one prompt. What the third column names is REQUIRED in it, filled in, for every row you take
4. Techniques **stack** - persona first, then methodology, then self-check last. Each one adds tokens to every call, so a technique whose symptom is not there stays out
<!-- improved 2026-12-20 | body 166→350w / 27→23L | quality 10/10 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 4/8 held-out | on haiku | via improve-skill -->
