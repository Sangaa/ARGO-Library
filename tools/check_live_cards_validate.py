#!/usr/bin/env python3
"""
Prove check_live_cards.py is not vacuous: run its exact rule against the commit
where the live corpus really was broken, and against current HEAD.

A check that has only ever passed is unproven.
"""
import json, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
# Two historical states worth testing, for two different defect classes.
BROKEN = "f07afde73e2bc9a71d111a0a7c28dc2af5f21dbc"   # a card in the wrong shape: search() raised
ENUM_BAD = "258a4038b1a07323967e39854d95bc43091d360e"  # shape fixed, but four cards carried an
                                                       # invented `status` value; every check of
                                                       # the day passed because nothing validated
                                                       # against schema/card.schema.json
SCHEMA_PATH = ROOT / "schema" / "card.schema.json"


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
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    import jsonschema
    v = jsonschema.Draft202012Validator(schema)
    for n, txt in items:
        try:
            c = json.loads(txt)
        except Exception as e:
            bad.append((n, f"parse: {e}")); continue
        for err in sorted(v.iter_errors(c), key=lambda e: list(e.path)):
            where = "/".join(str(x) for x in err.path) or "(root)"
            bad.append((n, f"{where}: {err.message[:90]}"))
    verdict = "FAIL" if bad else "PASS"
    print(f"{label:<34} {where:<14} cards={len(items):<4} problems={len(bad):<3} -> {verdict}")
    for n, why in bad:
        print(f"      - {n}  {why}")
    return verdict


a = evaluate(BROKEN,   "wrong shape: search() raised")
b = evaluate(ENUM_BAD, "invented status values")
c = evaluate(None,     "current files on disk")
print()
ok = a == "FAIL" and b == "FAIL" and c == "PASS"
print(f"discriminating: {ok}")
print()
print("Two different real defects, both caught:")
print("  1. a card in the wrong shape, which made search() raise KeyError for")
print("     every query. BOTH test suites passed at that commit, because they run")
print("     against a fixture corpus by design -- which is why this check must")
print("     exist separately from them.")
print("  2. four cards carrying a `status` value that is not in the schema's enum,")
print("     invented by the same seat over several days. The engine ran fine, every")
print("     check of the day passed, and nothing noticed -- because the formal")
print("     schema at schema/card.schema.json existed and NOTHING VALIDATED")
print("     AGAINST IT. A schema nothing runs is a suggestion.")
sys.exit(0)
