---
description: Use when the user wants work attacked by a reviewer who had no part in writing it - an expert, outside or merciless look - on code, a change, risky logic (auth, money, deletion, migrations), tests, deployment, a UI, a spec, agent instructions, copy or a whole repo before a merge or release; also "red-team this", "break it". To score or rewrite a text for its toughest reader use devils-advocate:improve-artefact; for acc-crit or defects files project-management:review.
allowed-tools: [Read, Write, Edit, Glob, Grep, Bash, Agent, TaskCreate, TaskUpdate]
argument-hint: "what to review, e.g. 'the auth middleware change before I merge' or 'audit the repo architecture' or 'my spec against the code'"
---

# Adversarial Review

Read this plugin's skill file `skills/adversarial-review/SKILL.md` first and follow it exactly. It owns the whole procedure; this command only routes into it. Pass the remainder of this invocation through unchanged as the skill's arguments.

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

## What to do

1. **Multi-round**: with the dynamic Workflow capability, construct the workflow from the spec and pass it inline; without it, run the shipped `adversarial-loop.js` as the supplied protocol. `${CLAUDE_PLUGIN_ROOT}/skills/adversarial-review/references/loop-spec.md` is the one full statement of the contract; emit the constructed script's invariant map before the first spawn - `INV-1` .. `INV-9`, each naming the site that carries it. This command is the Workflow opt-in
2. **Every `devils-advocate:adversarial-reviewer` you spawn by hand** is labelled `<stage>:<lens>` (`discover:bug-hunter`) and gets target, scope, the bar, the code graph path when one exists, locked decisions, and in a confirming round the closure list with each fix's patch path - `review-tools prompt <args.json> --lens <name>` prints it from the args object, which has no field for locked decisions: state them in `scope`
3. **A custom adversary the caller describes** joins the panel as `custom:<name>`, in addition to the standard lens; an unclear brief, or a name that is a shipped lens under another name, is a question to the caller before spawning
