# Claude prompting practice

Sources: https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/overview and https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices. The best-practice page targets Claude 4.6 and later and has one guide per model; read the guide for the model first. A technique measured on one model is tested on your own cases before it is used on another.

## Before you write

- Have success criteria, a way to test against them and a first draft; guide: https://platform.claude.com/docs/en/test-and-evaluate/develop-tests
- Not every failing criterion is a prompt problem: latency and cost are sometimes easier to fix with another model
- Current API ids: `claude-fable-5-2`, `claude-opus-5-6`, `claude-sonnet-5-6`, `claude-haiku-5-5` - https://platform.claude.com/docs/en/models/overview

## Clarity

- Clear, explicit instructions; ask for more than the bare task when you want more
- Write for a capable new colleague who lacks context: such a colleague could follow the prompt
- State the output form and the constraints; numbered steps when order or completeness matters
- Give the reason behind a rule ("read aloud by a text-to-speech engine, so never use ellipses")
- Say what to do, not what to avoid ("flowing prose paragraphs", not "no markdown"); the prompt's own formatting shows in the output
- Action verbs make Claude act ("Change this function"); "Can you suggest" gets suggestions only
- "CRITICAL: You MUST use this tool" over-triggers on current models; write "Use this tool when ..."
- A role in the system prompt sets behaviour and tone; one sentence is enough

## Examples and XML

- Examples steer form, tone and structure reliably: 3 to 5, relevant, diverse (edge cases, no unintended pattern), each in `<example>`, all in `<examples>`
- Worked examples (problem, method, answer) shape how Claude reasons
- Each kind of content in its own tag (`<instructions>`, `<context>`, `<input>`); nest where content is hierarchical (`<documents>` → `<document index="n">`)
- An output tag steers the form ("write the prose in `<prose>` tags")

## Long input (20,000 tokens or more)

- Documents at the top, above the query, instructions and examples; a query at the end improves quality by up to 30%, most with several documents
- Each document in `<document>` with `<document_content>` and `<source>`, all in `<documents>`
- Ask for the relevant quotes first (in `<quotes>`), then the answer from the quotes

## Thinking and chains

- Claude 4.6 and later think adaptively (`thinking: {type: "adaptive"}`, steered by `output_config.effort`); on Claude 5 and later thinking is on when the parameter is left out
- `budget_tokens` is deprecated on 4.6 and returns 400 from 4.7 on
- A general instruction ("think thoroughly") beats a hand-written list of steps on a thinking model
- Ask for a self-check against the criteria, except on Claude Opus 5, where it causes over-verification
- Too much thinking: say when to think, or lower the effort; `max_tokens` caps thinking and text together
- Thinking off: reasoning first, the final answer in `<answer>` tags
- A chain of calls (draft → review against criteria → refine) still helps to inspect the steps or enforce a pipeline

## Prefill

- Prefilling the last assistant turn returns 400 from Claude 4.6 on
- Use instead: structured outputs or a format instruction for JSON; a tool with an enum field for classification; "Respond directly without preamble"; the interrupted text in the user turn for a continuation

## Other

- Current models are concise and may skip a summary after tool calls; ask for one when you need it. Opus 5 runs long; ask it for brevity
- Older prompts: remove anti-laziness wording and "if in doubt, use [tool]", which now over-trigger
