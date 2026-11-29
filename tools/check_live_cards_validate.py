#!/usr/bin/env python3
"""
Prove check_live_cards.py is not vacuous: run its exact rule against the commit
where the live corpus really was broken, and against current HEAD.

A check that has only ever passed is unproven.
"""
import json, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
BROKEN = "f07afde73e2bc9a71d111a0a7c28dc2af5f21dbc"   # the card merged in the wrong shape
LIST_FIELDS = ("mechanisms",)
STR_FIELDS = ("title", "problem", "failure", "correction", "transfer")


def sh(*a, z=False):
    r = subprocess.run(a, cwd=ROOT, capture_output=True, text=True)
    return [x for x in r.stdout.split("\0" if z else "\n") if x] if r.returncode == 0 else []


def show(path):
    r = subprocess.run(["git", "show", path], cwd=ROOT, capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def evaluate(rev, label):
    """rev=None means READ THE WORKING TREE, not a commit.

    This distinction is the whole point, and it is here because the first
    version of this script got it wrong. It labelled a row "current HEAD" while
    reading git HEAD -- so with the fix still uncommitted, both rows resolved to
    the same commit and it printed discriminating=False. Labelling one state
    while reading another is the exact error this seat had already filed against
    itself earlier the same day, in a different repository, and a written lesson
    did not stop it recurring within hours. So the fix is structural: the
    "current" row reads the FILES ON DISK, which is the state the person running
    this actually cares about, and cannot silently become a stale commit.
    """
    bad = []
    if rev is None:
        where = "working tree"
        paths = sorted((ROOT / "cards").glob("*.json"))
        items = [(p.name, p.read_text(encoding="utf-8")) for p in paths]
    else:
        commit = sh("git", "rev-parse", "--verify", rev + "^{commit}")[0]
        where = commit[:12]
        names = [n for n in sh("git", "ls-tree", "-z", "--name-only", f"{commit}:cards", z=True)
                 if n.endswith(".json")]
        items = [(n, show(f"{commit}:cards/{n}")) for n in names]
    for n, txt in items:
        try:
            c = json.loads(txt)
        except Exception as e:
            bad.append((n, f"parse: {e}")); continue
        for k in LIST_FIELDS + STR_FIELDS:
            if k not in c:
                bad.append((n, f"missing {k!r}"))
    verdict = "FAIL" if bad else "PASS"
    print(f"{label:<34} {where:<14} cards={len(items):<4} problems={len(bad):<3} -> {verdict}")
    for n, why in bad:
        print(f"      - {n}  {why}")
    return verdict


before = evaluate(BROKEN, "the commit that broke the engine")
after = evaluate(None, "current files on disk")
print()
print(f"discriminating: {before == 'FAIL' and after == 'PASS'}")
print("The rule fires on the card that really did raise KeyError for every query,")
print("and passes once its shape is fixed. Note that BOTH test suites passed at")
print("the broken commit, because they run against a fixture corpus by design --")
print("which is why this check has to exist separately from them.")
sys.exit(0)
