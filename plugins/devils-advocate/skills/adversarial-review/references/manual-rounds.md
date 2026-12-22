# The rounds protocol (manual fallback - only without the Workflow tool)

Execute `../workflows/adversarial-loop.js` stage by stage as the procedural checklist (its control flow is the round order, gates and exit conditions), holding every invariant yourself.

1. **Round 1 - find.** Spawn the reviewers (below), save each report as `<lens>.md`
2. **Triage.** Adjudicate before you fix (below). Confirm each finding against the code yourself - context-free reviewers raise false positives. Keep the real ones
3. **Fix** the confirmed findings: `reverts` first, then the plan, nothing else. Write the diff of each change to a file as you apply it and run the tests
4. **Round 2 - re-confirm.** SAME review, same bar, PINNED to the fixes and touched files - never a fresh sweep (unpinned Mode 2 samples different ground each round, so "new findings" means it looked elsewhere). The prompt lists each applied fix as site, summary and the path of its diff file, and nothing else is the attack surface. Two jobs, demand both in the prompt: reproduce each closed finding (a reviewer accepting the author's account cannot catch a fix wrong in a new way), and attack what the fix broke. Seed with fix-round shapes - partial conversion, borrowed defaults, sibling left behind, Nth weaker copy - and the question under them all: what did the old code fail at, and who silently relied on that failure? Full recipe: `regression-patterns.md`
5. **Stop on the first clean pass.** Routine = 2-3 rounds. Past 3, adjudicate before spawning another reviewer - round inflation is the symptom of oversized remedies. On a clean pass, ask the user whether to run one confirmation round, with the recommendation the skill's `SHIP` rule gives. Never flip a "survived review" criterion on the round that still had findings

## Spawn the reviewers

**Mode 1 - diff bug-hunt (no tools, inline diff).** Spawn `devils-advocate:adversarial-reviewer` with the diff pasted into the prompt, instructed to review only that. Tools-off is an instruction here - the agent still holds `Read`/`Grep`; to provably deny tools use `claude -p`. Template: `../examples/mode1-diff-prompt.txt`.

**Mode 2 - architecture & quality audit (tools on, whole-repo).** Spawn `devils-advocate:adversarial-reviewer` naming the lens - it carries `Read`/`Grep`/`Glob`/`Bash`, no turn cap. Template: `../examples/mode2-audit-prompt.txt`.

- **Tools on is the difference** - the reviewer greps the repo, reads call sites, judges the relationship; without tools it sees only what you paste
- **Tools are least-privilege, not a sandbox** - no `Write`/`Edit`, no MCP; `Bash` still writes, so critique-only stays the persona's rule
- **Scope by instruction, not diff** - name in-scope and excluded dirs (tests, vendored, generated)
- **The graph is data, never a command line** - a spelled-out invocation pins an API that moves, and the reviewer reads the tool's own help for its current surface
- **Dossier for discovery reviewers only** - `review-tools dossier <src dirs> --plugins <plugin docs> --graph tmp/graphify-out/graph.json --out /tmp/dossier.md` writes the inventory a discovery reviewer otherwise spends 40-60 turns rediscovering; paste under `DOSSIER:`. Never in a confirming round - its attack surface is the closure list and fix delta
- **Name the smell classes** - the template enumerates them and demands file:line evidence; only executable use is a violation, never a comment/docstring literal

**Perspective-diverse panel (high stakes)** - one distinct lens each, one spawn per lens in a single message, so they run concurrently; diversity catches what redundancy cannot. A finding is real when you confirm it, not by vote.

## Adjudicate before you fix

Findings are input to a decision, not a work order. Merge the reports first - `review-tools findings <lens>.md ... [--full]` merges VERDICT lines and severity bullets into one table keyed by `file:line`; `--full` keeps the original bullets. The verdict is a pure function of the severity mix - `DO-NOT-SHIP` iff any finding is CRITICAL or MAJOR, otherwise `SHIP` - and the tool flags a verdict line that disagrees.

Then spawn `devils-advocate:adjudicator`, labelled `adjudicate:r<round>`, with the merged table, the reports and the bar → one change plan: verified, grouped by root cause, smallest change per group, radius, what each could break, what is deferred. It plans, never edits.

- **It triages materiality first and rules reverts before refinements** - pass the bar so it can test materiality; the plan flags `newMechanism` and stays inside the per-round budget (default 3)
- **Common sense holds for every triage** - an edge case counts only when it can and will reasonably occur; the reviewer and adjudicator agent files state the rule, and a caller triaging a single lens by hand applies it too
- **Always for a panel** (three lenses reporting one defect is one item) **and past round 3** (the findings are usually the previous round's fixes; its `STOP` ruling is the honest outcome). Skip for a single lens with findings you can verify yourself
- **Pass what you know** - graph, blast radius, locked decisions, previous round's findings and fixes. Supplied context outranks its inference
- **You still own the final call** - triage what it left UNPROVEN and spot-check its confirmed and refuted calls
