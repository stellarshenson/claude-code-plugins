---
name: improve-artefact
description: Use when a proposal, letter, report or other document meant to persuade must hold up against its toughest reader - client, board, finance director, lawyer, jury - and the user asks for that reader's persona, provable facts, a residual-risk score, the top gaps or a rewrite; also for "devil's advocate", "devil's concerns", "scorecard", "pushback", devils_advocate.md or versions with a score in the file name. To hunt defects and change nothing, use adversarial-review
---

# Devil's Advocate - Improve an Artefact

Build the devil, score the artefact from its chair, correct it and score it again until the residual is acceptable. One call runs every step: where a step needs the user, ask, then go on from the answer.

**MANDATORY**: Use TaskCreate/TaskUpdate for setup, baseline score and each improvement cycle. Mark in_progress/completed.

## Where the run starts

The artefact is the file the user names; ask when none is named. The files beside it decide the first step: list and read them before your first message, then take the first row that fits. What is there stays and is not done again.

| Beside the artefact | Start |
|---|---|
| no `devils_advocate.md` | Read `references/setup.md`, then Step 1 |
| `devils_advocate.md`, and its title or scorecards name another artefact | Ask the user: use the same reader, replace the file, or give this artefact a folder of its own. Use and change nothing before the answer |
| persona, no `fact_repository.md` | Read `references/setup.md`, then Step 1, facts only |
| persona and facts, no scorecard | Step 2 |
| `<name>_v<NN>.md` with no score in its name | Step 3, Score: that version is INCOMPLETE |
| scorecard for this artefact | Step 3 |

When the user wants a score and no changes, the run ends with the scorecard.

## Files

Beside the artefact:

- `devils_advocate.md` - persona, concerns, every scorecard
- `fact_repository.md` - verified claims from sources and the user
- `<name>_v<NN>_<score>.md` - a version of the artefact with its scorecard at the end. `<score>` = total residual, rounded: `report_v01_89.md` -> `report_v02_34.md` -> `report_v03_12.md`

The first two are updated in place, never versioned: append, never overwrite. Original NOT modified.

## Step 1: Persona and facts

Read the artefact in full. This step writes the persona to `devils_advocate.md`, then the facts to `fact_repository.md`, both in the format that `references/setup.md` gives.

**MANDATORY**: Persona BEFORE concerns. The reader comes from a seed document or from the user. With neither, you MUST ask: your whole answer is the four-part message at the end of `references/setup.md`.

## Step 2: Baseline score

Read the artefact, `devils_advocate.md` and `fact_repository.md` in full.

### Two ways to score

ASK before you score, unless the user already chose:

1. **In-session** (default) - evaluate in conversation. See reasoning live, challenge scores
2. **Standalone** - construct prompt (persona + facts + target), run `claude -p --model sonnet`, parse scorecard. Faster, final scorecard only

Initial evaluations: in-session calibrates devil. Re-scoring: standalone faster.

### Concern catalogue

Write this before the scorecard, in `devils_advocate.md` above it: one full block per concern, in the form below. Fibonacci scale (1, 2, 3, 5, 8):

- **Likelihood** (1-8): chance persona raises it
- **Impact** (1-8): damage if unaddressed
- **Risk = Likelihood x Impact** (1-64)

**Risk adjustment**: review full set. Adjust where interactions amplify. Document: `Risk: N (adjusted from L x I = M, reason: ...)`.

```markdown
### N. "[Concern as the devil would phrase it]"

**Likelihood: N** | **Impact: N** | **Risk: N**

**Their take**: what devil thinks. Write as them.

**Reality**: factual counter. Reference fact_repository.md.

**Response**: how to address it.
```

**Categories** (persona-weighted):
- Accuracy gaps, trust signals, cognitive load, omissions
- Forward-looking, legal/contractual, professional responsibility

**No negative risk scores.** Strengths go in "Reality" and "Response".

### Scorecard

Score 0-100% per concern.

| Score | Devil's reaction |
|-------|-----------------|
| 95-100% | "I have no issue" |
| 80-94% | "Fine, but I noticed..." |
| 60-79% | "Doesn't fully answer" |
| 40-59% | "This is a problem" |
| 20-39% | "You're hiding something" |
| 0-19% | "Makes it worse" |

Append to `devils_advocate.md`, every part filled in:

```markdown
## Scorecard v01 ([document name] as-is)

| # | Concern | Risk | Score | Residual | Reasoning |
|---|---------|------|-------|----------|-----------|
| 1 | [name] | 25 | 85% | 3.75 | [specific text reference + quality assessment] |

**Document score**: [total residual] of [total absolute risk] (lower = better)

**Top gaps**: [top 5 residuals]

### Concern #N: [name] (residual: X)

**Option A**: [specific change]
- Expected effect: #N +15%, #12 -5%

**Option B**: [structural change]
- Expected effect: #N +20%

**Recommendation**: [which and why]
```

- **Residual** = `risk x (1 - score)`
- **Document score** = sum of residuals (minimise)
- **Reasoning MUST quote specific text**
- The block from `### Concern #N` on stands once for each top gap, with 2-4 options

### Version 01

Copy the original to `<name>_v01_<score>.md` with this at its end:

```markdown
---

## Document Scorecard (Devil's Advocate)

**Persona**: [devil role and key bias]
**Score**: [total residual risk] (lower = better, max [total absolute risk])

| # | Concern | Risk | Score | Residual | How addressed |
|---|---------|------|-------|----------|---------------|
| 1 | [name] | [risk] | [0-100%] | [residual] | [specific text] |
```

Tell user: "Baseline complete. Score: [N] out of [max]. Top gaps: [list]." Then go on with Step 3.

### Scoring principles

- **Aggression punishes.** Confrontational, accusatory, blame-shifting language drops tone scores even if facts improve. Tone registers before facts
- **Reader needs WHY.** Facts without reasons = devil fills blanks, usually badly
- **Transparency beats framing.** Hiding bad numbers costs more trust than showing with context
- **Quality over presence.** Weak addressing scores worse than no addressing. Half-answers signal awareness without competence
- **Never soften concerns.** Write as devil - harsh, direct, their voice
- **Never pre-judge priority.** Let math decide
- **Never remove concerns.** Mark resolved, keep in catalogue
- **Never score generously.** In doubt, score lower

## Step 3: Improvement cycle

### Decide

ASK at the start of every cycle, with this block word for word and all four choices in it. Skip it only when the user already chose for this cycle: a user who edited the text chose 4.

"Top concerns by residual risk:
[list top 5 from latest scorecard]

How to address them?
1. **Your suggestions** - tell me what to change
2. **Auto-apply** - I apply recommended options from scorecard
3. **Planning mode** - discuss each concern before changing
4. **You already edited** - skip to re-scoring (external edits)

Which? (or mix: 'auto for #1-3, discuss #4')"

### Apply

Choice 4: skip to Score. User's document IS current state.

1. Determine next version - scan existing `<name>_v*.md`
2. Copy current as `<name>_v<NN>.md` (no score suffix yet)
3. Apply the user's suggestions, the recommended options of the top gaps, or the changes agreed in planning
4. Track concerns each change targets, and the net effect across all concerns - some fixes break others: answering "why" may increase finger-pointing; adding evidence may increase verbosity; SOW quotes may increase defensive tone; brevity may drop supporting evidence; stronger language may improve facts but worsen tone

**One visual replaces three paragraphs.** SVG (via the `svg-infographics:svg-infographics` skill, which runs its own toolchain gate) = highest leverage for cognitive load: stacked bars for metric breakdowns, before/after for value, grid/field for composite metrics, classification distributions.

### Score

Re-read document in full. Re-score every concern 0-100% against current text, the way Step 2 scores. Then read each changed sentence as the devil and ask what it raises that the old text did not. Each concern found there gets a catalogue block and a numbered row like the others; a concern noted without a row is lost. A gap in text this cycle did not change does not replace this check. Append a new scorecard to `devils_advocate.md` and keep the previous ones. Every row, also an unchanged one, carries the old and the new percentage:

```markdown
## Scorecard v<NN> (<file name>)

| # | Concern | Risk | Score | Residual | Reasoning |
|---|---------|------|-------|----------|-----------|
| 1 | [name] | 40 | 90% | 4.0 | 70% -> 90% because "[specific text change]" |

**New concerns**: [the numbers of the rows added for concerns that the changed text raises, or "none: the changed text raises no new concern"]
```

For choice 4 the heading has `edited by the user` after the file name. `**Document score**` and `**Top gaps**` follow as in the first scorecard.

### Finalize

- **Choices 1-3**: put the document scorecard at the end of the new version, in place of the copied one. **RENAME** `<name>_v<NN>.md` -> `<name>_v<NN>_<score>.md`
- **Choice 4**: no new version, no rename. Update `devils_advocate.md` only

### Report, then stop or go on

Report: "Iteration complete. Score: [old] -> [new]. Top gaps: [list]."

Stop when one of these is true:

- Residual < 10% of total absolute risk: "Target reached."
- Top gaps all < 3.0: "All concerns adequately addressed."
- The new total is not below the previous total: "Stagnation - corrections creating new problems." Name the change that raised it and the version with the lowest total as the one to use. Write and plan no next version. A further round starts only when the user asks for it after reading this
- Corrections need scope changes beyond the document: name the scope change and hand it back
- User says stop

At the end report the trajectory (`v01_89 -> v02_28 -> v03_12`), the top remaining gaps, and what would close them.

Otherwise write the options for the top gaps under the new scorecard and end the report with the block from Decide: it starts the next cycle.
<!-- improved 2026-12-21 | body 1997→1481w / 403→215L | quality 192/195 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 4/8 held-out (fresh queries) | on haiku | via improve-skill -->
<!-- improved 2026-12-22 | body 1997→1548w / 403→215L | quality 195/195 assertions, without a skill 25/195, 1 grader, blind, uncalibrated, n=5/cell | trigger 4/8 held-out (fresh queries) | on haiku | via improve-skill -->
