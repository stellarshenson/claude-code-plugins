# DSPy prompt optimisation - GEPA and MIPROv2

Facts for `dspy 3.5.1` (`gepa 0.1.4`, `optuna` for MIPROv2). `src` means the installed package, files `dspy/teleprompt/gepa/gepa.py` and `dspy/teleprompt/mipro_optimizer_v2.py`. Check the version before you rely on an argument: `python -c "import dspy; print(dspy.__version__)"`.

## Which optimiser

Source: https://dspy.ai/current/diving-deeper/choosing-an-optimizer/

- Instruction optimisers (COPRO, GEPA, MIPROv2) help when the prompt wording is wrong
- GEPA wins on prompt-only optimisation with a strong reflection model and a metric that returns feedback text
- MIPROv2 is the choice when instructions and few-shot examples need tuning together; it treats the metric as a bare number
- Without feedback text in the metric, COPRO or MIPROv2 may do better than GEPA on the same budget
- Agent and tool-use tasks: GEPA. Just starting: BootstrapFewShot
- Tuning the examples tends to overfit, tuning the instructions tends to generalise; with a small or skewed evaluation set, lean towards instruction optimisation
- `auto` sets the budget inside one optimiser; it does not choose the optimiser
- GEPA paper: beats MIPROv2 by over 10% and GRPO by 6% on average with up to 35x fewer rollouts - https://arxiv.org/abs/2507.19457
- MIPRO paper: tunes the instructions and examples of every module of a multi-stage program without labels per module - https://arxiv.org/abs/2406.11695

## dspy.GEPA

It rewrites the instructions of every predictor by reflecting on execution traces and metric feedback, keeps a Pareto frontier of candidates and can merge them - https://dspy.ai/current/api/optimizers/GEPA/overview/

```python
dspy.GEPA(metric, *, auto=None, max_full_evals=None, max_metric_calls=None,
          reflection_minibatch_size=3, candidate_selection_strategy="pareto",
          reflection_lm=None, skip_perfect_score=True, add_format_failure_as_feedback=False,
          instruction_proposer=None, component_selector="round_robin",
          use_merge=True, max_merge_invocations=5, num_threads=None,
          failure_score=0.0, perfect_score=1.0, log_dir=None, track_stats=False,
          track_best_outputs=False, seed=0, gepa_kwargs=None)  # selection; src has more

gepa.compile(student, *, trainset, teacher=None, valset=None) -> Module
```

- Every argument after `metric` is keyword-only - src
- Exactly one of `auto`, `max_full_evals`, `max_metric_calls`, else an `assert` fails (`AssertionError`) - src
- `reflection_lm` (or a custom `instruction_proposer`) is required; use a strong model, larger than the task model; it is called a handful of times - src; https://dspy.ai/current/getting-started/gepa-optimization/
- `log_dir`: the same directory resumes the run from its last checkpoint - src
- `trainset` must not be empty; `teacher` must be `None` - src
- `trainset` feeds the reflection, `valset` tracks the Pareto scores; without `valset` the `trainset` is reused and overfits - src
- Keep as much data as possible in `trainset`; make `valset` the smallest sample that still represents the real inputs; keep a separate final test set. A `valset` above 35 examples logs a note to use a smaller one - https://dspy.ai/current/getting-started/gepa-optimization/; src

Metric:

```python
def metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
    # return a float, or dspy.Prediction(score=float, feedback=str)
```

- GEPA calls it per predictor with `pred_name` and its sub-trace; return feedback for that predictor when you have it, else feedback for the whole program - src
- No feedback → GEPA uses "This trajectory got a score of {score}." - src
- The score must be the same with and without `pred_name`; a difference warns - src
- Good feedback sources: reviewer notes, logs, unit tests, validators, an LLM judge; split the score by objective - https://dspy.ai/current/api/optimizers/GEPA/overview/

Cost:

- `auto` presets: `light` 6, `medium` 12, `heavy` 18 candidates; they become `max_metric_calls` (metric calls = program runs) - src

| auto | 1 predictor, valset 20 | 3 predictors, valset 50 |
|---|---|---|
| light | 460 | 1515 |
| medium | 790 | 2065 |
| heavy | 1175 | 2440 |

- `max_full_evals=k` means `k · (len(trainset) + len(valset))` metric calls - src
- A larger `valset` fits fewer candidates into a fixed budget; set `num_threads` against the provider's rate limit - https://dspy.ai/current/getting-started/gepa-optimization/
- `gepa_kwargs={"max_reflection_cost": ...}` is not supported and raises - src

Template:

```python
import dspy
dspy.configure(lm=dspy.LM("anthropic/claude-haiku-5-5"))
reflection_lm = dspy.LM("anthropic/claude-opus-5-6", max_tokens=32000)

classify = dspy.Predict("text -> label")

def metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
    ok = gold.label == pred.label
    feedback = "Correct." if ok else f"Expected '{gold.label}', got '{pred.label}'."
    return dspy.Prediction(score=float(ok), feedback=feedback)

data = [dspy.Example(text=t, label=l).with_inputs("text") for t, l in rows]
trainset, valset, testset = data[:200], data[200:240], data[240:]

gepa = dspy.GEPA(metric=metric, reflection_lm=reflection_lm, auto="light", num_threads=8)
optimized = gepa.compile(classify, trainset=trainset, valset=valset)
print(optimized.signature.instructions)
optimized.save("optimized.json")
```

## dspy.MIPROv2

It optimises the instruction of every predictor and its few-shot examples together; with both example limits at 0 it optimises instructions only - https://dspy.ai/current/api/optimizers/MIPROv2/

1. Bootstrap example candidates: run training examples through the program and keep the correct outputs
2. Propose instructions: `prompt_model` writes candidates from a summary of the data and the program, the examples and a random style tip
3. Search: Bayesian optimisation (Optuna) over instruction and example combinations for `num_trials`, on minibatches, with a full validation now and then

```python
dspy.MIPROv2(metric, prompt_model=None, task_model=None, teacher_settings=None,
             max_bootstrapped_demos=4, max_labeled_demos=4, auto="light",
             num_candidates=None, num_threads=None, max_errors=None, seed=9,
             init_temperature=1.0, verbose=False, track_stats=True, log_dir=None,
             metric_threshold=None)

mipro.compile(student, *, trainset, teacher=None, valset=None, num_trials=None,
              max_bootstrapped_demos=None, max_labeled_demos=None, seed=None,
              minibatch=True, minibatch_size=35, minibatch_full_eval_steps=5,
              program_aware_proposer=True, data_aware_proposer=True,
              view_data_batch_size=10, tip_aware_proposer=True,
              fewshot_aware_proposer=True, provide_traceback=None)
```

- Install `dspy[optuna]`; without it MIPROv2 raises - src
- `metric(gold, pred, trace=None)` returns a number or a bool - src
- `prompt_model` and `task_model` default to the LM of `dspy.configure(lm=...)` - src
- `auto` defaults to `"light"`; with `auto=None` both `num_candidates` and `num_trials` are required; setting either together with `auto` raises - src
- Do not pass `requires_permission_to_run`: `True` raises `ValueError`, `False` only logs a deprecation warning - src
- `minibatch_size` may not exceed the size of `valset` - src
- Without `valset`, MIPROv2 splits `trainset`: 80% (at most 1000) to validation, 20% to training - src
- `auto` caps `valset` at `light` 100, `medium` 300, `heavy` 1000 examples; minibatches run only when the capped `valset` has more than 50 - src

Cost - src:

- `auto` presets: `light` 6, `medium` 12, `heavy` 18 candidates
- `num_trials = max(2 · vars · log2(n), 1.5 · n)`, vars = predictors, doubled with examples; `light` on one predictor = 10 trials with examples, 9 without
- Task-model calls ≈ `minibatch_size · num_trials + len(valset) · (num_trials // minibatch_full_eval_steps + 1)`
- GEPA and MIPROv2 can spend hundreds of dollars on one run; compile once per program version and serve the saved file - https://dspy.ai/current/diving-deeper/choosing-an-optimizer/

Template:

```python
import dspy
task_lm = dspy.LM("anthropic/claude-haiku-5-5")
prompt_lm = dspy.LM("anthropic/claude-opus-5-6")
dspy.configure(lm=task_lm)

extract = dspy.ChainOfThought("text -> label")

def metric(gold, pred, trace=None):
    return gold.label == pred.label

data = [dspy.Example(text=t, label=l).with_inputs("text") for t, l in rows]
trainset, valset, testset = data[:60], data[60:120], data[120:]

mipro = dspy.MIPROv2(metric=metric, prompt_model=prompt_lm, task_model=task_lm,
                     auto="light", num_threads=8)  # examples on: default 4 and 4
optimized = mipro.compile(extract, trainset=trainset, valset=valset)
print(dspy.Evaluate(devset=testset, metric=metric)(optimized))
optimized.save("optimized.json")
```
