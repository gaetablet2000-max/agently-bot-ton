"""The agents that each harness gets from a role."""
import json
import re

from support import ProjectTest

import init


def split(text):
    head, body = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S).groups()
    return [line for line in head.splitlines() if not line.startswith("#")], body


class Agents(ProjectTest):
    def setUp(self):
        super().setUp()
        self.init("create", "--harness", "claude-code,copilot")

    def roles(self):
        for p in sorted((self.project / init.ROLES).glob("*.md")):
            yield init.parse_role(p.name, p.read_text(encoding="utf-8"))

    def test_generated_roles_match_source(self):
        for meta, body in self.roles():
            for i, tier in enumerate(meta["tiers"]):
                head, copy = split(self.read(".claude/agents/%s%s.md" % (meta["name"], "-" + tier if i else "")))
                self.assertEqual(copy, body)
                description = json.loads(head[1].partition(": ")[2])
                self.assertEqual(description, meta["description"] + (" " + init.TIER_USE[tier] if i else ""))
            self.assertEqual(split(self.read(".github/agents/%s.agent.md" % meta["name"]))[1], body)

    def test_agents_say_where_they_come_from(self):
        for folder in (".claude/agents", ".github/agents"):
            for p in (self.project / folder).iterdir():
                self.assertRegex(p.read_text(encoding="utf-8"), r"\A---\n# Made from docs/agents/roles/\w+\.md and agently\.json\. Do not edit")

    def test_claude_fields(self):
        head, _ = split(self.read(".claude/agents/reviewer.md"))
        self.assertEqual([line.partition(":")[0] for line in head], ["name", "description", "model", "effort", "tools", "omitClaudeMd", "isolation"])
        self.assertIn("tools: Read, Grep, Glob, Edit, Write, Bash", head)

    def test_copilot_level_gives_one_agent_with_no_model(self):
        names = {p.name for p in (self.project / ".github/agents").iterdir()}
        self.assertEqual(names, {"%s.agent.md" % meta["name"] for meta, _ in self.roles()})
        self.assertNotIn("\nmodel:", self.read(".github/agents/reviewer.agent.md"))

    def test_copilot_model_gives_an_agent_for_its_tier(self):
        p = self.profile()
        p["models"]["copilot"]["deep"] = "some-model"
        self.edit_profile(**p)
        self.init("configure")
        self.assertIn("\nmodel: some-model\n", self.read(".github/agents/reviewer-deep.agent.md"))
        self.assertNotIn("\nmodel:", self.read(".github/agents/reviewer.agent.md"))
