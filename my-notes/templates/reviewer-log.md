# Reviewer: predictions and the user's real answers

Before each review, the `reviewer` agent writes down whether it thinks the user will approve the work as it is, how
sure it is and the first note it expects. After the user has answered at that stop, the director (the main session)
fills in the user's answer, their first note in their own words, and whether the prediction was right. On its next
run the reviewer fills in the lesson: "none" when it was right, otherwise the one change it made in
`reviewer-rules.md`. Predictions are never edited.

| date | video | stop | round | reviewer's verdict / score | predicts approve? | sure | expected first note | user's answer | user's first note | right? | lesson |
|---|---|---|---|---|---|---|---|---|---|---|---|
