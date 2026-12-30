# Rules of this project

The facts and rules that hold only for this project. Every agent reads this page. It may add to the
rules of the base; it never weakens a guard rail. An update of the base never changes this file.
Write here only what the code does not show [P24]: no overview of the repository. The stack is a
decision, in `docs/DECISIONS.md`.

## The product

<One paragraph: what it is, for whom, and what is out of scope.>

## Commands

| Task | Command |
|---|---|
| Set up | <…> |
| Fast checks before a push (format, lint, types), in `tools/fast` | <…> |
| The acceptance checks (`tests/acceptance/`) | <…> |
| The tests of one change | <…> |
| The full suite (at the merge, or in CI) | <…> |
| Run the product locally | <…> |

## Areas

The parts of the code that two workers can change at the same time without conflict, for parallel
work (`AGENTS.md` § 3).

| Area | Paths |
|---|---|
| <…> | <…> |

## Facts of the machine

<Paths, limits, services that are not ours, what must never be touched.>
