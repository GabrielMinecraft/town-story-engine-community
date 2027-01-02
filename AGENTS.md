# AGENTS.md

Instructions for coding agents live in two places; read both:

- `.github/copilot-instructions.md`: commands, repo rules, what to commit
- `CLAUDE.md`: the full project guide (workflow, house style, file map)

Deep references: `bounce/STORY_PIPELINE.md` (staging rules), `bounce/tools/plan_story.py` docstring (plan.json format),
`CHARACTERS.md`, `my-notes/staging-issues.md`.

## Which model a subagent uses

When you hand work to a subagent, pick its model by how much damage a mistake could do.
Choose the current provider's model for the task rather than treating models from different providers as exact
equivalents. Look up the available model ID rather than guessing it. For OpenAI, see the
[model selection guide](https://developers.openai.com/api/docs/guides/model-selection).

- **Small, read-only jobs** (searching, reading files, summarising, drafting text that isn't posted or saved, checking
  code against a checklist): use Haiku (`claude-agent/haiku`) on Claude, GPT-6 Luna on OpenAI.
- **Visual or narrowly scoped work** (interpreting screenshots, reviewing a UI, navigating apps, small isolated
  fixes): GPT-6.1 Terra is a good OpenAI choice when available. Use Sonnet on Claude for changes.
- **Everyday engineering work** (code fixes, writing tests, commits, and other jobs that edit files, run commands
  that change things, push or post to GitHub): use Sonnet (`claude-agent/sonnet`) on Claude, GPT-6.2 Sol on OpenAI,
  or keep the session's model if that is more capable. Never the small tier for these.
- **Hard or risky work** (tricky bugs, design decisions, multi-file refactors, update or backup code): keep the
  session's model if it is suitable, or step up to Opus on Claude / GPT-6.3 Astra on OpenAI when available.
  Reserve Astra for genuinely difficult work, rather than routine tasks; Sol remains the everyday coding default.
- The user can always name a model for a job; what they ask for wins over this list.
- When tokens are short, or a fix-and-review loop has gone to about 3 cycles (CLAUDE.md, "Spending tokens"), a cheaper
  model than the list above is allowed for a job; say so in one line.
