#!/usr/bin/env python3
"""The checks of the base. Run before every pull request: python3 tools/check.py

1. Every practice ID that a file cites ([P17], [P11, P12], [P17–P22]) exists in knowledge/practices.md,
   and every practice is cited by the template, the profiles or the adapters.
2. Every source ID that a practice cites exists in knowledge/sources.md, and every source is cited.
3. The files that an agent reads at each start stay under their word caps.
4. Each role file has a valid front matter, with no ": " in its description (it breaks YAML), and
   each role that the template names in backticks (`reviewer`) exists.
5. tools/init.py makes a project for each harness, and --update keeps a file that the project changed.
Exit 1 on a failure.
"""
import json
import pathlib
import re
import subprocess
import sys
import tempfile

BASE = pathlib.Path(__file__).resolve().parent.parent
CAPS = {"template/AGENTS.md": 1600, "template/docs/agents/WORKER.md": 900, "template/docs/agents/PROJECT.md": 300}
ROLE_CAP = 450
CITE = re.compile(r"\[(P\d+(?:\s*[–-]\s*P\d+)?(?:,\s*P\d+(?:\s*[–-]\s*P\d+)?)*)\]")
failures = []


def cited_practices(text):
    ids = set()
    for group in CITE.findall(text):
        for part in group.split(","):
            ends = [int(n) for n in re.findall(r"\d+", part)]
            ids.update("P%d" % n for n in range(ends[0], ends[-1] + 1))
    return ids


def check_ids():
    practices = (BASE / "knowledge/practices.md").read_text(encoding="utf-8")
    defined = set(re.findall(r"^### (P\d+) ", practices, re.M))
    cited = set()
    for root in ("template", "profiles", "adapters"):
        for p in (BASE / root).rglob("*.md"):
            ids = cited_practices(p.read_text(encoding="utf-8"))
            failures.extend("%s cites %s, which does not exist" % (p.relative_to(BASE), i) for i in sorted(ids - defined))
            cited |= ids
    failures.extend("%s is cited by no rule" % i for i in sorted(defined - cited, key=lambda s: int(s[1:])))

    table = (BASE / "knowledge/sources.md").read_text(encoding="utf-8")
    sources = set(re.findall(r"^\| ([A-Z]+(?:-[A-Z0-9]+)?) \|", table, re.M)) - {"ID"}
    used = set(re.findall(r"\[([A-Z]+(?:-[A-Z0-9]+)?)\]", practices))
    failures.extend("practices.md cites source %s, which does not exist" % s for s in sorted(used - sources))
    failures.extend("source %s is cited by no practice" % s for s in sorted(sources - used))


def check_caps():
    for rel, cap in CAPS.items():
        n = len((BASE / rel).read_text(encoding="utf-8").split())
        if n > cap:
            failures.append("%s has %d words, over its cap of %d" % (rel, n, cap))
    sys.path.insert(0, str(BASE / "tools"))
    import init
    for p in sorted((BASE / "template/docs/agents/roles").glob("*.md")):
        meta, body = init.parse_role(p)
        if ": " in meta["description"]:
            failures.append("%s: the description has ': '" % p.relative_to(BASE))
        if len(p.read_text(encoding="utf-8").split()) > ROLE_CAP:
            failures.append("%s is over its cap of %d words" % (p.relative_to(BASE), ROLE_CAP))
    roles = {p.stem for p in (BASE / "template/docs/agents/roles").glob("*.md")}
    for p in sorted((BASE / "template").rglob("*.md")):
        for name in sorted(set(re.findall(r"`([a-z]+er)`", p.read_text(encoding="utf-8"))) - roles - {"later", "tier"}):
            failures.append("%s names a role `%s`, which does not exist" % (p.relative_to(BASE), name))


def check_init():
    run = lambda *args: subprocess.run([sys.executable, str(BASE / "tools/init.py"), *args], capture_output=True, text=True)
    with tempfile.TemporaryDirectory() as tmp:
        proj = pathlib.Path(tmp) / "p"
        p = run(str(proj), "--harness", "claude-code,copilot", "--budget", "mid", "--owner-language", "Italian")
        if p.returncode:
            return failures.append("init failed: " + p.stderr.strip())
        roles = [r.stem for r in (BASE / "template/docs/agents/roles").glob("*.md")]
        need = ["AGENTS.md", "CLAUDE.md", ".claude/settings.json", "agently.json", "docs/STATE.md", "tools/hooks/commit-msg", "tools/hooks/pre-push"]
        need += [".claude/agents/%s.md" % r for r in roles] + [".github/agents/%s.agent.md" % r for r in roles]
        failures.extend("init did not write " + n for n in need if not (proj / n).is_file())
        profile = json.loads((proj / "agently.json").read_text(encoding="utf-8"))
        if profile["models"]["claude-code"].get("standard") != "opus/high" or profile["owner_language"] != "Italian":
            failures.append("init wrote a wrong profile")
        (proj / "AGENTS.md").write_text("changed by the project\n", encoding="utf-8")
        (proj / "docs/agents/WORKER.md").unlink()
        p = run(str(proj), "--update")
        if "AGENTS.md (changed in the project)" not in p.stdout or (proj / "AGENTS.md").read_text() != "changed by the project\n":
            failures.append("--update did not keep a file that the project changed:\n" + p.stdout + p.stderr)
        if not (proj / "docs/agents/WORKER.md").is_file():
            failures.append("--update did not write back a missing managed file")


if __name__ == "__main__":
    check_ids()
    check_caps()
    check_init()
    print("\n".join("FAIL " + f for f in failures) or "ok")
    sys.exit(1 if failures else 0)
