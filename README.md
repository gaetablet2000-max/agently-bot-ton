# Agently - Bot Ton

Etiquette for multi-agent programming: a small base of rules that every new project starts from, so
that AI agents plan, build, review and hand over work without stepping on each other's toes.

- **Any harness, any model.** The rules are plain Markdown in `AGENTS.md`. Adapters make the files
  of Claude Code and GitHub Copilot; any harness that reads `AGENTS.md` works with the rules alone.
- **Any budget.** The roles are the same on a Pro plan and on a Max plan. A profile sets how many
  agents work at once, which reviews run, and which models each role uses.
- **Evidence first.** Each rule cites a practice in [knowledge/](knowledge/), and each practice
  cites its sources and its level of evidence. A monthly research sweep keeps them current.
- **Small by design.** Made for small and medium projects: one coordinator, four roles, a few
  labels. It takes the best of large setups, not their machinery.

## Start a project

```sh
git clone https://github.com/gaetablet2000-max/agently-bot-ton.git
python3 agently-bot-ton/tools/init.py path/to/project \
  --harness claude-code,copilot --budget low --quality build-then-harden --owner-language Italian
```

Then, in the project: `git config core.hooksPath tools/hooks`; commit and push this first version
yourself (the agents never push to `main`); open the agent and say "Read AGENTS.md and start". The
first session fills `docs/agents/PROJECT.md` with you. To take a newer version of the rules later:

```sh
python3 agently-bot-ton/tools/init.py path/to/project --update
```

An update never touches a file that the project changed, nor `docs/STATE.md`,
`docs/DECISIONS.md` and `docs/agents/PROJECT.md`.

## What a project gets

| File | For |
|---|---|
| `AGENTS.md` | The coordinator: the session that plans and runs the work |
| `docs/agents/WORKER.md` | Every worker: scope, code, tests, time and tokens |
| `docs/agents/roles/` | The four roles: implementer, reviewer, experimenter (spikes), sweeper |
| `docs/agents/PROJECT.md` | The facts of this project |
| `docs/STATE.md`, `docs/DECISIONS.md` | Where the work is; the decisions that are costly to reverse |
| `.github/` | Issue and pull request templates, labels |
| `tools/hooks/` | `commit-msg` removes AI credit lines; `pre-push` runs the project's `tools/fast` |
| `agently.json` | The profile, the models of each tier, the version of the base |
| Harness files | `CLAUDE.md`, `.claude/`, `.github/agents/` |

## This repository

| Folder | What |
|---|---|
| [template/](template/) | What `init` copies into a project |
| [adapters/](adapters/) | How each harness reads the roles |
| [profiles/](profiles/) | How to choose a budget and a quality mode; the models of each tier |
| [knowledge/](knowledge/) | The practices, their evidence, and the research sweep |
| [tools/](tools/) | `init.py`, and `check.py`, which runs before every change |

The rules of the base itself are in [AGENTS.md](AGENTS.md).
