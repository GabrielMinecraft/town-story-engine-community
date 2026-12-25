# Reviewer: rules learned from misses

The `reviewer` agent reads this before every review and applies each rule. It changes **one** rule per miss in
`reviewer-log.md` (add, sharpen or delete one), so it's clear what helped.

- Each rule says what to check, and the stop it's for (or "all").
- After each rule: `(added <date> for <video> <stop>; last caught <date>)`. When a rule catches something, the
  reviewer updates its "last caught" date.
- A rule that hasn't caught anything in the last 10 reviews (rows in `reviewer-log.md`) is deleted.
- This file stays under 90 lines. When it's full, sharpen or merge rules instead of adding.
- The reviewer never changes the approval stops, its promises or the scorecards here: those are changed in
  `.claude/agents/reviewer.md`, on the user's say-so.

## Rules

(none yet)
