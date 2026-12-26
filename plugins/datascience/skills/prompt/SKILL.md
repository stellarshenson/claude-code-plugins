---
name: prompt
description: Use when a prompt, system prompt, agent definition, judge or classifier prompt or claude -p call is to be written or improved - it is sloppy, misses half of the problems, ignores its instructions, answers in a different form each time, breaks a parser, costs too much, or should reason step by step before it answers - or when the prompt inside a DSPy program should get better automatically against a metric and labelled examples (GEPA, MIPROv2).
allowed-tools: [Read, Write, Edit, Glob, Grep, Bash, AskUserQuestion]
---

# Prompt

Decide first which kind of prompt it is. The kind sets the method.

| The prompt | Method |
|---|---|
| Text sent as it is: a one-time job, a system prompt, an agent file, a `claude -p` call | Write or improve it by hand, section "By hand" |
| Runs inside a program that has a metric and labelled examples (a DSPy module, or code that can become one) | Optimise it with DSPy, section "DSPy" |

A one-time job has no metric and no examples, so never propose DSPy for it.

## By hand

### Every prompt holds

These come from Anthropic's prompting best practices; `references/claude-practice.md` has the detail and the sources.

1. A role in one sentence
2. The task as a direct instruction with an action verb, and the reason behind each rule; Claude generalises from the reason
3. The input in its own XML-tagged block inside the prompt, apart from the instructions: documents, transcripts, tickets, code, data. Write the block itself with a placeholder where the input goes, for example `<transcripts><transcript id="I-01">...</transcript></transcripts>`, and refer to it from the instructions ("the transcripts in `<transcripts>`"). Long input (20,000 tokens or more) goes at the top and the question at the end
4. The output form, said as what to do; when a program reads the output, the exact form and filled-in examples of it
5. Plain wording: "CRITICAL: you MUST" makes current models over-apply a rule, so write "Use X when ..."

### Techniques by symptom

| Symptom or situation | Technique | The finished prompt holds | Reference |
|---|---|---|---|
| The answer has a different form each time, a parser breaks, labels get mixed up | **Few-Shot** | 3-5 filled-in pairs of input and output in the exact form, each in `<example>`, one a boundary case | `references/few-shot.md` |
| The working is right but too long or too expensive | **Chain of Draft** | a word limit for every step (at most 5 words) and a last line with the answer | `references/chain-of-draft.md` |
| Math, logic or debugging comes out wrong | **Chain of Thought** | reasoning before the answer, the answer in `<answer>`, a last step that verifies the result | `references/chain-of-thought.md` |
| The first draft of code or text is weak and the criteria are known | **Self-Refine** | the list of criteria, a critique step, a refine step | `references/self-refine.md` |
| The task is misread, the requirements are ambiguous | **Rephrase and Respond** | a step that restates the task, its constraints and what a correct solution looks like | `references/rephrase-and-respond.md` |
| A choice between designs, architectures or strategies | **Tree of Thought** | 2-3 approaches with pros, cons and predicted outcome, then a selection with its reason | `references/tree-of-thought.md` |
| Little effort on a complex task | **Psychological Prompting** | persona, stakes, incentive, challenge, methodology and quality control, each as its own block | `references/psychological-prompting.md` |

### Steps

1. An existing prompt to improve, no symptom named, and the user can answer: ask before you write. List the seven techniques of the table, one line each with its name, what it does and what it is best for. Say that the user can pick several and combine them. End the reply with this question: "Which technique or techniques should I apply? Give numbers or names; you can pick several." Write no new prompt in that reply; other questions go before the last one. After the answer, continue at step 3
2. A new prompt, or a prompt with named symptoms: list the symptoms and take one row for each - two symptoms are two rows
3. Read the reference of every row you take, for its template and examples
4. Write the prompt with "Every prompt holds" and the templates of the rows. What the third column names is required in it, filled in, for every row you take
5. Techniques stack: persona first, then methodology, then the self-check last. Each one adds tokens to every call, so a technique whose symptom is not there stays out
6. Show the old and the new prompt when you improved one, and ask whether it does what the user meant

## DSPy

Optimisation runs the program many times against a metric and rewrites the prompt; it needs the metric, labelled examples and money. Choose the optimiser:

| Situation | Optimiser |
|---|---|
| The metric can say in words why an output is wrong: reviewer notes, validator messages, test logs | `dspy.GEPA` |
| Agent, tool use, several modules | `dspy.GEPA` |
| The metric is only right or wrong (or a bare score), and the few-shot examples should be chosen too | `dspy.MIPROv2` |
| Very few labelled examples, a cheap first try | `dspy.BootstrapFewShot`, then one of the two |

A GEPA script (dspy 3.5.1) holds:

- A metric `metric(gold, pred, trace=None, pred_name=None, pred_trace=None)` that returns `dspy.Prediction(score=..., feedback=...)`, with the reason text of the data (the reviewer note, the validator message) in `feedback`; GEPA reads the feedback to rewrite the prompt
- `reflection_lm=` a strong model, larger than the task model
- Exactly one of `auto=`, `max_full_evals=` or `max_metric_calls=`; none or two fail an `assert` (`AssertionError`)
- `compile(program, trainset=..., valset=...)` with a separate `valset` from the labelled data: small but representative, so more candidates fit the budget. A third part stays out as the final test

A MIPROv2 script holds:

- `pip install "dspy[optuna]"`; without it MIPROv2 raises
- A metric `metric(gold, pred, trace=None)` that returns a bool or a number
- `auto="light"` (about 6 candidates and 10 trials on one module) for a first run or a small budget; `medium` and `heavy` only after `light`, when the money allows. With `auto=None`, both `num_candidates` and `num_trials` are required
- Few-shot examples on: keep `max_bootstrapped_demos` and `max_labeled_demos` above 0 (default 4), so the examples are optimised with the instructions; both 0 means instructions only
- No `requires_permission_to_run`: `True` raises `ValueError`, `False` only logs a deprecation warning

For both: one run can cost hundreds of dollars, so score the held-out test before and after, save with `optimized.save("....json")` and serve the saved file. Templates, argument lists and budget tables: `references/dspy.md`.
