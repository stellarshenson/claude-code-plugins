---
name: adversarial-review
description: Use when the user wants work attacked by a reviewer who had no part in writing it - an expert, outside or merciless look - on code, a change, risky logic (auth, money, deletion, migrations), tests, deployment, a UI, a spec, agent instructions, copy or a whole repo before a merge or release; also "red-team this", "break it". To score or rewrite a text for its toughest reader use devils-advocate:improve-artefact; for acc-crit or defects files project-management:review.
---

# Adversarial Review

Spawn a hostile reviewer with no attachment to the code - a second model catches what the author rationalises away. Two modes; run the one that fits the risk, or both:

- **Mode 1 - diff bug-hunt** - no tools, inline diff, one turn. Bugs, logic errors, security holes, broken edge cases in one change. Risky logic (auth, money, migrations, concurrency, deletion, permissions) → Mode 1, + Mode 2 if it touches structure
- **Mode 2 - architecture & quality audit** - tools on, whole-repo, many turns. Systemic rot a diff cannot show; the finding is usually a relationship across files. New config, env, labels, routes, components, cross-service boundaries → Mode 2

Pick the mode by where the defect lives, not by the adversary. Always multi-round: one pass is a smoke test, not a verdict. Not for trivial mechanical edits - spawn cost exceeds value.

## Toolchain gate (MANDATORY - before any `review-tools` call)

The `review-tools` commands ship in the library; run this first, every session, before the first of them. The upgrade always runs; a version mismatch blocks.

```bash
python3 -m pip install --user --upgrade stellars-claude-code-plugins 2>&1 | tail -1
LIB=$(python3 -c "import importlib.metadata as m;print(m.version('stellars-claude-code-plugins'))" 2>/dev/null) || { echo "FATAL: toolkit unavailable"; exit 1; }
PLUG=$(grep -m1 '"version"' "${CLAUDE_PLUGIN_ROOT}/.claude-plugin/plugin.json" 2>/dev/null | cut -d'"' -f4)
OLDER=$(printf '%s\n%s\n' "$LIB" "$PLUG" | sort -V | head -1)
[ -n "$PLUG" ] && [ "$LIB" != "$PLUG" ] && [ "$OLDER" = "$LIB" ] && { echo "STALE: library $LIB older than plugin $PLUG - refusing to run on an outdated CLI; re-run the upgrade"; exit 1; }
echo "toolkit $LIB"
```

**Run the CLI without touching the caller's project.** The gate above puts it on PATH, so the bare command name is the whole invocation. `uv run` instead resolves whatever project the working directory sits in and writes `uv.lock` and `.venv` into it, so if you reach for uv pass `--no-project` (`uv run --no-project <cli> ...`) - it skips project discovery, leaves the tree untouched and still finds the same PATH binary. `--no-sync` and `--frozen` are not substitutes; both still create `.venv`.

Both branches exit non-zero and neither is advisory: an absent library (`FATAL`) and a version mismatch (`STALE`). A mismatch means the CLI is not the one this file was written against, so its documented flags are unverified. Report the line and stop; do not work around it.

## Register the review as a task

`TaskCreate` before round 1, `TaskUpdate` through the loop - untracked, the re-confirm round silently never runs. One task per review, not per lens; the description carries adversary, mode, scope, round and findings location for a cold session. `completed` on a `SHIP` the user accepts.

## Workflow execution - the default multi-round path

Routing: with the dynamic Workflow capability, construct the workflow from the spec and pass it inline; without it, run the shipped `adversarial-loop.js` as the supplied protocol. The loop's nine invariants live in the script's control flow, never in your working memory - a hand-driven loop loses them to compaction. This skill and its command are the Workflow opt-in.

- **You have the Workflow tool** → read `references/loop-spec.md` before you write the script or its `args`. Then show the user, before the first spawn, the script's invariant map written out: nine lines, `INV-1` .. `INV-9`, each naming the site in your own script that carries that invariant. Script not written yet → name the planned sites.
- **You do not, or you start a reviewer by hand** → REQUIRED: read `references/manual-rounds.md` before you start an agent, write a prompt or lay out the next steps. Only that file says how the reports are merged and adjudicated, what a confirming prompt demands and how each mode is spawned
- **Findings from outside the panel** - pass rows from another review tool or the owner as `args.findings` on any invocation, each with the reviewer finding fields plus a free-text `source`; the reviewers never see them, and the spec's `findings` row states their path through the round

## What every reviewer is told

The reviewer must not inherit your context - one that read the author's reasoning reviews the case for the change, not the change. A subagent starts context-free; the leak channel is the prompt you write. These lines are the whole prompt, each one REQUIRED unless marked:

```
Adversary: <one lens>
TARGET: <what is under review, and where>
SCOPE: <in-scope and excluded dirs (tests, vendored, generated)>
BAR - PURPOSE: <what the product is for, for whom>
BAR - INPUTS: <the input universe - what a user actually feeds it>
BAR - PRIMARY PATH: <the use every CRITICAL/MAJOR must sit on>
LOCKED: <decisions the user has settled, or none>
GRAPH: <only when an index exists: what it is and where, never a command line>
CLOSURES: <only in a confirming round: each applied fix as site, summary, patch path>
```

Never your reasoning, what you ruled out, or what an earlier round concluded. The workflow takes the same parts as `args` (it has no field for locked decisions: state them in `scope`), and `review-tools prompt <args.json> --lens <name>` prints the prompt from that object.

- **The bar is yours to write** - in `args` an object with `purpose`, `inputs`, `primaryPath`; optional `guarantees`, `outOfScope`, `degrade`, and `heuristics` - name every statistical or heuristic component (regex tier, word list, threshold, classifier), because its miss on one input is a sample of a rate, not a finding. Confirm it with the user in one line before the first spawn. The script refuses a bar missing any of the three; out-of-bar findings cap at MINOR

## Adversaries - pluggable expert lenses

One self-contained persona prompt per expert in `adversaries/*.md`. The `lens:` frontmatter is authoritative; the table is the index.

| Adversary | Catches | Mode |
| --- | --- | --- |
| `architect` | architecture, consistency, config drift, SoC, over-engineering | 2 |
| `bug-hunter` | shell/installer/startup runtime bugs - quoting, `set -e`, restart asymmetry | 2 |
| `qa-engineer` | test strategy - risk-based coverage, can-each-test-fail, test slop | 2 |
| `ux-designer` | friction & intent, hierarchy, cognitive load, static text & tooltips, design-language reuse, motion comfort, accessibility, edge states | 2 |
| `tui` | Textual/Rich internals - chrome duplication, mis-wired widgets, key propagation | 2 |
| `data-scientist` | hypothesis formulation, refutation protocol, reproducibility, leakage, heuristic rules tuned on the inputs that test them | 2 |
| `methodologist` | scientific-method integrity - can the test fail, verdict ladder | 2 |
| `popular-science` | readability for a curious generalist - jargon, unsourced claims, buried lede, visuals | 1 |
| `devops` | containers & deploy - Dockerfile hygiene, secrets in layers, root runtime, env drift | 2 |
| `analyst` | specs & acceptance criteria - coverage gaps, unverifiable criteria, silos, spec-vs-code drift | 2 |
| `digital-marketer` | marketing copy - message, concreteness, calls to action, claim substantiation, channel mechanics, AI-sounding phrasing | 2 |
| `slop-hunter` | whole-tree dead weight - dead code, duplicated blocks, YAGNI, defensive guards, over-mocked tests, unrequested hunks, over-prose; AI-slop tells, fabrication & fake passes | 2 |
| `ai-engineer` | the instruction layer for any assistant - lock-in, pinned commands, drifted rules, unbounded loops, costly fan-out | 2 |

- **Caller named no adversary → ASK** - state the inferred target, list fitting candidates, recommend one, wait; skip only when one lens obviously fits. The wrong lens returns a fluent review of a risk the target does not have
- **Cap the panel at 3** unless the user asks for more - triage, not the spawn, is the bottleneck
- **The caller describes an expert the table does not ship** → `custom:<name>`, in addition to the standard lens: REQUIRED, read *A custom adversary at review time* in `references/authoring-an-adversary.md` before you write the args or the prompt
- Which lens owns an overlap, and how to add an expert to the roster: the same file

### Spawn path

One agent serves every adversary: `devils-advocate:adversarial-reviewer` loads the persona for the lens named in the prompt - one subagent per lens.

- **Never review with `general-purpose`** - no lens returns a fluent summary that reads like assurance
- **Label every spawn `<stage>:<lens>`** - `discover:bug-hunter`, `confirm:architect`. The label beside the transcript is the only thing that says which adversary spent which minutes and tokens
- **`claude -p` only for what a subagent cannot do** - genuinely deny tools (Mode 1), pin a model: read `references/spawn-mechanics.md` before you write that command
- **Two lenses degrade here** - `popular-science` wants no tools + a reference figure; `ux-designer` a rendered pixel. Route through `claude -p` when the visual bar decides the verdict

## Code graph - offer once at launch

A refreshed index passed as `args.graph` cuts reviewer turns (cost grows with turns squared) and lets the adjudicator group findings by cause and bound each change's radius. Before you run `graphify`, read `references/code-graph-instrument.md`.

- `tmp/graphify-out/graph.json` exists → `graphify update` (AST-only, free), use, no question
- No index → one `AskUserQuestion` before the discovery round: AST-only (default) / LLM-assisted (`graphify extract`, billed) / none; `graphify` absent → the same question also asks to install it (`uv tool install graphifyy`). Build the pick
- Refresh AST-only after each fix round, no question

## What each return asks of you

- **`PLAN`** - read `mechanisms` first and veto any that does not answer a material CRITICAL/MAJOR: the only entries that are yours to leave out. Apply in the main session every entry of `reverts`, then the plan - exact changes, smallest radius, nothing else; write the diff of each change to a file as you apply it; run the tests. Then re-invoke with the same args word for word (`scope` gains a lock only when the user settled one since) plus `args.state` from the return and one `args.appliedFixes` row per applied change, reverts included. The script refuses a row that lacks one of these four fields:

  ```json
  {"site": "src/queue.py:88", "summary": "reverted: <mechanism>", "files": ["src/queue.py"], "patch": "<path of this change's diff file>"}
  ```

  `summary` says what the change does; only a revert opens with `reverted:`.
- **Fixing without a plan** → that a finding is confirmed or safe to apply is no reason to apply it:
  - `(taste)` → declined, stays out of the diff
  - immaterial, or one input a heuristic misses → no edit, no special case
  - material → the smallest edit that removes the cause, not the reviewer's remedy; a new pass, helper, option or guard needs a measurement that the smaller edit fails
- **`SHIP`** - one clean round is enough. Ask the user once with `AskUserQuestion`: accept, or run one confirmation round. Recommend from the complexity of the campaign: accept after a short one (one or two rounds, a few local changes, no new mechanism or revert); a confirmation round after a long one (three or more rounds, changes across several files, a new mechanism or a revert) or on risky logic (auth, money, migrations, concurrency, deletion, permissions). A confirmation round re-invokes with `args.state` from the `SHIP` return and no `appliedFixes`: it attacks every closure, or repeats discovery when the review applied no change
- **`STOP`, `FANOUT_STOP`, `ROUND_CAP`** are user decision points, never a licence to loop again by hand. Every status returns round history, findings, closures, deferrals, refutations - relay them
- **`ADJUDICATOR_DIED`, `PANEL_DIED`** - the round produced no ruling; resume the run with `resumeFromRunId`, never read it as clean
- **A non-empty `research.queue` or `research.suggestions`, whatever the status** → read *Research during a review* in `references/research-brief.md` before you re-invoke; nothing is researched without the user's permission

Run the shipped script from its installed path, `${CLAUDE_PLUGIN_ROOT}/skills/adversarial-review/workflows/adversarial-loop.js`, on every invocation, never a copy kept from an earlier session: every return's `state.contract` must equal `LOOP_CONTRACT` in the installed file, and a return without one came from a stale copy.

## Never gate a Stop hook on "survived adversarial review"

A hostile reviewer on freshly written remedy code near-never returns clean, so a Stop hook or goal that opens only on a clean verdict is an unbounded loop. The gate reads the status of the latest round and nothing else:

- opens on `SHIP`, and on `STOP`, `FANOUT_STOP`, `ROUND_CAP` even with findings open and the user away: only the user settles them
- stays closed on `PLAN`, `ADJUDICATOR_DIED`, `PANEL_DIED` or no status

The user's acceptance of a `SHIP` and a confirmation round come after the stop, never in the gate.

## After the review

- For each dismissed finding, know why it is wrong (caller guards it, type forbids it, test covers it, env provides it)
- `DO-NOT-SHIP` on a confirmed CRITICAL or MAJOR blocks the ship; one driven by false positives or style nits does not - say which
- Record what the review caught and the fix (acc-crit log, journal)
- **Measure each round; report elapsed wall clock, agent minutes and tokens with its findings** - `review-tools cost <the round's run directory, or its transcripts> --by stage|lens|run`, after the invocation returns. The launch result names the directory (a workflow's own `workflows/wf_*` directory is one round; a hand-spawned round is its `agent-*.jsonl` files in the session's subagent transcript directory).
<!-- improved 2026-08-29 | body 2872→2196 w | via improve-skill -->
<!-- improved 2026-12-21 | body 3213→2199w / 156→136L | quality 184/185 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 4/8 held-out (fresh queries) | on haiku | via improve-skill -->
