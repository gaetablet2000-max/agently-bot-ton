#!/usr/bin/env python3
"""Make a project from the agently-bot-ton base, or update one that was made from it.

usage: python3 tools/init.py TARGET [--harness claude-code,copilot] [--budget low|mid|high]
                             [--quality finish-each|build-then-harden] [--owner-language LANG]
                             [--force] [--dry-run] [--labels]
       python3 tools/init.py TARGET --update [--dry-run]

TARGET is the root of the project (a git repository, new or existing).

What it writes:
- the files of template/, and for each harness the files of adapters/<harness>/files/;
- each role of template/docs/agents/roles/ in the form of each harness (adapters/README.md);
- agently.json: the profile, the models of each tier, the version of the base, and the hash of each
  file that it manages.

A file that exists is kept, unless --force. With --update the profile comes from agently.json, and a
managed file is replaced only when the project did not change it (its hash is the one recorded).
docs/STATE.md, docs/DECISIONS.md and docs/agents/PROJECT.md belong to the project: written once,
never updated. --labels creates the labels of .github/labels.json with gh, in TARGET.
Only the standard library: Python 3.9 or newer.
"""
import argparse
import hashlib
import json
import pathlib
import re
import subprocess
import sys

BASE = pathlib.Path(__file__).resolve().parent.parent
TEMPLATE = BASE / "template"
ADAPTERS = BASE / "adapters"
HARNESSES = ("claude-code", "copilot")
BUDGETS = ("low", "mid", "high")
QUALITIES = ("finish-each", "build-then-harden")
TIERS = ("deep", "standard", "light")
TOOLS = ("read", "search", "edit", "execute", "web", "agent")
OWNED = {"docs/STATE.md", "docs/DECISIONS.md", "docs/agents/PROJECT.md"}  # the project's, never updated
CLAUDE_TOOLS = {"read": ["Read"], "search": ["Grep", "Glob"], "edit": ["Edit", "Write"],
                "execute": ["Bash"], "web": ["WebSearch", "WebFetch"], "agent": ["Agent"]}
FRONT = re.compile(r"\A---\n(.*?)\n---\n(.*)\Z", re.S)


def parse_role(path):
    """The front matter (name, description, tier, tools) and the body of a neutral role file."""
    m = FRONT.match(path.read_text(encoding="utf-8"))
    if not m:
        sys.exit("init: %s: no front matter" % path)
    meta = {}
    for line in m.group(1).splitlines():
        key, _, value = line.partition(":")
        value = value.strip()
        meta[key.strip()] = [t.strip() for t in value[1:-1].split(",")] if value.startswith("[") else value
    bad = [t for t in meta.get("tools", []) if t not in TOOLS]
    if not {"name", "description", "tier", "tools"} <= set(meta) or meta["tier"] not in TIERS or bad:
        sys.exit("init: %s: needs name, description, a tier of %s and tools of %s" % (path, TIERS, TOOLS))
    return meta, m.group(2)


def render_role(harness, meta, body, models):
    if harness == "claude-code":
        model, _, effort = models[meta["tier"]].partition("/")
        lines = ["name: " + meta["name"], "description: " + meta["description"], "model: " + model]
        lines += ["effort: " + effort] if effort else []
        lines += ["tools: " + ", ".join(t for k in meta["tools"] for t in CLAUDE_TOOLS[k]), "omitClaudeMd: true"]
        lines += ["isolation: worktree"] if "edit" in meta["tools"] else []
        return ".claude/agents/%s.md" % meta["name"], "---\n%s\n---\n%s" % ("\n".join(lines), body)
    tools = ", ".join('"%s"' % t for t in meta["tools"])
    head = "name: %s\ndescription: %s\ntools: [%s]" % (meta["name"], meta["description"], tools)
    return ".github/agents/%s.agent.md" % meta["name"], "---\n%s\n---\n%s" % (head, body)


def files_for(profile):
    """Every file that the base writes into a project with this profile: {relative path: bytes}."""
    # The neutral role files go too: a harness with no adapter reads them by path.
    out = {p.relative_to(TEMPLATE).as_posix(): p.read_bytes()
           for p in sorted(TEMPLATE.rglob("*")) if p.is_file() and p.name != ".DS_Store"}
    roles = [parse_role(p) for p in sorted((TEMPLATE / "docs/agents/roles").glob("*.md"))]
    for harness in profile["harness"]:
        files = ADAPTERS / harness / "files"
        for src in sorted(p for p in files.rglob("*") if p.is_file()) if files.is_dir() else []:
            out[src.relative_to(files).as_posix()] = src.read_bytes()
        for meta, body in roles:
            path, text = render_role(harness, meta, body, profile["models"].get(harness, {}))
            out[path] = text.encode("utf-8")
    return out


def sha(data):
    return hashlib.sha256(data).hexdigest()


def version():
    run = lambda *a: subprocess.run(["git", "-C", str(BASE), *a], capture_output=True, text=True).stdout.strip()
    return {"repo": run("remote", "get-url", "origin") or str(BASE), "version": run("describe", "--always", "--dirty") or "unknown"}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("target")
    ap.add_argument("--harness", default="claude-code")
    ap.add_argument("--budget", choices=BUDGETS, default="low")
    ap.add_argument("--quality", choices=QUALITIES, default="build-then-harden")
    ap.add_argument("--owner-language", default="English")
    ap.add_argument("--update", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--labels", action="store_true")
    a = ap.parse_args()
    target = pathlib.Path(a.target).resolve()
    config = target / "agently.json"
    models = json.loads((BASE / "profiles/models.json").read_text(encoding="utf-8"))

    if a.update:
        if not config.is_file():
            sys.exit("init: %s has no agently.json: run without --update first" % target)
        profile = json.loads(config.read_text(encoding="utf-8"))
        managed = profile.get("managed", {})
    else:
        harness = [h.strip() for h in a.harness.split(",") if h.strip()]
        if not harness or any(h not in HARNESSES for h in harness):
            sys.exit("init: --harness takes a list of %s" % ", ".join(HARNESSES))
        profile = {"harness": harness, "budget": a.budget, "quality": a.quality, "owner_language": a.owner_language}
        managed = {}
    profile["models"] = {h: models.get(h, {}).get(profile["budget"], {}) for h in profile["harness"]}
    profile["base"] = version()

    written, kept = [], []
    for rel, data in files_for(profile).items():
        dest = target / rel
        now = dest.read_bytes() if dest.is_file() else None
        if now == data:
            managed[rel] = sha(data)
            continue
        if now is not None:
            local_change = managed.get(rel) != sha(now)
            if (a.update and (rel in OWNED or local_change)) or (not a.update and not a.force):
                kept.append(rel + (" (changed in the project)" if a.update and local_change and rel not in OWNED else ""))
                continue
        written.append(rel)
        if rel not in OWNED:
            managed[rel] = sha(data)
        if not a.dry_run:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            if dest.parent.name == "hooks":
                dest.chmod(0o755)
    for rel in OWNED:
        managed.pop(rel, None)
    profile["managed"] = dict(sorted(managed.items()))
    if not a.dry_run:
        target.mkdir(parents=True, exist_ok=True)
        config.write_text(json.dumps(profile, indent=2) + "\n", encoding="utf-8")

    print("%s %s from agently-bot-ton %s" % ("Would update" if a.dry_run else "Updated", target, profile["base"]["version"]))
    print("written: %d%s" % (len(written), "".join("\n  " + r for r in written)))
    print("kept: %d%s" % (len(kept), "".join("\n  " + r for r in kept)))

    if a.labels and not a.dry_run:
        for label in json.loads((TEMPLATE / ".github/labels.json").read_text(encoding="utf-8")):
            cmd = ["gh", "label", "create", label["name"], "--color", label["color"], "--description", label["description"], "--force"]
            p = subprocess.run(cmd, cwd=target, capture_output=True, text=True)
            print("label %s: %s" % (label["name"], "ok" if p.returncode == 0 else p.stderr.strip()))
    if not a.update:
        print("\nNext:\n  1. git config core.hooksPath tools/hooks   (removes AI credit lines; runs tools/fast before a push)\n"
              "  2. Labels: run again with --labels, or create those of .github/labels.json.\n"
              "  3. Commit and push this first version yourself: the agents never push to main.\n"
              "  4. Open the agent in the project and say: \"Read AGENTS.md and start\". The first session\n"
              "     fills docs/agents/PROJECT.md with you.")
        if "copilot" in profile["harness"]:
            print("  5. Copilot: choose %s in the model picker." % profile["models"]["copilot"].get("picker", "a model"))


if __name__ == "__main__":
    main()
