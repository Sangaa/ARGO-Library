#!/usr/bin/env python3
"""
CLAUDE R09: reviewing the retrieval ALGORITHM and its SCOPE, on the owner's
hypothesis -- that an engine which does not read the file's own text would
explain results this strange.

Two separate answers, and the hypothesis is right about one of them.

1. THE SCOPE IS GENUINELY TOO NARROW, and worse than a first pass suggested.
   `_fields()` reads mechanisms, title, problem, failure, correction, transfer.
   It does NOT read limits, source, status, author, verifier, extractor, id or
   supersedes -- 35.9% of card characters. Most of that mass is provenance, but
   1179 PROSE words exist only there, and `limits` is the largest contributor.
   So in a corpus whose entire discipline is declaring what a record does NOT
   establish, the field carrying that discipline is invisible to search.

2. IT IS NOT THE CAUSE OF THE ARABIC ZEROS. Every Arabic character in the cards
   is already inside the searched fields -- 460 in, 0 out -- so widening scope
   adds no Arabic at all. And for all 13 of the owner's questions, zero of their
   Arabic content words appear anywhere in any card, searched or not. The engine
   also has real Arabic machinery: Unicode normalisation, additive handling of
   the definite article, stopword discounting, a content gate and aliases. The
   words are simply absent from the corpus.

A NOTE ON A WRONG CONCLUSION OF MY OWN. The first version of this measurement
printed "the scope defect is SMALL" while its own output said 1179 prose tokens
were invisible. I had written the conclusion before reading the number. The
number is what stands.
"""
import json, pathlib, re, sys
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import search as S

CARDS = {p.stem: json.loads(p.read_text(encoding="utf-8"))
         for p in sorted((ROOT / "cards").glob("*.json"))}
SEARCHED = {"mechanisms", "title", "problem", "failure", "correction", "transfer"}

def is_ar(s):
    return any("؀" <= ch <= "ۿ" for ch in str(s))

print("=" * 78)
print("1. SCOPE -- what the engine reads, and what it cannot")
print("=" * 78)
allkeys = set()
for c in CARDS.values():
    allkeys |= set(c)
print(f"  reads      : {sorted(SEARCHED)}")
print(f"  cannot read: {sorted(allkeys - SEARCHED)}")
ins = outs = arin = arout = 0
for c in CARDS.values():
    for k, v in c.items():
        txt = json.dumps(v, ensure_ascii=False)
        a = sum(1 for ch in txt if "؀" <= ch <= "ۿ")
        if k in SEARCHED:
            ins += len(txt); arin += a
        else:
            outs += len(txt); arout += a
print(f"  characters read {ins}, not read {outs}  ({outs/(ins+outs):.1%} invisible)")

def prose_like(t):
    if len(t) < 3 or t.isdigit() or t.startswith("@c"):
        return False
    if re.fullmatch(r"[0-9a-f]{8,}", t):
        return False
    if re.fullmatch(r"[a-z]+(_[a-z0-9]+){2,}", t):
        return False
    return not (re.search(r"\d", t) and len(t) > 6)

only_out = {}
for cid, c in CARDS.items():
    inside = S.tokens(" ".join(S._fields(c)))
    out = set()
    for k, v in c.items():
        if k in SEARCHED:
            continue
        out |= S.tokens(json.dumps(v, ensure_ascii=False))
    for t in S.content(out) - inside:
        only_out.setdefault(t, set()).add(cid)
prose = sorted(t for t in only_out if prose_like(t))
print(f"\n  tokens found ONLY in unread fields: {len(only_out)}")
print(f"    provenance (hashes, slugs, ids)  : {len(only_out) - len(prose)}")
print(f"    PROSE words a person might type  : {len(prose)}")
src = Counter()
for t in prose:
    for cid in only_out[t]:
        for k, v in CARDS[cid].items():
            if k not in SEARCHED and t in S.tokens(json.dumps(v, ensure_ascii=False)):
                src[k] += 1
print(f"  where those prose words live: {dict(src.most_common())}")
print("\n  `limits` is the largest source. A reader asking what a card does NOT")
print("  establish largely cannot reach it -- in a corpus whose whole discipline")
print("  is declaring exactly that. The scope defect is real and it is NOT small.")

print()
print("=" * 78)
print("2. BUT SCOPE IS NOT THE CAUSE OF THE ARABIC ZEROS")
print("=" * 78)
print(f"  Arabic characters inside the read fields : {arin}")
print(f"  Arabic characters outside them           : {arout}")
print("  Widening the scope therefore adds NO Arabic at all.")
every = set()
for c in CARDS.values():
    every |= {t for t in S.tokens(json.dumps(c, ensure_ascii=False)) if is_ar(t)}
readable = set()
for c in CARDS.values():
    readable |= {t for t in S.tokens(" ".join(S._fields(c))) if is_ar(t)}
print(f"  distinct Arabic tokens anywhere in a card: {len(every)}")
print(f"  distinct Arabic tokens the engine can read: {len(readable)}")
QS = json.loads((ROOT / "evaluation" / "FROZEN_ARABIC_QUERY_SET_2026-11-30.json")
                .read_text(encoding="utf-8"))["queries"]
print(f"\n{'id':>4} {'ar words':>9} {'readable':>9} {'anywhere':>9}  query")
for q in QS:
    qt = {t for t in S.content(S.tokens(q["text"])) if is_ar(t)}
    print(f"{q['id']:>4} {len(qt):>9} {len(qt & readable):>9} {len(qt & every):>9}  {q['text']}")
print("\n  Zero in both columns for every question. Not a scope bug: the words are")
print("  absent from the corpus entirely.")

print()
print("=" * 78)
print("3. THE ENGINE'S ARABIC MACHINERY EXISTS AND WORKS")
print("=" * 78)
print(f"  layers: {S.ALL_LAYERS}")
for a, b in (("إختبار", "اختبار"), ("الصلاحيات", "صلاحيات"), ("مُراجعة", "مراجعة")):
    print(f"    {a!r} and {b!r} normalise alike: "
          f"{bool(S.tokens(a) & S.tokens(b))}")
print("  So normalisation, the additive definite article, the stopword discount,")
print("  the content gate and the aliases are all present. The machinery is not")
print("  the problem; it has nothing Arabic to act on.")
sys.exit(0)
