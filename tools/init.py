#!/usr/bin/env python3
"""Make a project from the agently-bot-ton base, and keep the project coherent with it.

  create     make a project; stops when TARGET is already one
  update     take the newer rules of the base; keep what the project changed
  configure  change the profile, and make the agents again from the roles and the profile
  labels     create the labels of the project's .github/labels.json with gh; changes no local file
  doctor     say what is incoherent (exit 1), and what the project cannot do yet of the work that the
             rules ask for (exit 1 with --strict); changes nothing

The files of a project:
- its own: docs/STATE.md, docs/DECISIONS.md, docs/agents/PROJECT.md. Written once, never updated;
- rules: the other files of template/ and of adapters/<harness>/files/. An update replaces a rule
  only when the project did not change it: its hash is the one recorded in agently.json;
- agents: made from the project's own docs/agents/roles/ and the models of agently.json. Never edit
  one: change the role, then run configure.

create, update and configure make a full plan first, then write all of it or nothing. --dry-run
prints the plan. A file that the project and the base both changed needs a decision: --take PATH
takes the version of the base, --keep PATH keeps the one of the project. While one is open, nothing is
written and the exit is 1. Windows line ends are no change.
Only the standard library: Python 3.9 or newer.
"""
import argparse
import collections
import copy
import hashlib
import json
import os
import pathlib
import re
import shlex
import shutil
import subprocess
import sys

BASE = pathlib.Path(__file__).resolve().parent.parent
TEMPLATE = BASE / "template"
ADAPTERS = BASE / "adapters"
ROLES = "docs/agents/roles/"
HOOKS = "tools/hooks/"
CONFIG = "agently.json"
SCHEMA = 2  # the form of agently.json; a project with no number has form 1 (see migrate)
STATE = "docs/STATE.md"
PROJECT = "docs/agents/PROJECT.md"
PROJECT_CAP = 600  # words of a filled PROJECT.md: every agent reads it at each start
OWNED = (STATE, "docs/DECISIONS.md", PROJECT)
HARNESSES = ("claude-code", "copilot")
BUDGETS = ("low", "mid", "high")
QUALITIES = ("finish-each", "build-then-harden")
TIERS = ("light", "standard", "deep", "escalation")
TIER_USE = {"light": "On the light tier: for documents, moves and counts.",
            "standard": "On the standard tier: for ordinary work.",
            "deep": "On the deep tier: for a risk:high change.",
            "escalation": "On the escalation tier: only when a must-fix is still open after its fix round."}
CLAUDE_TOOLS = {"read": ["Read"], "search": ["Grep", "Glob"], "edit": ["Edit", "Write"],
                "execute": ["Bash"], "web": ["WebSearch", "WebFetch"], "agent": ["Agent"]}
PICKER = "Fusion "  # a level of the model picker of Copilot, which an agent file cannot choose
EFFORTS = ("low", "medium", "high", "xhigh", "max")
FRONT = re.compile(r"\A---\n(.*?)\n---\n(.*)\Z", re.S)
# What an older base wrote into a file of the project, where no update goes, and what is wrong with it.
OLD_TEXT = ((STATE, "spikes (`planner`)", "there is no role `planner`: the coordinator plans"),
            (PROJECT, "`gh issue view N --comments`", "an agent gets the comments alone, without the issue: put `gh issue view N && ` before it"),
            (PROJECT, "--match-head-commit HEAD", "HEAD is not a commit: write <reviewed-sha>"))
Step = collections.namedtuple("Step", "action data note derived")


def fail(text):
    sys.exit("init: " + text)


def sha(data):
    """The hash of a file, the same with Unix and with Windows line ends."""
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def read(path):
    return path.read_bytes() if path.is_file() else None


def read_text(path):
    return (read(path) or b"").decode("utf-8").replace("\r\n", "\n")


def git(folder, *args):
    try:
        return subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True).stdout.strip()
    except OSError:
        return ""


# --- roles and agents ---------------------------------------------------------------------------

def parse_role(name, text):
    """The front matter (name, description, tiers, tools) and the body of a neutral role file."""
    m = FRONT.match(text.replace("\r\n", "\n"))
    if not m:
        fail("%s: no front matter" % name)
    meta = {}
    for line in m.group(1).splitlines():
        key, _, value = line.partition(":")
        value = value.strip()
        meta[key.strip()] = [t.strip() for t in value[1:-1].split(",")] if value.startswith("[") else value
    if "tiers" not in meta and isinstance(meta.get("tier"), str):
        meta["tiers"] = [meta["tier"]]  # the role files of form 1 had one tier
    good = all(isinstance(meta.get(k), str) and meta[k] for k in ("name", "description"))
    for key, allowed in (("tiers", TIERS), ("tools", CLAUDE_TOOLS)):
        good = good and isinstance(meta.get(key), list) and set(meta[key]) <= set(allowed)
    if not good or not re.fullmatch(r"[a-z][a-z0-9-]*", meta["name"]):
        fail("%s: needs a name, a description, tiers: [%s] and tools: [%s]" % (name, ", ".join(TIERS), ", ".join(CLAUDE_TOOLS)))
    return meta, m.group(2)


def render_agents(harness, source, meta, body, models):
    """The agents that one harness gets from one role: {path: bytes}. The first tier keeps the name of
    the role; each other tier is <role>-<tier>, with the same body and another model."""
    out = {}
    for i, tier in enumerate(meta["tiers"]):
        value = models[tier]
        name = meta["name"] + ("-" + tier if i else "")
        description = meta["description"] + (" " + TIER_USE[tier] if i else "")
        lines = ["# Made from %s and %s. Do not edit this file, change those and run configure." % (source, CONFIG),
                 "name: " + name, "description: " + json.dumps(description, ensure_ascii=False)]
        if harness == "claude-code":
            path = ".claude/agents/%s.md"
            model, _, effort = value.rpartition("/")
            if effort not in EFFORTS or not model:
                model, effort = value, ""
            lines += ["model: " + model] + (["effort: " + effort] if effort else [])
            lines += ["tools: " + ", ".join(t for k in meta["tools"] for t in CLAUDE_TOOLS[k]), "omitClaudeMd: true"]
            lines += ["isolation: worktree"] if "edit" in meta["tools"] else []
        else:
            path = ".github/agents/%s.agent.md"
            level = value.startswith(PICKER)
            if level and i:
                continue
            lines += ["tools: " + json.dumps(meta["tools"])] + ([] if level else ["model: " + value])
        out[path % name] = ("---\n%s\n---\n%s" % ("\n".join(lines), body)).encode("utf-8")
    return out


# --- the profile --------------------------------------------------------------------------------

def base_models(harnesses, budget):
    matrix = json.loads((BASE / "profiles/models.json").read_text(encoding="utf-8"))
    return {h: matrix[h][budget] for h in harnesses}


def version():
    """The commit of the base; for a copy with no git (a ZIP), a hash of what it gives to projects."""
    top = git(BASE, "rev-parse", "--show-toplevel")
    if top and pathlib.Path(top).resolve() == BASE:
        url = git(BASE, "remote", "get-url", "origin")
        url = re.sub(r"://[^/@]+@", "://", url) if "://" in url or re.match(r"[\w.-]+@[\w.-]+:", url) else None
        return {"repo": url, "version": git(BASE, "describe", "--always", "--dirty") or "no commit"}
    digest = hashlib.sha256()
    for root in ("template", "adapters", "profiles", "tools"):
        for p in sorted((BASE / root).rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts and p.name != ".DS_Store":
                digest.update(p.relative_to(BASE).as_posix().encode() + b"\0" + p.read_bytes() + b"\0")
    return {"repo": None, "version": "files-" + digest.hexdigest()[:12]}


def validate(profile):
    """Stop on a profile that a person or an agent broke, before anything is written."""
    def check(good, text):
        if not good:
            fail("%s: %s" % (CONFIG, text))
    check(isinstance(profile, dict), "is not an object")
    form = profile.setdefault("schema_version", 1)
    check(type(form) is int and form > 0, "schema_version is not a number")
    check(form <= SCHEMA, "a newer base made it (schema_version %s, this base knows %d): use a newer copy of the base" % (form, SCHEMA))
    harness = profile.get("harness")
    check(isinstance(harness, list) and all(h in HARNESSES for h in harness) and len(set(harness)) == len(harness),
          "harness takes a list of %s, or an empty one" % ", ".join(HARNESSES))
    check(profile.get("budget") in BUDGETS, "budget is one of " + ", ".join(BUDGETS))
    check(profile.get("quality") in QUALITIES, "quality is one of " + ", ".join(QUALITIES))
    language = profile.get("owner_language")
    check(isinstance(language, str) and language.strip(), "owner_language is empty")
    for key in ("models", "base", "managed"):
        check(isinstance(profile.setdefault(key, {}), dict), key + " is not an object")
    for h, tiers in profile["models"].items():
        check(isinstance(tiers, dict) and all(isinstance(v, str) and v.strip() and "\n" not in v for v in tiers.values()),
              "models.%s maps each tier to the name of a model" % h)
    for rel in profile["managed"]:
        path = pathlib.PurePosixPath(rel)
        check(not path.is_absolute() and ".." not in path.parts, "managed: %s is outside the project" % rel)


def load(target):
    if not (target / CONFIG).is_file():
        fail("%s has no %s: run create first" % (target, CONFIG))
    try:
        profile = json.loads((target / CONFIG).read_text(encoding="utf-8"))
    except ValueError as e:
        fail("%s: %s" % (CONFIG, e))
    validate(profile)
    return profile


def migrate(profile):
    """The profile in the form of this base. A change of the form adds its step here."""
    profile = copy.deepcopy(profile)
    if profile["schema_version"] < 2:
        # Form 1 did not record the project's own files. It wrote each of them once, so one that is
        # not there now was deleted: do not write it again.
        profile["managed"].update(dict.fromkeys(OWNED, "project"))
        profile["base"].setdefault("models", base_models(profile["harness"], profile["budget"]))
    profile["schema_version"] = SCHEMA
    return {"schema_version": SCHEMA, **profile}  # first in the file


def with_models(profile):
    """The profile with the models of the base for its budget. A value that differs from the one that
    the base gave (base.models) was set by the project, and stays."""
    out = copy.deepcopy(profile)
    given, new = out["base"].get("models", {}), base_models(out["harness"], out["budget"])
    out["models"] = {}
    for h in out["harness"]:
        mine = {t: v for t, v in profile["models"].get(h, {}).items() if t in TIERS and v != given.get(h, {}).get(t)}
        out["models"][h] = {**new[h], **mine}
    out["base"]["models"] = new
    return out


# --- the plan -----------------------------------------------------------------------------------

def choose(rel, new, now, recorded, take, keep):
    """What happens to one rule or agent: the action."""
    if now is None:
        return "create"
    if now == new or sha(now) == sha(new) and not rel.startswith(HOOKS):  # sh runs no hook with Windows line ends
        return "same"
    if rel in take or sha(now) == recorded:
        return "update"
    if rel in keep or sha(new) == recorded:
        return "keep"
    return "decide"


def make_plan(target, profile, refresh, take=(), keep=(), prune=False):
    """{path: Step} for every file. refresh: also bring the rules to the version of the base; without
    it, only what the profile makes (the agents, the files of a new harness)."""
    managed, steps = profile["managed"], {}
    roots = [TEMPLATE] + [ADAPTERS / h / "files" for h in profile["harness"]]
    for root in roots:
        for src in sorted(p for p in root.rglob("*") if p.is_file() and p.name != ".DS_Store"):
            rel, data = src.relative_to(root).as_posix(), src.read_bytes()
            now, recorded = read(target / rel), managed.get(rel)
            if rel in OWNED:
                action = "create" if now is None and recorded is None else "own"
                note = ""
            elif recorded and not refresh:
                action, note = "skip", ""
            else:
                action = choose(rel, data, now, recorded, take, keep)
                note = {"keep": "changed in the project",
                        "decide": "%s: compare it with %s" % ("the project and the base both changed it" if recorded else "it was here before the base", src)}.get(action, "")
            steps[rel] = Step(action, data, note, False)

    def retire(paths):
        """The managed files that the base or the profile no longer gives."""
        for rel in paths:
            now = read(target / rel)
            if rel in steps or rel in OWNED or now is None:
                continue
            if sha(now) != managed[rel]:
                steps[rel] = Step("forget" if prune else "obsolete", None, "the base no longer has it; changed in the project, so it stays", False)
            else:
                steps[rel] = Step("remove" if prune else "obsolete", None, "" if prune else "no longer used: update --prune removes it", False)

    retire([rel for rel in managed if rel.startswith(ROLES)])  # first: a role that goes takes its agents along
    roles = {ROLES + p.name: p.read_bytes() for p in sorted((target / ROLES).glob("*.md"))}
    roles = {rel: data for rel, data in roles.items() if rel not in steps or steps[rel].action != "remove"}
    roles.update({rel: s.data for rel, s in steps.items() if rel.startswith(ROLES) and s.action in ("create", "update")})
    for source, data in sorted(roles.items()):
        meta, body = parse_role(source, data.decode("utf-8"))
        for harness in profile["harness"]:
            missing = [t for t in meta["tiers"] if t not in profile["models"].get(harness, {})]
            if missing:
                fail("%s: models.%s has no %s: run configure" % (CONFIG, harness, ", ".join(missing)))
            for rel, new in render_agents(harness, source, meta, body, profile["models"][harness]).items():
                if rel in steps:
                    fail("%s and another file both make %s" % (source, rel))
                action = choose(rel, new, read(target / rel), managed.get(rel), take, ())
                if action == "keep":  # its source did not change, but the agent was edited by hand
                    action = "decide"
                note = "edited by hand: move the change to %s" % source if rel in managed else "it was here before the base"
                steps[rel] = Step(action, new, note if action == "decide" else "", True)

    retire(managed)
    for rel in (*take, *keep):
        if rel not in steps or steps[rel].data is None or rel in OWNED or steps[rel].action == "skip":
            fail("--take/--keep %s: not a file that this command manages in this project" % rel)
        if rel in keep and steps[rel].derived:
            fail("--keep %s: an agent is always made from its role; change the role" % rel)
    return steps


def record(steps, managed):
    """The hashes to write into agently.json after the plan."""
    out = {}
    for rel, s in steps.items():
        if rel in OWNED:
            out[rel] = "project"
        elif s.action in ("create", "update", "same", "keep"):
            out[rel] = sha(s.data)
        elif s.action in ("skip", "decide", "obsolete") and rel in managed:
            out[rel] = managed[rel]
    return dict(sorted(out.items()))


def flat(value, prefix=""):
    if isinstance(value, dict):
        return {k: v for key, item in value.items() for k, v in flat(item, prefix + "." + key if prefix else key).items()}
    return {prefix: ", ".join(value or []) or "none" if isinstance(value, (list, type(None))) else str(value)}


def report(steps, old, new):
    titles = (("create", "create"), ("update", "update"), ("remove", "remove"), ("keep", "keep"), ("forget", "keep, no longer managed"),
              ("obsolete", "obsolete"), ("decide", "NEEDS A DECISION (--take PATH or --keep PATH)"))
    for action, title in titles:
        lines = ["  " + rel + (" (%s)" % s.note if s.note else "") for rel, s in sorted(steps.items()) if s.action == action]
        if lines:
            print("%s: %d\n%s" % (title, len(lines), "\n".join(lines)))
    a, b = ({k: v for k, v in flat({**p, "managed": {}}).items() if not k.startswith("base.models")} for p in (old, new))
    lines = ["  %s: %s -> %s" % (k, a.get(k, "none"), b.get(k, "none")) for k in dict.fromkeys([*a, *b]) if a.get(k) != b.get(k)]
    if not lines and old != new:
        lines = ["  the record of the managed files"]
    print("%s: %s" % (CONFIG, "\n".join(["changes"] + lines) if lines else "no change"))
    mine = ["  %s.%s: %s" % (h, t, v) for h, tiers in new["models"].items() for t, v in tiers.items() if v != new["base"]["models"][h].get(t)]
    if mine:
        print("models set by the project, kept:\n" + "\n".join(mine))


# --- writing ------------------------------------------------------------------------------------

def blocked(target, rel):
    """Why a path cannot be written, or None."""
    dest, parent = target / rel, (target / rel).parent
    if dest.is_dir():
        return "%s is a folder" % rel
    while not os.path.lexists(parent):
        parent = parent.parent
    if not parent.is_dir():
        return "%s is not a folder" % parent
    if target.exists() and target not in (parent.resolve(), *parent.resolve().parents):
        return "%s leads outside the project" % rel
    return None if os.access(parent, os.W_OK) else "%s is not writable" % parent


def write(path, data):
    """Write a file whole: a reader sees the old one or the new one, never a part."""
    tmp = path.with_name(path.name + ".agently-tmp")
    try:
        tmp.write_bytes(data)
        if path.parent.name == "hooks":
            tmp.chmod(0o755)
        elif path.is_file():
            shutil.copymode(path, tmp)
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()


def apply(target, changes):
    """Make every change, or none: after an error the old files come back. changes: {path: bytes or
    None to remove}."""
    reasons = [r for r in (blocked(target, rel) for rel in changes) if r]
    if reasons:
        fail("nothing was written:\n  " + "\n  ".join(dict.fromkeys(reasons)))
    files, folders = [], []
    try:
        for rel, data in changes.items():
            path = target / rel
            for folder in reversed([p for p in (path.parent, *path.parent.parents) if not p.exists()]):
                folder.mkdir()
                folders.append(folder)
            files.append((path, read(path)))
            path.unlink() if data is None else write(path, data)
    except BaseException as e:
        lost = []
        for path, old in reversed(files):
            try:
                if old is not None:
                    write(path, old)
                elif path.exists():
                    path.unlink()
            except OSError:
                lost.append(str(path))
        for folder in reversed(folders):
            try:
                folder.rmdir()
            except OSError:
                lost.append(str(folder))
        if not isinstance(e, OSError):
            raise
        fail("%s\n%s" % (e, "could not restore:\n  " + "\n  ".join(lost) if lost else "The project is as it was. Correct the cause and run again."))


# --- commands -----------------------------------------------------------------------------------

def change(a, target):
    """create, update and configure."""
    if a.command == "create":
        if (target / CONFIG).exists():
            fail("%s is already a project of the base: use update, or configure to change its profile" % target)
        old = {"schema_version": SCHEMA, "harness": [], "budget": "none", "quality": "none", "owner_language": "none", "models": {}, "base": {}, "managed": {}}
        profile = {**copy.deepcopy(old), "harness": ["claude-code"], "budget": "low", "quality": "build-then-harden", "owner_language": "English"}
    else:
        old = load(target)
        if old["schema_version"] < SCHEMA and a.command != "update":
            fail("%s: an older base made it: run update first" % CONFIG)
        profile = migrate(old)
    for key in ("harness", "budget", "quality", "owner_language"):
        if getattr(a, key, None) is not None:
            profile[key] = getattr(a, key)
    validate(profile)
    profile = with_models(profile)
    refresh = a.command != "configure"
    if refresh:
        profile["base"] = {**version(), "models": profile["base"]["models"]}
    steps = make_plan(target, profile, refresh, a.take, a.keep, getattr(a, "prune", False))
    profile["managed"] = record(steps, profile["managed"])

    print("%s %s (agently-bot-ton %s)%s" % (a.command, target, profile["base"].get("version"), ": dry run, nothing is written" if a.dry_run else ""))
    report(steps, old, profile)
    if any(s.action == "decide" for s in steps.values()):
        print("\nNothing was written. Decide on each path, then run the same command with every --take and --keep.")
        return 1
    changes = {rel: s.data for rel, s in steps.items() if s.action in ("create", "update", "remove")}
    text = (json.dumps(profile, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    if text != read(target / CONFIG):
        changes[CONFIG] = text  # last: it records what the other changes did
    if a.dry_run:
        reasons = [r for r in (blocked(target, rel) for rel in changes) if r]
        if reasons:
            fail("it would write nothing:\n  " + "\n  ".join(dict.fromkeys(reasons)))
    else:
        apply(target, changes)
        if a.command == "create":
            print("\nNext, in the project:\n"
                  "  1. git config core.hooksPath tools/hooks   (after git init, when it is not a repository)\n"
                  "  2. Commit and push this first version yourself: the agents never push to the main branch.\n"
                  "  3. Labels: python3 %s labels %s\n"
                  "  4. Open the agent and say: \"Read AGENTS.md and start\". The first session fills\n"
                  "     %s with you. Then run doctor: it says what is still missing." % (__file__, target, PROJECT))
            if "copilot" in profile["harness"]:
                print("  5. Copilot: choose %s in the model picker." % profile["models"]["copilot"]["standard"])
    return 0


def labels(a, target):
    path = target / ".github/labels.json"
    if not path.is_file():
        fail("%s does not exist" % path)
    def gh(*args):
        try:
            return subprocess.run(["gh", "label", *args], cwd=target, capture_output=True, text=True)
        except OSError as e:
            fail("cannot run gh: %s" % e)
    listed = gh("list", "--limit", "1000", "--json", "name,color,description")
    if listed.returncode:
        fail("gh cannot list the labels: " + listed.stderr.strip())
    have = {l["name"].lower(): l for l in json.loads(listed.stdout or "[]")}
    done = collections.defaultdict(list)
    for label in json.loads(path.read_text(encoding="utf-8")):
        old = have.get(label["name"].lower())
        if old and (old["color"].lower(), old["description"] or "") == (label["color"].lower(), label["description"]):
            done["unchanged"].append(label["name"])
        elif old and not a.overwrite:
            done["kept, with another color or description (--overwrite updates it)"].append(label["name"])
        else:
            p = None if a.dry_run else gh("edit" if old else "create", label["name"], "--color", label["color"], "--description", label["description"])
            if p and p.returncode:
                done["FAILED"].append("%s: %s" % (label["name"], p.stderr.strip()))
            else:
                done[("would be " if a.dry_run else "") + ("updated" if old else "created")].append(label["name"])
    for title, names in done.items():
        print("%s: %d\n  %s" % (title, len(names), "\n  ".join(names)))
    return 1 if "FAILED" in done else 0


def command_table(text):
    """{task: its cell} of the table "Commands" of a PROJECT.md."""
    section = re.search(r"^## Commands\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    rows = [[c.strip() for c in line.strip().strip("|").split("|", 1)] for line in section[1].splitlines()] if section else []
    return {r[0]: r[1] for r in rows if len(r) == 2 and r[0] not in ("Task", "") and not set(r[0]) <= set("-: ")}


def command_fault(target, cell):
    """What is wrong with the cell of a command, or None. `none`: the project has no such step."""
    if cell.strip("`") == "none":
        return None
    if not cell or cell.startswith("<"):
        return "no command"
    faults = []
    for command in re.findall(r"`([^`]+)`", cell):
        try:
            words = [w for w in shlex.split(command) if not re.match(r"\w+=", w)]
        except ValueError:
            words = []
        word = words[0] if words else ""
        if word and word not in ("cd", ".", "source", "test", "[", "tools/fast") and not ((target / word).is_file() if "/" in word else shutil.which(word)):
            faults.append("`%s`: there is no %s" % (command, word))
    return "; ".join(faults) or None


def workflow(target, profile):
    """What the rules ask a project to be able to do: [(what, state, how)]. MISSING: it cannot. MANUAL: a
    person or the coordinator does a step. NONE: the project says that it has none. OFF: in this clone."""
    review, rows = "risk:high review", []
    if not (target / ROLES / "reviewer.md").is_file():
        rows.append((review, "MISSING", "there is no role reviewer"))
    for path in sorted((TEMPLATE / ROLES).glob("*.md")):
        rel = ROLES + path.name
        if (target / rel).is_file():
            mine = parse_role(rel, read_text(target / rel))[0]["tiers"]
            lost = [tier for tier in parse_role(rel, read_text(path))[0]["tiers"] if tier not in mine]
            rows += [(review if (path.stem, tier) == ("reviewer", "deep") else "%s, tier %s" % (path.stem, tier), "MISSING",
                      "write tiers: [%s] in %s, then run configure" % (", ".join(mine + lost), rel)) for tier in lost]
    if review not in [what for what, _, _ in rows]:
        for harness, models in profile["models"].items():
            picker = models["deep"].startswith(PICKER)
            how = ["choose %s in the model picker first" % models["deep"]] if picker else []
            how += ["the model of an ordinary review: only the procedure is deeper"] if models["deep"] == models["standard"] else []
            rows.append(("%s, %s" % (review, harness), "MANUAL" if picker else "OK", "; ".join(how)))
        if not profile["models"]:
            rows.append((review, "MANUAL", "no adapter: choose the model by hand"))
    fast = target / "tools/fast"
    ready = fast.is_file() and os.access(fast, os.X_OK)
    rows.append(("fast checks", "OK" if ready else "MISSING", "" if ready else "tools/fast is missing or not executable: no check runs before a push"))
    table = command_table(read_text(target / PROJECT))
    for what, key, none in (("full suite", "The full suite", "each worker runs every test"), ("acceptance checks", "The acceptance checks", "a person checks each exit criterion")):
        cell = next((c for task, c in table.items() if task.startswith(key)), "")
        fault = command_fault(target, cell)
        state, how = ("MISSING", "%s: %s" % (PROJECT, fault)) if fault else ("NONE", none) if cell.strip("`") == "none" else ("OK", "")
        rows.append((what, state, how))
    on = git(target, "config", "core.hooksPath").rstrip("/") == HOOKS.rstrip("/")
    rows.append(("git hooks", "OK" if on else "OFF", "" if on else "in this clone: git config core.hooksPath tools/hooks"))
    return rows


def project_gaps(target):
    """What the project's own files do not have yet: empty parts, and the form of an older base."""
    gaps, text, table = [], read_text(target / PROJECT), command_table(read_text(target / PROJECT))
    for task, cell in table.items():
        fault = command_fault(target, cell)
        if fault and not task.startswith(("The full suite", "The acceptance checks")):
            gaps.append("%s: %s: %s" % (PROJECT, task, fault))
    keys = [re.split(r"[(,:]", task)[0].strip() for task in command_table(read_text(TEMPLATE / PROJECT))]
    lost = [key for key in keys if not any(task.startswith(key) for task in table)]
    if lost:
        gaps.append("%s: no row in \"Commands\" for: %s. Copy them from %s" % (PROJECT, "; ".join(lost), TEMPLATE / PROJECT))
    if re.search(r"^<(?!!--)|\| <", re.sub(r"^## Commands\n.*?(?=^## |\Z)", "", text, flags=re.S | re.M), re.M):
        gaps.append("%s: parts between < and > are not filled in" % PROJECT)
    heads = [re.findall(r"^\|.*\|$(?=\n\|[-:| ]+\|$)", re.sub(r" *\| *", "|", read_text(root / STATE)), re.M) for root in (TEMPLATE, target)]
    gaps += ["%s: no table %s: the rules keep the work in flight there. Compare the file with %s" % (STATE, head, TEMPLATE / STATE)
             for head in heads[0] if head not in heads[1] and (target / STATE).is_file()]
    gaps += ["%s: %s: %s" % (rel, old, why) for rel, old, why in OLD_TEXT if old in read_text(target / rel)]
    return gaps


def doctor(a, target):
    profile = load(target)
    if profile["schema_version"] < SCHEMA:
        print("INCOHERENT: 1\n  %s: an older base made it: run update, then doctor again" % CONFIG)
        return 1
    problems, notes = [], []
    if with_models(profile)["models"] != profile["models"]:
        problems.append("%s: the models are not those of budget %s in this base: run configure" % (CONFIG, profile["budget"]))
        profile = with_models(profile)
    for rel, s in make_plan(target, profile, refresh=False).items():
        if s.derived and s.action in ("create", "update"):
            problems.append("%s is not what its role and %s make: run configure" % (rel, CONFIG))
        elif s.derived and s.action == "decide":
            problems.append("%s: %s, then run configure --take %s" % (rel, s.note, rel))
        elif s.action == "obsolete":
            notes.append("%s: %s" % (rel, s.note))
    for rel, s in make_plan(target, profile, refresh=True).items():
        if s.derived or s.action in ("same", "keep", "obsolete"):
            continue
        if read(target / rel) is None:
            problems.append("%s is missing: %s" % (rel, "write it, or copy it from %s" % (TEMPLATE / rel) if rel in OWNED else "run update"))
        elif s.action == "decide":
            problems.append("%s: %s, then run update with --take or --keep" % (rel, s.note))
        elif s.action == "update":
            notes.append("%s: the base has a newer version: run update" % rel)
    for hook in (target / HOOKS).glob("*"):
        if not os.access(hook, os.X_OK):
            problems.append("%s%s is not executable, so git skips it" % (HOOKS, hook.name))
    words = len(read_text(target / PROJECT).split())
    if words > PROJECT_CAP:
        notes.append("%s has %d words, over about %d: every agent reads it at each start" % (PROJECT, words, PROJECT_CAP))
    rows, gaps = workflow(target, profile), project_gaps(target)
    width = max(len(what) for what, _, _ in rows)
    table = [("%-*s  %-7s  %s" % (width, *row)).rstrip() for row in rows]
    for title, lines in (("INCOHERENT", problems), ("workflow", table), ("not set up yet", gaps), ("notes", notes)):
        if lines:
            print("%s: %d\n  %s" % (title, len(lines), "\n  ".join(lines)))
    open_ = sum(state == "MISSING" for _, state, _ in rows) + len(gaps)
    if not problems:
        print("coherent: the agents match the roles and the profile" + ("; NOT READY for work: %d missing or not set up" % open_ if open_ else ""))
    return 1 if problems or a.strict and open_ else 0


def harness_list(text):
    names = [h.strip() for h in text.split(",") if h.strip()]
    if names == ["none"]:
        return []
    if not names or any(h not in HARNESSES for h in names):
        raise argparse.ArgumentTypeError("a list of %s, or none" % ", ".join(HARNESSES))
    return list(dict.fromkeys(names))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True, metavar="COMMAND")
    for name in ("create", "update", "configure", "labels", "doctor"):
        p = sub.add_parser(name)
        p.add_argument("target", metavar="TARGET", help="the root of the project")
        if name in ("create", "configure"):
            p.add_argument("--harness", type=harness_list, help="%s (a list), or none for the rules alone" % ", ".join(HARNESSES))
            p.add_argument("--budget", choices=BUDGETS)
            p.add_argument("--quality", choices=QUALITIES)
            p.add_argument("--owner-language")
        if name in ("create", "update", "configure"):
            p.add_argument("--take", action="append", default=[], metavar="PATH", help="replace this file by the version of the base")
            p.add_argument("--keep", action="append", default=[], metavar="PATH", help="keep the version of the project")
        if name == "update":
            p.add_argument("--prune", action="store_true", help="remove the obsolete files that the project did not change")
        if name == "labels":
            p.add_argument("--overwrite", action="store_true", help="also update the labels that exist with other values")
        if name == "doctor":
            p.add_argument("--strict", action="store_true", help="exit 1 also when something is MISSING or not set up yet")
        else:
            p.add_argument("--dry-run", action="store_true", help="print what would change; write nothing")
    a = ap.parse_args()
    target = pathlib.Path(a.target).resolve()
    if target.exists() and not target.is_dir():
        fail("%s is not a folder" % target)
    sys.exit({"labels": labels, "doctor": doctor}.get(a.command, change)(a, target))


if __name__ == "__main__":
    main()
