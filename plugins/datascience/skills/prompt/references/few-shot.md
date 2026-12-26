# Few-Shot Prompting

Provide examples of the desired input-output pattern before the actual task.

## Technique

Show 3-5 examples of the exact format you want, then present the task. The model pattern-matches on the examples to produce consistent output. Make them diverse, with one boundary case, so the model does not copy an unintended pattern. For Claude, wrap each in `<example>` and all of them in `<examples>`.

## When to use

- Structured output (JSON, YAML, tables)
- Classification tasks
- Format-sensitive extraction
- When zero-shot produces inconsistent format

## Template

```
<examples>
<example>
<input>example input 1</input>
<output>example output 1</output>
</example>
<example>
<input>example input 2</input>
<output>example output 2</output>
</example>
<example>
<input>boundary case input</input>
<output>example output 3</output>
</example>
</examples>

<input>actual input</input>
```

## Variations

- **Zero-shot**: no examples, rely on instruction only
- **One-shot**: single example
- **Few-shot**: 3-5 examples (sweet spot)
- **Many-shot**: 10+ examples (diminishing returns, context waste)

## References

- [Language Models are Few-Shot Learners](https://arxiv.org/abs/2005.14165) (Brown et al. 2020)
- [Claude prompting best practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices)
