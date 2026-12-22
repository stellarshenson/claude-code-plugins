"""Guardrails for the canonical adversarial-review workflow script.

The script IS the loop protocol - plugins/devils-advocate ships it so the
control flow (forced adjudication, computed verdict, pinned confirms, the
trajectory stop and round caps) is versioned code instead of orchestrator context. These tests
pin the gates so an edit cannot silently drop one.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import shutil
import subprocess

import pytest

SCRIPT = (
    Path(__file__).parent.parent
    / "plugins/devils-advocate/skills/adversarial-review/workflows/adversarial-loop.js"
)


def text() -> str:
    return SCRIPT.read_text(encoding="utf-8")


def agent(name: str) -> str:
    """ACC-REVIEW-62: the review method lives in the agent files; the script's
    prompts carry data only. Method guardrails assert against the agent file."""
    return (SCRIPT.parents[3] / "agents" / f"{name}.md").read_text(encoding="utf-8")


def test_script_exists_with_pure_literal_meta():
    t = text()
    assert t.startswith("export const meta = {")
    meta = t[: t.index("\n}") + 2]
    for banned in ("${", "Date.", "Math.random", "...'"):
        assert banned not in meta


def test_no_runtime_banned_calls():
    t = text()
    assert "Date.now(" not in t and "Math.random(" not in t and "new Date(" not in t
    assert not re.search(r":\s*string\b|:\s*number\b|interface ", t)  # plain JS, not TS


def test_mandatory_args_throw():
    assert re.search(r"args\.target.*args\.bar.*args\.lenses.*mandatory", text(), re.S)


def test_bar_must_name_purpose_inputs_and_primary_path():
    """DEF-ADVR-40: an output-only bar promotes every input in the world into
    scope. The script refuses a bar without purpose, inputs and primaryPath."""
    t = text()
    assert re.search(r"args\.bar\.purpose.*args\.bar\.inputs.*args\.bar\.primaryPath", t)
    assert "PURPOSE" in t and "INPUT UNIVERSE" in t and "PRIMARY PATH" in t


def test_materiality_before_severity():
    """DEF-ADVR-40: every finding answers who is harmed on the primary path;
    material=false is capped by the script at MINOR/outOfBar - scope, not
    blocking - and the adjudicator triages materiality before verifying."""
    t = text()
    assert "'material'" in t and "'materiality'" in t
    assert "material === false" in t and "capImmaterial" in t
    assert (
        "return capImmaterial(rows)" in t
    )  # the cap is wired into mergeFindings, not just defined
    assert "severity: 'MINOR', outOfBar: true" in t
    assert "caps material=false" in t  # the reviewer prompt names the script's cap
    adj = agent("adjudicator")
    assert "Materiality triage" in adj and "refute it as immaterial" in adj
    assert "Technical truth is not materiality" in adj or "technically true defect" in adj
    rev = agent("adversarial-reviewer")
    assert "Materiality before severity" in rev and "technically true defect" in rev
    assert "EDIT" in rev and "DEFER" in rev and "NEW MECHANISM" in rev


def test_common_sense_reaches_the_prompt_templates_and_the_skill():
    """ACC-REVIEW-276-SENSE-TEMPLATES: an exotic edge case is immaterial even
    when it reproduces. A claude -p reviewer built from a template never loads
    the agent file that owns the rule, so each template states it too."""
    skill = SCRIPT.parents[1]
    for template in ("mode1-diff-prompt.txt", "mode2-audit-prompt.txt"):
        prompt = (skill / "examples" / template).read_text(encoding="utf-8")
        assert "reasonably occur" in prompt and "material=false too" in prompt, template
    assert "Common sense holds for every triage" in (
        skill / "references/manual-rounds.md"
    ).read_text(encoding="utf-8")


def test_new_mechanism_flag_and_change_budget():
    """DEF-ADVR-41: every planned change says whether it adds review surface;
    the plan is budgeted and mechanisms are surfaced in the PLAN payload."""
    t = text()
    assert "'newMechanism'" in t and "newMechanism: { type: 'boolean'" in t
    assert "MAX_CHANGES" in t and "CHANGE BUDGET" in t
    assert "mechanisms," in t and "NEW MECHANISM" in t


def test_revert_before_refine():
    """DEF-ADVR-42: loop-introduced machinery is removed, not polished - the
    adjudication carries reverts, and PLAN / STOP / FANOUT_STOP hand them to
    the main session (every applied change when the adjudicator ruled none)."""
    t = text()
    assert "'reverts'" in t and "REVERT BEFORE REFINE" in t
    adj = agent("adjudicator")
    assert "Revert before refine" in adj and "REVERT CANDIDATE" in adj
    assert "contested semantics" in adj and "`reverted:`" in adj
    assert t.count("reverts: reverts.length ? reverts : closures") == 2  # STOP and FANOUT_STOP
    assert re.search(r"status: 'PLAN',\s+reverts,", t)


def test_confirm_round_filter_is_script_enforced():
    """DEF-ADVR-43: pinning was prompt-only on record and reviewers swept
    anyway; a confirming finding survives only if it names a failing closure
    or sits in the applied delta, and is not taste - dropped ones are logged."""
    t = text()
    assert "pinFilter" in t and t.count("pinFilter(mergeFindings(") == 1  # the one confirm panel
    assert "f.closure" in t and "inDelta(f)" in t and "!f.taste" in t
    assert "confirm filter:" in t and "confirm-filter" in t  # logged and in history
    assert "TURN BUDGET" in t and "DISCARDS" in t


def test_adjudicator_decides_blocking_not_a_severity_gate():
    t = text()
    assert "REPORTING ONLY" in t and "severityTally" in t  # severities never gate
    assert "blockingOf" not in t  # the old deterministic gate is gone
    assert "never a gate" in t
    assert "An empty change plan rules the round clean" in agent("adjudicator")
    assert "who alone decides what blocks" in agent("adversarial-reviewer")
    assert "adj.changes.length" in t  # empty plan rules the round clean
    assert "adjudicated clean" in t
    assert "prose verdict" in t.lower()  # reviewer verdicts never consumed


def test_adjudicator_continuity_threaded():
    """The adjudicator starts fresh every round - the script must thread its
    own prior record (rulings, refuted, deferred) into each prompt."""
    t = text()
    assert "priorRecord" in t and "PRIOR ADJUDICATIONS" in t
    assert "do not re-litigate" in t
    assert "rulings.push" in t


def test_gates_present():
    t = text()
    assert "'STOP'" in t and "FANOUT_STOP" in t and "ROUND_CAP" in t and "'PLAN'" in t
    # DEF-ADVR-74: two of the last three rounds the adjudicator judges spiralling, a window
    # not a streak; DEF-ADVR-50: the judgment gates, the ratio is evidence; DEF-ADVR-46: a
    # clean round ships before it can count
    assert "rulings.slice(-3)" in t and "spiralling.length >= 2" in t
    assert "spiralStreak" not in t
    assert "'trajectory', 'trajectoryReason'" in t  # required of every adjudication
    assert (
        "highFanoutStreak" not in t and "fanout > 0.5" not in t
    )  # no ratio gate or ratio log left
    assert (
        "r.trajectory === 'spiralling' && (r.changes > 0 || r.reverts > 0 || r.appliedDelta > 0)"
        in t
    )  # a spiralling round counts while it orders changes or reverts, or carries an applied delta
    assert "devils-advocate:adjudicator" in t and "devils-advocate:adversarial-reviewer" in t


def test_workflow_never_edits_the_tree():
    """The workflow reviews and adjudicates only: a non-empty plan EXITS with
    status PLAN for the main session to apply; the pinned confirm on the next
    invocation attacks exactly the applied delta - that is the regression
    protection, with no agent writing to the tree from inside the workflow."""
    t = text()
    assert "NEVER EDITS THE TREE" in t
    assert "FIX_SCHEMA" not in t and "'Fix'" not in t  # no fixer stage at all
    assert "Apply ONLY this plan in the main session" in t
    assert "args.state" in t and "appliedFixes" in t and "stateOut" in t  # cross-invocation state
    # the rule is stated ONCE, in the agent files both roles load via agentType
    assert "never modify any file" not in t, "the script restates a rule the agent files own"
    assert "Never modify a file in the repo under review" in agent("adjudicator")
    assert "never modify a file in the repo under review" in agent("adversarial-reviewer").lower()


def test_instrument_threaded_as_data_never_prescribed():
    """ACC-REVIEW-72. An instrument reaches the agents as data - what exists,
    where, what it answers - and the agent decides whether and how to use it,
    reading the tool's own help for its current surface. A command spelled out
    here pins an API that moves, and a hardcoded approach overfits to the
    problems it was written for and misclassifies the rest. So the pins are the
    threading and the outcome, never a vendor command string."""
    t = text()
    assert "args.graph" in t and "graphBlock" in t
    assert "${GRAPH}" in t  # the caller's own path reaches the prompt
    assert "INSTRUMENT AVAILABLE" in t and "as your method sees fit" in t
    assert t.count(".filter(Boolean)") >= 2  # optional block dropped cleanly from both prompts
    assert "blast radius" in agent("adversarial-reviewer")
    for name in ("adversarial-reviewer", "adjudicator"):
        body = agent(name)
        assert "whatever instrument answers fastest" in body
        assert "tmp/graphify-out/graph.json" not in body  # no hardcoded path
        assert "graphify " not in body  # no pinned command surface


def test_confirm_round_is_pinned():
    t = text()
    assert "CONFIRMING round, pinned" in t and "CLOSURES (all applied so far):" in t
    assert "NEWEST DELTA" in t
    assert "do not review code the changes did not touch" in t


def test_phase_labels_match_meta():
    t = text()
    titles = re.findall(r"title: '([^']+)'", t[: t.index("\n}") + 2])
    assert titles == ["Discover", "Adjudicate", "Confirm"]
    for title in titles:
        assert f"'{title}'" in t[t.index("\n}") + 2 :]


@pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")
def test_script_parses_as_workflow_body():
    """The runtime runs the body inside an async function (top-level return and
    await are legal); AsyncFunction reproduces that parse exactly."""
    body = text().replace("export const meta", "const meta", 1)
    check = (
        "const fs = require('fs');"
        "const body = fs.readFileSync(0, 'utf8');"
        "const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;"
        "new AsyncFunction('args','budget','agent','parallel','pipeline','phase','log','workflow', body);"
        "console.log('PARSE-OK');"
    )
    r = subprocess.run(
        ["node", "-e", check], input=body, capture_output=True, text=True, timeout=30
    )
    assert r.returncode == 0 and "PARSE-OK" in r.stdout, r.stderr


SPEC = (
    Path(__file__).parent.parent
    / "plugins/devils-advocate/skills/adversarial-review/references/loop-spec.md"
)


def test_spec_ships_in_the_plugin_with_the_full_contract():
    """The plugin owns the spec and ships it - constructing a workflow from it
    IS the dynamic execution path, so it must carry the whole contract."""
    t = SPEC.read_text(encoding="utf-8")
    assert "## Invariants" in t and "## Execution paths" in t
    for marker in (
        "No run without a bar",
        "adjudicator rules what blocks",
        "never edits the tree",
        "pinned",
        "`PLAN`",
        "FANOUT_STOP",
        "ROUND_CAP",
        "prior record",
        "Materiality before severity",
        "Revert before refine",
        "`reverts`",
        "newMechanism",
        "discarded before adjudication",
    ):
        assert marker in t, marker
    assert "docs/spec-adversarial-loop-execution" not in t  # old repo-only home is gone


PLUGIN = Path(__file__).parent.parent / "plugins/devils-advocate"


ROUTING = (
    "construct the workflow from the spec and pass it inline; "
    "without it, run the shipped `adversarial-loop.js` as the supplied protocol"
)


def test_routing_dynamic_constructs_from_spec_shipped_script_is_fallback():
    """ACC-REVIEW-61: one routing sentence on every surface read on its own
    (skill, command, README) plus a pointer to the spec; the spec alone carries
    the full contract and the incident record, so the `<select>` anecdote
    appears in no other plugin file."""
    skill = (PLUGIN / "skills/adversarial-review/SKILL.md").read_text(encoding="utf-8")
    command = (PLUGIN / "commands/adversarial-review.md").read_text(encoding="utf-8")
    readme = (PLUGIN / "README.md").read_text(encoding="utf-8")
    spec = SPEC.read_text(encoding="utf-8")
    for surface in (skill, command, readme):
        assert ROUTING in surface
        assert "references/loop-spec.md" in surface
    assert "**Dynamic (default)**" in spec
    assert "**Supplied (no dynamic capability - different harness)**" in spec
    # the worked example's meta names are its own - a constructed loop names
    # itself for its target - so pin the harness convention, not the string
    meta = text()[: text().index("\n}") + 2]
    name = re.search(r"name: '([^']+)'", meta).group(1)
    desc = re.search(r"description: '([^']+)'", meta).group(1)
    assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name), name  # kebab-case, lowercase
    assert desc[0].islower(), desc[:40]  # no sentence case in a meta description
    offenders = [
        str(p.relative_to(PLUGIN))
        for p in PLUGIN.rglob("*")
        if p.is_file() and p != SPEC and "<select>" in p.read_text(encoding="utf-8")
    ]
    assert not offenders, offenders


def test_hand_spawn_paths_carry_the_bar_and_closure_slots():
    """DEF-ADVR-68: a reviewer spawned outside the script gets the same context.

    The script prints the bar into every prompt and, in a confirming round,
    the closure list with patch paths; the hand paths (both example templates,
    the command's fallback step and a freehand prompt) carried none of it, so a
    hand-spawned reviewer rated every technically true defect against every
    input in the world. Both templates carry the slots, step 2 names them, and
    the agent file stops without a bar so the freehand path is covered too.
    """
    examples = PLUGIN / "skills/adversarial-review/examples"
    for name in ("mode1-diff-prompt.txt", "mode2-audit-prompt.txt"):
        body = (examples / name).read_text(encoding="utf-8")
        for slot in (
            "PURPOSE (",
            "INPUT UNIVERSE (",
            "PRIMARY PATH (",
            "CLOSURES (all applied so far):",
        ):
            assert slot in body, f"{name} lacks the {slot!r} slot"
        assert "MATERIALITY" in body, f"{name} asks for no materiality line"
    assert "CODE GRAPH:" in (examples / "mode2-audit-prompt.txt").read_text(encoding="utf-8")
    command = (PLUGIN / "commands/adversarial-review.md").read_text(encoding="utf-8")
    step2 = next(line for line in command.splitlines() if line.startswith("2. "))
    for word in ("the bar", "code graph", "closure list"):
        assert word in step2, f"step 2 does not name {word!r}"
    reviewer = agent("adversarial-reviewer")
    assert "nothing to rate materiality against" in reviewer
    assert "calls the round confirming and lists no closures" in reviewer


def test_every_spawn_is_labelled_stage_and_lens():
    """ACC-REVIEW-152: the label is what makes a finished round measurable.

    The harness records each spawn's label beside its transcript, and every
    lens runs the same agent, so the label is the only thing that says which
    adversary spent which minutes and tokens. The script labels its panel
    `<stage>:<lens>` and its adjudicator by round; the hand paths and a
    constructed loop are held to the same shape, because a renamed label
    turns the ledger back into a heap of agent ids.
    """
    t = text()
    assert "label: `${phase.toLowerCase()}:${lens}`" in t
    assert "label: `adjudicate:r${round}`" in t
    for name, path in (
        ("skill", PLUGIN / "skills/adversarial-review/SKILL.md"),
        ("command", PLUGIN / "commands/adversarial-review.md"),
        ("spec", SPEC),
    ):
        assert "<stage>:<lens>" in path.read_text(encoding="utf-8"), (
            f"the {name} does not state the label shape"
        )


def test_the_invariant_check_produces_an_artifact():
    """DEF-ADVR-48: a constructed loop emits an invariant map before it runs.

    The check used to be `check the script against the invariant list`, which
    leaves nothing behind - a model can skip it and nobody, itself included,
    can tell afterwards. The shipped script carries tests, so the unobservable
    check made the fallback route the one that felt provably safe, and a
    capable session took it. The map is the artifact that makes constructing
    as checkable as copying."""
    skill = (PLUGIN / "skills/adversarial-review/SKILL.md").read_text(encoding="utf-8")
    command = (PLUGIN / "commands/adversarial-review.md").read_text(encoding="utf-8")
    spec = SPEC.read_text(encoding="utf-8")
    marker = "`INV-1` .. `INV-9`"
    for name, surface in (("skill", skill), ("command", command), ("spec", spec)):
        assert marker in surface, name
    assert "## The invariant map - required before a constructed loop runs" in spec
    assert "emits the invariant map above, passes it inline, and runs it" in spec
    assert "before the first spawn" in skill
    # the exact unobservable phrasings this defect removed - a revert fails here
    assert "verifies it against the invariant list" not in spec
    assert "check the script against the spec's invariant list one by one" not in skill
    assert "check the constructed script against its invariant list" not in command


def _return_block(status: str) -> str:
    """The full `return { ... }` object literal that carries a given status.

    Walks back from the status token to its `return {` and forward with brace
    matching, so the assertion reads the real object rather than a line window.
    """
    body = text()
    # anchor on the STATUS FIELD - the bare token also appears in a schema enum
    idx = body.index(f"status: '{status}'")
    start = body.rindex("return {", 0, idx)
    depth, i = 0, start + len("return ")
    while i < len(body):
        if body[i] == "{":
            depth += 1
        elif body[i] == "}":
            depth -= 1
            if depth == 0:
                return body[start : i + 1]
        i += 1
    raise AssertionError(f"unbalanced return block for {status}")


def test_full_history_on_every_return():
    """Invariant 7: a killed loop still reports what it knew.

    This test is filed late and its absence was recorded as present, which is
    how invariant 7 went unguarded while the record said otherwise. Writing it
    found the gap it was supposed to have closed: `closures` was missing from
    four of five returns, and ADJUDICATOR_DIED - the killed-loop case the
    invariant names - carried neither `deferred` nor `refuted`. `research` joined
    the invariant with LOOP_CONTRACT 2 (loop-spec invariant 7).
    """
    for status in ("ADJUDICATOR_DIED", "STOP", "FANOUT_STOP", "PLAN", "ROUND_CAP"):
        block = _return_block(status)
        for key in ("history", "closures", "deferred", "refuted", "research", "state"):
            assert re.search(rf"\b{key}[,:]", block), f"{status} return drops `{key}`"
    # the terminal return is SHIP
    final = text()[text().rindex("\nreturn {") :]
    for key in ("history", "closures", "deferred", "refuted", "research", "state"):
        assert re.search(rf"\b{key}[,:]", final), f"the SHIP return drops `{key}`"


def test_the_invariants_are_stated_once():
    """ACC-REVIEW-61: the nine invariants live in the spec, nowhere else.

    A verifier proved this unenforced by pasting all nine invariants verbatim
    into the plugin README with the whole suite still green. Pointers are the
    contract; a second copy is the defect. Matching is on the invariant TEXT,
    so a paraphrase that reproduces the list still trips it.
    """
    spec = SPEC.read_text(encoding="utf-8")
    # the distinguishing clause of each invariant, taken from the spec itself
    marks = re.findall(r"^\d+\.\s+([^-\[\n]{20,60})", spec, re.M)
    assert len(marks) >= 8, f"only found {len(marks)} invariant openings in the spec"
    offenders = []
    for path in PLUGIN.rglob("*"):
        if not path.is_file() or path == SPEC or path.suffix not in (".md", ".js", ".txt"):
            continue
        body = path.read_text(encoding="utf-8")
        hits = [m.strip() for m in marks if m.strip() in body]
        if len(hits) >= 3:
            offenders.append(f"{path.relative_to(PLUGIN)} restates {len(hits)} invariants")
    assert not offenders, (
        "the invariant list is stated somewhere other than the spec - state it once "
        f"and point at it: {offenders}"
    )


def test_method_is_not_stated_in_both_the_script_and_an_agent_file():
    """ACC-REVIEW-62: method in the agent file, data in the script prompt.

    A verifier proved this unenforced by inserting eight lines of the
    adjudicator's method into the script's adjudicator prompt with the whole
    suite still green. Each phrase below is a rule an agent file owns; finding
    it in the script means the rule is stated twice and the two will drift.
    """
    body = text()
    owned = {
        "adjudicator": (
            "Materiality triage",
            "Revert before refine",
            "REVERT CANDIDATE",
            "contested semantics",
            "Technical truth is not materiality",
            "Common sense",
            "judge the final product with the report",
            "Rule on the whole stack",
            "Test this round's findings together with the prior record",
        ),
        "adversarial-reviewer": (
            "Materiality before severity",
            "who alone decides what blocks",
            "Common sense",
            "Challenge each finding before you report it",
            "a symptom is never reported beside its cause",
        ),
    }
    offenders = []
    for name, phrases in owned.items():
        agent_file = agent(name)
        for phrase in phrases:
            assert phrase in agent_file, f"{name}.md no longer owns '{phrase}'"
            if phrase in body:
                offenders.append(f"'{phrase}' is in the script AND {name}.md")
    assert not offenders, offenders


def test_a_dead_panel_is_never_a_clean_round():
    """DEF-ADVR-47. A null agent return means the reviewer DIED, not that it
    reviewed and found nothing. Observed live: an agentType that did not
    resolve killed all three lenses, and the run exited SHIP in 82ms having
    reviewed nothing. The clean path is reachable only through adjudication
    (invariant 2); a panel that never returned must reach neither.
    """
    t = text()
    assert "panelDied" in t, "no dead-panel detection at all"
    assert "PANEL_DIED" in t, "a dead panel has no distinct terminal status"
    # every panel call goes through the checked wrapper, never the raw one
    raw_calls = re.findall(r"await runPanel\(", t)
    assert len(raw_calls) == 1, (
        f"{len(raw_calls)} raw runPanel calls - every panel must route through "
        "runPanelChecked so a dead panel cannot reach the clean path"
    )
    # the death check sits between the panel and the clean/adjudicate branch
    assert t.index("if (panelDeath)") < t.index("const adj = await agent("), (
        "the panel's death is checked after adjudication begins - too late"
    )
    died = _return_block("PANEL_DIED")
    for key in ("history", "closures", "deferred", "refuted", "research", "state"):
        assert re.search(rf"\b{key}[,:]", died), f"PANEL_DIED drops `{key}` (invariant 7)"


def test_confirm_reads_the_applied_patch_not_the_whole_delta():
    """DEF-ADVR-63. Lab-mounts forensics 2026-09-06: 53% of confirming-round
    tool output was diff against the base commit. The prompt repeated the
    target's reading instructions and carried no diff of the applied change, so
    every reviewer read the whole uncommitted delta again. A re-invocation now
    names files and a patch per fix, and the confirm prompt reads those."""
    t = text()
    assert "!f.patch" in t and "!f.files.length" in t  # refused without them
    assert "orientation only; do not re-read it" in t
    assert "Never re-read the whole delta" in t and "patch: ${c.patch}" in t


def test_a_ruled_finding_stays_ruled_while_its_site_is_unchanged():
    """DEF-ADVR-64. 34 of 80 confirming-round findings repeated an earlier one,
    and each went back to the adjudicator. The settled record keeps the site of
    every finding ruled without a change; its filter runs after pinFilter."""
    t = text()
    assert "settledFilter(addRows(pinFilter(mergeFindings(" in t
    assert "touchedSince" in t and "settled-filter" in t


def test_a_clean_round_ships():
    """DEF-ADVR-65. Round 6 of the lab-mounts review re-ran every lens on a tree
    nothing had changed since round 5: 20% of the campaign's cache reads for no
    change. One panel per invocation, and a clean round returns SHIP."""
    t = text()
    assert "CLEAN_REQUIRED" not in t and "cleanStreak" not in t and "while (true)" not in t
    assert t.count("await runPanelChecked(") == 2  # discovery or confirm, never both
    assert "S && round >= MAX_ROUNDS" in t  # the cap is checked before a panel spawns


def test_state_carries_the_loop_contract():
    """DEF-ADVR-66. A copy of the 1.7.8 script ran a whole review against
    plugin 1.8.2 and nothing said so. The state names the contract it was
    written under, and a state from another contract is refused. Change the
    state keys pinned here only together with LOOP_CONTRACT."""
    t = text()
    contract = int(re.search(r"const LOOP_CONTRACT = (\d+)", t).group(1))
    block = t[t.index("const stateOut = () => ({") :]
    keys = re.findall(r"^\s+(\w+)[,:]", block[: block.index("})")], re.M)
    assert (contract, keys) == (
        6,
        [
            "contract",
            "round",
            "history",
            "deferred",
            "refuted",
            "rulings",
            "closures",
            "settled",
            "research",
        ],
    )
    assert "args.state.contract !== LOOP_CONTRACT" in t


BAR = {"purpose": "p", "inputs": "i", "primaryPath": "pp"}

DRIVER = r"""
const fs = require('fs')
const body = fs.readFileSync(process.argv[2], 'utf8').replace('export const meta', 'const meta')
const scenario = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'))
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor
const run = new AsyncFunction('args', 'budget', 'agent', 'parallel', 'pipeline', 'phase', 'log', 'workflow', body)
const logs = []
const prompts = []
const labels = []
const agent = async (prompt, opts) => {
  prompts.push(prompt)
  labels.push(opts.label)
  return scenario.replies[opts.label.split(':')[0]].shift()
}
const parallel = (thunks) => Promise.all(thunks.map((thunk) => thunk()))
run(scenario.args, null, agent, parallel, null, () => {}, (line) => logs.push(line), null).then(
  (result) => console.log(JSON.stringify({ result, logs, prompts, labels })),
  (error) => console.log(JSON.stringify({ error: error.message, logs, prompts, labels }))
)
"""


def _finding(title: str, file: str, line: int) -> dict:
    return {
        "severity": "MINOR",
        "title": title,
        "file": file,
        "line": line,
        "evidence": "e",
        "material": True,
        "materiality": "m",
        "selfChallenge": "c",
        "remedy": "r",
    }


def _ruling(*answers: str) -> dict:
    changes = [
        {
            "answers": [a],
            "site": a,
            "change": "edit",
            "radius": "one file",
            "newMechanism": False,
            "layers": [],
            "evidence": "e",
        }
        for a in answers
    ]
    return {
        "ruling": "PROCEED",
        "changes": changes,
        "reverts": [],
        "fixVerdicts": [],
        "deferred": [],
        "refuted": [],
        "fanoutTraced": 0,
        "fanoutTotal": 1,
        "trajectory": "converging",
        "trajectoryReason": "shrinking",
        "withoutFix": [],
        "centralCauses": [],
    }


def _invoke(tmp_path: Path, args: dict, replies: dict) -> dict:
    """One workflow invocation with stub agents: each label prefix (discover,
    confirm, adjudicate) pops its next reply."""
    driver, scenario = tmp_path / "driver.js", tmp_path / "scenario.json"
    driver.write_text(DRIVER, encoding="utf-8")
    scenario.write_text(json.dumps({"args": args, "replies": replies}), encoding="utf-8")
    r = subprocess.run(
        ["node", str(driver), str(SCRIPT), str(scenario)],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _state(**overrides) -> dict:
    """A contract 6 loop state as stateOut writes it, for re-invocation tests."""
    return {
        "contract": 6,
        "round": 1,
        "history": [],
        "deferred": [],
        "refuted": [],
        "rulings": [],
        "closures": [],
        "settled": [],
        "research": None,
        **overrides,
    }


@pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")
def test_round_cap_names_the_rows_it_never_judged(tmp_path):
    """DEF-ADVR-90. ROUND_CAP fires before a round runs, so args.findings rows
    reached no adjudicator and nothing said so; the log names the count and
    titles and the return carries the rows for the next invocation."""
    base = {"target": "src", "bar": BAR, "lenses": ["architect"]}
    rows = [_row("a breaks", "src/a.py", 10), _row("b leaks", "src/b.py", 20)]
    out = _invoke(
        tmp_path,
        {**base, "state": _state(round=2, shipped=True), "maxRounds": 2, "findings": rows},
        {},
    )
    result = out["result"]
    assert result["status"] == "ROUND_CAP" and out["prompts"] == []
    assert result["findings"] == []
    assert [r["title"] for r in result["rows"]] == ["a breaks", "b leaks"]
    assert any(
        line.startswith("round cap: 2") and "a breaks" in line and "b leaks" in line
        for line in out["logs"]
    )


@pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")
def test_an_immaterial_critical_does_not_lift_a_merged_row(tmp_path):
    """DEF-ADVR-91. The materiality cap reads the primary row's `material`
    alone, so a CRITICAL from a lens that marked the finding immaterial lifted
    the merged row past the cap; promotion now skips material=false."""
    base = {"target": "src", "bar": BAR, "lenses": ["architect", "bug-hunter"]}
    primary = {**_finding("leaks the socket on error", "src/a.py", 10), "severity": "MAJOR"}
    immaterial = {
        **_finding("leaks the socket on error", "src/a.py", 40),
        "severity": "CRITICAL",
        "material": False,
    }
    out = _invoke(
        tmp_path,
        base,
        {
            "discover": [{"findings": [primary]}, {"findings": [immaterial]}],
            "adjudicate": [_ruling()],
        },
    )
    row = out["result"]["openFindings"][0]
    assert row["severity"] == "MAJOR" and "cappedFrom" not in row
    assert row["lenses"] == ["architect", "bug-hunter"]  # the merge still happened


@pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")
def test_a_material_lens_uncaps_an_immaterial_primary_row_in_either_order(tmp_path):
    """A material lens's scope claim and identity replace an immaterial
    primary's, so the lens order cannot cap a finding the panel rates material
    or flip the merged row's file, line or severity."""
    material = {
        **_finding("leaks the socket on error", "src/a.py", 10),
        "severity": "CRITICAL",
        "materiality": "a paying user loses the connection on the primary path",
    }
    immaterial = {
        **_finding("leaks the socket on error", "src/a.py", 40),
        "severity": "CRITICAL",
        "material": False,
        "materiality": "NONE - only the dev harness reaches it",
    }
    for other in (
        material,  # the original pair at one file
        dict(material, file="src/b.py"),  # different files: identity follows material
        dict(material, severity="MINOR"),  # divergent severity: material's MINOR wins
    ):
        rows = []
        for reports in ([immaterial, other], [other, immaterial]):
            out = _invoke(
                tmp_path,
                {"target": "src", "bar": BAR, "lenses": ["architect", "bug-hunter"]},
                {
                    "discover": [{"findings": [report]} for report in reports],
                    "adjudicate": [_ruling()],
                },
            )
            rows.append(out["result"]["openFindings"][0])
        assert [row["severity"] for row in rows] == [other["severity"]] * 2
        assert [(row["file"], row["line"]) for row in rows] == [(other["file"], other["line"])] * 2
        assert [row["materiality"] for row in rows] == [other["materiality"]] * 2
        assert all(row["material"] is True and not row.get("outOfBar") for row in rows)
        assert all("cappedFrom" not in row for row in rows)


@pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")
def test_a_settled_title_at_another_file_is_still_judged(tmp_path):
    """DEF-ADVR-92. The settled record matched by title only, so a title ruled
    at src/a.py silenced the same title at src/b.py; the settled entry must
    name the finding's file."""
    base = {"target": "src", "bar": BAR, "lenses": ["architect"]}
    state = _state(
        shipped=True,
        settled=[{"round": 1, "file": "src/a.py", "line": 40, "title": "a stale name"}],
    )
    out = _invoke(
        tmp_path,
        {**base, "state": state},
        {
            "discover": [{"findings": [_finding("a stale name", "src/b.py", 40)]}],
            "adjudicate": [_ruling()],
        },
    )
    assert out["result"]["status"] == "SHIP"
    assert [f["file"] for f in out["result"]["openFindings"]] == ["src/b.py"]
    assert "a stale name" in _adjudication(out)
    assert not any(line.startswith("settled filter:") for line in out["logs"])


@pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")
def test_a_settled_title_at_a_file_a_fix_touched_is_judged(tmp_path):
    """DEF-ADVR-93. With two settled files for one title, an untouched entry
    discarded a finding at the other file under the false reason 'at a site no
    fix has touched since'; the matched entry must be at the finding's file, so
    a file the fix touched is judged again and the reason stays true."""
    base = {"target": "src", "bar": BAR, "lenses": ["architect"]}
    state = _state(
        settled=[
            {"round": 1, "file": "src/a.py", "line": 40, "title": "a stale name"},
            {"round": 1, "file": "src/b.py", "line": 40, "title": "a stale name"},
        ]
    )
    fix = {
        "site": "src/a.py",
        "summary": "fixed a",
        "files": ["src/a.py"],
        "patch": "/tmp/r1.patch",
    }
    out = _invoke(
        tmp_path,
        {**base, "state": state, "appliedFixes": [fix]},
        {
            "confirm": [{"findings": [_finding("a stale name", "src/a.py", 45)]}],
            "adjudicate": [_ruling()],
        },
    )
    assert out["result"]["status"] == "SHIP"
    assert [f["file"] for f in out["result"]["openFindings"]] == ["src/a.py"]
    assert "a stale name" in _adjudication(out)
    assert not any(line.startswith("settled filter:") for line in out["logs"])


@pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")
def test_invocations_read_patches_skip_ruled_sites_and_ship_on_a_clean_round(tmp_path):
    """DEF-ADVR-63..66 end to end. Discovery exits PLAN; a confirm reads the
    patches and exits PLAN; the next confirm drops a finding at a ruled site no
    fix touched, keeps one whose file a fix changed, and ships on the clean
    adjudication without spawning a second panel."""
    base = {"target": "src and its tests", "bar": BAR, "lenses": ["architect"]}
    one = _invoke(
        tmp_path,
        base,
        {
            "discover": [{"findings": [_finding("a breaks", "src/a.py", 10)]}],
            "adjudicate": [_ruling("a breaks")],
        },
    )
    assert one["result"]["status"] == "PLAN" and one["result"]["state"]["contract"] == 6

    fix_a = [
        {
            "site": "src/a.py",
            "summary": "fixed a",
            "files": ["src/a.py", "src/b.py"],
            "patch": "/tmp/r1.patch",
        }
    ]
    two = _invoke(
        tmp_path,
        {**base, "state": one["result"]["state"], "appliedFixes": fix_a},
        {
            "confirm": [
                {
                    "findings": [
                        _finding("a stale name", "src/a.py", 40),
                        _finding("b stale name", "src/b.py", 40),
                        _finding("b leaks", "src/b.py", 200),
                    ]
                }
            ],
            "adjudicate": [_ruling("b leaks")],
        },
    )
    assert two["result"]["status"] == "PLAN"
    confirm = two["prompts"][0]
    assert "orientation only" in confirm
    assert "fixed a [patch: /tmp/r1.patch]" in confirm  # the closure list names its patch
    assert "[src/a.py, src/b.py] patch: /tmp/r1.patch" in confirm  # so does the newest delta
    settled = [s["title"] for s in two["result"]["state"]["settled"]]
    assert settled == ["a stale name", "b stale name"]

    fix_b = [
        {
            "site": "src/b.py",
            "summary": "closed the leak",
            "files": ["src/b.py"],
            "patch": "/tmp/r2.patch",
        }
    ]
    args_three = {**base, "state": two["result"]["state"], "appliedFixes": fix_b}
    three = _invoke(
        tmp_path,
        args_three,
        {
            "confirm": [
                {
                    "findings": [
                        _finding("a stale name", "/repo/src/a.py", 45),
                        _finding("b stale name", "src/b.py", 42),
                    ]
                }
            ],
            "adjudicate": [_ruling()],
        },
    )
    assert three["result"]["status"] == "SHIP" and three["result"]["rounds"] == 3
    assert len(three["prompts"]) == 2  # one reviewer, one adjudicator - no second panel
    adjudication = three["prompts"][1]
    assert "b stale name" in adjudication and "a stale name" not in adjudication
    assert any(line.startswith("settled filter: 1") for line in three["logs"])

    capped = _invoke(tmp_path, {**args_three, "maxRounds": 2}, {})
    assert capped["result"]["status"] == "ROUND_CAP" and capped["prompts"] == []

    stale = {k: v for k, v in two["result"]["state"].items() if k != "contract"}
    assert "loop contract" in _invoke(tmp_path, {**args_three, "state": stale}, {})["error"]
    no_patch = [{k: v for k, v in fix_b[0].items() if k != "patch"}]
    assert "patch" in _invoke(tmp_path, {**args_three, "appliedFixes": no_patch}, {})["error"]


@pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")
def test_a_shipped_review_runs_one_confirmation_round_only_on_request(tmp_path):
    """One clean round is enough: SHIP ends the review and tells the main
    session to ask the user. A re-invocation with the SHIP state and no applied
    fixes is the confirmation round - discovery again when nothing was ever
    applied, otherwise a pinned confirm over every closure. A PLAN state
    without applied fixes is still refused."""
    base = {"target": "src", "bar": BAR, "lenses": ["architect"]}
    clean = _invoke(tmp_path, base, {"discover": [{"findings": []}]})["result"]
    assert clean["status"] == "SHIP" and clean["state"]["shipped"] is True
    assert "confirmation round" in clean["instructions"]

    again = _invoke(tmp_path, {**base, "state": clean["state"]}, {"discover": [{"findings": []}]})
    assert again["result"]["status"] == "SHIP" and again["result"]["rounds"] == 2
    assert any(line.startswith("round 2 discovery") for line in again["logs"])

    closure = {
        "round": 1,
        "site": "src/a.py",
        "summary": "fixed a",
        "files": ["src/a.py"],
        "patch": "/tmp/r1.patch",
    }
    shipped = {**clean["state"], "round": 2, "closures": [closure]}
    confirm = _invoke(tmp_path, {**base, "state": shipped}, {"confirm": [{"findings": []}]})
    assert confirm["result"]["status"] == "SHIP" and confirm["result"]["rounds"] == 3
    assert "fixed a [patch: /tmp/r1.patch]" in confirm["prompts"][0]
    assert "NEWEST DELTA: none" in confirm["prompts"][0]

    planned = {k: v for k, v in shipped.items() if k != "shipped"}
    assert "appliedFixes" in _invoke(tmp_path, {**base, "state": planned}, {})["error"]


@pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")
def test_research_is_approved_by_the_adjudicator_and_routed_by_the_permission(tmp_path):
    """Research is opt-in and budgeted. The adjudicator approves a request; the
    user's permission routes it: not asked yet - the queue; the lens's budget
    used up - a suggestion; denied - dropped, logged, and both prompts say so.
    A budget other than 1, 3 or 5 is refused."""
    base = {"target": "ui", "bar": BAR, "lenses": ["ux-designer"]}
    asked = {
        **_finding("helper text above the form", "src/form.tsx", 12),
        "research": "where does form help go",
    }
    approved = [
        {"lens": "ux-designer", "question": "Where does form help go", "reason": "r"},
        {"lens": "ux-designer", "question": "where does form help go ", "reason": "r"},
        {"lens": "architect", "question": "not a lens in this review", "reason": "r"},
    ]

    def replies() -> dict:
        return {
            "discover": [{"findings": [asked]}],
            "adjudicate": [{**_ruling(), "research": approved}],
        }

    fresh = _invoke(tmp_path, base, replies())["result"]
    assert fresh["status"] == "SHIP" and fresh["state"]["research"] is None
    assert [r["question"] for r in fresh["research"]["queue"]] == ["Where does form help go"]
    assert fresh["research"]["suggestions"] == []

    spent = {"allowed": True, "budget": 1, "used": {"ux-designer": 1}}
    out = _invoke(tmp_path, {**base, "research": spent}, replies())["result"]
    assert out["research"]["queue"] == [] and len(out["research"]["suggestions"]) == 1
    assert out["state"]["research"] == spent

    denied = _invoke(tmp_path, {**base, "research": {"allowed": False}}, replies())
    assert denied["result"]["research"] == {"queue": [], "suggestions": []}
    assert len(denied["prompts"]) == 2
    assert all("RESEARCH: denied" in p for p in denied["prompts"])
    assert any("dropped - the user denied research" in line for line in denied["logs"])

    bad = {**base, "research": {"allowed": True, "budget": 2}}
    assert "budget" in _invoke(tmp_path, bad, {})["error"]


@pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")
def test_the_spiral_stop_counts_two_of_the_last_three_rounds(tmp_path):
    """DEF-ADVR-74. Groundrails rounds 3-6 were judged spiralling, converging,
    spiralling, converging; a streak of consecutive spiralling rounds reset on
    every converging one and the stop never fired. Two spiralling rounds among
    the last three, each still ordering changes, stop the loop."""
    base = {"target": "src", "bar": BAR, "lenses": ["architect"]}

    def statuses(trajectories: list[str]) -> list[str]:
        out, state = [], None
        for n, trajectory in enumerate(trajectories, 1):
            ruling = {**_ruling(f"f{n}"), "trajectory": trajectory}
            finding = {"findings": [_finding(f"f{n}", "src/a.py", 100 * n)]}
            if state is None:
                args, replies = base, {"discover": [finding], "adjudicate": [ruling]}
            else:
                fix = {"site": "src/a.py", "summary": f"fix {n}", "files": ["src/a.py"]}
                args = {**base, "state": state, "appliedFixes": [{**fix, "patch": "/tmp/p"}]}
                replies = {"confirm": [finding], "adjudicate": [ruling]}
            result = _invoke(tmp_path, args, replies)["result"]
            out.append(result["status"])
            state = result["state"]
        return out

    assert statuses(["spiralling", "converging", "spiralling"]) == ["PLAN", "PLAN", "FANOUT_STOP"]
    assert statuses(["spiralling", "converging", "converging", "spiralling"]) == ["PLAN"] * 4
    assert statuses(["spiralling", "spiralling"]) == ["PLAN", "FANOUT_STOP"]
    assert statuses(["spiralling", "spiralling", "converging"]) == ["PLAN", "FANOUT_STOP", "PLAN"]


@pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")
def test_different_titles_within_25_lines_in_one_file_stay_separate(tmp_path):
    """DEF-ADVR-80. mergeFindings merged by position: two reviewers reporting
    different defects 20 lines apart in one file became one row carrying the
    first finding's text alone, so the second never reached the adjudicator."""
    base = {"target": "src", "bar": BAR, "lenses": ["architect", "bug-hunter"]}
    out = _invoke(
        tmp_path,
        base,
        {
            "discover": [
                {"findings": [_finding("drops the retry budget", "src/a.py", 10)]},
                {"findings": [_finding("leaks the socket on error", "src/a.py", 30)]},
            ],
            "adjudicate": [_ruling()],
        },
    )
    assert [f["title"] for f in out["result"]["openFindings"]] == [
        "drops the retry budget",
        "leaks the socket on error",
    ]
    adjudication = next(p for p in out["prompts"] if p.startswith("You adjudicate"))
    assert "leaks the socket on error" in adjudication


@pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")
def test_a_merged_finding_keeps_every_lens_evidence_and_remedy(tmp_path):
    """DEF-ADVR-80. An equal-title merge kept only the first finding's fields,
    so the adjudicator never saw the other lens's evidence or remedy."""
    base = {"target": "src", "bar": BAR, "lenses": ["architect", "bug-hunter"]}
    first = {
        **_finding("leaks the socket on error", "src/a.py", 10),
        "evidence": "architect saw the fd leak",
        "remedy": "close in the error branch",
    }
    second = {
        **_finding("Leaks the socket on error ", "/repo/src/a.py", 40),
        "evidence": "bug-hunter reproduced it with curl",
        "remedy": "defer the close to a context manager",
        "selfChallenge": "a context manager already owns every other socket",
    }
    out = _invoke(
        tmp_path,
        base,
        {"discover": [{"findings": [first]}, {"findings": [second]}], "adjudicate": [_ruling()]},
    )
    rows = out["result"]["openFindings"]
    assert len(rows) == 1
    assert rows[0]["evidence"] == "architect saw the fd leak"
    assert rows[0]["remedy"] == "close in the error branch"
    assert rows[0]["also"] == [
        {
            "lens": "bug-hunter",
            "evidence": "bug-hunter reproduced it with curl",
            "remedy": "defer the close to a context manager",
            "selfChallenge": "a context manager already owns every other socket",
        }
    ]
    adjudication = next(p for p in out["prompts"] if p.startswith("You adjudicate"))
    assert "bug-hunter reproduced it with curl" in adjudication
    assert "defer the close to a context manager" in adjudication
    assert "a context manager already owns every other socket" in adjudication


MECHANISM = "a special case for one input (a regex arm, word-list entry or threshold)"


def test_a_heuristic_miss_is_a_rate_and_a_fix_for_one_input_is_a_mechanism():
    """DEF-ADVR-71..73. The groundrails review rated 56 of 113 per-input misses of a
    regex tier material, verified each special-case fix on the input that
    motivated it, passed those fixes as no new mechanism and deferred the rest
    with defect ids. The bar names the heuristic components, the reviewer and the
    adjudicator treat a miss there as a sample of a rate, the data-scientist lens
    flags a rule fitted to its own counterexample, and the mechanism list names
    a special case for one input wherever it is stated."""
    assert "BAR.heuristics ?" in text() and "HEURISTIC COMPONENTS" in text()
    judge = agent("adjudicator")
    assert "one sample of an error rate" in judge and "carries none" in judge
    assert "one sample of an error rate" in agent("adversarial-reviewer")
    persona = (SCRIPT.parents[1] / "adversaries/data-scientist.md").read_text(encoding="utf-8")
    assert "learner scoring its own fold" in persona and "held-out measurement" in persona
    stated = [
        agent("adjudicator"),
        agent("adversarial-reviewer"),
        (SCRIPT.parents[1] / "references/remedy-discipline.md").read_text(encoding="utf-8"),
        SPEC.read_text(encoding="utf-8"),
    ]
    assert all(MECHANISM in body for body in stated) and text().count(MECHANISM) == 2


def test_the_spec_names_every_status_the_script_returns():
    """DEF-ADVR-52. The spec's status list omitted PANEL_DIED, so a loop constructed
    from the spec had no status for a round that reviewed nothing."""
    returned = set(re.findall(r"status: '([A-Z_]+)'", text()))
    statuses = SPEC.read_text(encoding="utf-8").split("Its statuses:", 1)[1].split("\n", 1)[0]
    assert returned and all(f"`{s}`" in statuses for s in returned), sorted(returned)
    # invariant 5 lists the exits, and the skill says what to do on each
    inv5 = next(ln for ln in SPEC.read_text(encoding="utf-8").splitlines() if ln.startswith("5. "))
    skill = (PLUGIN / "skills/adversarial-review/SKILL.md").read_text(encoding="utf-8")
    for dead in ("ADJUDICATOR_DIED", "PANEL_DIED"):
        assert f"`{dead}`" in inv5 and f"`{dead}`" in skill, dead


@pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")
def test_a_panel_that_returned_nothing_ends_panel_died_not_ship(tmp_path):
    """DEF-ADVR-47. A null agent return was read as an empty review, so a round whose
    every reviewer died reached the clean path and shipped."""
    base = {"target": "src", "bar": BAR, "lenses": ["architect", "bug-hunter"]}
    result = _invoke(tmp_path, base, {"discover": [None, None]})["result"]
    assert result["status"] == "PANEL_DIED"


def _row(title: str, file: str, line: int, source: str = "the owner") -> dict:
    return {**_finding(title, file, line), "source": source}


def _adjudication(out: dict) -> str:
    return next(p for p in out["prompts"] if p.startswith("You adjudicate"))


def test_extra_rows_are_an_optional_arg_checked_against_the_finding_schema():
    """ACC-REVIEW-259, ACC-REVIEW-260: args.findings is documented with the
    other args, checked against the panel's own finding schema plus `source`
    before any agent spawns, and never written into `state`."""
    t = text()
    comment = t[t.index("// args - first invocation") : t.index("if (!args")]
    assert "findings   optional, on any invocation" in comment and "`source`" in comment
    assert "['source', ...ROW.required]" in t and "ROW.properties.severity.enum" in t
    assert t.index("ROWS.forEach((f, i)") < t.index("const runPanel =")
    state = t[t.index("const stateOut = () => ({") :]
    assert "ROWS" not in state[: state.index("})")]


def test_rows_join_after_the_pin_filter_and_never_reach_a_reviewer():
    """ACC-REVIEW-261, ACC-REVIEW-262: rows join both panels' findings after
    the pin filter and before the settled filter, merge by title, pass the
    materiality cap, and the reviewer prompt does not read them."""
    t = text()
    assert "settledFilter(addRows(mergeFindings(" in t
    assert "settledFilter(addRows(pinFilter(mergeFindings(" in t
    rows = t[t.index("const addRows = ") : t.index("const barBlock")]
    assert "sameSite(r, f)" in rows and "capImmaterial(ROWS.map(" in rows
    reviewer = t[t.index("const reviewerPrompt = ") : t.index("const runPanel =")]
    assert "ROWS" not in reviewer


@pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")
def test_a_malformed_row_is_refused_by_index_and_field(tmp_path):
    """ACC-REVIEW-260: a malformed args.findings throws before any spawn,
    naming the row index and the field."""
    base = {"target": "src", "bar": BAR, "lenses": ["architect"]}
    good = _row("a breaks", "src/a.py", 10)
    no_source = {k: v for k, v in good.items() if k != "source"}
    no_evidence = {k: v for k, v in good.items() if k != "evidence"}
    cases = [
        ("a string", "args.findings must be an array"),
        ([good, no_source], "args.findings[1] has no valid source"),
        ([no_evidence], "args.findings[0] has no valid evidence"),
        ([{**good, "source": ""}], "args.findings[0] has no valid source"),
        ([{**good, "material": "false"}], "args.findings[0] has no valid material"),
        ([{**good, "severity": "MEDIUM"}], "args.findings[0] severity MEDIUM"),
        ([{**good, "closure": 5}], "args.findings[0] has no valid closure"),
    ]
    for rows, message in cases:
        out = _invoke(tmp_path, {**base, "findings": rows}, {})
        assert message in out.get("error", ""), (rows, out)
        assert out["prompts"] == []


@pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")
def test_rows_reach_the_adjudicator_with_their_source_and_merge_by_title(tmp_path):
    """ACC-REVIEW-259, ACC-REVIEW-261: a row with a lens finding's title merges
    into it under `also` with its source, another row reaches the adjudicator
    with its own source, no reviewer prompt names a row, and a re-invocation
    without args.findings carries none."""
    base = {"target": "src", "bar": BAR, "lenses": ["architect"]}
    rows = [
        {
            **_row("Leaks the socket ", "src/a.py", 12, "another review tool"),
            "evidence": "tool saw it",
            "severity": "CRITICAL",
        },
        {**_row("drops the retry budget", "src/b.py", 30), "evidence": "owner saw it"},
    ]
    out = _invoke(
        tmp_path,
        {**base, "findings": rows},
        {
            "discover": [{"findings": [_finding("leaks the socket", "src/a.py", 10)]}],
            "adjudicate": [_ruling()],
        },
    )
    found = out["result"]["openFindings"]
    assert [f["title"] for f in found] == ["leaks the socket", "drops the retry budget"]
    also = found[0]["also"][0]
    assert also["source"] == "another review tool" and also["severity"] == "CRITICAL"
    assert found[0]["severity"] == "MINOR" and found[1]["source"] == "the owner"
    adjudication = _adjudication(out)
    assert "owner saw it" in adjudication and "tool saw it" in adjudication
    assert "came from outside the lens panel" in adjudication
    reviewer = out["prompts"][0]
    assert "drops the retry budget" not in reviewer and "the owner" not in reviewer
    assert "findings" not in out["result"]["state"]
    again = _invoke(
        tmp_path, {**base, "state": out["result"]["state"]}, {"discover": [{"findings": []}]}
    )
    assert again["result"]["status"] == "SHIP" and len(again["prompts"]) == 1


@pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")
def test_rows_merge_only_into_a_lens_finding_and_are_capped_before_the_merge(tmp_path):
    """Two rows with one title at two files reach the adjudicator and the
    settled record as two findings; an immaterial CRITICAL row merged into a
    material lens finding is capped inside `also` and leaves the lens
    severity unchanged."""
    base = {"target": "src", "bar": BAR, "lenses": ["architect"]}
    rows = [_row("leaks the socket", "src/a.py", 12), _row("leaks the socket", "src/b.py", 30)]
    out = _invoke(
        tmp_path,
        {**base, "findings": rows},
        {"discover": [{"findings": []}], "adjudicate": [_ruling()]},
    )["result"]
    assert [f["file"] for f in out["openFindings"]] == ["src/a.py", "src/b.py"]
    assert [s["file"] for s in out["state"]["settled"]] == ["src/a.py", "src/b.py"]

    immaterial = {
        **_row("leaks the socket", "src/a.py", 12),
        "severity": "CRITICAL",
        "material": False,
    }
    merged = _invoke(
        tmp_path,
        {**base, "findings": [immaterial]},
        {
            "discover": [{"findings": [_finding("leaks the socket", "src/a.py", 10)]}],
            "adjudicate": [_ruling()],
        },
    )["result"]["openFindings"]
    assert merged[0]["severity"] == "MINOR" and merged[0]["also"][0]["cappedFrom"] == "CRITICAL"


@pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")
def test_rows_pass_the_materiality_cap_and_the_settled_record_but_not_the_pin_filter(tmp_path):
    """ACC-REVIEW-262: an immaterial row is capped to MINOR/outOfBar; in a
    confirming round a row at a ruled site no fix touched is dropped, and a
    row outside the applied delta is kept where a lens finding there is not."""
    base = {"target": "src", "bar": BAR, "lenses": ["architect"]}
    immaterial = {
        **_row("misreads a fax header", "src/a.py", 5),
        "severity": "MAJOR",
        "material": False,
    }
    capped = _invoke(
        tmp_path,
        {**base, "findings": [immaterial]},
        {"discover": [{"findings": []}], "adjudicate": [_ruling()]},
    )["result"]["openFindings"]
    assert capped[0]["severity"] == "MINOR" and capped[0]["outOfBar"] is True
    assert capped[0]["cappedFrom"] == "MAJOR"

    state = {
        "contract": 6,
        "round": 1,
        "history": [],
        "deferred": [],
        "refuted": [],
        "rulings": [],
        "closures": [],
        "settled": [{"round": 1, "file": "src/a.py", "line": 40, "title": "a stale name"}],
        "research": None,
    }
    fix = {
        "site": "src/b.py",
        "summary": "fixed b",
        "files": ["src/b.py"],
        "patch": "/tmp/r1.patch",
    }
    rows = [_row("a stale name", "src/a.py", 41), _row("row outside the delta", "src/zeta.py", 9)]
    out = _invoke(
        tmp_path,
        {**base, "state": state, "appliedFixes": [fix], "findings": rows},
        {
            "confirm": [
                {"findings": [_finding("lens finding outside the delta", "src/zeta.py", 9)]}
            ],
            "adjudicate": [_ruling()],
        },
    )
    assert [f["title"] for f in out["result"]["openFindings"]] == ["row outside the delta"]
    assert any(line.startswith("confirm filter: 1") for line in out["logs"])
    assert any(line.startswith("settled filter: 1") for line in out["logs"])


@pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")
def test_a_clean_panel_with_a_row_runs_the_adjudicator(tmp_path):
    """ACC-REVIEW-263: a panel with 0 findings and 1 row adjudicates; an empty
    plan ships and a plan with a change exits PLAN."""
    base = {
        "target": "src",
        "bar": BAR,
        "lenses": ["architect"],
        "findings": [_row("a breaks", "src/a.py", 10)],
    }
    clean = _invoke(tmp_path, base, {"discover": [{"findings": []}], "adjudicate": [_ruling()]})
    assert clean["result"]["status"] == "SHIP" and len(clean["prompts"]) == 2
    assert "a breaks" in _adjudication(clean)
    planned = _invoke(
        tmp_path, base, {"discover": [{"findings": []}], "adjudicate": [_ruling("a breaks")]}
    )
    assert planned["result"]["status"] == "PLAN"


@pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")
def test_rows_are_accepted_after_a_plan_and_on_the_ship_confirmation_round(tmp_path):
    """ACC-REVIEW-264: a contract 6 state in the shape written before
    args.findings existed is accepted with rows after a PLAN and on both kinds
    of confirmation round after SHIP; every return keeps contract 6."""
    base = {
        "target": "src",
        "bar": BAR,
        "lenses": ["architect"],
        "findings": [_row("b row", "src/z.py", 3)],
    }
    planned = {
        "contract": 6,
        "round": 1,
        "history": [
            {
                "round": 1,
                "kind": "discover",
                "findings": 1,
                "severities": "CRITICAL:0 MAJOR:0 MINOR:1",
            }
        ],
        "deferred": [],
        "refuted": [],
        "rulings": [
            {
                "round": 1,
                "ruling": "PROCEED",
                "changes": 1,
                "reverts": 0,
                "fanout": "0/1",
                "trajectory": "converging",
            }
        ],
        "closures": [],
        "settled": [],
        "research": None,
    }
    fix = {
        "site": "src/a.py",
        "summary": "fixed a",
        "files": ["src/a.py"],
        "patch": "/tmp/r1.patch",
    }
    closure = {"round": 1, **fix}
    for state, extra, stage in (
        (planned, {"appliedFixes": [fix]}, "confirm"),
        ({**planned, "shipped": True}, {}, "discover"),
        ({**planned, "closures": [closure], "shipped": True}, {}, "confirm"),
    ):
        out = _invoke(
            tmp_path,
            {**base, "state": state, **extra},
            {stage: [{"findings": []}], "adjudicate": [_ruling()]},
        )
        assert out["result"]["status"] == "SHIP", out
        assert out["result"]["state"]["contract"] == 6
        assert "b row" in _adjudication(out)


def test_the_findings_arg_is_documented_once_and_names_no_tool():
    """ACC-REVIEW-265: the spec's args contract, the skill's Workflow execution
    section and the changelog's unreleased section each name args.findings
    once, and no plugin file names a specific other review tool."""
    spec = SPEC.read_text(encoding="utf-8")
    assert spec.count("args.findings") == 1 and spec.count("| `findings` |") == 1
    skill = (PLUGIN / "skills/adversarial-review/SKILL.md").read_text(encoding="utf-8")
    section = skill[skill.index("## Workflow execution") :]
    section = section[: section.index("\n## ")]
    assert skill.count("args.findings") == 1 and "args.findings" in section
    changelog = (PLUGIN.parents[1] / "CHANGELOG.md").read_text(encoding="utf-8")
    unreleased = changelog[changelog.index("## [Unreleased]") :]
    assert unreleased[: unreleased.index("\n## [")].count("args.findings") == 1
    named = [
        str(p.relative_to(PLUGIN))
        for p in PLUGIN.rglob("*")
        if p.is_file() and "ponytail" in p.read_text(encoding="utf-8", errors="ignore").lower()
    ]
    assert not named, named


# ---------------------------------------------------------------------------
# Adjudicator convergence (forensics section 5, A1-A6)
# ---------------------------------------------------------------------------


@pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")
def test_a_fix_that_changes_a_bar_guarantee_must_carry_it_into_the_bar(tmp_path):
    """ACC-REVIEW-279-BAR-GUARANTEE: a fix that changes a guarantee the bar
    states passes the replacement text with the applied fix; the confirm and
    the prior record carry the replacement, and a text the unchanged bar does
    not state is refused before any agent spawns."""
    replacement = "every label stays inside its tile"
    old = "labels may overhang their tile"
    base = {"target": "src", "lenses": ["architect"]}
    fix = {
        "site": "src/a.css",
        "summary": "clipped the overflowing label",
        "files": ["src/a.css"],
        "patch": "/tmp/r1.patch",
        "barGuarantee": replacement,
    }
    updated_bar = {**BAR, "guarantees": f"{old}; {replacement}"}
    out = _invoke(
        tmp_path,
        {**base, "bar": updated_bar, "state": _state(), "appliedFixes": [fix]},
        {
            "confirm": [{"findings": [_finding("labels still overhang", "src/a.css", 5)]}],
            "adjudicate": [_ruling()],
        },
    )
    assert out["result"]["status"] == "SHIP"
    assert out["result"]["state"]["closures"][0]["barGuarantee"] == replacement
    assert replacement in out["prompts"][0]  # the confirm reviews the updated bar
    assert replacement in _adjudication(out)  # priorRecord carries the persisted change

    unchanged = _invoke(
        tmp_path,
        {**base, "bar": {**BAR, "guarantees": old}, "state": _state(), "appliedFixes": [fix]},
        {},
    )
    assert "args.appliedFixes[0]" in unchanged["error"] and "barGuarantee" in unchanged["error"]
    assert unchanged["prompts"] == []

    non_string = _invoke(
        tmp_path,
        {
            **base,
            "bar": updated_bar,
            "state": _state(),
            "appliedFixes": [{**fix, "barGuarantee": 7}],
        },
        {},
    )
    assert "barGuarantee" in non_string["error"] and non_string["prompts"] == []

    list_bar = {**BAR, "guarantees": [old, replacement]}
    carried = _invoke(
        tmp_path,
        {**base, "bar": list_bar, "state": _state(), "appliedFixes": [fix]},
        {"confirm": [{"findings": []}]},
    )
    assert carried["result"]["status"] == "SHIP"
    absent = _invoke(
        tmp_path,
        {**base, "bar": {**BAR, "guarantees": [old]}, "state": _state(), "appliedFixes": [fix]},
        {},
    )
    assert "barGuarantee" in absent["error"] and absent["prompts"] == []


def test_a_clip_is_a_new_mechanism():
    """ACC-REVIEW-280-CLIP-MECH: an overflow/clip pairing, clip-path, hidden
    visibility or aria-hidden is new review surface, and the change names what
    becomes unreachable - in both script descriptions, the adjudicator's step 5
    and INV-9 - with no numeric threshold added."""
    t = text()
    assert "makes content unreachable" in t and t.count("clip-path") == 2  # remedy + newMechanism
    assert "what becomes unreachable and the finding that justifies it" in t
    adj = agent("adjudicator")
    assert "clip-path" in adj and "what becomes unreachable" in adj
    inv9 = next(ln for ln in SPEC.read_text(encoding="utf-8").splitlines() if ln.startswith("9. "))
    assert "clip-path" in inv9 and "what becomes unreachable" in inv9
    # a class of change, never a numeric threshold on it
    assert not re.search(r"clip[^'\n]*\d", t)


@pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")
def test_deferred_entries_carry_the_open_owner_decision(tmp_path):
    """ACC-REVIEW-281-OWNER-DECISION: a deferral is {finding, reason,
    ownerDecision}; the round ships with zero changes, the next adjudication
    renders the decision as blocking, and a contract 4 state is refused."""
    base = {"target": "src", "bar": BAR, "lenses": ["architect"]}
    deferred = {
        "finding": "the tile truncates its digit group",
        "reason": "the type scale competes with the value width",
        "ownerDecision": "narrow the tile or drop tabular figures",
    }
    first = _invoke(
        tmp_path,
        base,
        {
            "discover": [
                {"findings": [_finding("the tile truncates its digit group", "src/tile.css", 10)]}
            ],
            "adjudicate": [{**_ruling(), "deferred": [deferred]}],
        },
    )["result"]
    assert first["status"] == "SHIP"
    assert first["deferred"] == [deferred] and first["state"]["deferred"] == [deferred]

    second = _invoke(
        tmp_path,
        {**base, "state": first["state"]},
        {
            "discover": [
                {"findings": [_finding("the header strip scrolls sideways", "src/header.css", 20)]}
            ],
            "adjudicate": [_ruling("the header strip scrolls sideways")],
        },
    )
    assert second["result"]["status"] == "PLAN"
    prompt = _adjudication(second)
    for part in (
        "OWNER DECISION OPEN",
        deferred["ownerDecision"],
        deferred["finding"],
        deferred["reason"],
    ):
        assert part in prompt, part

    stale = {**first["state"], "contract": 4}
    assert "loop contract 4" in _invoke(tmp_path, {**base, "state": stale}, {})["error"]

    t = text()
    assert "required: ['finding', 'reason']" in t and "ownerDecision" in t
    adj = agent("adjudicator")
    assert "Every deferral is `{finding, reason, ownerDecision}`" in adj
    assert "A change whose cause depends on an open `ownerDecision` is not planned" in adj
    inv3 = next(ln for ln in SPEC.read_text(encoding="utf-8").splitlines() if ln.startswith("3. "))
    assert "open owner decision" in inv3 and "graphGap" in inv3


@pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")
def test_a_verdict_on_every_closure(tmp_path):
    """ACC-REVIEW-282-FIX-VERDICT: every applied change carries a keep,
    revert or refine verdict; a revert verdict becomes a plan revert in the
    closure's shape, is persisted in rulings, and reaches the next
    adjudication's prior record."""
    base = {"target": "src", "bar": BAR, "lenses": ["architect"]}
    closure = {
        "round": 1,
        "site": "src/tile.css",
        "summary": "clipped the tile label",
        "files": ["src/tile.css"],
        "patch": "/tmp/r1.patch",
    }
    verdict = {
        "fix": "src/tile.css",
        "verdict": "revert",
        "reason": "it caused this round's finding",
    }
    first = _invoke(
        tmp_path,
        {**base, "state": _state(round=1, closures=[closure], shipped=True)},
        {
            "confirm": [{"findings": [_finding("the clip hides the unit", "src/tile.css", 7)]}],
            "adjudicate": [{**_ruling(), "fixVerdicts": [verdict]}],
        },
    )["result"]
    assert first["status"] == "PLAN"
    assert first["reverts"] == [
        {
            "mechanism": "clipped the tile label",
            "site": "src/tile.css",
            "dissolves": [],
            "defers": [],
        }
    ]
    assert first["state"]["rulings"][0]["fixVerdicts"] == [verdict]

    revert_fix = {
        "site": "src/tile.css",
        "summary": "reverted: clipped the tile label",
        "files": ["src/tile.css"],
        "patch": "/tmp/r2.patch",
    }
    second = _invoke(
        tmp_path,
        {**base, "state": first["state"], "appliedFixes": [revert_fix]},
        {
            "confirm": [{"findings": [_finding("the unit is readable again", "src/tile.css", 7)]}],
            "adjudicate": [_ruling()],
        },
    )
    assert second["result"]["status"] == "SHIP"
    assert "src/tile.css: revert - it caused this round's finding" in _adjudication(second)

    two_closures = [
        closure,
        {
            "round": 2,
            "site": "src/tile.css",
            "summary": "narrowed the tile",
            "files": ["src/tile.css"],
            "patch": "/tmp/r2.patch",
        },
    ]
    same_site = _state(round=2, closures=two_closures, shipped=True)
    finding = {"findings": [_finding("the unit is unreadable", "src/tile.css", 7)]}
    named = _invoke(
        tmp_path,
        {**base, "state": same_site},
        {
            "confirm": [finding],
            "adjudicate": [
                {
                    **_ruling("the unit is unreadable"),
                    "fixVerdicts": [
                        {
                            "fix": "round 2 src/tile.css: narrowed the tile",
                            "verdict": "revert",
                            "reason": "the narrowing hides the unit",
                        }
                    ],
                }
            ],
        },
    )
    assert named["result"]["status"] == "PLAN"
    assert named["result"]["reverts"] == [
        {"mechanism": "narrowed the tile", "site": "src/tile.css", "dissolves": [], "defers": []}
    ]

    ambiguous = _invoke(
        tmp_path,
        {**base, "state": same_site},
        {
            "confirm": [finding],
            "adjudicate": [
                {
                    **_ruling("the unit is unreadable"),
                    "fixVerdicts": [
                        {"fix": "src/tile.css", "verdict": "revert", "reason": "it hides the unit"}
                    ],
                }
            ],
        },
    )
    assert ambiguous["result"]["status"] == "PLAN"
    assert (
        ambiguous["result"]["reverts"] == []
    )  # two closures share the site - nothing synthesized
    assert any(
        "revert verdict" in line and "src/tile.css" in line and "2" in line
        for line in ambiguous["logs"]
    )
    assert all(
        r["site"].startswith("src/")
        for result in (named["result"], ambiguous["result"])
        for r in result["reverts"]
    )

    assert "'fixVerdicts'" in text() and "required: ['fix', 'verdict', 'reason']" in text()
    adj = agent("adjudicator")
    assert "a fix that answered a finding the prior record refuted" in adj
    assert "every applied change in `fixVerdicts`" in adj
    inv9 = next(ln for ln in SPEC.read_text(encoding="utf-8").splitlines() if ln.startswith("9. "))
    assert "keep, revert or refine verdict" in inv9 and "`fixVerdicts`" in inv9


@pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")
def test_the_trajectory_window_counts_an_applied_delta(tmp_path):
    """ACC-REVIEW-283-TRAJECTORY-DELTA: a spiralling round whose plan is empty
    but whose invocation applied a fix still fills the two-of-three window, and
    the persisted reason reaches the next adjudication."""
    base = {"target": "src", "bar": BAR, "lenses": ["architect"]}
    first = _invoke(
        tmp_path,
        base,
        {
            "discover": [{"findings": [_finding("the tile overflows", "src/tile.css", 10)]}],
            "adjudicate": [
                {
                    **_ruling("the tile overflows"),
                    "trajectory": "spiralling",
                    "trajectoryReason": "one mechanism added",
                }
            ],
        },
    )["result"]
    assert first["status"] == "PLAN"

    fix = {
        "site": "src/tile.css",
        "summary": "added an overflow guard",
        "files": ["src/tile.css"],
        "patch": "/tmp/r1.patch",
    }
    second = _invoke(
        tmp_path,
        {**base, "state": first["state"], "appliedFixes": [fix]},
        {
            "confirm": [
                {"findings": [_finding("the guard hides the second row", "src/tile.css", 12)]}
            ],
            "adjudicate": [
                {
                    **_ruling(),
                    "trajectory": "spiralling",
                    "trajectoryReason": "the finding sits in the applied guard",
                }
            ],
        },
    )
    result = second["result"]
    assert result["status"] == "FANOUT_STOP"
    assert [r["appliedDelta"] for r in result["state"]["rulings"]] == [0, 1]
    assert (
        result["state"]["rulings"][1]["trajectoryReason"]
        == "the finding sits in the applied guard"
    )
    assert "one mechanism added" in _adjudication(second)


@pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")
def test_the_graph_gap_is_named(tmp_path):
    """ACC-REVIEW-284-GRAPH-GAP: the graph block states what the graph covers
    and does not, the adjudicator records the uncovered layer, and a review
    without an instrument says so instead of staying silent."""
    base = {"target": "src", "bar": BAR, "lenses": ["architect"]}
    out = _invoke(
        tmp_path,
        {**base, "graph": "tmp/graph.json"},
        {
            "discover": [
                {"findings": [_finding("the strip clips its arrow", "src/header.css", 10)]}
            ],
            "adjudicate": [
                {**_ruling(), "graphGap": "rendered geometry - the graph holds no CSS nodes"}
            ],
        },
    )
    reviewer, adjudication = out["prompts"]
    for prompt in (reviewer, adjudication):
        assert "covers symbols, files and call edges" in prompt
        assert "does NOT cover CSS rules and rendered geometry" in prompt
    assert "GRAPH GAP" in adjudication
    assert (
        out["result"]["state"]["rulings"][0]["graphGap"]
        == "rendered geometry - the graph holds no CSS nodes"
    )

    no_graph = _invoke(
        tmp_path,
        base,
        {
            "discover": [
                {"findings": [_finding("the strip clips its arrow", "src/header.css", 10)]}
            ],
            "adjudicate": [{**_ruling(), "graphGap": "no instrument was supplied"}],
        },
    )
    assert "no instrument was supplied" in _adjudication(no_graph)

    adj = agent("adjudicator")
    assert "A code graph covers symbols, files and call edges" in adj
    assert "Name in `graphGap` the uncovered layer" in adj
    spec = SPEC.read_text(encoding="utf-8")
    graph_row = next(ln for ln in spec.splitlines() if ln.startswith("| `graph` |"))
    assert "symbols, files and call edges" in graph_row and "`graphGap`" in graph_row
    inv3 = next(ln for ln in spec.splitlines() if ln.startswith("3. "))
    assert "`graphGap`" in inv3


# ---------------------------------------------------------------------------
# Lens self-challenge and adjudicator pruning (ACC-REVIEW-285..290)
# ---------------------------------------------------------------------------


@pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")
def test_a_lens_challenges_its_finding_before_reporting_it(tmp_path):
    """ACC-REVIEW-285-SELF-CHALLENGE: a lens argues against each finding in the
    context of the whole project before it reports it. The findings schema
    requires selfChallenge, the reviewer prompt names it, the adjudicator
    receives it, and an args.findings row without one is accepted."""
    t = text()
    required = re.search(r"required: \[('severity'[^\]]*)\]", t).group(1)
    assert "'selfChallenge'" in required
    assert "in the context of the whole project" in t
    rev = agent("adversarial-reviewer")
    for part in (
        "Challenge each finding before you report it",
        "is not reported",
        "`selfChallenge`",
    ):
        assert part in rev, part

    base = {"target": "src", "bar": BAR, "lenses": ["architect"]}
    finding = {
        **_finding("a breaks", "src/a.py", 10),
        "selfChallenge": "only a pasted table reaches it, and pasting tables is the product",
    }
    out = _invoke(
        tmp_path, base, {"discover": [{"findings": [finding]}], "adjudicate": [_ruling()]}
    )
    adjudication = _adjudication(out)
    assert '"selfChallenge"' in adjudication and finding["selfChallenge"] in adjudication

    row = {k: v for k, v in _row("a breaks", "src/a.py", 10).items() if k != "selfChallenge"}
    accepted = _invoke(
        tmp_path,
        {**base, "findings": [row]},
        {"discover": [{"findings": []}], "adjudicate": [_ruling()]},
    )
    assert "error" not in accepted and row["title"] in _adjudication(accepted)

    inv8 = next(ln for ln in SPEC.read_text(encoding="utf-8").splitlines() if ln.startswith("8. "))
    assert "`selfChallenge`" in inv8


@pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")
def test_a_lens_reports_the_cause_with_its_symptoms_as_evidence(tmp_path):
    """ACC-REVIEW-286-LENS-CAUSE: a lens reports one finding at the cause with
    the symptoms as its evidence, never a symptom beside its cause. Two lenses
    reporting one cause under one title still merge by title into one row that
    keeps both symptom lists."""
    rev = agent("adversarial-reviewer")
    assert "one finding at the cause" in rev
    assert "a symptom is never reported beside its cause" in rev
    assert "a finding at a cause lists here every symptom it produces" in text()

    base = {"target": "src", "bar": BAR, "lenses": ["architect", "ux-designer"]}
    architect = {
        **_finding("the tile width is fixed in px", "src/tile.css", 4),
        "evidence": "the value wraps at 320px; the unit drops to a second line",
    }
    ux = {
        **_finding("The tile width is fixed in px ", "src/tile.css", 4),
        "evidence": "the label truncates at 200% zoom; the count overlaps the icon",
    }
    out = _invoke(
        tmp_path,
        base,
        {"discover": [{"findings": [architect]}, {"findings": [ux]}], "adjudicate": [_ruling()]},
    )
    rows = out["result"]["openFindings"]
    assert len(rows) == 1 and rows[0]["evidence"] == architect["evidence"]
    assert rows[0]["also"][0]["evidence"] == ux["evidence"]

    inv8 = next(ln for ln in SPEC.read_text(encoding="utf-8").splitlines() if ln.startswith("8. "))
    assert "one finding at a cause" in inv8


@pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")
def test_the_adjudicator_rules_on_the_product_without_the_finding_and_its_fix(tmp_path):
    """ACC-REVIEW-287-COUNTERFACTUAL: step 0 judges the final product with the
    report and its fix both removed and refutes a finding nobody is worse off
    without. The ruling records withoutFix per finding, the next adjudication
    reads it, and a contract 5 state is refused."""
    base = {"target": "src", "bar": BAR, "lenses": ["architect"]}
    without = [
        {"finding": "a breaks", "worseOff": "a user pasting a table loses its header row"},
        {"finding": "b drifts", "worseOff": "nobody - the drift is in a debug log"},
    ]
    one = _invoke(
        tmp_path,
        base,
        {
            "discover": [
                {
                    "findings": [
                        _finding("a breaks", "src/a.py", 10),
                        _finding("b drifts", "src/b.py", 20),
                    ]
                }
            ],
            "adjudicate": [
                {
                    **_ruling("a breaks"),
                    "withoutFix": without,
                    "refuted": [
                        "b drifts: nobody is worse off without it - src/b.py:20 is a debug log"
                    ],
                }
            ],
        },
    )
    result = one["result"]
    assert result["status"] == "PLAN"
    assert result["state"]["rulings"][0]["withoutFix"] == without

    fix = {
        "site": "src/a.py",
        "summary": "kept the header row",
        "files": ["src/a.py"],
        "patch": "/tmp/r1.patch",
    }
    two = _invoke(
        tmp_path,
        {**base, "state": result["state"], "appliedFixes": [fix]},
        {
            "confirm": [{"findings": [_finding("a still breaks", "src/a.py", 11)]}],
            "adjudicate": [_ruling()],
        },
    )
    assert "round 1 a breaks: a user pasting a table loses its header row" in _adjudication(two)

    stale = {**result["state"], "contract": 5}
    stale_out = _invoke(tmp_path, {**base, "state": stale, "appliedFixes": [fix]}, {})
    assert "loop contract 5" in stale_out["error"]

    t = text()
    assert "required: ['finding', 'worseOff']" in t
    assert "'withoutFix'" in re.search(r"required: \[('ruling'[^\]]*)\]", t).group(1)
    adj = agent("adjudicator")
    for part in (
        "judge the final product with the report and the fix it would bring both removed",
        "`withoutFix`",
        "`selfChallenge` are claims",
        "Materiality triage",
        "refute it as immaterial",
    ):
        assert part in adj, part
    inv8 = next(ln for ln in SPEC.read_text(encoding="utf-8").splitlines() if ln.startswith("8. "))
    assert "`withoutFix`" in inv8


@pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")
def test_no_fix_is_planned_on_top_of_a_fix(tmp_path):
    """ACC-REVIEW-288-FIX-STACK: a change at a site that already holds a fix
    names the layers it replaces, and the applied layer it replaces leaves
    through a revert verdict instead of staying under another case."""
    base = {"target": "src", "bar": BAR, "lenses": ["architect"]}
    closure = {
        "round": 1,
        "site": "src/tile.css",
        "summary": "clipped the tile label",
        "files": ["src/tile.css"],
        "patch": "/tmp/r1.patch",
    }
    layers = ["round 1 src/tile.css: clipped the tile label"]
    change = {
        "answers": ["the count wraps"],
        "site": "src/tile.css",
        "change": "size the tile from its content",
        "radius": "src/tile.css",
        "newMechanism": False,
        "layers": layers,
        "evidence": "round 1 closure; src/tile.css:12",
    }
    verdict = {
        "fix": "src/tile.css",
        "verdict": "revert",
        "reason": "the central change replaces the clip",
    }
    out = _invoke(
        tmp_path,
        {**base, "state": _state(round=1, closures=[closure], shipped=True)},
        {
            "confirm": [{"findings": [_finding("the count wraps", "src/tile.css", 12)]}],
            "adjudicate": [{**_ruling(), "changes": [change], "fixVerdicts": [verdict]}],
        },
    )
    result = out["result"]
    assert result["status"] == "PLAN" and result["plan"][0]["layers"] == layers
    assert result["reverts"] == [
        {
            "mechanism": "clipped the tile label",
            "site": "src/tile.css",
            "dissolves": [],
            "defers": [],
        }
    ]
    prompt = _adjudication(out)
    assert "round 1 src/tile.css: clipped the tile label" in prompt

    t = text()
    assert (
        "required: ['answers', 'site', 'change', 'radius', 'newMechanism', 'layers', 'evidence']"
        in t
    )
    adj = agent("adjudicator").splitlines()
    step4 = next(ln for ln in adj if ln.startswith("4. "))
    for part in ("Rule on the whole stack", "special-case handling", "`layers`"):
        assert part in step4, part
    assert "one more layer on a stack (step 4)" in next(ln for ln in adj if ln.startswith("5. "))
    inv9 = next(ln for ln in SPEC.read_text(encoding="utf-8").splitlines() if ln.startswith("9. "))
    assert "`changes[].layers`" in inv9 and "not planned as another layer" in inv9


@pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")
def test_symptoms_across_the_loop_join_one_central_cause(tmp_path):
    """ACC-REVIEW-289-CENTRAL-CAUSE: the adjudicator sees prior rulings,
    refutations and deferrals beside this round's findings, joins them in a
    centralCauses entry answered by one change at the cause, and the entry is
    persisted in rulings and reaches the next adjudication."""
    base = {"target": "src", "bar": BAR, "lenses": ["architect"]}
    one = _invoke(
        tmp_path,
        base,
        {
            "discover": [
                {
                    "findings": [
                        _finding("a copies twice", "src/tile.ts", 30),
                        _finding("b speaks three leaves", "src/tile.ts", 29),
                    ]
                }
            ],
            "adjudicate": [
                {
                    **_ruling(),
                    "refuted": ["a copies twice: nobody is worse off - src/tile.ts:30"],
                    "deferred": [
                        {
                            "finding": "b speaks three leaves",
                            "reason": "one root cause with a",
                            "ownerDecision": "",
                        }
                    ],
                }
            ],
        },
    )["result"]
    assert one["status"] == "SHIP"

    cause = {
        "cause": "the split count renders the value twice",
        "site": "src/tile.ts:28",
        "symptoms": [
            "round 1 refuted: a copies twice (src/tile.ts:30)",
            "round 1 deferred: b speaks three leaves (src/tile.ts:29)",
            "round 2: c pastes twice (src/tile.ts:31)",
        ],
    }
    at_cause = {**_ruling("c pastes twice")["changes"][0], "site": "src/tile.ts:28"}
    two = _invoke(
        tmp_path,
        {**base, "state": one["state"]},
        {
            "discover": [{"findings": [_finding("c pastes twice", "src/tile.ts", 31)]}],
            "adjudicate": [{**_ruling(), "changes": [at_cause], "centralCauses": [cause]}],
        },
    )
    assert two["result"]["status"] == "PLAN"
    prompt = _adjudication(two)
    for part in (
        "a copies twice: nobody is worse off",
        "b speaks three leaves",
        "round 1 PROCEED",
    ):
        assert part in prompt, part
    assert two["result"]["state"]["rulings"][1]["centralCauses"] == [cause]

    fix = {
        "site": "src/tile.ts:28",
        "summary": "rendered the split count once",
        "files": ["src/tile.ts"],
        "patch": "/tmp/r2.patch",
    }
    three = _invoke(
        tmp_path,
        {**base, "state": two["result"]["state"], "appliedFixes": [fix]},
        {
            "confirm": [{"findings": [_finding("d selects twice", "src/tile.ts", 32)]}],
            "adjudicate": [_ruling()],
        },
    )
    prompt = _adjudication(three)
    assert "Central causes found in earlier rounds:" in prompt
    assert (
        "round 2 the split count renders the value twice at src/tile.ts:28 - symptoms: " in prompt
    )

    t = text()
    assert "required: ['cause', 'site', 'symptoms']" in t
    step2 = next(ln for ln in agent("adjudicator").splitlines() if ln.startswith("2. "))
    for part in (
        "Test this round's findings together with the prior record",
        "`centralCauses`",
        "no change at a symptom",
    ):
        assert part in step2, part
    inv3 = next(ln for ln in SPEC.read_text(encoding="utf-8").splitlines() if ln.startswith("3. "))
    assert "one larger shared cause" in inv3


def test_a_ruling_connects_its_evidence():
    """ACC-REVIEW-290-EVIDENCE-CHAIN: every change, refutation and central
    cause cites the findings, prior rulings and code sites it rests on, and the
    adjudicator spawn runs at the highest reasoning effort."""
    t = text()
    assert (
        "evidence: { type: 'string', description: 'the findings, prior rulings (round and entry) "
        "and code sites (file:line) this change rests on' }" in t
    )
    assert "the refutation rests on" in t and "its round and prior ruling" in t
    call = t[t.index("const adj = await agent(") : t.index("if (!adj)")]
    assert "effort: 'max'" in call
    step1 = next(ln for ln in agent("adjudicator").splitlines() if ln.startswith("1. "))
    assert "cites the findings, prior rulings and code sites" in step1
    spec = SPEC.read_text(encoding="utf-8")
    inv3 = next(ln for ln in spec.splitlines() if ln.startswith("3. "))
    assert "highest reasoning effort" in inv3 and "`effort: 'max'`" in inv3
    freedom = next(ln for ln in spec.splitlines() if ln.startswith("- **Budget and scale**"))
    assert "`effort` per stage except the adjudicator's" in freedom


CUSTOM_BRIEF = "an expert on schema migrations, locks and rollbacks"


@pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")
def test_a_custom_lens_with_no_brief_is_refused_before_any_spawn(tmp_path):
    """ACC-REVIEW-297-CUSTOM-ASK: a `custom:` lens without a non-empty brief is
    refused before any agent spawns, and the error names the lens and the brief."""
    reply = {"discover": [{"findings": []}]}
    base = {"target": "src", "bar": BAR, "lenses": ["custom:db-migration"]}
    absent = _invoke(tmp_path, base, reply)
    assert "error" in absent and "lens custom:db-migration has no brief" in absent["error"]
    assert "args.customAdversaries.db-migration" in absent["error"]
    assert absent["prompts"] == []
    empty = _invoke(tmp_path, {**base, "customAdversaries": {"db-migration": ""}}, reply)
    assert "error" in empty and "custom:db-migration has no brief" in empty["error"]
    assert empty["prompts"] == []


@pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")
def test_a_custom_lens_with_a_brief_reaches_the_reviewer_as_custom(tmp_path):
    """ACC-REVIEW-294-CUSTOM-LENS, ACC-REVIEW-296-CUSTOM-STATED: the caller's brief
    reaches the reviewer under CUSTOM ADVERSARY BRIEF:, the prompt calls the lens a
    CUSTOM adversary, and the spawn label reads discover:custom:<name>."""
    out = _invoke(
        tmp_path,
        {
            "target": "src",
            "bar": BAR,
            "lenses": ["custom:db-migration"],
            "customAdversaries": {"db-migration": CUSTOM_BRIEF},
        },
        {"discover": [{"findings": []}]},
    )
    assert out["result"]["status"] == "SHIP"
    assert out["labels"] == ["discover:custom:db-migration"]
    reviewer = out["prompts"][0]
    assert f"CUSTOM ADVERSARY BRIEF: {CUSTOM_BRIEF}" in reviewer
    assert "CUSTOM adversary supplied by the caller, not a shipped lens" in reviewer


def test_the_reviewer_agent_refines_a_custom_brief_and_stops_without_one():
    """ACC-REVIEW-295-CUSTOM-REFINE, ACC-REVIEW-296-CUSTOM-STATED: the agent refines
    the brief into the authoring contract, writes no file, states the prose line
    under the verdict, stops on a missing or unusable brief, and scopes the
    roster-stop rule to lenses without the custom prefix."""
    body = agent("adversarial-reviewer")
    assert "CUSTOM ADVERSARY BRIEF:" in body
    assert "references/authoring-an-adversary.md" in body
    assert "Write no file" in body
    assert "CUSTOM ADVERSARY: <name> - refined from the caller's brief, not a shipped lens" in body
    assert "names what is missing and STOP without reviewing" in body
    assert "A lens without the `custom:` prefix that names no shipped adversary" in body


def test_the_skill_and_command_state_the_custom_rules():
    """ACC-REVIEW-294-CUSTOM-LENS, ACC-REVIEW-296-CUSTOM-STATED, ACC-REVIEW-297-CUSTOM-ASK:
    the command and skill state beside-the-panel and the ask rule, and the skill also
    states the custom name and brief and the stated-custom line."""
    skill = "".join(
        (PLUGIN / "skills/adversarial-review" / name).read_text(encoding="utf-8")
        for name in ("SKILL.md", "references/authoring-an-adversary.md")
    )
    command = (PLUGIN / "commands/adversarial-review.md").read_text(encoding="utf-8")
    assert "in addition to the standard lens" in command
    assert "question to the caller before spawning" in command
    assert "custom:<name>" in skill and "args.customAdversaries" in skill
    assert "in addition to the standard lens" in skill
    assert "panel cap of 3" in skill
    assert "refused before any spawn" in skill
    assert (
        "CUSTOM ADVERSARY: <name> - refined from the caller's brief, not a shipped lens" in skill
    )
    assert "question to the caller before spawning" in skill
