# AGENTS.md

Instructions for coding agents live in two places; read both:

- `.github/copilot-instructions.md`: commands, repo rules, what to commit
- `CLAUDE.md`: the full project guide (workflow, house style, file map)

Deep references: `bounce/STORY_PIPELINE.md` (staging rules), `bounce/tools/plan_story.py` docstring (plan.json format),
`CHARACTERS.md`, `my-notes/staging-issues.md`.

## Which model a subagent uses

When you hand work to a subagent, pick its model by how much damage a mistake could do.
Use the current provider's equivalent tier; look up the available model ID rather than guessing it:

- **Small, read-only jobs** (searching, reading files, summarising, drafting text that isn't posted or saved, checking
  code against a checklist): use Haiku (`claude-agent/haiku`) on Claude, Luna on OpenAI.
- **Work beyond the small tier** (code fixes, writing tests, commits, and other jobs that edit files, run commands
  that change things, push or post to GitHub): use Sonnet (`claude-agent/sonnet`) on Claude, Terra on OpenAI, or
  keep the session's model if that is higher. Never the small tier for these.
- **Hard or risky work** (tricky bugs, design decisions, multi-file refactors, update or backup code): keep the
  session's model, or step up to Opus on Claude / Sol on OpenAI if the session is on something smaller.
- **Astra** is the OpenAI Fable model, not a replacement for the size tiers above; use it when specifically asked.
- The user can always name a model for a job; what they ask for wins over this list.
- When tokens are short, or a fix-and-review loop has gone to about 3 cycles (CLAUDE.md, "Spending tokens"), a cheaper
  model than the list above is allowed for a job; say so in one line.
