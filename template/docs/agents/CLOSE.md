# The close of a milestone

Read this page only when a milestone closes. The close is the last issue of the milestone, with these
boxes [P39]:

1. **Sweep.** The `sweeper` removes dead code, drift and slow or flaky checks.
2. **Dogfood.** An agent uses the product as a user would, and files what a user meets first.
3. **Acceptance.** Every script of `tests/acceptance/` passes on the default branch. Then the scripts of
   this milestone join the full suite for good: add their folder to its command or its CI job. From now
   on, one that fails is a red check [P48].
4. **The owner's run** [P44]. Notes for the owner: what a user can do now, how to install it, the
   known limits, what no one checked. The owner uses the product on the real target; an agent's demo
   does not count. What the owner finds is filed before the next milestone.
5. **The process.** From the merged pull requests: the review rounds, the conflicts, the defects found
   after a merge, the questions to the owner. Say what to change, the number of writers too [P40].
6. **The rules.** What the milestone taught is written once, in `PROJECT.md` or as a proposal for the
   rules; a rule that did not pay is removed. A lesson for other projects is an issue on the base,
   with its numbers and their conditions [P41].
7. **Report.** On the close issue: each exit criterion with its evidence, what slipped and why, the
   decisions that changed. Tell the owner in short.
