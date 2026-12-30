"""update and configure: what the project changed stays, and nothing diverges in silence."""
import re

from support import ProjectTest

import init

ROLE = "docs/agents/roles/reviewer.md"
AGENTS = (".claude/agents/reviewer.md", ".claude/agents/reviewer-deep.md", ".github/agents/reviewer.agent.md")


class MidProject(ProjectTest):
    def setUp(self):
        super().setUp()
        self.init("create", "--harness", "claude-code,copilot", "--budget", "mid", "--owner-language", "Italian")


class Update(MidProject):
    def test_update_twice_changes_nothing(self):
        before = self.tree()
        self.init("update")
        self.init("update")
        self.assertEqual(self.tree(), before)

    def test_update_preserves_owned_files(self):
        base = self.other_base()
        for rel in ("docs/STATE.md", "docs/DECISIONS.md", "docs/agents/PROJECT.md"):
            self.append("template/" + rel, "\nNewer.\n", base)
        self.append("docs/STATE.md", "\nMine.\n")
        (self.project / "docs/DECISIONS.md").unlink()
        project = self.read("docs/agents/PROJECT.md")
        self.init("update", base=base)
        self.assertTrue(self.read("docs/STATE.md").endswith("\nMine.\n"))
        self.assertFalse((self.project / "docs/DECISIONS.md").exists())
        self.assertEqual(self.read("docs/agents/PROJECT.md"), project)

    def test_update_takes_the_newer_rules(self):
        base = self.other_base()
        self.append("template/AGENTS.md", "\nNewer.\n", base)
        self.init("update", base=base)
        self.assertIn("\nNewer.\n", self.read("AGENTS.md"))

    def test_update_writes_back_a_missing_rule(self):
        (self.project / "docs/agents/WORKER.md").unlink()
        self.init("update")
        self.assertTrue((self.project / "docs/agents/WORKER.md").is_file())

    def test_changed_rule_stays_while_the_base_stands_still(self):
        self.append("AGENTS.md", "\nMine.\n")
        self.assertIn("AGENTS.md (changed in the project)", self.init("update"))
        self.assertIn("\nMine.\n", self.read("AGENTS.md"))

    def test_conflict_writes_nothing(self):
        base = self.other_base()
        self.append("template/AGENTS.md", "\nNewer.\n", base)
        self.append("template/docs/agents/WORKER.md", "\nNewer.\n", base)
        self.append("AGENTS.md", "\nMine.\n")
        before = self.tree()
        self.assertIn("Nothing was written", self.init("update", base=base, code=1))
        self.assertEqual(self.tree(), before)

    def conflict(self):
        base = self.other_base()
        self.append("template/AGENTS.md", "\nNewer.\n", base)
        self.append("AGENTS.md", "\nMine.\n")
        for _ in range(2):  # it asks until there is a decision
            self.assertIn("the project and the base both changed it", self.init("update", base=base, code=1))
            self.assertIn("\nMine.\n", self.read("AGENTS.md"))
        return base

    def test_conflict_take(self):
        base = self.conflict()
        self.init("update", "--take", "AGENTS.md", base=base)
        self.assertIn("\nNewer.\n", self.read("AGENTS.md"))
        self.assertNotIn("\nMine.\n", self.read("AGENTS.md"))

    def test_conflict_keep(self):
        base = self.conflict()
        self.init("update", "--keep", "AGENTS.md", base=base)
        self.init("update", base=base)
        self.assertIn("\nMine.\n", self.read("AGENTS.md"))

    def test_take_of_an_unknown_file_is_an_error(self):
        for rel in ("no/such/file", "docs/STATE.md"):
            self.assertIn("not a file that this command manages", self.init("update", "--take", rel, code=1))

    def test_update_refuses_a_change_of_profile(self):
        before = self.tree()
        self.assertIn("unrecognized arguments: --budget high", self.init("update", "--budget", "high", code=2))
        self.assertEqual(self.tree(), before)

    def test_update_preserves_custom_models(self):
        p = self.profile()
        p["models"]["claude-code"]["standard"] = "claude-opus-5-6[1m]/low"
        self.edit_profile(**p)
        self.assertIn("claude-code.standard: claude-opus-5-6[1m]/low", self.init("update"))
        self.assertEqual(self.profile()["models"]["claude-code"]["standard"], "claude-opus-5-6[1m]/low")
        self.assertIn("model: claude-opus-5-6[1m]\neffort: low\n", self.read(AGENTS[0]))
        self.init("doctor")

    def test_new_models_of_the_base_arrive_beside_custom_ones(self):
        base = self.other_base()
        path = base / "profiles/models.json"
        path.write_text(path.read_text().replace('"opus/high",   "deep": "opus/xhigh"', '"opus/max", "deep": "fable/max"'))
        p = self.profile()
        p["models"]["claude-code"]["standard"] = "haiku"
        self.edit_profile(**p)
        self.init("update", base=base)
        models = self.profile()["models"]["claude-code"]
        self.assertEqual((models["standard"], models["deep"]), ("haiku", "fable/max"))

    def test_obsolete_files(self):
        base = self.other_base()
        for rel in ("sweeper", "experimenter"):
            (base / "template/docs/agents/roles" / (rel + ".md")).unlink()
        self.append("docs/agents/roles/sweeper.md", "\nMine.\n")
        self.assertIn("update --prune removes it", self.init("update", base=base))
        self.assertTrue((self.project / "docs/agents/roles/experimenter.md").is_file())
        self.init("update", "--prune", base=base)
        self.assertFalse((self.project / "docs/agents/roles/experimenter.md").exists())
        self.assertIn("\nMine.\n", self.read("docs/agents/roles/sweeper.md"))
        self.assertIn("\nMine.\n", self.read(".claude/agents/sweeper.md"))

    def test_prune_removes_role_and_derived_agents(self):
        base = self.other_base()
        (base / "template" / ROLE).unlink()
        self.init("update", "--prune", base=base)
        for rel in (ROLE, *AGENTS):
            self.assertFalse((self.project / rel).exists(), rel)
        out = self.init("doctor", base=base)
        self.assertNotIn("no longer used", out)
        self.assertRegex(out, r"risk:high review +MISSING +there is no role reviewer")

    def test_repeated_prune_is_idempotent(self):
        base = self.other_base()
        (base / "template" / ROLE).unlink()
        (base / "template/docs/agents/roles/sweeper.md").unlink()
        self.append("docs/agents/roles/sweeper.md", "\nMine.\n")
        self.append("template/docs/agents/WORKER.md", "\nNewer.\n", base)
        self.init("configure", "--harness", "claude-code", base=base)
        for args in ((), ("--prune",)):
            with self.subTest(args):
                self.init("update", *args, base=base)
                before = self.tree()
                self.assertIn("agently.json: no change", self.init("update", *args, base=base))
                self.assertEqual(self.tree(), before)
        self.assertFalse(any(rel.startswith(".github/agents/") for rel in before))

    def test_role_with_crlf(self):
        for rel, data in self.tree().items():
            (self.project / rel).write_bytes(data.replace(b"\n", b"\r\n"))
        self.assertIn("no command", self.init("doctor"))
        out = self.init("update")
        self.assertIn("update: 2\n  tools/hooks/commit-msg\n  tools/hooks/pre-push\n", out)  # sh cannot run them
        self.assertNotIn("changed in the project", out)
        self.assertNotIn(b"\r", self.tree()["tools/hooks/pre-push"])
        self.append(ROLE, "\r\nLocal rule.\r\n")
        self.init("configure")
        self.assertTrue(self.read(AGENTS[0]).endswith("\nLocal rule.\n"))
        self.init("doctor")

    def test_dry_run_reports_manifest_changes(self):
        before = self.tree()
        out = self.init("configure", "--budget", "high", "--owner-language", "French", "--dry-run")
        self.assertIn("agently.json: changes", out)
        self.assertIn("budget: mid -> high", out)
        self.assertIn("owner_language: Italian -> French", out)
        self.assertEqual(self.tree(), before)


class Upgrade(MidProject):
    """From a project as the first version of the base made it: form 1 of agently.json."""

    def setUp(self):
        super().setUp()
        for path in (self.project / init.ROLES).glob("*.md"):
            path.write_text(re.sub(r"tiers: \[(\w+).*\]", r"tier: \1", path.read_text(encoding="utf-8")), encoding="utf-8")
        for rel in (AGENTS[1], ".claude/agents/implementer-light.md", ".claude/agents/implementer-escalation.md", "docs/agents/CLOSE.md"):
            (self.project / rel).unlink()
        state = re.sub(r"## In flight\n.*?(?=## Next)", "## In flight\n\n- Nothing.\n\n", self.read(init.STATE), flags=re.S)
        (self.project / init.STATE).write_text(state + "\n- The first milestone and its spikes (`planner`).\n", encoding="utf-8")
        profile = self.profile()
        del profile["schema_version"]
        profile["models"]["copilot"] = {"picker": "Copilot Fusion High"}
        profile["base"] = {"repo": "/a/folder", "version": "unknown"}
        profile["managed"] = {rel: init.sha(data) for rel, data in self.tree().items() if rel not in (*init.OWNED, "agently.json")}
        (self.project / "agently.json").write_text(init.json.dumps(profile), encoding="utf-8")

    def test_upgrade_from_v1(self):
        state = self.read(init.STATE)
        self.assertIn("schema_version: 1 -> 2", self.init("update"))
        p = self.profile()
        self.assertEqual((p["schema_version"], p["budget"], p["owner_language"], p["harness"]), (2, "mid", "Italian", ["claude-code", "copilot"]))
        self.assertEqual(self.read(init.STATE), state)
        self.assertTrue((self.project / AGENTS[1]).is_file())
        self.init("doctor")
        before = self.tree()
        self.init("update")
        self.assertEqual(self.tree(), before)

    def test_upgrade_from_v1_with_custom_role(self):
        self.append(ROLE, "\nMine.\n")
        before = self.tree()
        self.assertIn("NEEDS A DECISION", self.init("update", code=1))
        self.assertEqual(self.tree(), before)
        self.init("update", "--keep", ROLE)
        self.assertIn("\nMine.\n", self.read(ROLE))
        self.assertIn("\nMine.\n", self.read(AGENTS[0]))
        self.assertIn("write tiers: [standard, deep] in " + ROLE, self.init("doctor"))
        (self.project / ROLE).write_text(self.read(ROLE).replace("tier: standard", "tiers: [standard, deep]"), encoding="utf-8")
        self.init("configure")
        self.assertIn("\nMine.\n", self.read(AGENTS[1]))
        self.assertRegex(self.init("doctor"), r"risk:high review, claude-code +OK")

    def test_upgrade_from_v1_takes_the_role_of_the_base(self):
        self.append(ROLE, "\nMine.\n")
        self.init("update", "--take", ROLE)
        self.assertNotIn("\nMine.\n", self.read(ROLE))
        self.init("doctor")

    def test_upgrade_preserves_deleted_owned_files(self):
        (self.project / init.STATE).unlink()
        self.init("update")
        self.init("update")
        self.assertFalse((self.project / init.STATE).exists())
        self.assertIn("docs/STATE.md is missing: write it, or copy it from", self.init("doctor", code=1))

    def test_doctor_reports_legacy_state_structure(self):
        self.init("update")
        out = self.init("doctor")
        self.assertIn("docs/STATE.md: no table |Issues|Worker|Area and shared files|Branch|Base commit|State|", out)
        self.assertIn("there is no role `planner`", out)
        self.init("doctor", "--strict", code=1)

    def test_only_update_takes_an_older_form(self):
        before = self.tree()
        for command in ("configure", "doctor"):
            self.assertIn("an older base made it: run update", self.init(command, code=1))
        self.assertEqual(self.tree(), before)


class Configure(MidProject):
    def test_role_change_reaches_every_agent(self):
        self.append(ROLE, "\nLocal rule.\n")
        self.init("doctor", code=1)
        self.init("configure")
        for rel in AGENTS:
            self.assertIn("\nLocal rule.\n", self.read(rel))
        self.init("doctor")
        self.init("update")
        for rel in (ROLE, *AGENTS):
            self.assertIn("\nLocal rule.\n", self.read(rel))

    def test_a_role_of_the_project_becomes_an_agent(self):
        (self.project / "docs/agents/roles/translator.md").write_text(
            "---\nname: translator\ndescription: Translates: all of it.\ntiers: [light]\ntools: [read, edit]\n---\n\nTranslate.\n")
        self.init("configure")
        self.assertIn('description: "Translates: all of it."', self.read(".claude/agents/translator.md"))
        self.assertTrue((self.project / ".github/agents/translator.agent.md").is_file())

    def test_agent_edited_by_hand_is_reported_and_kept(self):
        self.append(AGENTS[0], "\nBy hand.\n")
        for command in ("update", "configure"):
            self.assertIn("move the change to " + ROLE, self.init(command, code=1))
            self.assertIn("\nBy hand.\n", self.read(AGENTS[0]))
        self.assertIn("an agent is always made from its role", self.init("update", "--keep", AGENTS[0], code=1))
        self.init("configure", "--take", AGENTS[0])
        self.assertNotIn("\nBy hand.\n", self.read(AGENTS[0]))
        self.init("doctor")

    def test_configure_changes_only_what_was_asked(self):
        self.append("AGENTS.md", "\nMine.\n")
        before = self.profile()
        self.init("configure", "--budget", "high")
        after = self.profile()
        self.assertEqual(after["budget"], "high")
        for key in ("harness", "quality", "owner_language"):
            self.assertEqual(after[key], before[key])
        self.assertIn("\nMine.\n", self.read("AGENTS.md"))
        self.init("doctor")

    def test_configure_conflict_preserves_entire_profile(self):
        self.append(AGENTS[0], "\nBy hand.\n")
        before = self.tree()
        self.assertIn("Nothing was written", self.init("configure", "--budget", "high", "--quality", "finish-each", code=1))
        self.assertEqual(self.tree(), before)
        self.init("configure", "--budget", "high", "--quality", "finish-each", "--take", AGENTS[0])
        self.assertEqual((self.profile()["budget"], self.profile()["quality"]), ("high", "finish-each"))
        self.init("doctor")

    def test_new_harness_beside_a_file_of_the_project(self):
        self.project = self.tmp / "other"
        self.init("create", "--harness", "copilot")
        (self.project / "CLAUDE.md").write_text("mine\n", encoding="utf-8")
        before = self.tree()
        self.init("configure", "--harness", "claude-code,copilot", code=1)
        self.assertEqual(self.tree(), before)
        self.init("configure", "--harness", "claude-code,copilot", "--keep", "CLAUDE.md")
        self.assertEqual(self.read("CLAUDE.md"), "mine\n")
        self.init("doctor")

    def test_configure_leaves_the_rules_to_update(self):
        base = self.other_base()
        self.append("template/AGENTS.md", "\nNewer.\n", base)
        self.init("configure", "--quality", "finish-each", base=base)
        self.assertNotIn("\nNewer.\n", self.read("AGENTS.md"))

    def test_harness_that_leaves_and_comes_back(self):
        self.init("configure", "--harness", "claude-code")
        self.assertIn(AGENTS[2], self.profile()["managed"])  # still there, still managed
        self.assertIn("no longer used", self.init("doctor"))
        self.init("update", "--prune")
        self.assertFalse((self.project / AGENTS[2]).exists())
        self.assertNotIn(AGENTS[2], self.profile()["managed"])
        self.init("configure", "--harness", "claude-code,copilot")
        self.assertTrue((self.project / AGENTS[2]).is_file())
        self.init("doctor")

    def test_broken_role_stops_before_writing(self):
        (self.project / ROLE).write_text("no front matter\n")
        before = self.tree()
        self.assertIn("no front matter", self.init("configure", "--budget", "high", code=1))
        self.assertEqual(self.tree(), before)
