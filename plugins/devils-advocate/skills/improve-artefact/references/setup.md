# Setup: persona and fact repository

Write only what is missing beside the artefact. The persona comes first.

## Persona

### Source A: User-provided seed

Seed document (evaluation, review) alongside the artefact. Infer persona from tone, priorities. Confirm with user.

### Source B: User describes persona

Take what the request already says. Ask ALL that is missing in ONE message:

"Describe the toughest reader for this document:
1. Who are they? (role, seniority)
2. What do they care about most? (cost, risk, timeline, compliance, quality)
3. Style? (data-driven, gut-feel, political, legalistic)
4. Default bias? (skeptical, risk-averse, cost-focused)
5. What triggers them? (blame-shifting, excuses, missing numbers)
6. What can they do? (approve, reject, escalate)"

### Source C: No seed or persona

**MUST ask.** Never proceed with generic concerns. One message:

"No persona provided. Either:
(a) Describe toughest reader (role, priorities, biases), OR
(b) List 2-4 roles and I'll build a composite devil"

For groups: merge priorities (union), harshest bias per persona, weight likelihood by which persona raises each concern.

### Persona documentation

Write to `devils_advocate.md`:

```markdown
# Devil's Advocate - [Project Name]

## The Devil

**Role**: [title and context]
**Cares about**: [2-3 priorities in order]
**Style**: [how they process information]
**Default bias**: [their starting stance]
**Triggers**: [what makes them react negatively]
**Decision**: [what they can do with the document]
**Source**: [seed-inferred / user-described / composite]

---
```

## Facts

Scan sources. Extract verifiable claims with sources. If `fact_repository.md` exists, read it and write only the new entries, under its headings. Otherwise create it:

```markdown
# Fact Repository - [Project Name]

No interpretation - just facts.

## Document facts
- [Claim with source reference]
- Source: [document, section/line]

## Contract clauses
> *"Exact quote from contract/SOW"*
- Source: [document name, section/line reference]

## User-provided facts
- [Fact as stated by user]
- Source: user input

## Data facts
- [Metric or measurement]
- Source: [report, dataset]

## Historical facts
- [Decision, event, or timeline fact]
- Source: [meeting notes, email, git history]
```

**Rules**:
- Verbatim quotes for legal/contract text
- Separate user-provided from document-extracted

## The message that asks for the reader

Your whole answer while the reader is unknown. It starts with part 1 and ends with part 4:

1. The question who the toughest reader is, worded as in Source B or C
2. The text for `fact_repository.md`, in the format and under the rules of Facts
3. The documents still missing as a source, one line each
4. The last line: "Weak points come with the score, once I know who reads this."

A weak point under another name is a concern without a persona: it says what you would attack, not what this reader would. This holds also when the text goes out tomorrow and the user is about to leave. Before you send, delete every line of these kinds:

- "Before you go", "Heads-up", "One thing to check before it goes out"
- "What the files show", "Early findings", "What I can already see"
- "The text cites no evidence", "Your strongest point is missing"
- a judgement beside a missing document: "without it, this argument is weak"
