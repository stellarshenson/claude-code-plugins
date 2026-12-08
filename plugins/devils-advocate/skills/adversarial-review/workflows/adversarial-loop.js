export const meta = {
  name: 'adversarial-review-loop',
  description: 'lens panel, adjudicator rules what blocks, exits with a change plan for the main session to apply - the workflow never edits the tree; pinned confirming rounds attack each applied delta',
  phases: [
    { title: 'Discover', detail: 'one reviewer per lens over the full scope' },
    { title: 'Adjudicate', detail: 'the adjudicator rules what blocks and returns the change plan' },
    { title: 'Confirm', detail: 'pinned re-review of the closures and the applied delta' },
  ],
}

// meta must be a pure literal (the harness parses it before the script runs),
// so a CONSTRUCTED loop hardcodes its own name for its own target - kebab-case,
// lowercase, saying what is under review: `review-turndown-diff`,
// `audit-clipboard-path`. These two strings belong to this worked example only.

// The loop's protocol lives in this script's control flow, never in an
// orchestrator's working memory. The BLOCKING JUDGMENT is the adjudicator's:
// severities are reviewer evidence, never a gate, and an empty change plan
// rules the round clean. The nine invariants and the incidents behind each
// are stated once in ../references/loop-spec.md; the review method lives in
// the agent files (agents/adjudicator.md, agents/adversarial-reviewer.md) -
// the prompts built here carry data only.
//
// THE WORKFLOW NEVER EDITS THE TREE: a non-empty plan exits with status PLAN,
// the main session applies it and re-invokes with the state plus what it
// applied, and the next invocation opens with a pinned confirm on that delta.
//
// REVERT BEFORE REFINE: FANOUT_STOP, STOP and PLAN carry the revert candidates
// so the main session reverts deterministically.
//
// THE STOP IS A JUDGMENT: FANOUT_STOP fires when two of the last three
// refining rounds are judged spiralling by the adjudicator; the fanout ratio is
// evidence it cites, never the gate (DEF-ADVR-50).
//
// ONE CLEAN ROUND SHIPS: nothing edits the tree inside the workflow, so a
// second panel after a clean round would review identical code (DEF-ADVR-65).
// The main session asks the user whether to run one confirmation round, and
// re-invokes with the SHIP state only on a yes.
//
// args - first invocation (bar, lenses, target mandatory):
//   target     what is under review, e.g. "src/turndown.ts and its tests"
//   scope      in-scope dirs/files and the exclusions, stated as prose
//   bar        OBJECT - the product bar. Required: purpose (what the product is
//              for and for whom), inputs (the input universe it converts /
//              handles), primaryPath (the use every CRITICAL/MAJOR must sit on).
//              Optional: guarantees (output guarantees), outOfScope (input
//              classes explicitly out), degrade (what "degrade gracefully" covers),
//              heuristics (the statistical or heuristic components, whose
//              accuracy is a rate measured on data, not a per-input guarantee)
//   lenses     array of adversary names, e.g. ["architect", "bug-hunter"]
//   graph      optional path to a refreshed code-graph index - reviewers
//              price blast radius from it instead of grepping (fewer turns),
//              the adjudicator uses it to group findings by shared cause and
//              bound each change's radius (cleaner fixes)
//   maxRounds  total reviewer rounds before ROUND_CAP (default 6)
//   maxChanges     advisory plan budget per round (default 3)
//   research   optional - the user's research permission, asked once per review
//              by the main session and carried in `state` once given:
//              {allowed: false} (no means no) or {allowed: true, budget: 1|3|5,
//              used: {<lens>: n}}; absent = not asked. Research covers best
//              practices, paradigms and patterns only: a reviewer requests it,
//              the adjudicator approves it, the main session researches between
//              invocations and passes the updated `used` back here
//   findings   optional, on any invocation - rows from a source outside the
//              lens panel (another review tool, the owner), each with the
//              reviewer finding fields plus a free-text `source`. They reach
//              this invocation's adjudicator with the panel's findings, under
//              the same materiality cap and settled record; the reviewers never
//              see them and `state` does not carry them
// args - re-invocation after applying a PLAN:
//   state         the `state` object from the previous PLAN return, verbatim;
//                 refused when its `contract` is not this script's LOOP_CONTRACT
//   appliedFixes  [{site, summary, files, patch, barGuarantee?}] - what the main
//                 session actually applied (reverts included, as "reverted:
//                 <mechanism>"); `files` lists the touched paths, `patch` is the
//                 path of a file holding the diff of exactly that change - the
//                 confirming reviewers read it instead of the whole delta
//                 (DEF-ADVR-63); `barGuarantee` is the replacement text when the
//                 fix changes a guarantee the bar states, and the same
//                 invocation's args.bar.guarantees must carry it
// args - re-invocation after SHIP, when the user asked for a confirmation round:
//   state         the `state` object from the SHIP return, verbatim, and no
//                 appliedFixes - the round attacks every closure, or repeats
//                 discovery when the review applied no change

if (!args || !args.target || !args.bar || !Array.isArray(args.lenses) || !args.lenses.length) {
  throw new Error('args.target, args.bar and args.lenses are mandatory - the bar is the review\'s scope anchor, refuse to review without one')
}
if (typeof args.bar !== 'object' || !args.bar.purpose || !args.bar.inputs || !args.bar.primaryPath) {
  throw new Error('args.bar must be an object with purpose, inputs and primaryPath - an output-only bar gives reviewers nothing to test materiality against')
}

// A custom adversary is the caller's, not the roster's: `custom:<name>` in
// args.lenses carries its brief in args.customAdversaries. A custom lens with
// no non-empty brief is refused before any spawn, so no reviewer reviews from
// a bare name.
const CUSTOM = args.customAdversaries === undefined ? {} : args.customAdversaries
if (typeof CUSTOM !== 'object' || CUSTOM === null || Array.isArray(CUSTOM)) {
  throw new Error('args.customAdversaries must be an object mapping a custom adversary name to its brief, e.g. {"db-migration": "an expert on schema migrations, locks and rollbacks"}')
}
args.lenses.forEach((lens) => {
  if (!lens.startsWith('custom:')) return
  const name = lens.slice('custom:'.length)
  const brief = CUSTOM[name]
  if (typeof brief !== 'string' || !brief.trim()) {
    throw new Error(`lens ${lens} has no brief - a custom adversary is refused without one; pass args.customAdversaries.${name} as a non-empty string describing the expert`)
  }
})

// The shape of `state` and `appliedFixes` this script reads. Bump it whenever
// either changes, so a state written by another version - or this script run
// from a stale copy - is refused instead of misread (DEF-ADVR-66).
const LOOP_CONTRACT = 6
if (args.state) {
  if (args.state.contract !== LOOP_CONTRACT) {
    throw new Error(`args.state was written under loop contract ${args.state.contract} and this script reads contract ${LOOP_CONTRACT} - the state and the script come from different versions; run the installed adversarial-loop.js and start the review again`)
  }
  const fixes = args.appliedFixes
  const confirmation = args.state.shipped && !fixes
  if (!confirmation && (!Array.isArray(fixes) || !fixes.length || fixes.some((f) => !f.site || !f.summary || !f.patch || !Array.isArray(f.files) || !f.files.length))) {
    throw new Error('args.appliedFixes must list every applied change as {site, summary, files, patch} - files the change touched, patch the path of a file holding the diff of exactly that change; without them a confirming reviewer re-reads the whole delta. Only a confirmation round after SHIP omits them')
  }
  if (!confirmation) {
    const guarantees = Array.isArray(args.bar.guarantees) ? args.bar.guarantees.join('; ') : typeof args.bar.guarantees === 'string' ? args.bar.guarantees : ''
    fixes.forEach((f, i) => {
      if (f.barGuarantee !== undefined && (typeof f.barGuarantee !== 'string' || !f.barGuarantee || !guarantees.includes(f.barGuarantee))) {
        throw new Error(`args.appliedFixes[${i}].barGuarantee must be a non-empty string contained in args.bar.guarantees - a fix that changes a bar guarantee passes the replacement text and the updated bar in the same invocation, or the confirm reviews a clause the code no longer claims`)
      }
    })
  }
}
// Research permission - the user's answer to the one research question per
// review. A yes grants each lens 1, 3 or 5 research units.
const RESEARCH = args.research !== undefined ? args.research : args.state ? args.state.research : null
if (RESEARCH && (typeof RESEARCH.allowed !== 'boolean' || (RESEARCH.allowed && ![1, 3, 5].includes(RESEARCH.budget)) || Object.values(RESEARCH.used || {}).some((n) => !Number.isInteger(n) || n < 0))) {
  throw new Error('args.research must be {allowed: false} or {allowed: true, budget: 1, 3 or 5, used: {<lens>: n}} - the budget is the number of research units the user granted each lens')
}
const TARGET = args.target
const SCOPE = args.scope || 'the named target only'
const BAR = args.bar
const LENSES = args.lenses
const GRAPH = args.graph || null
const MAX_ROUNDS = args.maxRounds || 6
const MAX_CHANGES = args.maxChanges || 3

// An instrument is DATA, never a prescribed command: the caller says what
// exists and where, the agent decides whether and how to use it. Turns are the
// token bill, so a code graph is usually the cheap path to callers and shared
// causes - but a hardcoded tool overfits to the problems it was written for and
// misclassifies the rest, and any one tool drifts on its own timeline.
const graphBlock = GRAPH
  ? `INSTRUMENT AVAILABLE - a refreshed code graph matching HEAD at ${GRAPH}. It answers callers, dependents and whether two sites share one cause faster than grepping. It covers symbols, files and call edges; it does NOT cover CSS rules and rendered geometry, lint config, test bodies, the accessibility tree, browser behaviour or rendered layout. Use it as your method sees fit and point it at that path.`
  : null

// A6: the adjudicator names the layer its instrument did not reach, so a
// finding priced from a graph's silence is visible as such.
const graphGapBlock = GRAPH
  ? `GRAPH GAP: name in \`graphGap\` the layer the graph did not cover that the adjudicated findings turn on - CSS rules and rendered geometry, lint config, test bodies, the accessibility tree, browser behaviour, rendered layout - empty only when the graph held a node for every adjudicated finding's file and symbol.`
  : `GRAPH GAP: no instrument was supplied - say so in \`graphGap\`, and name there the layer the adjudicated findings turn on; never leave it silent.`

// A denied permission reaches both prompts as data, so no turn goes into a
// request nobody will act on.
const researchBlock =
  RESEARCH && RESEARCH.allowed === false ? 'RESEARCH: denied by the user for this review - no research request is acted on.' : null

const FINDINGS_SCHEMA = {
  type: 'object',
  required: ['findings'],
  properties: {
    findings: {
      type: 'array',
      items: {
        type: 'object',
        required: ['severity', 'title', 'file', 'evidence', 'material', 'materiality', 'selfChallenge', 'remedy'],
        properties: {
          severity: { type: 'string', enum: ['CRITICAL', 'MAJOR', 'MINOR'] },
          taste: { type: 'boolean' },
          title: { type: 'string' },
          file: { type: 'string' },
          line: { type: 'integer' },
          evidence: { type: 'string', description: 'what was observed or reproduced, with the exact input; a finding at a cause lists here every symptom it produces' },
          material: { type: 'boolean', description: 'true ONLY when a user on the primary path, with an input inside the input universe, is harmed; false for a technically true defect on an input the product is not for' },
          materiality: { type: 'string', description: 'who is harmed, doing what the product is for, on which input - or NONE and why' },
          selfChallenge: { type: 'string', description: 'the strongest argument against this finding in the context of the whole project - who meets it, what the product loses while it stays unfixed - and why the finding survives it' },
          remedy: { type: 'string', description: 'smallest EDIT that removes the cause, or DEFER; a remedy that would add a pass, plugin, branch, helper, guard, data shape, or a special case for one input (a regex arm, word-list entry or threshold) - or any rule that hides, clips or makes content unreachable (an overflow/clip pairing, clip-path, visibility: hidden, aria-hidden) - opens with NEW MECHANISM, and the clip or hide must name what becomes unreachable and the finding that justifies it' },
          outOfBar: { type: 'boolean', description: 'true when the input class sits outside the stated bar' },
          research: { type: 'string', description: 'one-line best-practice, paradigm or pattern question this finding rests on that no research file carries; empty otherwise' },
          closure: { type: 'string', description: 'confirming rounds only: the closure this finding fails, quoted from the closure list - a closure that is NOT closed, or the closure whose change caused a regression elsewhere (a broken caller or test in a file the change did not touch); empty only when `file` is one of the closure\'s own files' },
        },
      },
    },
    notes: { type: 'string' },
  },
}

// args.findings is checked here, after the schema it is checked against, and
// before any agent spawns: a refused row names its index and its field.
// selfChallenge is a lens's argument against its own finding, so a row from
// outside the panel is accepted without it; one it carries must be a string.
const ROW = { ...FINDINGS_SCHEMA.properties.findings.items }
ROW.required = ROW.required.filter((k) => k !== 'selfChallenge')
const ROWS = args.findings === undefined ? [] : args.findings
if (!Array.isArray(ROWS)) throw new Error('args.findings must be an array of rows, each with source plus the panel finding fields')
ROWS.forEach((f, i) => {
  const field =
    ['source', ...ROW.required].find((k) => typeof (f || {})[k] !== (k === 'source' ? 'string' : ROW.properties[k].type) || f[k] === '') ||
    Object.keys(ROW.properties).find((k) => f[k] !== undefined && (ROW.properties[k].type === 'integer' ? !Number.isInteger(f[k]) : typeof f[k] !== ROW.properties[k].type))
  if (field) throw new Error(`args.findings[${i}] has no valid ${field} - every row carries source plus ${ROW.required.join(', ')}`)
  if (!ROW.properties.severity.enum.includes(f.severity)) throw new Error(`args.findings[${i}] severity ${f.severity} is not one of ${ROW.properties.severity.enum.join(', ')}`)
})

const ADJUDICATION_SCHEMA = {
  type: 'object',
  required: ['ruling', 'changes', 'reverts', 'fixVerdicts', 'fanoutTraced', 'fanoutTotal', 'trajectory', 'trajectoryReason', 'graphGap', 'withoutFix', 'centralCauses'],
  properties: {
    ruling: { type: 'string', enum: ['PROCEED', 'PROCEED_WITH_DEFERRALS', 'STOP'] },
    changes: {
      type: 'array',
      description: 'the change plan, ranked by the materiality of what each answers; EMPTY when no finding warrants a change - that rules the round clean',
      items: {
        type: 'object',
        required: ['answers', 'site', 'change', 'radius', 'newMechanism', 'layers', 'evidence'],
        properties: {
          answers: { type: 'array', items: { type: 'string' }, description: 'finding titles this change closes' },
          site: { type: 'string' },
          change: { type: 'string' },
          radius: { type: 'string', description: 'what it stays inside and what it could break' },
          newMechanism: { type: 'boolean', description: 'true when the change adds a pass, plugin, branch, helper, guard, data shape, or a special case for one input (a regex arm, word-list entry or threshold) that did not exist - new review surface; also true for any rule that hides, clips or makes content unreachable (an overflow/clip pairing, clip-path, visibility: hidden, aria-hidden), whose change must name what becomes unreachable and the finding that justifies it' },
          layers: { type: 'array', items: { type: 'string' }, description: 'the fixes and special-case handling already at this site that this change replaces or removes - an applied change as listed under CHANGES APPLIED, or file:line of handling already in the code; EMPTY when the site holds none' },
          evidence: { type: 'string', description: 'the findings, prior rulings (round and entry) and code sites (file:line) this change rests on' },
        },
      },
    },
    reverts: {
      type: 'array',
      description: 'mechanisms a previous plan introduced that this round removes instead of refining; EMPTY when nothing loop-introduced is reverted',
      items: {
        type: 'object',
        required: ['mechanism', 'site', 'dissolves', 'defers'],
        properties: {
          mechanism: { type: 'string', description: 'the applied change being removed, as listed under CHANGES APPLIED' },
          site: { type: 'string' },
          dissolves: { type: 'array', items: { type: 'string' }, description: 'this round\'s finding titles that cease to exist once the mechanism is gone' },
          defers: { type: 'array', items: { type: 'string' }, description: 'the original finding(s) the mechanism answered, now deferred with a reason' },
        },
      },
    },
    fixVerdicts: {
      type: 'array',
      description: 'one keep, revert or refine verdict with its reason for every applied change listed under CHANGES APPLIED; a revert verdict removes that mechanism through reverts; EMPTY only when no change was applied',
      items: {
        type: 'object',
        required: ['fix', 'verdict', 'reason'],
        properties: {
          fix: { type: 'string', description: 'the applied change this verdict judges, as listed under CHANGES APPLIED' },
          verdict: { type: 'string', enum: ['keep', 'revert', 'refine'] },
          reason: { type: 'string', description: 'the evidence weighed - a finding the prior record refuted, this round\'s finding, or the owner\'s new evidence' },
        },
      },
    },
    deferred: {
      type: 'array',
      description: 'confirmed-but-deferred, each with its reason and the owner decision it waits on',
      items: {
        type: 'object',
        required: ['finding', 'reason'],
        properties: {
          finding: { type: 'string', description: 'the finding title deferred' },
          reason: { type: 'string', description: 'why it is deferred and what stays live' },
          ownerDecision: { type: 'string', description: 'the design question and the decision that must answer it; empty only when no owner decision is open - a change whose cause depends on it is not planned' },
        },
      },
    },
    refuted: { type: 'array', items: { type: 'string' }, description: 'findings refuted, each with the findings, prior rulings and code sites (file:line) the refutation rests on - immaterial findings land here with their withoutFix judgment' },
    fanoutTraced: { type: 'integer', description: 'how many of this round\'s findings sit in code a previous plan\'s applied fix introduced' },
    fanoutTotal: { type: 'integer' },
    trajectory: { type: 'string', enum: ['converging', 'spiralling'], description: 'your judgment of the loop from the prior rulings and this round: converging when the delta shrinks, the worst severity falls and the plan edits what exists; spiralling when findings sit in mechanisms a previous plan added and the plan enlarges or refines them, or severity holds or rises across rounds; the judgment covers the plan and the invocation\'s applied delta, and the reason is persisted in the ruling' },
    trajectoryReason: { type: 'string', description: 'one line saying why - the evidence weighed, fanoutTraced/fanoutTotal and this invocation\'s appliedFixes included' },
    graphGap: { type: 'string', description: 'the layer the graph did not cover that the adjudicated findings turn on (CSS rules and rendered geometry, lint config, test bodies, the accessibility tree, browser behaviour, rendered layout); empty only when the graph held a node for every adjudicated finding\'s file and symbol; "no instrument was supplied" when no graph was given' },
    withoutFix: { type: 'array', description: 'one entry per adjudicated finding: the final product with the report and the fix it would bring both removed', items: { type: 'object', required: ['finding', 'worseOff'], properties: { finding: { type: 'string', description: 'the finding title' }, worseOff: { type: 'string', description: 'who is worse off without the report and its fix - who, doing what, on which input - or nobody' } } } },
    centralCauses: { type: 'array', description: 'each larger cause shared by this round\'s findings and the prior record (rulings, closures, deferrals, refuted findings); EMPTY when no shared cause is found', items: { type: 'object', required: ['cause', 'site', 'symptoms'], properties: { cause: { type: 'string' }, site: { type: 'string', description: 'file:line of the cause' }, symptoms: { type: 'array', items: { type: 'string' }, description: 'each finding this cause produces - its title, its round and prior ruling (planned, closed, deferred or refuted) and its file:line' } } } },
    research: {
      type: 'array',
      description: 'the reviewer research requests you approve; EMPTY when none is approved',
      items: {
        type: 'object',
        required: ['lens', 'question', 'reason'],
        properties: {
          lens: { type: 'string' },
          question: { type: 'string' },
          reason: { type: 'string', description: 'the ruling the answer could change' },
        },
      },
    },
  },
}

// Severity tally - REPORTING ONLY; reviewer prose verdicts are never consumed.
const severityTally = (findings) =>
  ['CRITICAL', 'MAJOR', 'MINOR'].map((s) => `${s}:${findings.filter((f) => f.severity === s).length}`).join(' ')

// Materiality cap - SCOPE, not blocking.
const capImmaterial = (findings) => {
  let capped = 0
  findings.forEach((f) => {
    if (f.material === false && f.severity !== 'MINOR') {
      Object.assign(f, { severity: 'MINOR', outOfBar: true, cappedFrom: f.severity })
      capped += 1
    }
  })
  if (capped) log(`materiality cap: ${capped} immaterial finding(s) reduced to MINOR/outOfBar`)
  return findings
}

// DEF-ADVR-47: a null return is a DEAD agent, never an empty review. A round
// whose whole panel died must not reach the clean path - it reviewed nothing.
const panelDied = (perLens) => perLens.every((rep) => !rep)
let panelDeath = null
const runPanelChecked = async (phase, body) => {
  const raw = await runPanel(phase, body)
  if (panelDied(raw)) panelDeath = { phase, lenses: LENSES.length }
  return raw
}

// One finding reported twice: the same title, case-insensitive and trimmed
// (DEF-ADVR-80). A shared file and a line within 25 is NOT a duplicate - two
// different findings 20 lines apart in one file both reach the adjudicator.
// sameFile still treats a path one reviewer gives absolute and another
// relative as one file, for the settled record.
const sameFile = (a, b) => {
  const x = (a || '').replace(/\\/g, '/')
  const y = (b || '').replace(/\\/g, '/')
  return !!x && !!y && (x === y || x.endsWith(`/${y}`) || y.endsWith(`/${x}`))
}
const sameSite = (a, b) =>
  a.title.toLowerCase().trim() === b.title.toLowerCase().trim()

const mergeFindings = (perLens) => {
  const rows = []
  perLens.forEach((rep, i) => {
    ;(rep && rep.findings ? rep.findings : []).forEach((f) => {
      const hit = rows.find((r) => sameSite(r, f))
      if (hit) {
        // The first row's fields stay primary and every merged lens's text is
        // kept in `also`, so the adjudicator sees all of it (DEF-ADVR-80).
        ;(hit.also = hit.also || []).push({ lens: LENSES[i], evidence: f.evidence, remedy: f.remedy, selfChallenge: f.selfChallenge })
        hit.lenses.push(LENSES[i])
        // A CRITICAL from a lens that marked the finding immaterial never lifts
        // the row - the cap reads only the primary row's material (DEF-ADVR-91).
        if (f.severity === 'CRITICAL' && f.material !== false && hit.severity !== 'CRITICAL') Object.assign(hit, { severity: 'CRITICAL' })
        // A material lens's scope claim replaces an immaterial primary's, so
        // the lens order cannot cap a finding the panel rates material.
        if (f.material !== false && hit.material === false) Object.assign(hit, { material: true, materiality: f.materiality, outOfBar: false, severity: f.severity, file: f.file, line: f.line })
      } else {
        rows.push(Object.assign({}, f, { lenses: [LENSES[i]] }))
      }
    })
  })
  return capImmaterial(rows)
}

// Rows from args.findings join after the pin filter, so a confirming round
// keeps a row outside the applied delta. A row merges whole into a lens
// finding of the same title under `also`; the lens finding's own fields stay
// primary.
const addRows = (rows) => {
  const panel = rows.slice()
  capImmaterial(ROWS.map((f) => Object.assign({}, f))).forEach((f) => {
    const hit = panel.find((r) => sameSite(r, f))
    if (!hit) return rows.push(f)
    ;(hit.also = hit.also || []).push(f)
  })
  return rows
}

const barBlock = [
  `BAR (the product bar - severity is judged against THIS, not against all inputs in the world):`,
  `PURPOSE (what the product is for, and for whom): ${BAR.purpose}`,
  `INPUT UNIVERSE (what it handles - anything outside is out of bar): ${BAR.inputs}`,
  `PRIMARY PATH (every CRITICAL or MAJOR must sit on it): ${BAR.primaryPath}`,
  BAR.guarantees ? `GUARANTEES (on the primary path, for the input universe): ${BAR.guarantees}` : null,
  BAR.outOfScope ? `OUT OF SCOPE (explicitly): ${BAR.outOfScope}` : null,
  BAR.degrade ? `DEGRADE GRACEFULLY COVERS: ${BAR.degrade}` : null,
  BAR.heuristics ? `HEURISTIC COMPONENTS (accuracy is a rate measured on data - one misread input is not a finding unless it crashes, regresses against HEAD or breaks a guarantee): ${BAR.heuristics}` : null,
  `The script caps material=false at MINOR/outOfBar whatever the reproduction shows.`,
]
  .filter(Boolean)
  .join('\n')

const customLens = (lens) => lens.startsWith('custom:')
const customBrief = (lens) => CUSTOM[lens.slice('custom:'.length)]

const reviewerPrompt = (lens, body, confirming) =>
  [
    customLens(lens)
      ? `Adversary lens: ${lens} - a CUSTOM adversary supplied by the caller, not a shipped lens. Adopt that persona exactly, refined from the brief below.`
      : `Adversary lens: ${lens}. Adopt that persona file exactly.`,
    confirming
      ? `TARGET (reviewed in full in round 1 - orientation only; do not re-read it): ${TARGET}`
      : `TARGET: ${TARGET}`,
    `SCOPE: ${SCOPE}`,
    barBlock,
    graphBlock,
    researchBlock,
    body,
    customLens(lens) ? `CUSTOM ADVERSARY BRIEF: ${customBrief(lens)}` : null,
    `Return your findings through the structured output tool; no prose report.`,
  ]
    .filter(Boolean)
    .join('\n\n')

// The label is the ledger key: the harness records it beside each spawn's
// transcript, so `<stage>:<lens>` is what lets a finished round be read per
// stage and per adversary rather than per opaque agent id. Keep the shape.
const runPanel = (phase, body) =>
  parallel(
    LENSES.map((lens) => () =>
      agent(reviewerPrompt(lens, body, phase === 'Confirm'), {
        label: `${phase.toLowerCase()}:${lens}`,
        phase,
        schema: FINDINGS_SCHEMA,
        agentType: 'devils-advocate:adversarial-reviewer',
      })
    )
  )

// --- Loop state, threaded across invocations via the PLAN return ----------
const S = args.state || null
const history = S ? S.history : []
const allDeferred = S ? S.deferred : []
const allRefuted = S ? S.refuted : []
const rulings = S ? S.rulings : []
const closures = S ? S.closures : []
const settled = S ? S.settled : []
let round = S ? S.round : 0

const newDelta = (S && args.appliedFixes) || []
newDelta.forEach((f) => closures.push({ round, site: f.site, summary: f.summary, files: f.files, patch: f.patch, barGuarantee: f.barGuarantee }))

const stateOut = () => ({
  contract: LOOP_CONTRACT,
  round,
  history,
  deferred: allDeferred,
  refuted: allRefuted,
  rulings,
  closures,
  settled,
  research: RESEARCH,
})

// Research routing - the adjudicator approves each request on merit; the
// user's permission decides where an approved one goes. Denied: dropped and
// logged. The lens's budget used up: a suggestion the user may accept.
// Otherwise: the queue the main session checks against the cache first.
const research = { queue: [], suggestions: [] }
const routeResearch = (approved) => {
  const denied = RESEARCH && RESEARCH.allowed === false
  const seen = new Set()
  ;(approved || []).forEach((r) => {
    const key = `${r.lens}|${(r.question || '').toLowerCase().trim()}`
    if (denied || !LENSES.includes(r.lens) || !r.question || seen.has(key)) return
    seen.add(key)
    const spent = RESEARCH && (RESEARCH.used || {})[r.lens] >= RESEARCH.budget
    ;(spent ? research.suggestions : research.queue).push(r)
  })
  if (denied && approved && approved.length) log(`research: ${approved.length} approved request(s) dropped - the user denied research for this review`)
  else if (research.queue.length || research.suggestions.length) log(`research: ${research.queue.length} queued, ${research.suggestions.length} suggested`)
}

// The adjudicator starts fresh every round (new spawn, no memory) - this
// record IS its continuity, threaded into every adjudication prompt so a
// refuted finding is not re-litigated and a deferral is not forgotten.
const priorRecord = () =>
  [
    `PRIOR ADJUDICATIONS (you start fresh each round - this record is your own continuity; do not re-litigate what it settled unless this round brings NEW evidence):`,
    `Rulings: ${rulings.length ? rulings.map((r) => `round ${r.round} ${r.ruling} (${r.changes} changes, ${r.reverts} reverts, ${r.appliedDelta || 0} applied, fanout ${r.fanout}, ${r.trajectory} - ${r.trajectoryReason})`).join('; ') : '(none - first adjudication)'}`,
    `Refuted (stay refuted absent new evidence):`,
    allRefuted.length ? allRefuted.map((r) => `- ${r}`).join('\n') : '(none)',
    `Deferred (stay deferred absent new evidence; do not silently promote):`,
    allDeferred.length
      ? allDeferred
          .map((d) => `- ${d.finding}: ${d.reason}${d.ownerDecision ? ` [OWNER DECISION OPEN: ${d.ownerDecision} - a change whose cause depends on it is not planned]` : ''}`)
          .join('\n')
      : '(none)',
    `Bar guarantees changed by applied fixes (the bar states the replacement):`,
    closures.filter((c) => c.barGuarantee).length
      ? closures.filter((c) => c.barGuarantee).map((c) => `- ${c.site}: ${c.barGuarantee}`).join('\n')
      : '(none)',
    `Fix verdicts on applied changes:`,
    rulings.some((r) => (r.fixVerdicts || []).length)
      ? rulings
          .filter((r) => (r.fixVerdicts || []).length)
          .map((r) => r.fixVerdicts.map((v) => `round ${r.round} ${v.fix}: ${v.verdict} - ${v.reason}`).join('; '))
          .join('; ')
      : '(none)',
    `Without-fix judgments:`,
    rulings.flatMap((r) => (r.withoutFix || []).map((w) => `round ${r.round} ${w.finding}: ${w.worseOff}`)).join('; ') || '(none)',
    `Central causes found in earlier rounds:`,
    rulings.flatMap((r) => (r.centralCauses || []).map((c) => `round ${r.round} ${c.cause} at ${c.site} - symptoms: ${c.symptoms.join(' | ')}`)).join('; ') || '(none)',
  ].join('\n')

// A confirm runs only on a re-invocation. After a PLAN the contract check
// above guarantees at least one applied fix with its files and patch; a
// confirmation round after SHIP carries none and attacks every closure.
const confirmBody = () =>
  [
    `This is a CONFIRMING round, pinned - not a fresh sweep. Two jobs only:`,
    `1. Reproduce each closure below and verify the defect is gone - a closure that is NOT closed is reported with its text in the \`closure\` field.`,
    `2. Attack what the applied changes could have broken - the applied delta is your only attack surface; do not review code the changes did not touch. A regression the change caused outside its own files - a caller, a test - is reported with the causing closure quoted in \`closure\`; the filter keeps a finding by that field, so an unnamed closure means the finding is discarded.`,
    `TURN BUDGET: read the patch of each NEWEST DELTA entry, then only the lines a closure you reproduce needs; run the test command once if one is named; report. Never re-read the whole delta - no diff against the base, no re-reading of documents the target names - it was reviewed in full in round 1. Do not rebuild the inventory, do not audit prose, naming, comments or test style, do not write scratch specs beyond what reproduces a closure. The script DISCARDS any finding that is taste, sits outside the applied delta without naming a failing closure, or repeats a finding already ruled at a site no fix has touched since - do not spend turns producing one.`,
    `CLOSURES (all applied so far):`,
    closures.map((c) => `- ${c.site}: ${c.summary} [patch: ${c.patch}]`).join('\n'),
    newDelta.length
      ? `NEWEST DELTA (this invocation's attack surface - read these patches first):\n${newDelta.map((c) => `- ${c.site}: ${c.summary} [${c.files.join(', ')}] patch: ${c.patch}`).join('\n')}`
      : `NEWEST DELTA: none - the previous round shipped and nothing changed since. The user asked for this confirmation round, so every closure above is the attack surface.`,
  ].join('\n')

// Confirm-round filter - SCOPE, not blocking.
const stem = (p) => (p || '').split('/').pop().replace(/\.[^.]+$/, '').toLowerCase()
const inDelta = (f) => {
  const s = stem(f.file)
  if (!s) return false
  return closures.some(
    (c) => (c.files || []).some((p) => stem(p) === s) || (c.site || '').toLowerCase().includes(s)
  )
}
const pinFilter = (findings) => {
  const kept = []
  const dropped = []
  findings.forEach((f) => {
    if (!f.taste && ((f.closure && f.closure.trim()) || inDelta(f))) kept.push(f)
    else dropped.push(f)
  })
  if (dropped.length) {
    log(`confirm filter: ${dropped.length} finding(s) discarded - taste or outside the applied delta: ${dropped.map((d) => d.title).join(' | ')}`)
    history.push({ round, kind: 'confirm-filter', discarded: dropped.map((d) => `${d.file}: ${d.title}`) })
  }
  return kept
}

// Settled record - SCOPE, not blocking. A finding the adjudicator ruled
// without a change stays ruled while no fix applied since that ruling has
// touched its file; a later finding at that site is discarded unless it names
// a closure it fails (DEF-ADVR-64). The site is the title AND the file: a
// title ruled at one file does not silence the same title at another
// (DEF-ADVR-92), and the finding's own file decides touchedSince, so a file a
// fix touched since the ruling is judged again (DEF-ADVR-93).
const touchedSince = (s) => closures.some((c) => c.round >= s.round && c.files.some((p) => sameFile(p, s.file)))
const settledFilter = (findings) => {
  const kept = []
  const dropped = []
  findings.forEach((f) => {
    const ruled = !(f.closure && f.closure.trim()) && settled.some((s) => sameSite(s, f) && sameFile(s.file, f.file) && !touchedSince(s))
    ;(ruled ? dropped : kept).push(f)
  })
  if (dropped.length) {
    log(`settled filter: ${dropped.length} finding(s) discarded - already ruled at a site no fix has touched since: ${dropped.map((d) => d.title).join(' | ')}`)
    history.push({ round, kind: 'settled-filter', discarded: dropped.map((d) => `${d.file}: ${d.title}`) })
  }
  return kept
}

// --- The one panel of this invocation -------------------------------------
if (S && round >= MAX_ROUNDS) {
  // No adjudicator runs here, so the rows would vanish silently; name them in
  // the log and carry them back so the main session can judge them later
  // (DEF-ADVR-90).
  if (ROWS.length) log(`round cap: ${ROWS.length} finding row(s) from args.findings never judged: ${ROWS.map((f) => f.title).join(' | ')}`)
  return { status: 'ROUND_CAP', reason: `${round} reviewer rounds reached maxRounds ${MAX_ROUNDS} - the last applied delta is unconfirmed; put it to the user`, rounds: round, history, findings: [], rows: ROWS, closures, deferred: allDeferred, refuted: allRefuted, research, state: stateOut() }
}

let findings
round += 1
// No closure means no change was ever applied: the first round, or a
// confirmation round after a review that shipped without a PLAN - discovery.
if (!closures.length) {
  phase('Discover')
  log(`round ${round} discovery (loop contract ${LOOP_CONTRACT}): ${LENSES.join(', ')} over ${TARGET}`)
  findings = settledFilter(addRows(mergeFindings(
    await runPanelChecked(
      'Discover',
      `This is a discovery round: the full scope against the bar.`
    )
  )))
  history.push({ round, kind: 'discover', findings: findings.length, severities: severityTally(findings) })
} else {
  log(`round ${round} confirming (loop contract ${LOOP_CONTRACT}): pinned to ${closures.length} closure(s), ${newDelta.length} new`)
  findings = settledFilter(addRows(pinFilter(mergeFindings(await runPanelChecked('Confirm', confirmBody())))))
  history.push({ round, kind: 'confirm', findings: findings.length, severities: severityTally(findings) })
}

if (panelDeath)
  return { status: 'PANEL_DIED', reason: `every reviewer in the ${panelDeath.phase} panel died - this round reviewed NOTHING; relaunch it, never read it as clean`, round, history, findings: [], closures, deferred: allDeferred, refuted: allRefuted, research, state: stateOut() }

if (findings.length) {
  // --- Adjudicate: always, on every finding - the adjudicator decides ------
  const adj = await agent(
    [
      `You adjudicate adversarial-review findings for ${TARGET}.`,
      barBlock,
      graphBlock,
      graphGapBlock,
      researchBlock,
      priorRecord(),
      `FINDINGS (round ${round}, ${findings.length}: ${severityTally(findings)}; findings carrying cappedFrom were reduced by the script for material=false${ROWS.length ? '; a finding carrying source, or an also entry with source, came from outside the lens panel (another review tool, the owner) and is judged against the same bar' : ''}):`,
      JSON.stringify(findings, null, 2),
      `CHANGES APPLIED IN PREVIOUS ROUNDS (the revert candidates; fanoutTraced counts against these; rule one keep, revert or refine verdict with its reason on each, under fixVerdicts):`,
      closures.length ? closures.map((c) => `round ${c.round} ${c.site}: ${c.summary}`).join('\n') : '(none - round 1)',
      `CHANGE BUDGET: ${MAX_CHANGES}`,
      `TRAJECTORY: judge it - converging or spiralling - and say why; two of the last three refining rounds you judge spiralling stop the loop.`,
    ]
      .filter(Boolean)
      .join('\n\n'),
    { label: `adjudicate:r${round}`, phase: 'Adjudicate', schema: ADJUDICATION_SCHEMA, agentType: 'devils-advocate:adjudicator', effort: 'max' }
  )
  if (!adj)
    return { status: 'ADJUDICATOR_DIED', round, history, findings, closures, deferred: allDeferred, refuted: allRefuted, research, state: stateOut() }
  routeResearch(adj.research)
  // A4: every closure carries a keep, revert or refine verdict; a revert
  // verdict enters the plan's reverts through the one closure it names. The
  // listed line, the summary and the site are one match set; an ambiguous or
  // unmatched verdict is logged and fabricates no revert.
  const fixVerdicts = adj.fixVerdicts || []
  const reverts = (adj.reverts || []).slice()
  fixVerdicts.forEach((v) => {
    if (v.verdict !== 'revert') return
    const matches = closures.filter((c) => c.site === v.fix || c.summary === v.fix || `round ${c.round} ${c.site}: ${c.summary}` === v.fix)
    if (matches.length !== 1) {
      log(`round ${round} revert verdict: "${v.fix}" matches ${matches.length} applied change(s) - no revert pushed`)
      return
    }
    const closure = matches[0]
    if (!reverts.some((r) => r.site === closure.site && r.mechanism === closure.summary)) reverts.push({ mechanism: closure.summary, site: closure.site, dissolves: [], defers: [] })
  })
  allDeferred.push(...(adj.deferred || []))
  allRefuted.push(...(adj.refuted || []))
  // Every finding no planned change answers is now ruled - refuted, deferred
  // or taste - and the settled record keeps its site for the next confirm.
  const answered = new Set(adj.changes.flatMap((c) => c.answers || []).map((a) => a.toLowerCase().trim()))
  findings
    .filter((f) => !answered.has(f.title.toLowerCase().trim()))
    .forEach((f) => settled.push({ round, file: f.file, line: f.line, title: f.title }))
  rulings.push({ round, ruling: adj.ruling, changes: adj.changes.length, reverts: reverts.length, fixVerdicts, fanout: `${adj.fanoutTraced}/${adj.fanoutTotal}`, trajectory: adj.trajectory, trajectoryReason: adj.trajectoryReason, appliedDelta: newDelta.length, graphGap: adj.graphGap, withoutFix: adj.withoutFix, centralCauses: adj.centralCauses })
  log(`round ${round} adjudicated: ${adj.ruling}, ${adj.changes.length} changes, ${reverts.length} reverts, fanout ${adj.fanoutTraced}/${adj.fanoutTotal}, ${adj.trajectory} - ${adj.trajectoryReason}`)
  const mechanisms = adj.changes.filter((c) => c.newMechanism)
  if (mechanisms.length) log(`round ${round}: ${mechanisms.length} change(s) add a NEW MECHANISM - veto at PLAN unless each answers a material CRITICAL/MAJOR: ${mechanisms.map((m) => m.site).join(' | ')}`)
  if (adj.changes.length > MAX_CHANGES) log(`round ${round}: plan carries ${adj.changes.length} changes against a budget of ${MAX_CHANGES} - apply the top ${MAX_CHANGES}, defer the rest`)
  if (adj.ruling === 'STOP') {
    return { status: 'STOP', reason: 'adjudicator: the loop is generating its own work - re-model instead of another round - `reverts` is the adjudicator\'s list ({mechanism, site, dissolves, defers}); when the adjudicator ruled none it is every applied change in closure shape ({site, summary, files}) - revert each whose summary does not start "reverted:" (those are reverts already applied, not mechanisms), defer what it answered', round, history, findings, reverts: reverts.length ? reverts : closures, closures, deferred: allDeferred, refuted: allRefuted, research, state: stateOut() }
  }
  // The stop is the adjudicator's judgment, not a ratio: two of the last
  // three rounds it calls spiralling while still ordering changes or reverts,
  // or while this invocation applied a delta the plan leaves in place. A
  // window, not a streak - one converging round between two spiralling ones
  // reset a streak and the stop never fired (DEF-ADVR-74). A clean round ships
  // before it can count (DEF-ADVR-46); the fanout ratio is evidence the
  // adjudicator cites, never the gate (DEF-ADVR-50).
  const spiralling = rulings.slice(-3).filter((r) => r.trajectory === 'spiralling' && (r.changes > 0 || r.reverts > 0 || r.appliedDelta > 0))
  if (adj.trajectory === 'spiralling' && (adj.changes.length > 0 || reverts.length > 0 || newDelta.length > 0) && spiralling.length >= 2) {
    // Revert candidates: what the adjudicator ruled ({mechanism, site,
    // dissolves, defers}), else every applied change in closure shape
    // ({site, summary, files}) - the findings live in the loop's own fixes
    // by definition; entries whose summary starts "reverted:" are reverts
    // already applied and are skipped by the main session.
    return { status: 'FANOUT_STOP', reason: 'the adjudicator judged the loop spiralling in two of the last three rounds (' + adj.trajectoryReason + ') - revert the listed mechanisms, defer what they answered, then re-model if anything material remains - `reverts` is the adjudicator\'s list ({mechanism, site, dissolves, defers}); when the adjudicator ruled none it is every applied change in closure shape ({site, summary, files}) - revert each whose summary does not start "reverted:" (those are reverts already applied, not mechanisms), defer what it answered', round, history, findings, reverts: reverts.length ? reverts : closures, closures, deferred: allDeferred, refuted: allRefuted, research, state: stateOut() }
  }

  if (adj.changes.length || reverts.length) {
    // --- Exit with the PLAN: the workflow NEVER edits the tree ------------
    return {
      status: 'PLAN',
      reverts,
      mechanisms,
      plan: adj.changes,
      fanout: `${adj.fanoutTraced}/${adj.fanoutTotal}`,
      trajectory: adj.trajectory,
      instructions:
        'Apply ONLY this plan in the main session: first `reverts` (remove each listed mechanism, record its deferred originals), then `plan` - these exact changes, smallest radius, nothing else; do not apply reviewer remedies the plan does not name. Read `mechanisms` before applying: each adds review surface and is yours to veto unless it answers a material CRITICAL/MAJOR. As you apply each change, write the diff of exactly that change to a file - the uncommitted tree cannot separate it from earlier rounds. Run the test suite. Then re-invoke this workflow with args.state set to the `state` object below, verbatim, and args.appliedFixes = [{site, summary, files, patch}] describing what you actually applied, reverts included - `files` the paths the change touched, `patch` the path of its diff file; record each applied revert with summary starting "reverted: <mechanism>"; STOP and FANOUT_STOP skip those entries. The script refuses a re-invocation without files and patch; the next round is a pinned confirm that reads exactly those patches. Handle a non-empty `research.queue` or `research.suggestions` per the skill before re-invoking, and pass the permission as args.research.',
      round,
      history,
      closures,
      deferred: allDeferred,
      refuted: allRefuted,
      research,
      state: stateOut(),
    }
  }

  // Adjudicator ruled the round clean: every finding refuted, deferred or taste.
  log(`round ${round} adjudicated clean - no change warranted`)
} else {
  log(`round ${round} clean - no findings`)
}

// One clean round ships: nothing edits the tree inside the workflow, so a
// panel run now would review exactly the code this one did (DEF-ADVR-65).
// Whether to run one confirmation round anyway is the user's decision.
return {
  status: 'SHIP',
  rounds: round,
  instructions:
    'One clean round is enough. Ask the user whether to accept it or to run one confirmation round, and recommend one from the complexity of the campaign. On a confirmation round, re-invoke with args.state set to the `state` object below, verbatim, and no args.appliedFixes: the round attacks every closure, or repeats discovery when the review applied no change.',
  history,
  openFindings: findings,
  closures,
  deferred: allDeferred,
  refuted: allRefuted,
  research,
  state: Object.assign(stateOut(), { shipped: true }),
}
