# The research sweep

The procedure that keeps [practices.md](practices.md) current with new evidence. Any agent of any
harness can run it. Run it once a month, and when a new model, harness or major study appears.

## Steps

1. **Read** `practices.md` and `sources.md`. Note the practices with level P or J, and those whose
   date of check is older than 3 months.
2. **Search** for evidence since the last sweep (the line "Last research sweep" of `sources.md`), and
   for older work that it missed:
   - papers and preprints on coding agents, multi-agent software development, code review by
     models, context and token efficiency, prompt injection in agents;
   - benchmarks with a stated method (for example SWE-bench and its successors, Terminal-Bench);
   - the official documentation and engineering posts of the harness and model vendors;
   - measured reports of practitioners (numbers, with the project and the method).
3. **Judge** each source:
   - What was measured, on what, by whom? A vendor's claim about its own product is level P, not S.
   - Does it hold for every harness and budget, or for one case?
   - Does it support, contradict or extend a practice? Directly, or by a deduction?
4. **Write** one pull request:
   - each new source as a row of `sources.md` with an ID and a date;
   - each practice that changes: its rule, evidence, level, kind, support, confidence, scope and date;
   - the line "Last research sweep", also when nothing was found;
   - a new practice only when a rule of the template will cite it;
   - the rules of `template/` that cite a changed practice, in the same pull request;
   - the date of check of each practice that you read again and that still holds.
5. **Report** in the pull request body: what changed and why, what contradicts the current rules,
   and the questions that no source answered yet.

## The field trial

No number here was measured on this base. A field trial gives them, and comes before any new practice.

- **Projects**: a small utility; an application with an interface and a backend; an existing project
  with tests, dependencies and old problems.
- **Compare** three ways to do the same task: one agent with a few lines of instructions, the base at
  `low`, the base at `mid`. Each way starts from the same commit, with the same requirements and the same
  acceptance checks. The first against the second, on the same model, says what the rules give; the
  second against the third says what more agents and stronger models give. Alternate the ways. Write
  the sample before the start.
- **Tasks**: a feature; a bug; a refactoring; a change of a stored format; a new dependency; two
  independent features; two features that share a file; work taken up again after a stop.
- **Measure**, from the record of the harness and the tracker:

| Measure | What it says |
|---|---|
| **Cost for each accepted task**: the tokens of every run (failed attempts, fixes, reviews, discarded work) divided by the tasks that the owner accepted | The main measure: efficiency |
| Time from the start to the merge | Real speed |
| Defects found after the merge | Quality |
| Fix rounds for each pull request | What a review gives |
| Conflicts between branches | Coordination |
| Questions to the owner | Autonomy |
| Acceptance checks that pass at the first run | Correctness |
| Share of the tokens spent on the process | The weight of this base |

- **Write** each project as a `PRJ-` row of `sources.md`, and correct the practices that rest on one
  project: first P7, P15, P17, P18, P20, P21 and P22. A rule that shows no gain is removed.

## Rules of the sweep

- Never change a rule because a source is new. Change it because the evidence is better.
- Say what failed or was not found as plainly as what was found.
- Keep `tools/check.py` green: every ID that a rule cites exists, and the files stay under their caps.
