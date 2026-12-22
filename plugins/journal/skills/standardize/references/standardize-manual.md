# Standardize - manual procedure

The per-entry walk behind `journal-tools standardize --all`. Use it to inspect one subprocess prompt or step through one decision after `--all` logged a `SKIP`; for everything else, run `--all`.

Rules for every subprocess you start yourself (`--all` enforces them in code):

- `env -u CLAUDECODE` on every call (in Python: `env={k: v for k, v in os.environ.items() if k != "CLAUDECODE"}`). Without this the SDK hangs on file ops
- `--no-session-persistence` on every call. The decisions are one-shot and never resumed; without the flag each one leaves a JSONL file under `~/.claude/projects/<slug>/`
- `--max-turns 3`. The task is a single decision; more turns means the subprocess is wandering
- ONE subprocess per entry. Several entries in one prompt let the subprocess drift across boundaries
- On a usage-policy refusal (`violate our Usage Policy` in the decision file) retry once with `--model sonnet`, the alias: a dated id stops working when that model is retired. The default model occasionally flags benign technical bodies (long file-path lists, words like FAIL / kill / inject as plain prose). If Sonnet also refuses, report the entry and skip; no further model swaps

### 1. List repair candidates

```bash
journal-tools standardize .claude/JOURNAL.md --list
```

Emits a JSON array, one object per entry needing repair:

```json
[
  {
    "number": 116,
    "line_start": 27,
    "line_end": 29,
    "word_count": 303,
    "has_extended_marker": false,
    "action_needed": "decide",
    "task_line": "116. **Task - ...** (...): ...<br>",
    "body": "..."
  }
]
```

`action_needed` is one of:
- `drop_marker` - deterministic, no subprocess needed.
- `decide` - subprocess decides EXTENDED vs CONDENSE.
- `condense` - body > extended-max, subprocess must condense (marker may stay).

### 2. Drop spurious markers first (no subprocess needed)

For every entry where `action_needed == "drop_marker"`:

```bash
journal-tools standardize .claude/JOURNAL.md --apply <N> --decision drop-marker
```

Idempotent. Confirm via the CLI's own response: `entry N: dropped [Extended] marker -> now Standard (W words)`.

### 3. Decide-or-condense via ACP subprocess (one per entry)

For every remaining entry (`decide` or `condense`):

**3a. Render the prompt** for entry N:

```bash
journal-tools standardize .claude/JOURNAL.md --prompt <N> > /tmp/standardize-<N>.prompt.txt
```

**3b. Spawn a focused `claude -p` subprocess** under the rules above. `2>/dev/null` keeps the harmless "no stdin data received" warning out of the decision file:

```bash
# Attempt 1: default model.
env -u CLAUDECODE claude -p "$(cat /tmp/standardize-<N>.prompt.txt)" \
  --output-format text \
  --dangerously-skip-permissions \
  --max-turns 3 \
  --no-session-persistence \
  > /tmp/standardize-<N>.decision.txt 2>/dev/null

# Soft landing: on "violate our Usage Policy" refusal, retry with the sonnet alias.
if grep -q "violate our Usage Policy" /tmp/standardize-<N>.decision.txt; then
  env -u CLAUDECODE claude -p "$(cat /tmp/standardize-<N>.prompt.txt)" \
    --output-format text \
    --dangerously-skip-permissions \
    --max-turns 3 \
    --model sonnet \
    --no-session-persistence \
    > /tmp/standardize-<N>.decision.txt 2>/dev/null
fi
```

The subprocess reads only the prompt (system header + per-entry user template), makes one decision, returns one of three exact formats:

- `DECISION: EXTENDED` - mark the entry as Extended, no body change.
- `DECISION: CONDENSE\nBODY:\n<rewritten body>` - replace the Result paragraph.
- `DECISION: DROP_MARKER` - shouldn't fire here (step 2 already handled these) but accept it idempotently.

**3c. Parse the subprocess output** and apply via the CLI:

For `DECISION: EXTENDED`:
```bash
journal-tools standardize .claude/JOURNAL.md --apply <N> --decision extended
```

For `DECISION: CONDENSE`:
```bash
# Strip the leading "DECISION: CONDENSE\nBODY:\n" header from the subprocess output
sed -n '/^BODY:$/,$p' /tmp/standardize-<N>.decision.txt | tail -n +2 > /tmp/standardize-<N>.body.txt
journal-tools standardize .claude/JOURNAL.md --apply <N> --decision condense --body-file /tmp/standardize-<N>.body.txt
```

The CLI auto-drops the `[Extended]` marker if the condensed body falls below `EXTENDED_MIN` (150 words) - no second call needed.

For `DECISION: DROP_MARKER`:
```bash
journal-tools standardize .claude/JOURNAL.md --apply <N> --decision drop-marker
```

### 4. Validate

After every entry is processed, re-run the validator:

```bash
journal-tools check .claude/JOURNAL.md
```

Exit 0 + no warnings = clean. Any remaining warning = the subprocess produced a non-compliant body (e.g. condensed but still > 150 without marker). Do not retry by hand - re-run `--all`; if it still fails, surface the entry's body + the subprocess's last response to the user.

### 5. Report

Print one line per entry processed:
```
entry N: <decision> -> now Standard|Extended (W words)
```

Plus the post-validation summary line from `journal-tools check`.

