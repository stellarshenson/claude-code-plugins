---
name: create
description: Use when new SVG graphics are wanted for a document, a slide or a web page - a timeline, flowchart, banner, card grid, diagram, chart or a set of infographics that have to match each other, scale, or work in light and dark mode ("create svg", "make an infographic", "draw a diagram"). To repair an existing SVG use svg-infographics:fix, to decorate one svg-infographics:beautify, to only check one svg-infographics:validate. Not for Mermaid, draw.io or matplotlib plots.
allowed-tools: [Read, Write, Edit, Bash, Glob, Grep, Agent, AskUserQuestion, Skill, TaskCreate, TaskUpdate]
---

# Create SVG Infographic

## Toolchain gate

Run first:

```bash
python3 -m pip install --user --upgrade stellars-claude-code-plugins 2>&1 | tail -1
LIB=$(python3 -c "import importlib.metadata as m;print(m.version('stellars-claude-code-plugins'))" 2>/dev/null) || { echo "FATAL: toolkit unavailable"; exit 1; }
PLUG=$(grep -m1 '"version"' "${CLAUDE_PLUGIN_ROOT}/.claude-plugin/plugin.json" 2>/dev/null | cut -d'"' -f4)
OLDER=$(printf '%s\n%s\n' "$LIB" "$PLUG" | sort -V | head -1)
[ -n "$PLUG" ] && [ "$LIB" != "$PLUG" ] && [ "$OLDER" = "$LIB" ] && { echo "STALE: library $LIB older than plugin $PLUG - refusing to run on an outdated CLI; re-run the upgrade"; exit 1; }
echo "toolkit $LIB"
```

**Run the CLI without touching the caller's project.** The gate above puts it on PATH, so the bare command name is the whole invocation. `uv run` instead resolves whatever project the working directory sits in and writes `uv.lock` and `.venv` into it, so if you reach for uv pass `--no-project` (`uv run --no-project <cli> ...`) - it skips project discovery, leaves the tree untouched and still finds the same PATH binary. `--no-sync` and `--frozen` are not substitutes; both still create `.venv`.

Verify CLI: `svg-infographics --help`. **The gate above blocks on both failures** - an absent library (`FATAL`) and a version mismatch (`STALE`) each exit non-zero. Neither is advisory: this command documents the current plugin's flags, so a mismatched CLI may reject them and anything it does produce is unverified. Report the line and stop. No fallback, no hand-built output.

## Task tracking

MANDATORY: task list at start, all phases per image. Update status as you go.

## Steps

1. **Read the document** the infographics are for: the figures and dates in it are the content of question 1, of the draft and of the brief. Its path does not open → `Glob` for the file name in the project and read that copy; the output folder stays beside the path the user gave. **Then ask user** - one round, before anything is written. Send these six questions, each with ALL its options and your recommendation, also where one option is clearly better: the user may know a reason against it. Copy every lettered line of the template, also under a word limit; a question that names only the recommended option cannot be answered with the other letter. `AskUserQuestion` takes up to 4 per call; without it, one message:

   ```
   1. Infographics: <type, content, purpose of each one> - right, or what else?
   2. Draft mode
      A interactive: you see each draft as text and approve it before I draw
      B headless: draft → finished SVGs, no stop
      Recommended: <A or B>, because <reason>
   3. Output folder
      A visible: <dir-of-document>/images_<context>
      B hidden: <dir-of-document>/.images_<context>
      Recommended: A
   4. Theme
      A the approved swatch: <path, or "none found">
      B a new one from your brand colours: which hex values, mood, reference material?
      Recommended: <A or B>
   5. Style preferences: <two or three that fit> / none
   6. Where the drawing runs
      A in-session fork: cheapest; one build cannot be watched or stopped
      B background agents: each one named, visible and stoppable; every agent reloads theme and rule cards
      Recommended: <A up to 5 images, B above that>, because <reason>
   ```

   **Output dir `<output-dir>`**: `<context>` = document basename slug ONLY (e.g. `next_best_site`), never a path. Folder is a SIBLING of the document - directly inside the document's own directory. Resolve `<output-dir>` to ONE absolute path now (`<dir-of-document>/images_<context>`); an absolute path cannot nest under itself. Default visible unless user picks hidden

2. **Concept draft** (ALWAYS written, both modes): one ```svg-infographics``` fenced spec per image, per `${CLAUDE_PLUGIN_ROOT}/examples/concept_draft_deck.md` - canvas + format preset, theme, every band, CONCRETE facts per band (real numbers, not lorem), per-image data sources, open questions. Draft = the spec the builder consumes; headless skips approval, not the draft.
   - **Interactive**: present draft(s), apply edits, do NOT generate until approved
   - **Headless**: save draft(s) into `<output-dir>` as `<context>_concept_draft.md`, proceed

3. **Theme check**: an approved swatch for this brand exists → use it. None exists:
   - **Interactive**: run `/svg-infographics:theme` first and wait for its approval
   - **Headless**: run `/svg-infographics:theme` with the colours from question 4 of step 1. It writes `<output-dir>/theme_swatch.svg` before the first image and does not wait; the report names the swatch as not approved

4. **Dispatch the builder** per the execution plane chosen in step 1. REQUIRED SUB-SKILL for the builder: svg-infographics:svg-infographics - it owns the workflow per image (preflight, scaffold, author, check, finalize, readback); nothing of it is repeated here.

   Common to both - pass the absolute `<output-dir>` from step 1 verbatim; the builder writes files DIRECTLY into it as `<output-dir>/<NN-name>.svg` and must NOT prepend cwd or re-derive the folder (nests the doc path inside itself). The draft goes INTO the brief - the builder builds the draft, not its own interpretation.

   **In-session fork** - ONE `Skill` call per deck; sibling images for one document are ONE deck, capped at 5. Above 5, split into multiple decks and make one call each - one call per image would waste ~100KB context per fork. The fork runs on the plugin's `svg-infographics:svg-builder` agent - eight tools, no MCP schemas - so the context it costs is the skill and the deck, not a general-purpose tool surface.
   `Skill(skill="svg-infographics:svg-infographics", args="Create <deck description, all images> into the absolute directory <output-dir> - write files there verbatim, do NOT nest or re-derive the path - from this concept draft (<approved | headless, not approved>): <the draft itself, with every figure and date; a path in its place is not enough>. Follow the workflow per image, sequentially. Theme <swatch>. Close with the deck consistency check.")`

   **Background agents** - first Read `${CLAUDE_PLUGIN_ROOT}/skills/create/references/background-agents.md`, before you write or describe a call. The `Agent` call per graphic, what stays out of it and the closing check that you run yourself stand only there.

5. **Report**: created files, validation results, remaining items, a swatch or draft that nobody approved. Interactive: note where the draft deviated and why.
<!-- improved 2026-12-20 | body 1336→955w / 84→69L | quality 46/50 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 4/8 held-out | on haiku | via improve-skill -->
<!-- improved 2026-12-22 | body 1336→982w / 84→69L | quality 46/50 assertions, old text 44/50, 1 grader, blind, uncalibrated, n=5/cell | trigger 4/8 held-out | on haiku | via improve-skill -->
