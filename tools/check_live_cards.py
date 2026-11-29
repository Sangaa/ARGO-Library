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

AND A DEFECT IN THE FIRST VERSION OF THIS FILE. It hardcoded the six fields
search.py dereferences. But `schema/card.schema.json` already existed, declaring
TWELVE required fields and `additionalProperties: false` -- a formal spec that
nothing in the repository validated against. So the card I broke the engine with
violated a written schema, and the guard I wrote to prevent a recurrence
duplicated a subset of that schema in a second place, where the two could drift.
A schema nothing runs is a suggestion, and two sources of truth for one shape is
the next defect waiting. This version reads `schema/card.schema.json` and
enforces it, so there is one source of truth and it is the declared one.

WHAT IT CHECKS
  1. every cards/*.json parses as JSON and is an object;
  2. every card validates against schema/card.schema.json -- all 12 required
     fields, their declared types and patterns, and additionalProperties: false,
     which also rejects a card carrying invented keys;
  3. `id` matches the filename stem (not in the schema: it relates a card to its
     path, which a per-document schema cannot express);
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

SCHEMA_PATH = ROOT / "schema" / "card.schema.json"

# Fields search._fields() dereferences, kept only to explain WHY a missing field
# breaks the engine. The authority on the card shape is SCHEMA_PATH, not this.
ENGINE_FIELDS = ("mechanisms", "title", "problem", "failure", "correction", "transfer")


def main():
    if not SCHEMA_PATH.is_file():
        print(f"FAIL: {SCHEMA_PATH} is missing; there is nothing to validate against")
        return 1
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    # The fallback FAILS CLOSED, on ARGO's challenge (ARGO-KOP #783, 12:55Z):
    # "check fallback equivalence against actual JSON Schema, including
    # unsupported future keywords fail closed."
    #
    # The earlier fallback checked only `required` and `additionalProperties`.
    # The schema also uses enum, type, items, minItems, pattern and format -- so
    # had jsonschema been unavailable, that fallback would have PASSED the exact
    # invented-`status` enum violations repaired earlier the same day, while
    # printing PASS. A partial validator that reports success is worse than no
    # validator, because it answers the question it was not able to ask.
    #
    # So: the fallback now refuses to certify. It reports what it could and
    # could not check and exits non-zero, rather than implying the corpus is
    # clean. Equivalence with a real JSON Schema implementation is not something
    # to approximate by hand.
    SUPPORTED_BY_FALLBACK = {"$schema", "properties", "required", "additionalProperties"}
    try:
        import jsonschema
        validator = jsonschema.Draft202012Validator(schema)
    except ImportError:
        validator = None

    cards = sorted((ROOT / "cards").glob("*.json"))
    print(f"live cards: {len(cards)}")
    print(f"schema    : {SCHEMA_PATH.relative_to(ROOT)}  "
          f"({len(schema.get('required', []))} required fields, "
          f"additionalProperties={schema.get('additionalProperties', 'unset')})")
    print(f"validator : {'jsonschema' if validator else 'built-in fallback'}")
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
        # The declared schema is the authority on shape.
        if validator is not None:
            for err in sorted(validator.iter_errors(c), key=lambda e: list(e.path)):
                where = "/".join(str(x) for x in err.path) or "(root)"
                note = ""
                field = err.path[0] if err.path else None
                for k in ENGINE_FIELDS:
                    if field == k or (f"'{k}'" in err.message):
                        note = f"  [search._fields() dereferences {k!r}, so this breaks the engine]"
                        break
                problems.append((p.name, f"{where}: {err.message}{note}"))
        else:
            # Partial, and reported as partial. See the fail-closed note above.
            for k in schema.get("required", []):
                if k not in c:
                    problems.append((p.name, f"missing required field {k!r} (partial fallback)"))
            allowed = set(schema.get("properties", {}))
            if schema.get("additionalProperties") is False:
                for k in c:
                    if k not in allowed:
                        problems.append((p.name, f"field {k!r} is not in the schema (partial fallback)"))

        # Not expressible in a per-document schema: a card's id relates it to its path.
        if "id" in c and c["id"] != p.stem:
            problems.append((p.name, f"'id' is {c['id']!r} but the filename stem is {p.stem!r}"))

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

    # Fail closed when the fallback cannot cover the schema it was handed.
    if validator is None:
        used = set()
        def _walk(n):
            if isinstance(n, dict):
                for k, v in n.items():
                    if k in ("properties", "$defs", "definitions"):
                        for vv in v.values():
                            _walk(vv)
                    else:
                        used.add(k); _walk(v)
            elif isinstance(n, list):
                for x in n:
                    _walk(x)
        _walk(schema)
        unchecked = sorted(used - SUPPORTED_BY_FALLBACK)
        print()
        print("FAIL (closed) -- the jsonschema package is unavailable and the")
        print("built-in fallback cannot enforce this schema in full.")
        print(f"  checked by the fallback : {sorted(SUPPORTED_BY_FALLBACK - {'$schema', 'properties'})}")
        print(f"  NOT checked             : {unchecked}")
        if problems:
            print(f"  (it still found {len(problems)} problem(s) above, which are real)")
        print("  An enum, pattern or type violation would pass unseen, so no PASS")
        print("  is reported. Install jsonschema and run this again.")
        print("LIVE_CARDS=FAIL_CLOSED")
        return 1

    if problems or not engine_ok:
        print()
        print("FAIL -- the live corpus is not readable by the engine.")
        print("Fix the card's shape to match schema/card.schema.json.")
        print("Do not relax the schema, the engine, or this check to make a card")
        print("pass, and do not delete a card to clear the failure.")
        print("LIVE_CARDS=FAIL")
        return 1

    print()
    print("LIVE_CARDS=PASS")
    print("SCOPE: shape and runnability only, against the DECLARED schema. It says")
    print("  nothing about whether any card's claim is true, supported, honestly")
    print("  classified or unique, and a schema cannot check any of those.")
    return 0


sys.exit(main())
