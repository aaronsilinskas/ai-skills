# kaizen

kaizen is retired.
This is its final release, and it gets no more updates.
Each of its parts now lives in a skill or a stock hook, so nothing needs the `kaizen` command.

## Where each part lives now

The skills come from [aaronsilinskas/ai-skills](https://github.com/aaronsilinskas/ai-skills); add them with `npx skills add aaronsilinskas/ai-skills`.

- **The leak check** is the [`leak-check`](https://github.com/aaronsilinskas/ai-skills/blob/main/skills/work-in-progress/leak-check/SKILL.md) skill: the agent's own review before each commit, push and post to a public project, with nothing to install.
- **The `section-banners` and `work-tracking` hooks** are in [`comments-backpressure`](https://github.com/aaronsilinskas/ai-skills/blob/main/skills/engineering/comments-backpressure/hooks.md), whose `hooks.md` says how to install them.
- **The `prose-marks` hook** is in [`pocock-sidecar`](https://github.com/aaronsilinskas/ai-skills/blob/main/skills/work-in-progress/pocock-sidecar/writing-for-agents.md), whose `writing-for-agents.md` note says how to install it.
- **The `no-commit-to-branch` hook** is the stock one from [pre-commit/pre-commit-hooks](https://github.com/pre-commit/pre-commit-hooks).
- **The ticket and spec workflow** is in [`pocock-sidecar`](https://github.com/aaronsilinskas/ai-skills/blob/main/skills/work-in-progress/pocock-sidecar/SKILL.md).
- **The choice of which pull requests merge themselves** is the [`auto-merge`](https://github.com/aaronsilinskas/ai-skills/blob/main/skills/work-in-progress/auto-merge/SKILL.md) skill.
- **Homes and their project registries** are the [`setup-home`](https://github.com/aaronsilinskas/ai-skills/blob/main/skills/work-in-progress/setup-home/SKILL.md) skill.

## Move a home off kaizen

1. Replace each `kaizen hook` entry in `.pre-commit-config.yaml` with its new hook, as the list above says.
2. Move the home's `leak.allow` list from `kaizen.toml` to a line in the home's own section of its `AGENTS.md`, where the `leak-check` skill reads it.
3. Delete `kaizen.toml`, and unset `KAIZEN_HOME`.
4. Uninstall kaizen with `uv tool uninstall kaizen-kit`.
