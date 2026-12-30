"""tools/check.py finds a text that no longer agrees with the others: each case breaks one thing."""
import subprocess
import sys

import support
from support import ProjectTest

ROLES = "template/docs/agents/roles/"
CASES = {
    # what is broken: (file, old text, new text, what check.py says)
    "tier of the reviewer": (ROLES + "reviewer.md", "tiers: [standard, deep]", "tiers: [light, deep]", "is not what the roles make"),
    "reviewer without deep": (ROLES + "reviewer.md", "tiers: [standard, deep]", "tiers: [standard]", "`reviewer-deep`, which does not exist"),
    "label renamed": ("template/.github/labels.json", '"risk:high"', '"risk:higher"', "label `risk:high`, which does not exist"),
    "label with no rule": ("template/.github/labels.json", '"later"', '"someday"', "someday is used by no rule"),
    "kind of label that does not exist": ("template/.github/ISSUE_TEMPLATE/task.md", "one risk:,", "one risk:, one area:,", "kind of label area:"),
    "practice cited inside the practices": ("knowledge/practices.md", "[P47]", "[P999]", "names P999"),
    "practice cited by a rule": ("template/AGENTS.md", "[P46]", "[P998]", "names P998"),
    "practice with no rule": (ROLES + "reviewer.md", "[P15]", "", "P15 is cited by no rule"),
    "source that does not exist": ("knowledge/practices.md", "[FLICT]", "[FLOCT]", "FLOCT is cited but not"),
    "role that does not exist": ("template/docs/STATE.md", "- Nothing.", "- Ask the `planner`.", "`planner`, which does not exist"),
    "path that does not exist": ("template/AGENTS.md", "`docs/agents/CLOSE.md`", "`docs/agents/END.md`", "names docs/agents/END.md"),
    "confidence above the evidence": ("knowledge/practices.md", "**Kind.** default. **Support.** direct. **Confidence.** low.",
                                      "**Kind.** default. **Support.** direct. **Confidence.** high.", "its confidence is low"),
    "practice with no kind": ("knowledge/practices.md", "**Kind.** heuristic.", "**Kind.** rule.", "its kind, support and confidence"),
    "never on a default": ("template/AGENTS.md", "Write\n  no file that only records work", "Never\n  write a file that only records work", "with no invariant cited"),
    "model in a rule": ("template/AGENTS.md", "on the `escalation` tier", "on Opus", "names `Opus`"),
    "command of the tracker in a role": (ROLES + "reviewer.md", "the issue and the diff.", "`gh pr diff N`.", "names `gh pr`"),
    "file over its cap": ("template/docs/agents/CLOSE.md", "# The close", "word " * 300 + "\n# The close", "over its cap"),
    "date of the sweep": ("knowledge/sources.md", "**Last research sweep:**", "**Sweep:**", "last research sweep"),
}


class Mutations(ProjectTest):
    def check(self, base):
        return subprocess.run([sys.executable, str(base / "tools/check.py"), "--texts"], capture_output=True, text=True)

    def test_each_broken_text_is_found(self):
        base = self.other_base()
        self.assertEqual(self.check(base).stdout, "ok\n")
        for name, (rel, old, new, said) in CASES.items():
            with self.subTest(name):
                path = base / rel
                good = path.read_text(encoding="utf-8")
                self.assertIn(old, good)
                path.write_text(good.replace(old, new), encoding="utf-8")
                p = self.check(base)
                path.write_text(good, encoding="utf-8")
                self.assertEqual(p.returncode, 1, p.stdout)
                self.assertIn(said, p.stdout)


class Copy(ProjectTest):
    def test_copy_excludes_temporary_directory(self):
        small = self.tmp / "small"
        for name in ("template", "adapters", "profiles", "knowledge", "tools", "tests", ".git"):
            (small / name).mkdir(parents=True)
            (small / name / "file.md").write_text("x", encoding="utf-8")
        self.addCleanup(setattr, support, "BASE", support.BASE)
        support.BASE, self.tmp = small, small / "tmp"
        self.tmp.mkdir()
        copied = {p.name for p in self.other_base().iterdir()}
        self.assertEqual(copied, {"template", "adapters", "profiles", "knowledge", "tools", "tests"})
