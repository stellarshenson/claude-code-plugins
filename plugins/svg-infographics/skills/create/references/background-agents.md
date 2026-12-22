# Background agents

For step 4 of `create`, when the drawing runs in background agents.

ONE `Agent` per graphic, all dispatched in a single message so they run concurrently. Name each agent for the graphic it owns so the agent list is readable.

The agent type is the plugin's `svg-infographics:svg-builder`: it reads the umbrella skill itself and carries the eight-tool grant and the sonnet pin in its own definition, so pass neither a skill path nor a model. An `Agent` prompt is literal text - no shell runs on it - so the output path in it must already be absolute.

`Agent(subagent_type="svg-infographics:svg-builder", description="<NN> <graphic name>", prompt="Build EXACTLY ONE graphic: <this image's spec from the draft>. Write it to the absolute path <output-dir>/<NN-name>.svg - that exact path, do NOT nest or re-derive it. Theme <swatch> (<approved | headless, not approved>). Run the full per-image workflow including preflight, check and finalize.")`

Each agent finalized only its own file, so run the deck close YOURSELF once all have returned: `svg-infographics finalize <all files>` in one call - cross-file consistency is automatic on multi-file (it rides the visual layer, so `--no-visual` suppresses it).
