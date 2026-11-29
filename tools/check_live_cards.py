#!/usr/bin/env python3
"""
Validate every card in the LIVE cards/ directory against what search.py needs,
and prove the live engine actually runs.

WHY THIS EXISTS. On 2026-11-29 CLAUDE added a card written in a plausible but
wrong shape -- it had `rule`, `evidence` and `evidence_class` instead of
`mechanisms`, `problem`, `correction` and `transfer`. `search._fields()` reads
`c["mechanisms"]` directly, so from that commit **every query against the live
corpus raised KeyError**. The retrieval engine was broken for every seat.

Both test suites passed throughout.

That is not a flaw in the tests. tests/retrieval_soundness_R01.py deliberately
runs against tests/fixture_corpus_R01/ and says so in its own header, for a
documented reason: cards that describe retrieval defects otherwise make the live
corpus fail its own assertions. The fixtures are right. But a test pinned to a
fixture corpus **cannot see a malformed live card**, so nothing was watching the
one thing that breaks the tool.

So this check is the other half, and it must stay separate from the tests rather
than be folded into them -- folding it in would re-create exactly the coupling
the fixture corpus exists to avoid.

WHAT IT CHECKS
  1. every cards/*.json parses as JSON and is an object;
  2. every field search.py reads is present and of the right type;
  3. `id` is present and matches the filename stem;
  4. search() actually runs against the live corpus and returns without raising.

Step 4 is the one that would have caught the real breakage, because it exercises
the engine instead of describing it. Steps 1-3 say WHICH card is wrong and why.

WHAT IT DOES NOT CHECK. Nothing about a card's content: whether it is true,
whether its evidence class is honest, whether its claim is supported, or whether
it duplicates another card. A card can pass this and still be wrong. Schema
validity is necessary, not sufficient.

EXIT 0 = every live card is readable by the engine and the engine runs.
EXIT 1 = at least one card is not, or the engine raises.
"""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

# Exactly the fields search._fields() dereferences, with the type it assumes.
LIST_FIELDS = ("mechanisms",)
STR_FIELDS = ("title", "problem", "failure", "correction", "transfer")


def main():
    cards = sorted((ROOT / "cards").glob("*.json"))
    print(f"live cards: {len(cards)}")
    problems = []

    for p in cards:
        try:
            c = json.loads(p.read_text(encoding="utf-8"))
        except Exception as e:
            problems.append((p.name, f"does not parse: {type(e).__name__}: {e}"))
            continue
        if not isinstance(c, dict):
            problems.append((p.name, f"top level is {type(c).__name__}, not an object"))
            continue
        if "id" not in c:
            problems.append((p.name, "missing 'id'"))
        elif c["id"] != p.stem:
            problems.append((p.name, f"'id' is {c['id']!r} but the filename stem is {p.stem!r}"))
        for k in LIST_FIELDS:
            if k not in c:
                problems.append((p.name, f"missing {k!r} -- search._fields() dereferences it"))
            elif not isinstance(c[k], list) or not all(isinstance(x, str) for x in c[k]):
                problems.append((p.name, f"{k!r} must be a list of strings, got {type(c[k]).__name__}"))
        for k in STR_FIELDS:
            if k not in c:
                problems.append((p.name, f"missing {k!r} -- search._fields() dereferences it"))
            elif not isinstance(c[k], str):
                problems.append((p.name, f"{k!r} must be a string, got {type(c[k]).__name__}"))

    print(f"schema problems: {len(problems)}")
    for name, why in problems:
        print(f"  - {name}\n      {why}")

    # The step that exercises the engine rather than describing it.
    engine_ok, engine_err = True, None
    try:
        import search as S
        for q in ("independent review", "retrieval coverage", "التحقق قبل الكتابة"):
            S.search(q, root=ROOT, limit=3)
    except Exception as e:
        engine_ok, engine_err = False, f"{type(e).__name__}: {e}"
    print(f"live search() runs: {engine_ok}" + (f"   -> {engine_err}" if engine_err else ""))

    if problems or not engine_ok:
        print()
        print("FAIL -- the live corpus is not readable by the engine.")
        print("Fix the card's shape; do not relax the engine or delete the card.")
        print("LIVE_CARDS=FAIL")
        return 1

    print()
    print("LIVE_CARDS=PASS")
    print("SCOPE: shape and runnability only. It says nothing about whether any")
    print("  card's claim is true, supported, honestly classified or unique.")
    return 0


sys.exit(main())
