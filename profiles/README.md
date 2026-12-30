# Profiles

A project chooses its profile when `tools/init.py` makes it. The profile is in the project's
`agently.json`. What each key does is in the template's `AGENTS.md` § 0 and § 4; this page says how
to choose.

## Budget: from the plan that you pay for

The roles are the same at every budget. The budget sets how many agents work at once, which reviews
run, and which model each tier uses [P26]. These are start values (level J): change them when your
usage shows otherwise.

| Budget | Typical plans | How the work runs |
|---|---|---|
| `low` | Claude Pro; GitHub Copilot Free or Pro; other entry plans | One session plays the roles in turn. The independent review runs for high risk only. |
| `mid` | Claude Max (5x); GitHub Copilot Pro+; team plans | Subagents, 2 that write at once. Review from medium risk. |
| `high` | Claude Max (20x); enterprise plans; an API budget | Up to 4 writers in separate areas. |

On `low`, the rules of [P17–P25] matter most: they save the most tokens.

## Model tiers

A role file names a tier. [models.json](models.json) maps each tier to a model of each harness for
each budget; `tools/init.py` writes the result into the generated role files and into
`agently.json`.

| Tier | Use |
|---|---|
| `deep` | The review of `risk:high` changes; the coordinator's plan when the budget allows |
| `standard` | implementer, reviewer, experimenter, sweeper |
| `light` | Documents, moves, counts |
| `escalation` | Only after the standard model failed twice on the same point [P27] |

**The coordinator** is the session that you open, so you choose its model (level J): the `deep`
model to plan a specification or a milestone; at budget `low`, the `standard` one for the rest of
the work.

**Claude Code.** A value is `model/effort`. The names `opus`, `sonnet` and `fable` are aliases that
always point to the newest model of that family.

**GitHub Copilot.** Copilot Fusion chooses the models of each request; you choose an effort level in
the model picker (Standard, High or Max). Its docs say that the higher levels are not on every plan,
so check yours. A custom agent cannot choose a Fusion level, so the generated Copilot agents name no
model and use the one in the picker. To pin a model for one role, add `model:` to its file.

## Quality

Choose by the shape of the product [P10], and change the mode when the shape changes:

- `build-then-harden` (the default): a new product with a set of features that you want working
  soon, to show, test and try. Defects are queued; polish comes in batches [P42]; simplification,
  speed and long tests come in a harden milestone.
- `finish-each`: a product whose core is done and that grows by independent features, delivered
  one at a time.

In both modes, data, security and money are never "later": their `risk:high` issues are reviewed
and finished at once.
