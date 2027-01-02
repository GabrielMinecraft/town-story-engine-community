# Validate the script

The checker in the skill's `scripts/` folder runs two independent reviewers in clean sessions. It verifies that their reports quote the story and checks for unresolved blocking findings. See the [review prompt](../scripts/script_judge.md) and the [JSON schema](../scripts/script_judge.schema.json).

1. Start with an editorial pass using [Script critique](script-critique.md) and record the fixes.
2. Run the commands from your project's root. Pass the delivery language with `--language` and include the requested regional variety when relevant. Without that option, the reviewers use the script's main language.
3. Fix the causes of blocking findings and run the check again. Report remaining issues or unavailable CLIs.

```sh
python .claude/skills/roblox-animation-skill/scripts/check_script.py judges stories/NN-name-script.md --bible stories/NN-name-bible.md --language "<delivery language>"
python .claude/skills/roblox-animation-skill/scripts/check_script.py check stories/NN-name-script.md --bible stories/NN-name-bible.md
```

Reports go in `outputs/NN-name/`. Set `CLAUDE_JUDGE_MODEL` and `CODEX_JUDGE_MODEL` to choose models available on your account. The `judges` command sends the bible and script to the configured CLIs. The `check` command checks the saved reports locally. A reviewer whose CLI isn't installed is skipped and named in the output, so one installed CLI is enough; with neither, both commands fail.
