# Knowledge

The rules of the template rest on the practices in [practices.md](practices.md). A rule cites its
practice by its ID, for example `[P17]`. A practice cites its sources by their IDs in
[sources.md](sources.md). `tools/check.py` refuses an ID that does not exist.

## Evidence levels

Each practice says how strong its evidence is.

| Level | Meaning |
|---|---|
| **M** | Measured in a real project: numbers, with the source that holds them. |
| **S** | A study: a paper or a benchmark with a stated method. |
| **P** | Practice: what experienced teams do and wrote down, with no controlled measurement. |
| **J** | Judgement: a choice of the owner or of this base, with no outside evidence. |

A practice with level P or J is a candidate for a study. When a study contradicts a practice, the
practice changes or goes.

## Scope

Each practice says when it holds. A practice measured on one project, one harness or one budget is
not general. Say the case.

## How the knowledge changes

- A research sweep ([RESEARCH.md](RESEARCH.md)) looks for new evidence and proposes changes.
- A project that uses this base sends back what it learned as an issue on this repository.
- A change of a practice and of the rules that cite it is one pull request.
- A practice that no rule cites, or that did not pay, is removed. Git keeps its history.
