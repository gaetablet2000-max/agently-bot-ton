# Adapters

The rules and the roles are written once, in a form that no harness owns: `template/AGENTS.md`,
`template/docs/agents/WORKER.md` and the role files in `template/docs/agents/roles/`. An adapter
makes the files that one harness reads. `tools/init.py` runs the adapters that a project chooses.

Every harness reads `AGENTS.md` or can be told to. What differs is how a harness defines a
subagent, its model and its permissions.

## The role file

A role file has a front matter that no harness owns:

| Key | Meaning |
|---|---|
| `name` | The id of the role |
| `description` | When to use it; the harness shows it to the coordinator |
| `tier` | `deep`, `standard` or `light` ([profiles/README.md](../profiles/README.md)) |
| `tools` | A list of `read`, `search`, `edit`, `execute`, `web`, `agent` |

The body is the same for every harness.

## Claude Code

| What | Where |
|---|---|
| Main rules | `CLAUDE.md`, one line `@AGENTS.md` that imports `AGENTS.md` |
| Roles | `.claude/agents/<name>.md` |
| Permissions | `.claude/settings.json`: routine commands allowed; merges and rule files ask the owner; the irreversible denied [P34]. No AI attribution [P35] |

A role becomes: `model` and `effort` from the tier; `omitClaudeMd: true`, so a worker does not load
the coordinator's rules [P23]; `isolation: worktree` for a role that edits; and the tools:

| Neutral | Claude Code |
|---|---|
| `read` | Read |
| `search` | Grep, Glob |
| `edit` | Edit, Write |
| `execute` | Bash |
| `web` | WebSearch, WebFetch |
| `agent` | Agent |

## GitHub Copilot (and Copilot Fusion)

| What | Where |
|---|---|
| Main rules | `AGENTS.md`: Copilot reads it, as well as `.github/copilot-instructions.md` and `CLAUDE.md` |
| Roles | `.github/agents/<name>.agent.md` (Copilot CLI, cloud agent, VS Code, JetBrains) |
| Permissions | Set per session or in the Copilot settings of the repository; the repository has no file for them |

A role becomes: `name`, `description`, and `tools` with the aliases of Copilot (`read`, `search`,
`edit`, `execute`, `web`, `agent`: the same words). No `model`: Copilot Fusion, or the model in the
picker, chooses; see [profiles/README.md](../profiles/README.md). A role file must stay under
30,000 characters.

## Another harness

Any harness that reads `AGENTS.md` works with the rules alone: the coordinator gives a worker the
path of its role file in the brief. To add an adapter, add its mapping to `tools/init.py` and a
section here, with the source of each fact about the harness.

Sources: the docs of Claude Code; for Copilot,
https://docs.github.com/en/copilot/reference/custom-agents-configuration and
https://docs.github.com/en/copilot/concepts/models/copilot-fusion (read 2026-12-30).
