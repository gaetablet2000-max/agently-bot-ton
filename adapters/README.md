# Adapters

The rules and the roles are written once, in a form that no harness owns. An adapter makes the files
that one harness reads. `tools/init.py` runs the adapters that a project chooses.

```
project's docs/agents/roles/*.md  ─┐
                                   ├─ tools/init.py ─→ .claude/agents/, .github/agents/
project's agently.json (models)   ─┘
```

**One source for each role: the project's own `docs/agents/roles/`.** The agents are made from it and
say so in their first lines. To change a role, change that file and run `tools/init.py configure`. An
agent that was edited by hand is never overwritten in silence: `doctor` reports it, and `configure` and
`update` write nothing until you decide. A role file that the project adds becomes an agent too.

## What is neutral, and what is not

| Part | Depends on |
|---|---|
| Practices, rules, roles | Nothing: no harness, no model |
| Agents, permissions | The harness: this folder and `tools/init.py` |
| Models | The harness and the budget: [profiles/](../profiles/) |
| Workflow: issues, labels, milestones, pull requests, squash merges, worktrees | Git and GitHub, the first implementation |
| Commands, the tracker's too (`gh issue view`) | The project: the table of `docs/agents/PROJECT.md` |

For another tracker (GitLab, Forgejo), change the tracker commands of `PROJECT.md` and move the
templates of `.github/`; the labels are in `.github/labels.json`. This is not tested. A project with
no tracker does not fit the rules as they are: the issues are its plan [P2].

## The role file

| Key | Meaning |
|---|---|
| `name` | The id of the role |
| `description` | When to use it; the harness shows it to the coordinator |
| `tiers` | A list of `light`, `standard`, `deep`, `escalation` ([profiles/README.md](../profiles/README.md)). The first keeps the name of the role; each other one is the agent `<name>-<tier>` |
| `tools` | A list of `read`, `search`, `edit`, `execute`, `web`, `agent` |

The body is the same for every harness and tier.

## Claude Code

| What | Where |
|---|---|
| Main rules | `CLAUDE.md`, one line `@AGENTS.md` that imports `AGENTS.md` |
| Roles | `.claude/agents/<name>.md` |
| Permissions | `.claude/settings.json`: routine commands allowed; merges and rule files ask the owner; the irreversible denied [P34]. No AI attribution [P35] |

A role becomes one agent for each tier, with `model` and `effort` from `agently.json`;
`omitClaudeMd: true`, so a worker does not load the coordinator's rules [P23]; `isolation: worktree`
for a role that edits; and the tools:

| Neutral | Claude Code |
|---|---|
| `read` | Read |
| `search` | Grep, Glob |
| `edit` | Edit, Write |
| `execute` | Bash |
| `web` | WebSearch, WebFetch |
| `agent` | Agent |

The environment variables `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` and `CLAUDE_CODE_EFFORT_LEVEL` win over
these fields, so the review states the model that it ran on and the coordinator compares it.

## GitHub Copilot (and Copilot Fusion)

| What | Where |
|---|---|
| Main rules | `AGENTS.md`: Copilot reads it, as well as `.github/copilot-instructions.md` and `CLAUDE.md` |
| Roles | `.github/agents/<name>.agent.md` (Copilot CLI, cloud agent, VS Code, JetBrains) |
| Permissions | Set per session or in the Copilot settings of the repository; the repository has no file for them |

A role becomes `name`, `description`, and `tools` with the aliases of Copilot (the same words). A tier
whose value is a Fusion level gives no `model`, and no agent of its own: the person chooses the level in
the picker. A tier whose value is the name of a model gives an agent with that `model`. A role file must
stay under 30,000 characters.

## Another harness

`tools/init.py create TARGET --harness none` writes the rules alone. Any harness that reads `AGENTS.md`
works with them: the coordinator gives a worker the path of its role file in the brief, and chooses the
model of its tier by hand; with no adapter, `agently.json` holds no models, so write yours in
`PROJECT.md`. To add an adapter, add its mapping to `tools/init.py` and a section here, with the source
of each fact about the harness.

Sources, read 2026-12-30: https://code.claude.com/docs/en/sub-agents;
https://docs.github.com/en/copilot/reference/custom-agents-configuration;
https://docs.github.com/en/copilot/concepts/models/copilot-fusion.
