"""The map of tiers to models: the generator uses it, and it keeps what profiles/README.md says."""
import json
import unittest

from support import BASE, ProjectTest

import init

MATRIX = json.loads((BASE / "profiles/models.json").read_text(encoding="utf-8"))
ORDER = {  # from the weakest to the strongest
    "claude-code": lambda v: (("haiku", "sonnet", "opus", "fable").index(v.partition("/")[0]), init.EFFORTS.index(v.partition("/")[2])),
    "copilot": ("Fusion Standard", "Fusion High", "Fusion Max").index,
}


class Matrix(unittest.TestCase):
    def test_every_harness_budget_and_tier_has_a_model(self):
        self.assertEqual(set(MATRIX), set(init.HARNESSES))
        for harness, budgets in MATRIX.items():
            self.assertEqual(set(budgets), set(init.BUDGETS), harness)
            for budget, tiers in budgets.items():
                self.assertEqual(set(tiers), set(init.TIERS), (harness, budget))

    def test_no_tier_is_weaker_than_the_one_below(self):
        for harness, budgets in MATRIX.items():
            for budget, tiers in budgets.items():
                ranks = [ORDER[harness](tiers[t]) for t in init.TIERS]
                self.assertEqual(ranks, sorted(ranks), (harness, budget))

    def test_no_budget_is_weaker_than_the_one_below(self):
        for harness, budgets in MATRIX.items():
            for tier in init.TIERS:
                ranks = [ORDER[harness](budgets[b][tier]) for b in init.BUDGETS]
                self.assertEqual(ranks, sorted(ranks), (harness, tier))

    def test_copilot_low_uses_only_the_level_of_every_plan(self):
        # Free, Student, Pro and Pro+ have no Fusion High or Max (docs of Copilot, read 2026-12-30).
        self.assertEqual(set(MATRIX["copilot"]["low"].values()), {"Fusion Standard"})


class Generated(ProjectTest):
    def agent(self, name):
        head = self.read(".claude/agents/%s.md" % name).split("---\n")[1]
        fields = dict(line.split(": ", 1) for line in head.splitlines() if not line.startswith("#"))
        return fields["model"] + "/" + fields["effort"]

    def test_high_risk_review_uses_deep(self):
        for budget in init.BUDGETS:
            with self.subTest(budget):
                self.project = self.tmp / budget
                self.init("create", "--budget", budget)
                self.assertEqual(self.agent("reviewer-deep"), MATRIX["claude-code"][budget]["deep"])

    def test_every_agent_has_the_model_of_its_tier(self):
        want = {"implementer": "standard", "implementer-light": "light", "implementer-escalation": "escalation",
                "reviewer": "standard", "reviewer-deep": "deep", "experimenter": "deep", "sweeper": "standard"}
        for budget in init.BUDGETS:
            with self.subTest(budget):
                self.project = self.tmp / budget
                self.init("create", "--budget", budget)
                self.assertEqual({p.stem for p in (self.project / ".claude/agents").iterdir()}, set(want))
                for name, tier in want.items():
                    self.assertEqual(self.agent(name), MATRIX["claude-code"][budget][tier], name)
