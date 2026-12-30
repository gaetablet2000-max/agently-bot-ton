# Knowledge

The rules of the template rest on the practices in [practices.md](practices.md). A rule cites its
practice by its ID, for example `[P17]`. A practice cites its sources by their IDs in
[sources.md](sources.md). `tools/check.py` refuses an ID that does not exist.

The level says where the evidence comes from. It does not say that the evidence proves the rule: a
number measured in one project is a start value elsewhere. So each practice also has a kind, a
support and a confidence.

## Evidence levels

Each practice says how strong its evidence is.

| Level | Meaning |
|---|---|
| **M** | Measured in a real project: numbers, as the source reports them. |
| **S** | A study: a paper or a benchmark with a stated method. |
| **P** | Practice: what experienced teams do and wrote down, with no controlled measurement. |
| **J** | Judgement: a choice of the owner or of this base, with no outside evidence. |

A practice with level P or J is a candidate for a study. When a study contradicts a practice, the
practice changes or goes.

## Kind: how binding the rule is

| Kind | Meaning | In the rules |
|---|---|---|
| **invariant** | It holds in every case, because a breach costs more than the rule. | "must" or "never" |
| **default** | What to do first. When the case asks for something else, do that and say so. | Plain words |
| **heuristic** | A tip that depends on the harness, the plan or the project. Its numbers are start values. | Plain words, "about" |

The kind comes from the cost of a breach, not from the strength of the evidence: an invariant can
rest on weak evidence. `tools/check.py` refuses a rule with "must" or "never" that cites no invariant.

## Support and confidence: how well the evidence carries the rule

| Support | Meaning |
|---|---|
| **direct** | The source used or measured this rule, or the failure that it prevents, on coding agents. |
| **indirect** | The source studied something near: another task, another cause, or only the size of the problem. The rule is a deduction. |
| **none** | A choice or a judgement, with its owner. |

| Confidence | Meaning |
|---|---|
| **high** | A study or a measurement supports the rule directly, and a second source agrees. |
| **medium** | A source beside `[PRJ]` supports it, or part of it. |
| **low** | It rests on `[PRJ]` alone, on a judgement, or on a deduction. Test it in your project. |

## Scope

Each practice says when it holds. A practice measured on one project, one harness or one budget is
not general. Say the case.

## How the knowledge changes

- A research sweep ([RESEARCH.md](RESEARCH.md)) looks for new evidence and proposes changes.
- A project that uses this base sends back what it learned as an issue on this repository.
- A change of a practice and of the rules that cite it is one pull request.
- A practice that no rule cites, or that did not pay, is removed. Git keeps its history.
