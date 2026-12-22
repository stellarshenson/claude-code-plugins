---
name: validate
description: Use when SVG files have to be judged and nobody asked for a change - before they go to print, to a customer or into a document, after edits by hand, for an accessibility or overlap audit, for counts per file ("validate svg", "check svg", "audit svg", "are these good enough to ship"). To have the defects repaired use svg-infographics:fix. Not for checking numbers or claims in a text against its sources.
allowed-tools: [Read, Bash, Glob, Grep, Skill, TaskCreate, TaskUpdate]
---

# Validate SVG Infographics

## Toolchain gate (refuse only if the library is unavailable)

Before anything else run:

```bash
python3 -m pip install --user --upgrade stellars-claude-code-plugins 2>&1 | tail -1
LIB=$(python3 -c "import importlib.metadata as m;print(m.version('stellars-claude-code-plugins'))" 2>/dev/null) || { echo "FATAL: toolkit unavailable"; exit 1; }
PLUG=$(grep -m1 '"version"' "${CLAUDE_PLUGIN_ROOT}/.claude-plugin/plugin.json" 2>/dev/null | cut -d'"' -f4)
OLDER=$(printf '%s\n%s\n' "$LIB" "$PLUG" | sort -V | head -1)
[ -n "$PLUG" ] && [ "$LIB" != "$PLUG" ] && [ "$OLDER" = "$LIB" ] && { echo "STALE: library $LIB older than plugin $PLUG - refusing to run on an outdated CLI; re-run the upgrade"; exit 1; }
echo "toolkit $LIB"
```

**Run the CLI without touching the caller's project.** The gate above puts it on PATH, so the bare command name is the whole invocation. `uv run` instead resolves whatever project the working directory sits in and writes `uv.lock` and `.venv` into it, so if you reach for uv pass `--no-project` (`uv run --no-project <cli> ...`) - it skips project discovery, leaves the tree untouched and still finds the same PATH binary. `--no-sync` and `--frozen` are not substitutes; both still create `.venv`.

Verify the CLI runs: `svg-infographics --help`. **The gate above blocks on both failures** - an absent library (`FATAL`) and a version mismatch (`STALE`) each exit non-zero. Neither is advisory: this command documents the current plugin's flags, so a mismatched CLI may reject them and anything it does produce is unverified. Report the line and stop. No fallback, no hand-built output.


Run the consolidated validation gate on SVG files and report findings.

## Task Tracking

Create ONE task per finalize run (not per checker - finalize runs all checkers internally).

## Steps

1. **Identify targets**: glob for SVG files in the specified path

2. **Run the consolidated gate** - one call for the whole set:

   ```bash
   svg-infographics finalize <file1> [<file2> …]        # all checkers, HARD/SOFT tiers
   svg-infographics finalize <file1> --json             # machine-readable report
   ```

   It runs every checker. Call a single one (`svg-infographics overlaps --svg <file>` etc.) only
   when a specific finding needs more detail.

3. **Repairs - only when the user asked for them**; a request to check leaves the SVG files as they are. Fix ALL findings in one editing pass, re-run
   finalize ONCE. Hard cap 3 iterations; report residuals and stop.

4. **Classify findings**:
   - HARD findings: real defects until individually defended (Fixed / Accepted / Checker limitation). Not repaired, because nobody asked or the cap is reached = Open
   - SOFT findings: fix what is cheap, acknowledge remaining layers with `--ack-class SOFT-<LAYER>='reason'`

5. **Generate `verification_checklist.md`**, under that name, beside the files (if issues found), one entry per open finding:
   ```markdown
   - [ ] `<filename>` | `"<text>"` | <ratio/overlap%> | <light, dark or both>
     - **Root cause**: <description>
     - **Fix**: <specific action>
   ```

6. **Report summary**. The message to the user opens with one line for every file, a clean one too. No new run was possible → the counts of the last one:
   ```
   <file>: hard <n>, soft <n> (acknowledged <n>)
   <file>: hard <n>, soft <n> (acknowledged <n>)
   Top issues: <file> - <finding> - <what has to change>
   ```

## Background

Severity ladder, justification rules, what a finding means: `${CLAUDE_PLUGIN_ROOT}/skills/svg-infographics/references/validation.md`. For heavy validation work across many files, invoke the umbrella skill: `Skill(skill="svg-infographics:svg-infographics", args="Validate <paths>. Run finalize, classify findings.")` to keep main session responsive, or one `svg-infographics:svg-builder` agent per batch of files when each batch should be visible and stoppable on its own.
<!-- improved 2026-12-20 | body 520→575w / 62→65L | quality 14/15 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 6/8 held-out | on haiku | via improve-skill -->
