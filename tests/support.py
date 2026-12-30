"""What the tests share: a project in a temporary folder, and copies of the base to change."""
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

BASE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / "tools"))
sys.dont_write_bytecode = True


class ProjectTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = pathlib.Path(folder.name).resolve()
        self.project = self.tmp / "project"

    def init(self, command, *args, base=BASE, code=0, env=None):
        """Run tools/init.py on the project; give back what it printed."""
        p = subprocess.run([sys.executable, str(base / "tools/init.py"), command, str(self.project), *args],
                           capture_output=True, text=True, env=env)
        self.assertEqual(p.returncode, code, p.stdout + p.stderr)
        return p.stdout + p.stderr

    def other_base(self):
        """A copy of the base with no git, as from a ZIP, that a test can change. Only named folders: the
        temporary folder can be inside the base, and a copy of all of it would copy itself."""
        base = self.tmp / "base"
        for name in ("template", "adapters", "profiles", "knowledge", "tools"):
            shutil.copytree(BASE / name, base / name, ignore=shutil.ignore_patterns("__pycache__", ".DS_Store"))
        (base / "tests").mkdir()  # README.md links to it
        for path in BASE.glob("*.md"):
            shutil.copy2(path, base)
        return base

    def read(self, rel):
        return (self.project / rel).read_text(encoding="utf-8")

    def append(self, rel, text, root=None):
        with open((root or self.project) / rel, "a", encoding="utf-8") as f:
            f.write(text)

    def profile(self):
        return json.loads(self.read("agently.json"))

    def edit_profile(self, **values):
        (self.project / "agently.json").write_text(json.dumps({**self.profile(), **values}, indent=2), encoding="utf-8")

    def tree(self):
        """{path: content} of every file of the project."""
        return {p.relative_to(self.project).as_posix(): p.read_bytes() for p in self.project.rglob("*") if p.is_file()}
