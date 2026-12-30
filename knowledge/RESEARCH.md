# The research sweep

The procedure that keeps [practices.md](practices.md) current with new evidence. Any agent of any
harness can run it. Run it once a month, and when a new model, harness or major study appears.

## Steps

1. **Read** `practices.md` and `sources.md`. Note the practices with level P or J, and those whose
   date of check is older than 3 months.
2. **Search** for evidence since the last sweep (its date is at the head of the studies in
   `sources.md`):
   - papers and preprints on coding agents, multi-agent software development, code review by
     models, context and token efficiency, prompt injection in agents;
   - benchmarks with a stated method (for example SWE-bench and its successors, Terminal-Bench);
   - the official documentation and engineering posts of the harness and model vendors;
   - measured reports of practitioners (numbers, with the project and the method).
3. **Judge** each source:
   - What was measured, on what, by whom? A vendor's claim about its own product is level P, not S.
   - Does it hold for every harness and budget, or for one case?
   - Does it support, contradict or extend a practice?
4. **Write** one pull request:
   - each new source as a row of `sources.md` with an ID and a date;
   - each practice that changes: its rule, evidence, level, scope and date;
   - a new practice only when a rule of the template will cite it;
   - the rules of `template/` that cite a changed practice, in the same pull request;
   - the date of check of each practice that you read again and that still holds.
5. **Report** in the pull request body: what changed and why, what contradicts the current rules,
   and the questions that no source answered yet.

## Rules of the sweep

- Never change a rule because a source is new. Change it because the evidence is better.
- Say what failed or was not found as plainly as what was found.
- Keep `tools/check.py` green: every ID that a rule cites exists, and the files stay under their caps.
