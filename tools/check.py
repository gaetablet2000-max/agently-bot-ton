#!/usr/bin/env python3
"""The checks of the base. Run before every pull request: python3 tools/check.py

The texts agree with each other:
1. every practice, source, role, agent, label and path that a text names exists, and every practice,
   source and label is used;
2. every practice has its fields, and its confidence is not above what its sources allow;
3. a rule with "must" or "never" cites an invariant;
4. the rules and the roles name no harness, no model and no command of the tracker;
5. the table of tiers in profiles/README.md is what the role files make;
6. the files that an agent reads at each start stay under their word caps.
Then the tests of tests/ run: what init.py, the hooks and the adapters do. --texts skips them.
Exit 1 on a failure.
"""
import json
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import init  # noqa: E402

BASE = init.BASE
TEMPLATE = init.TEMPLATE
CAPS = {"AGENTS.md": 1300, "docs/agents/WORKER.md": 640, init.PROJECT: 300, "docs/agents/CLOSE.md": 300}
ROLE_CAP = 400
CITE = re.compile(r"\[(P\d+(?:\s*[–-]\s*P\d+)?(?:,\s*P\d+(?:\s*[–-]\s*P\d+)?)*)\]")
KINDS = ("invariant", "default", "heuristic")
MADE_BY_PROJECT = {"tools/fast", "tests/acceptance/"}
LABEL_KINDS = "type|risk|area|size|priority|status"
failures = []


def expect(good, text):
    if not good:
        failures.append(text)


def text(path):
    return path.read_text(encoding="utf-8")


def name(path):
    return path.relative_to(BASE).as_posix()


def cited_practices(content):
    ids = set()
    for group in CITE.findall(content):
        for part in group.split(","):
            ends = [int(n) for n in re.findall(r"\d+", part)]
            ids.update("P%d" % n for n in range(ends[0], ends[-1] + 1))
    return ids


def practices():
    """{ID: its text} from knowledge/practices.md."""
    blocks = re.split(r"^(?=### )", text(BASE / "knowledge/practices.md"), flags=re.M)[1:]
    return {b.split()[1]: re.split(r"^## ", b, flags=re.M)[0] for b in blocks}


def kind(block):
    return (re.search(r"^- \*\*Kind\.\*\* (.*?)\. \*\*Support", block, re.M) or [None, ""])[1]


def check_ids(known):
    rules = [p for root in (TEMPLATE, BASE / "profiles", BASE / "adapters") for p in root.rglob("*") if p.suffix == ".md" or p.parent.name == "hooks"]
    others = [*(BASE / "knowledge").glob("*.md"), *BASE.glob("*.md")]
    cited = set()
    for p in rules + others:
        content = text(p)
        for i in sorted(set(re.findall(r"\bP\d+\b", content)) - set(known)):
            expect(False, "%s names %s, which does not exist" % (name(p), i))
        cited |= cited_practices(content) if p in rules else set()
    for i in known:
        expect(i in cited, "%s is cited by no rule" % i)

    sources = set(re.findall(r"^\| ([A-Z]+(?:-[A-Z0-9]+)*) \|", text(BASE / "knowledge/sources.md"), re.M)) - {"ID"}
    used = set(re.findall(r"\[([A-Z]+(?:-[A-Z0-9]+)*)\]", "".join(known.values())))
    for s in sorted(used ^ sources):
        expect(False, "source %s is %s" % (s, "cited but not in sources.md" if s in used else "cited by no practice"))
    expect(re.search(r"^\*\*Last research sweep:\*\* \d{4}-\d\d-\d\d\b", text(BASE / "knowledge/sources.md"), re.M),
           "sources.md does not say the date of the last research sweep")


def check_practices(known):
    for i, block in known.items():
        for field in ("Rule.", "Why.", "Evidence.", "Kind.", "Holds"):
            expect(block.count("- **%s**" % field) == 1, "%s needs one field %s" % (i, field))
        line = re.search(r"^- \*\*Kind\.\*\* (\w+)[^.]*\. \*\*Support\.\*\* (\w+)[^.]*\. \*\*Confidence\.\*\* (\w+)\.$", block, re.M)
        if not line or line[1] not in KINDS or line[2] not in ("direct", "indirect", "none") or line[3] not in ("high", "medium", "low"):
            expect(False, "%s: the line of its kind, support and confidence is not as knowledge/README.md says" % i)
            continue
        evidence = re.search(r"^- \*\*Evidence\.\*\* (.*)$", block, re.M)
        sources = set(re.findall(r"\[([A-Z]+(?:-[A-Z0-9]+)*)\]", evidence[1] if evidence else ""))
        if sources <= {"PRJ", "OWN"}:
            expect(line[3] == "low", "%s rests on %s alone: its confidence is low" % (i, ", ".join(sorted(sources))))
        if line[3] == "high":
            expect(line[2] == "direct" and len(sources) > 1 and re.search(r"\b[SM]: ", evidence[1]),
                   "%s: high needs a study or a measurement, direct support and a second source" % i)


def rule_files():
    return [TEMPLATE / "AGENTS.md", TEMPLATE / "docs/agents/WORKER.md", TEMPLATE / "docs/agents/CLOSE.md", *sorted((TEMPLATE / init.ROLES).glob("*.md"))]


def check_invariants(known):
    """Each paragraph or list item with "must" or "never" cites an invariant, itself or in its heading."""
    for p in rule_files():
        body = re.sub(r"\A---\n.*?\n---\n", "", text(p), flags=re.S)
        heading = ""
        for block in re.split(r"\n\s*\n|\n(?=- |\d+\. |#)", body):
            if block.startswith("#"):
                heading = block
            elif re.search(r"\b(must|never)\b(?!-)", block, re.I) and "mark an invariant" not in block:
                ids = cited_practices(block) | cited_practices(heading)
                expect(any("invariant" in kind(known.get(i, "")) for i in ids),
                       "%s: \"must\" or \"never\" with no invariant cited: %s" % (name(p), " ".join(block.split())[:70]))


def check_names():
    roles = {p.stem: init.parse_role(name(p), text(p))[0] for p in sorted((TEMPLATE / init.ROLES).glob("*.md"))}
    agents = {(role + ("-" + tier if i else "")): tier for role, meta in roles.items() for i, tier in enumerate(meta["tiers"])}
    for role, meta in roles.items():
        expect(meta["name"] == role, "%s.md has the name %s" % (role, meta["name"]))
    for p in [*TEMPLATE.rglob("*.md"), BASE / "profiles/README.md", BASE / "adapters/README.md", BASE / "README.md"]:
        named = set(re.findall(r"`([a-z]+er(?:-(?:%s))?)`" % "|".join(init.TIERS), text(p))) - {"later", "tier"}
        for n in sorted(named - set(agents)):
            expect(False, "%s names an agent `%s`, which does not exist" % (name(p), n))
    table = text(BASE / "profiles/README.md")
    for tier in init.TIERS:
        row = re.search(r"^\| `%s` \|.*\|(.*)\|$" % tier, table, re.M)
        want = {a for a, t in agents.items() if t == tier}
        expect(row and set(re.findall(r"`([^`]+)`", row[1])) == want, "profiles/README.md: the row `%s` is not what the roles make: %s" % (tier, sorted(want)))

    labels = {l["name"]: l for l in json.loads(text(TEMPLATE / ".github/labels.json"))}
    kinds = {l.partition(":")[0] for l in labels if ":" in l}
    everything = ""
    for p in TEMPLATE.rglob("*.md"):
        content = text(p)
        everything += content
        for n in re.findall(r"`((?:%s):[a-z]+)`" % LABEL_KINDS, content):
            expect(n in labels, "%s names a label `%s`, which does not exist" % (name(p), n))
        for k in set(re.findall(r"\b(%s):(?=[\s`,.;])" % LABEL_KINDS, content)):
            expect(k in kinds, "%s names a kind of label %s:, which does not exist" % (name(p), k))
    for n, label in labels.items():
        expect(":" in n or "`%s`" % n in everything, "the label %s is used by no rule" % n)
        expect(len(label["description"]) <= 100, "the label %s: GitHub takes a description of 100 characters" % n)


def check_paths():
    for p in TEMPLATE.rglob("*.md"):
        for rel in set(re.findall(r"`((?:docs|\.github|tools|tests)/[\w./-]+|[A-Z]+\.md)`", text(p))) - MADE_BY_PROJECT:
            places = (rel, "docs/" + rel, "docs/agents/" + rel) if "/" not in rel else (rel,)
            expect(any((TEMPLATE / x).exists() for x in places), "%s names %s, which does not exist" % (name(p), rel))
    for p in [*BASE.glob("*.md"), *(q for d in ("knowledge", "profiles", "adapters") for q in (BASE / d).glob("*.md"))]:
        for link in re.findall(r"\]\((?!https?:)([^)#]+)", text(p)):
            expect((p.parent / link).exists(), "%s links to %s, which does not exist" % (name(p), link))


def check_neutral():
    for p in rule_files():
        for word in sorted(set(re.findall(r"\b(claude|copilot|codex|cursor|gemini|opus|sonnet|haiku|fable|gpt|gh (?:issue|pr|label|run))\b", text(p), re.I))):
            expect(False, "%s names `%s`: a rule is neutral" % (name(p), word))


def check_caps():
    caps = {**CAPS, **{init.ROLES + p.name: ROLE_CAP for p in (TEMPLATE / init.ROLES).glob("*.md")}}
    for rel, cap in caps.items():
        n = len(text(TEMPLATE / rel).split())
        expect(n <= cap, "template/%s has %d words, over its cap of %d" % (rel, n, cap))


if __name__ == "__main__":
    known = practices()
    check_ids(known)
    check_practices(known)
    check_invariants(known)
    check_names()
    check_paths()
    check_neutral()
    check_caps()
    if "--texts" not in sys.argv[1:]:
        # Each file in its own process, all at once: a test shares nothing with the others.
        runs = {p.name: subprocess.Popen([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", p.name],
                                         cwd=BASE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
                for p in sorted((BASE / "tests").glob("test_*.py"))}
        for test, run in runs.items():
            errors = run.communicate()[1]
            expect(run.returncode == 0 and "Ran 0 tests" not in errors, "tests/%s:\n%s" % (test, errors.strip()))
    print("\n".join("FAIL " + f for f in failures) or "ok")
    sys.exit(1 if failures else 0)
