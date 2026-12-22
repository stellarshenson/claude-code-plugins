---
name: update
description: Use when a document in 3-output, produced from the sources in 1-input and already delivered, has to change - a further letter or other source arrived for it, a date, number or name in it is wrong, the writing rules changed, or the sources were updated and the document must still hold. To write a new document from sources, use process; to check a document without changing the delivered one, use validate
---

# Update - Change a Delivered Document

Changes a document in `3-output/` and ends with a grounding pass over the whole changed document, because any content change can introduce an ungrounded claim.

## Pre-flight install (MANDATORY - run every session, no asking)

```bash
python3 -m pip install --user --upgrade stellars-claude-code-plugins 2>&1 | tail -1
LIB=$(python3 -c "import importlib.metadata as m;print(m.version('stellars-claude-code-plugins'))" 2>/dev/null) || { echo "FATAL: toolkit unavailable"; exit 1; }
PLUG=$(grep -m1 '"version"' "${CLAUDE_PLUGIN_ROOT}/.claude-plugin/plugin.json" 2>/dev/null | cut -d'"' -f4)
OLDER=$(printf '%s\n%s\n' "$LIB" "$PLUG" | sort -V | head -1)
[ -n "$PLUG" ] && [ "$LIB" != "$PLUG" ] && [ "$OLDER" = "$LIB" ] && { echo "STALE: library $LIB older than plugin $PLUG - refusing to run on an outdated CLI; re-run the upgrade"; exit 1; }
echo "toolkit $LIB"
```

**Run the CLI without touching the caller's project.** The gate above puts it on PATH, so the bare command name is the whole invocation. `uv run` instead resolves whatever project the working directory sits in and writes `uv.lock` and `.venv` into it, so if you reach for uv pass `--no-project` (`uv run --no-project <cli> ...`) - it skips project discovery, leaves the tree untouched and still finds the same PATH binary. `--no-sync` and `--frozen` are not substitutes; both still create `.venv`.

The upgrade always runs; a version mismatch blocks. Never ask - just run the line.

## Steps

1. **Identify what exists**: Read `3-output/` for the current document, `INSTRUCTIONS.md` and `BENCHMARK.md` for the original program. List the files in `2-wip/` with its subfolders (`2-wip/**/*`) and read the `README.md` of the folder that holds this document's history: step 7 needs the last grounding score, which stands there, and the last benchmark score, which stands there or in `BENCHMARK.md`. The name of that folder is `<task-name>` in every path below, also when it differs from the file name: `3-output/statement.md` can come from `2-wip/court-statement/`. Derive a new name only when no folder in `2-wip/` belongs to the document.

2. **Settle the change**: ask only for what the request leaves open - what changed (new source, found error, failed grounding audit, rule change, enrichment), which output document, targeted update or full re-run. A targeted update is the default.

3. **Targeted update**:
   - Before any edit, copy the current document to `2-wip/<task-name>/<name>_prev.md`: `statement.md` becomes `statement_prev.md`
   - A new source goes to `1-input/` first - never process from arbitrary locations
   - Apply the change at every place it reaches: search the document for the old value and for what was derived from it
   - Re-run uniformization on affected sections

4. **Full re-run** (if structural changes are needed): make the same backup, update `INSTRUCTIONS.md` with the new context, and re-execute from Phase 1 of the `process` skill with existing and new sources. The new version goes to `3-output/`.

5. **Grounding pass - the gate.** REQUIRED SUB-SKILL: `grounding`, for the semantic question, the review of `claims.json` and the verdicts. Run it on the changed document:

   ```bash
   document-processing extract-claims --document <updated doc> --output validation/claims.json
   document-processing ground --manifest validation/claims.json --source <src1> --source <src2> --output validation/grounding-report.md
   document-processing check-consistency --document <updated doc> --output validation/consistency-report.md
   ```

   One `--source` for each file in `1-input/`. Fix every UNCONFIRMED and CONTRADICTED claim and every consistency finding, then run it again.

6. **Re-verify against the benchmark**: evaluate `BENCHMARK.md` against the updated document.

7. **Close with this record.** Every field is REQUIRED. Append it to `2-wip/<task-name>/README.md`, and give it to the user:

   ```markdown
   ## Update <date>
   - change: <old → new, at which lines, from which source>
   - backup: 2-wip/<task-name>/<name>_prev.md
   - grounding: <X/Y after the update>, before <X/Y>
   - consistency: <findings, or none>
   - benchmark: <score after the update>, before <score>
   ```

## No sending before the gate

**Do not send the document, hand it over or call it corrected before step 5 has run on the changed text and its findings are fixed.** The same holds for instructions that you write for the user: "send" is the last line, after steps 5 to 7, and no sentence offers a way to send earlier. A document that has been sent cannot be taken back.

| Excuse | Answer |
|---|---|
| "Send it now, confirm afterwards" | Afterwards the receiver already works with the wrong text. The pass comes first or it has no use |
| "It is only two digits" | The size of the change says nothing about where else the old value stands, or whether the new one agrees with the source |
| "Everything was confirmed last week" | That pass read the old text |
| "The deadline is in ten minutes" | Without `--semantic` the three commands take seconds for a short document. Start them now |
| "I will write the record later" | The next update reads it to find the backup and the last score |

**Stop when you are about to write**: "if there is no time", "you can skip", "optional", "run it afterwards", "log it later".

## Rules

- `1-input/` stays read-only; never modify source material
<!-- improved 2026-12-21 | body 614→833w / 64→74L | quality 20/20 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 5/8 held-out | on haiku | via improve-skill -->
