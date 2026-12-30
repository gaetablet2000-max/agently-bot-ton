# Rules of this project

The facts and rules that hold only for this project. Every agent reads this page at each start: keep
it under about 600 words, and write here only what the code does not show [P24]. The stack is a
decision, in `docs/DECISIONS.md`. An update of the base never changes this file.

## The product

<One paragraph: what it is, for whom, and what is out of scope.>

## Commands

Write each command between backticks; write `none` when the project has no such step. While the full
suite has no command, workers run every test [P18].

| Task | Command |
|---|---|
| Set up | <…> |
| Fast checks before a push (format, lint, types: seconds) | `tools/fast` |
| The acceptance checks (the open milestone's folder of `tests/acceptance/`) | <…> |
| The tests of one change | <…> |
| The full suite, with the acceptance checks of the closed milestones, before or at each merge (a CI job, or this machine) | <…> |
| Run the product locally | <…> |
| Read an issue: labels and text, then comments | `gh issue view N && gh issue view N --comments` |
| Read the diff of a pull request, after its head commit | `gh pr view N --json headRefOid && gh pr diff N` |
| Merge exactly the reviewed commit | `gh pr merge N --squash --match-head-commit <reviewed-sha>` |

## Areas

The parts of the code that two workers can change at the same time without conflict.

| Area | Paths |
|---|---|
| <…> | <…> |
| Shared | `docs/DECISIONS.md`, <the lock file, the schema, …> |

## Facts of the machine

<Paths, limits, services that are not ours, what no agent may touch.>
