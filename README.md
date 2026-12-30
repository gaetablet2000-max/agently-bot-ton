# Agently - Bot Ton

Etiquette for multi-agent programming: a small base of rules that every new project starts from, so
that AI agents plan, build, review and hand over work without stepping on each other's toes.

- **Any harness, any model.** The rules are plain Markdown in `AGENTS.md`. Adapters make the files
  of Claude Code and GitHub Copilot; any harness that reads `AGENTS.md` works with the rules alone.
  The workflow itself is made for Git and GitHub ([what is neutral](adapters/README.md)).
- **Any budget.** The roles are the same on a Pro plan and on a Max plan. The budget sets the models
  and the most agents at once; the risk of a change sets the depth of its review.
- **Evidence on the table.** Each rule cites a practice in [knowledge/](knowledge/). A practice says
  where its evidence comes from, how well it carries the rule, and whether the rule is an invariant, a
  default or a heuristic. Many rest on earlier private projects alone, and say so. The base itself is
  not measured yet: the [field trial](knowledge/RESEARCH.md) is the next step.
- **Small by design.** Made for small and medium projects: one coordinator, four roles, a few
  labels. It takes the best of large setups, not their machinery.

## Start a project

```sh
git clone https://github.com/gaetablet2000-max/agently-bot-ton.git
python3 agently-bot-ton/tools/init.py create path/to/project \
  --harness claude-code,copilot --budget low --quality build-then-harden --owner-language Italian
```

Then, in the project: `git config core.hooksPath tools/hooks`; commit and push this first version
yourself (the agents never push to `main`); open the agent and say "Read AGENTS.md and start". The
first session fills `docs/agents/PROJECT.md` with you.

## Keep it coherent

| Command of `tools/init.py` | What it does |
|---|---|
| `create TARGET` | Makes a project. Stops when it is already one |
| `update TARGET` | Takes the newer rules of the base, and brings a project of an older base to the form of this one |
| `configure TARGET --budget high` | Changes the profile. With no option: makes the agents again after you changed a role or a model |
| `labels TARGET` | Creates the labels on GitHub, with `gh`. Keeps those that exist |
| `doctor TARGET` | Says what is incoherent (exit 1), and what the project cannot do yet: the `risk:high` review, the checks, the hooks. `--strict` exits with 1 for what is missing too, but not for the hooks: each clone turns them on |

- `--dry-run` shows the whole plan, `agently.json` too. The files are written all together or not at all.
- An update keeps what the project changed, its models too, and never touches `docs/STATE.md`,
  `docs/DECISIONS.md` and `docs/agents/PROJECT.md`, not even when you deleted them. `doctor` says when
  one of them still has the form of an older base.
- When the project and the base both changed a file, you decide: `--take PATH` or `--keep PATH`. Until
  every path has a decision, the command writes nothing and exits with 1.
- A file that the base no longer has is listed; `update --prune` removes it, unless the project changed
  it. A role that goes takes its agents along.
- To change a role, edit `docs/agents/roles/` in the project, then run `configure`. The files in
  `.claude/agents/` and `.github/agents/` are made from it.

## What a project gets

| File | For |
|---|---|
| `AGENTS.md` | The coordinator: the session that plans and runs the work |
| `docs/agents/WORKER.md` | Every agent: how to read a rule, scope, tests, time and tokens, safety |
| `docs/agents/roles/` | The four roles: implementer, reviewer, experimenter (spikes), sweeper |
| `docs/agents/CLOSE.md` | The close of a milestone, read only then |
| `docs/agents/PROJECT.md` | The commands, the areas and the facts of this project |
| `docs/STATE.md`, `docs/DECISIONS.md` | Where the work is and who holds what; the decisions that are costly to reverse |
| `.github/` | Issue and pull request templates, labels |
| `tools/hooks/` | `commit-msg` removes the credit lines of AI tools, never a person; `pre-push` runs the project's `tools/fast`, or says that nothing ran |
| `agently.json` | The profile, the models of each tier, the version of the base and of this file's form, the hash of each managed file |
| Harness files | `CLAUDE.md`, `.claude/`, `.github/agents/` (the agents are made from the roles) |

## This repository

| Folder | What |
|---|---|
| [template/](template/) | What `init` copies into a project |
| [adapters/](adapters/) | How each harness reads the roles |
| [profiles/](profiles/) | How to choose a budget and a quality mode; the models of each tier |
| [knowledge/](knowledge/) | The practices, their evidence, and the research sweep |
| [tools/](tools/) | `init.py`, and `check.py`, which runs before every change and in the CI |
| [tests/](tests/) | The tests of `init.py`, the hooks, the profiles and the adapters |

The rules of the base itself are in [AGENTS.md](AGENTS.md).
