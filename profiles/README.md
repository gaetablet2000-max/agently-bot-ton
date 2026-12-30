# Profiles

A project chooses its profile when `tools/init.py create` makes it, and changes it with
`tools/init.py configure`. The profile is in the project's `agently.json`. The template's `AGENTS.md`
says what the agents do with it; this page says how to choose.

## Budget: how much you can spend

The budget sets two things: the model of each tier, and the **most** agents that write at once. It
does not say how many to run: that comes from the independent work, and the depth of a review comes
from the risk [P26]. These are start values (level J): change them when your usage shows otherwise.

| Budget | Typical plans | Writers at once, at most |
|---|---|---|
| `low` | Claude Pro; GitHub Copilot Free, Pro or Pro+; other entry plans | 1 |
| `mid` | Claude Max (5x); GitHub Copilot Max or Business; team plans | 2 |
| `high` | Claude Max (20x); GitHub Copilot Enterprise; an API budget | 4 |

A project of a few thousand lines rarely has two areas that are independent: at any budget it runs
one writer. On `low`, the rules of [P17–P25] matter most: they save the most tokens.

## Model tiers

The work names a tier; the budget maps the tier to a model. [models.json](models.json) holds the map
for each harness. A role file lists its tiers: the first is its ordinary one, and each other one
becomes the agent `<role>-<tier>`, made from the same role file.

| Tier | Work | Agents |
|---|---|---|
| `light` | Documents, moves, counts | `implementer-light` |
| `standard` | Implementation, ordinary review, sweeps | `implementer`, `reviewer`, `sweeper` |
| `deep` | The review of a `risk:high` change, with the deep procedure of the role; a spike | `reviewer-deep`, `experimenter` |
| `escalation` | One more fix round, only when a must-fix is still open after the first [P27] | `implementer-escalation` |

**The coordinator** is the session that you open, so you choose its model (level J): the `deep`
model to plan a specification or a milestone; at budget `low`, the `standard` one for the rest of
the work.

**Your own models.** Write them into `models` in the project's `agently.json`, then run
`tools/init.py configure`. An update keeps them. Remove a line to go back to the value of the base.

**Claude Code.** A value is `model/effort`, or a model alone. The names `opus`, `sonnet` and `fable`
are aliases that always point to the newest model of that family.

**GitHub Copilot.** A value `Fusion …` is a level of Copilot Fusion in the model picker. An agent file
cannot choose it, so there is one agent for each role, and the coordinator asks the owner to set the
level of the tier before the work starts. The levels High and Max exist on the plans Max, Business and
Enterprise only: at `low` every tier is `Fusion Standard`.

**Where `deep` and `standard` are the same model** (Copilot at `low` and `high`, Claude Code at `high`),
a `risk:high` review is deeper by its procedure alone, and `doctor` says so. In the same way an
escalation on the same model changes only the approach. For a stronger model, write its name as the
value of the tier: on Copilot the project then gets a `reviewer-deep` agent that names it.

## Quality

Choose by the shape of the product [P10], and change the mode when the shape changes:

- `build-then-harden` (the default): a new product with a set of features that you want working
  soon, to show, test and try. Defects are queued; polish comes in batches [P42]; simplification,
  speed and long tests come in a harden milestone.
- `finish-each`: a product whose core is done and that grows by independent features, delivered
  one at a time.

In both modes, data, security and money are never "later": their `risk:high` issues are reviewed
and finished at once.
