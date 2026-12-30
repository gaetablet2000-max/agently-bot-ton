"""create, labels, doctor, and errors while writing."""
import json
import os
import subprocess
import sys

from support import BASE, ProjectTest

import init

MID = ("--harness", "claude-code,copilot", "--budget", "mid", "--quality", "finish-each", "--owner-language", "Italian")


class Create(ProjectTest):
    def test_reinit_preserves_profile(self):
        self.init("create", *MID)
        before = self.tree()
        self.assertIn("already a project", self.init("create", code=1))
        self.assertEqual(self.tree(), before)

    def test_profile_is_what_was_asked(self):
        self.init("create", *MID)
        p = self.profile()
        self.assertEqual((p["harness"], p["budget"], p["quality"], p["owner_language"]), (["claude-code", "copilot"], "mid", "finish-each", "Italian"))

    def test_every_profile_is_coherent(self):
        for harness in ("claude-code", "copilot", "claude-code,copilot", "none"):
            for budget in init.BUDGETS:
                for quality in init.QUALITIES:
                    with self.subTest(harness=harness, budget=budget, quality=quality):
                        self.project = self.tmp / "-".join((harness, budget, quality))
                        self.init("create", "--harness", harness, "--budget", budget, "--quality", quality)
                        before = self.tree()
                        self.init("doctor")
                        self.init("update")
                        self.assertEqual(self.tree(), before)

    def test_no_harness_gives_the_rules_alone(self):
        self.init("create", "--harness", "none")
        self.assertTrue((self.project / "AGENTS.md").is_file())
        self.assertFalse(any(p.startswith((".claude", ".github/agents", "CLAUDE")) for p in self.tree()))
        self.assertEqual(self.profile()["harness"], [])

    def test_existing_file_needs_a_decision(self):
        self.project.mkdir()
        (self.project / "AGENTS.md").write_text("mine\n")
        out = self.init("create", code=1)
        self.assertIn("NEEDS A DECISION", out)
        self.assertIn("Nothing was written", out)
        self.assertEqual(self.tree(), {"AGENTS.md": b"mine\n"})
        self.init("create", "--keep", "AGENTS.md")
        self.assertEqual(self.read("AGENTS.md"), "mine\n")
        self.init("doctor")
        self.init("update")
        self.assertEqual(self.read("AGENTS.md"), "mine\n")

    def test_hooks_are_executable(self):
        self.init("create")
        for hook in ("commit-msg", "pre-push"):
            self.assertTrue(os.access(self.project / "tools/hooks" / hook, os.X_OK))

    def test_dry_run_writes_nothing_and_shows_the_profile(self):
        out = self.init("create", "--budget", "high", "--dry-run")
        self.assertFalse(self.project.exists())
        self.assertIn("budget: none -> high", out)

    def test_zip_copy_has_a_version_and_no_local_path(self):
        self.init("create", base=self.other_base())
        base = self.profile()["base"]
        self.assertRegex(base["version"], r"^files-[0-9a-f]{12}$")
        self.assertIsNone(base["repo"])
        self.assertNotIn(str(self.tmp), self.read("agently.json"))

    def test_copy_inside_another_repository_has_its_own_version(self):
        base = self.other_base()
        subprocess.run(["git", "init", "-q", str(self.tmp)], check=True)
        self.init("create", base=base)
        self.assertTrue(self.profile()["base"]["version"].startswith("files-"))


class Errors(ProjectTest):
    def test_blocked_path_stops_before_writing(self):
        self.project.mkdir()
        (self.project / "docs").write_text("a file\n")
        for args in ((), ("--dry-run",)):
            self.assertIn("docs is not a folder", self.init("create", *args, code=1))
            self.assertEqual(self.tree(), {"docs": b"a file\n"})

    def test_link_out_of_the_project_is_refused(self):
        self.project.mkdir()
        (self.tmp / "outside").mkdir()
        (self.project / "docs").symlink_to(self.tmp / "outside")
        self.assertIn("outside the project", self.init("create", code=1))
        self.assertEqual(list((self.tmp / "outside").iterdir()), [])

    def fail_at(self, count):
        """Make the write number count fail, as a full disk does."""
        real, calls = init.os.replace, []

        def replace(src, dst):
            calls.append(dst)
            if len(calls) == count:
                raise OSError("no space left")
            return real(src, dst)
        init.os.replace = replace
        self.addCleanup(setattr, init.os, "replace", real)

    def test_failed_init_is_recoverable(self):
        self.fail_at(6)
        with self.assertRaises(SystemExit) as e:
            init.apply(self.project, {"a/b/%d" % i: b"x" for i in range(9)})
        self.assertIn("The project is as it was", str(e.exception))
        self.assertFalse(self.project.exists())
        self.init("create")
        self.init("doctor")

    def test_failed_update_brings_the_old_files_back(self):
        self.init("create")
        before = self.tree()
        self.fail_at(3)
        with self.assertRaises(SystemExit):
            init.apply(self.project, {"AGENTS.md": b"new", "CLAUDE.md": None, "docs/new/x": b"new", "docs/STATE.md": b"new"})
        self.assertEqual(self.tree(), before)
        self.assertFalse((self.project / "docs/new").exists())

    def test_broken_profile_stops_with_a_reason(self):
        self.init("create")
        good = self.profile()
        for values, reason in (({"budget": "huge"}, "budget is one of"), ({"harness": ["emacs"]}, "harness takes"), ({"owner_language": ""}, "owner_language"),
                               ({"schema_version": "2"}, "schema_version is not"), ({"schema_version": init.SCHEMA + 1}, "a newer base made it"),
                               ({"managed": {"../../x": "0"}}, "outside the project"), ({"models": {"claude-code": {"deep": 3}}}, "models.claude-code")):
            self.edit_profile(**{**good, **values})
            before = self.tree()
            for command in ("update", "configure", "doctor"):
                self.assertIn(reason, self.init(command, code=1))
            self.assertEqual(self.tree(), before)


class Labels(ProjectTest):
    """gh is a script that keeps its labels in a file; no call leaves this machine."""

    def setUp(self):
        super().setUp()
        self.init("create")
        (self.tmp / "bin").mkdir()
        gh = self.tmp / "bin/gh"
        gh.write_text("""#!%s
import json, os, sys
store = os.environ["GH_STORE"]
have = json.load(open(store))
verb, args = sys.argv[2], sys.argv[3:]
if verb == "list" and os.environ.get("GH_FAIL") != "list":
    print(json.dumps(have)); sys.exit()
if os.environ.get("GH_FAIL") or "--force" in args:
    sys.exit("HTTP 403")
new = {"name": args[0], "color": args[args.index("--color") + 1], "description": args[args.index("--description") + 1]}
json.dump([l for l in have if l["name"].lower() != args[0].lower()] + [new], open(store, "w"))
""" % sys.executable)
        gh.chmod(0o755)
        self.wanted = json.loads(self.read(".github/labels.json"))
        self.store([])

    def store(self, labels):
        (self.tmp / "labels").write_text(json.dumps(labels))

    def labels(self, *args, fail="", code=0):
        env = {**os.environ, "PATH": "%s:%s" % (self.tmp / "bin", os.environ["PATH"]), "GH_STORE": str(self.tmp / "labels"), "GH_FAIL": fail}
        return self.init("labels", *args, code=code, env=env)

    def stored(self):
        return {l["name"]: l for l in json.loads((self.tmp / "labels").read_text())}

    def test_labels_preserve_config(self):
        before = self.tree()
        self.assertIn("created: %d" % len(self.wanted), self.labels())
        self.assertEqual(self.tree(), before)
        self.assertEqual(set(self.stored()), {l["name"] for l in self.wanted})
        self.assertIn("unchanged: %d" % len(self.wanted), self.labels())

    def test_labels_failure_exit_code(self):
        self.assertIn("FAILED: %d" % len(self.wanted), self.labels(fail="create", code=1))
        self.assertIn("cannot list", self.labels(fail="list", code=1))

    def test_labels_keep_those_of_the_person(self):
        mine = {"name": "Later", "color": "000000", "description": "mine"}
        self.store([mine])
        self.assertIn("kept, with another color or description", self.labels())
        self.assertEqual(self.stored()["Later"], mine)
        self.assertIn("updated: 1", self.labels("--overwrite"))
        self.assertEqual(self.stored()["later"]["color"], "ededed")

    def test_labels_dry_run_creates_nothing(self):
        self.assertIn("would be created", self.labels("--dry-run"))
        self.assertEqual(self.stored(), {})

    def test_no_gh(self):
        self.assertIn("cannot run gh", self.init("labels", code=1, env={**os.environ, "PATH": str(self.tmp)}))


class Doctor(ProjectTest):
    def setUp(self):
        super().setUp()
        self.init("create")
        subprocess.run(["git", "init", "-q", str(self.project)], check=True)

    def test_missing_checks_are_said(self):
        out = self.init("doctor")
        for line in (r"risk:high review, claude-code +OK\n", r"fast checks +MISSING +tools/fast is missing", r"full suite +MISSING", r"acceptance checks +MISSING",
                     r"git hooks +OFF +in this clone", r"PROJECT\.md: Set up: no command", r"parts between < and > are not filled in", r"NOT READY for work: \d+ missing"):
            self.assertRegex(out, line)
        self.assertEqual(self.init("doctor", "--strict", code=1), out)

    def test_doctor_reports_missing_review_capability(self):
        role = self.project / "docs/agents/roles/reviewer.md"
        role.write_text(role.read_text(encoding="utf-8").replace("tiers: [standard, deep]", "tiers: [standard]"), encoding="utf-8")
        self.init("configure")
        self.init("update", "--prune")
        self.assertRegex(self.init("doctor"), r"risk:high review +MISSING +write tiers: \[standard, deep\] in docs/agents/roles/reviewer\.md")

    def test_review_that_a_person_has_to_start_is_said(self):
        for args, line in ((("--harness", "copilot", "--budget", "mid"), r"risk:high review, copilot +MANUAL +choose Fusion Max in the model picker first\n"),
                           (("--harness", "copilot", "--budget", "low"), r"MANUAL .*only the procedure is deeper"),
                           (("--harness", "claude-code", "--budget", "high"), r"claude-code +OK +the model of an ordinary review: only the procedure is deeper"),
                           (("--harness", "none"), r"risk:high review +MANUAL +no adapter")):
            with self.subTest(args):
                self.project = self.tmp / "-".join(args)
                self.init("create", *args)
                self.assertRegex(self.init("doctor"), line)

    def test_text_of_an_older_base_is_said(self):
        page = self.project / init.PROJECT
        text = page.read_text(encoding="utf-8")
        self.assertNotIn("reviewed-sha", self.init("doctor"))
        page.write_text(text.replace("<reviewed-sha>", "HEAD").replace("gh issue view N && ", ""), encoding="utf-8")
        out = self.init("doctor")
        self.assertIn("HEAD is not a commit: write <reviewed-sha>", out)
        self.assertIn("the comments alone, without the issue", out)
        page.write_text("".join(line for line in text.splitlines(True) if "| Merge" not in line), encoding="utf-8")
        self.assertIn('no row in "Commands" for: Merge exactly the reviewed commit', self.init("doctor"))

    def test_a_project_that_is_set_up_has_no_gap(self):
        text = self.read(init.PROJECT)
        self.assertIn("| Set up | <…> |", text)
        text = text.replace("| Set up | <…> |", "| Set up | `none` |")
        for a, b in (("<…>", "`git --version`"), ("<One paragraph: what it is, for whom, and what is out of scope.>", "A shop."),
                     ("<the lock file, the schema, …>", "`package.json`"), ("<Paths, limits, services that are not ours, what no agent may touch.>", "None.")):
            self.assertIn(a, text)
            text = text.replace(a, b)
        text = text.replace("`gh ", "`git ")  # gh may be absent where the tests run
        (self.project / init.PROJECT).write_text(text, encoding="utf-8")
        (self.project / "tools/fast").write_text("#!/bin/sh\n")
        (self.project / "tools/fast").chmod(0o755)
        self.assertIn("OFF", self.init("doctor", "--strict"))  # each clone turns the hooks on: the CI has none
        subprocess.run(["git", "-C", str(self.project), "config", "core.hooksPath", "tools/hooks"], check=True)
        out = self.init("doctor", "--strict")
        for word in ("not set up yet", "MISSING", "OFF", "NOT READY"):
            self.assertNotIn(word, out)

    def test_command_that_does_not_exist_is_said(self):
        text = self.read(init.PROJECT).replace("| Set up | <…> |", "| Set up | `CI=1 no-such-program install`, then `tools/none` |")
        (self.project / init.PROJECT).write_text(text, encoding="utf-8")
        out = self.init("doctor")
        self.assertIn("there is no no-such-program", out)
        self.assertIn("there is no tools/none", out)

    def test_incoherence_fails(self):
        cases = {
            "is not what its role": lambda: self.append("docs/agents/roles/reviewer.md", "\nLocal rule.\n"),
            "edited by hand": lambda: self.append(".claude/agents/reviewer.md", "\nLocal rule.\n"),
            "docs/STATE.md is missing": lambda: (self.project / "docs/STATE.md").unlink(),
            "AGENTS.md is missing": lambda: (self.project / "AGENTS.md").unlink(),
            "not those of budget high": lambda: self.edit_profile(budget="high"),
            "not executable": lambda: (self.project / "tools/hooks/pre-push").chmod(0o644),
        }
        good = self.tree()
        for reason, change in cases.items():
            with self.subTest(reason):
                change()
                self.assertIn(reason, self.init("doctor", code=1))
                for rel, data in good.items():
                    (self.project / rel).write_bytes(data)
                (self.project / "tools/hooks/pre-push").chmod(0o755)
        self.init("doctor")

    def test_doctor_changes_nothing(self):
        before = self.tree()
        self.init("doctor")
        self.assertEqual(self.tree(), before)
