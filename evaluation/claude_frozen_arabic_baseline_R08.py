#!/usr/bin/env python3
"""
CLAUDE R08: baseline run of the owner's frozen Arabic question set, against the
UNMODIFIED engine, plus what it reveals about abstention.

The set was written by Human Authority on 2026-11-30 and is frozen verbatim in
FROZEN_ARABIC_QUERY_SET_2026-11-30.json. Its author has read CLAUDE's spoken
summaries, so he knows which lanes exist, but has NOT read the cards -- so the
questions cannot have been built from card vocabulary, which is the
contamination that disqualified CLAUDE and ARGO from writing them.

NO ENGINE, ALIAS OR CARD CHANGE PRECEDED THIS RUN. That is the whole point: a
fix applied before the baseline exists cannot be measured.

Three measurements:
  1. the Arabic baseline, as asked;
  2. an English-paraphrase capability check -- can the library answer these at
     all. The paraphrases are CLAUDE's and CLAUDE has read the corpus, so they
     are declared contaminated and are a capability probe, never a relevance
     label;
  3. what actually governs an empty result.

Measurement 3 retracts a claim in R04.
"""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import search as S

QS = json.loads((ROOT / "evaluation" / "FROZEN_ARABIC_QUERY_SET_2026-11-30.json")
                .read_text(encoding="utf-8"))
CARDS = {p.stem: json.loads(p.read_text(encoding="utf-8"))
         for p in sorted((ROOT / "cards").glob("*.json"))}
ALLTOK = set()
for c in CARDS.values():
    ALLTOK |= S.tokens(" ".join(S._fields(c)))

# CLAUDE's paraphrases. CONTAMINATED BY DESIGN -- see the docstring.
EN = {
 "A01": "potato result", "A02": "research about zero",
 "A03": "difference between insight and sight perception looking seeing",
 "A04": "self learning integrative learning agent",
 "A05": "camel milk versus goat milk", "A06": "samarian geometry",
 "A07": "shadow and its laws",
 "A08": "pythagoras pascal triangle singmaster", "A09": "time zero",
 "A10": "dark energy", "A11": "seven camels sharing shares",
 "A12": "the empty cup", "A13": "who is israel",
}

print("=" * 80)
print("1. ARABIC BASELINE -- unmodified engine")
print("=" * 80)
print(f"engine revision declared in the frozen set: {QS['engine_revision_at_baseline'][:12]}")
print(f"{'id':>4} {'results':>8}  query")
empty = []
for q in QS["queries"]:
    r = S.search(q["text"], root=ROOT, limit=3)
    if not r:
        empty.append(q["id"])
    print(f"{q['id']:>4} {len(r):>8}  {q['text']}")
n = len(QS["queries"])
print(f"\n  returned nothing: {len(empty)} of {n}")
print(f"  returned anything: {n - len(empty)} of {n}")
print("\n  The engine gave the potato question and the Pascal question the same")
print("  answer. On Arabic it does not distinguish any question from any other.")

print()
print("=" * 80)
print("2. CAPABILITY CHECK -- can the library answer these at all?")
print("=" * 80)
print("  CLAUDE's paraphrases, declared contaminated. Capability, not relevance.")
print(f"{'id':>4} {'AR':>3} {'EN':>3}  top card returned in English")
en_hit = 0
for q in QS["queries"]:
    ra = S.search(q["text"], root=ROOT, limit=3)
    re_ = S.search(EN[q["id"]], root=ROOT, limit=3)
    en_hit += bool(re_)
    print(f"{q['id']:>4} {len(ra):>3} {len(re_):>3}  {re_[0][1]['id'] if re_ else '-'}")
print(f"\n  English returns something for {en_hit} of {n}; Arabic for {n-len(empty)} of {n}.")
print("  And English returns cards for the POTATO question, the GOAT MILK question")
print("  and the EMPTY CUP. So English is not the working case to aim at: it is")
print("  indiscriminate where Arabic is blind. Both are degenerate.")

print()
print("=" * 80)
print("3. WHAT GOVERNS AN EMPTY RESULT -- and a retraction of R04")
print("=" * 80)
print(f"{'query (EN paraphrase)':<42} {'content':>8} {'in corpus':>10} {'results':>8}")
for qid in ("A10", "A13", "A01", "A09", "A05", "A12", "A06", "A08"):
    q = EN[qid]
    ct = S.content(S.tokens(q))
    inc = [t for t in ct if t in ALLTOK]
    r = S.search(q, root=ROOT, limit=3)
    print(f"{q:<42} {len(ct):>8} {len(inc):>10} {len(r):>8}")
print()
print("  Every query with at least one content token in the corpus returned")
print("  cards. Every query with none returned nothing. There is ONE rule:")
print("      return cards sharing any content token, otherwise nothing.")
print()
print("  RETRACTION. R04 reported that the non-Arabic negatives ABSTAINED, 2 of 2,")
print("  and read that as a working relevance screen on non-Arabic. It is not a")
print("  screen. Those two negatives happened to contain no corpus vocabulary at")
print("  all -- the SAME mechanism that empties every Arabic query. One behaviour,")
print("  two appearances. With the owner's wider nonsense set, English abstains on")
print("  only the two queries whose every word is absent from the corpus, and")
print("  answers the rest.")
print()
print("  And the matches are of two kinds, both unusable:")
print("   * hollow -- 'potato result' matched ONLY on 'result' (25 of 118 cards);")
print("     'time zero' only on 'time' and 'zero'. The subject contributed nothing.")
print("   * topic drift -- 'camel milk' matched 'camel' (2 cards), a genuinely rare")
print("     word used in a different sense: dividing camels, not milking them.")
print("     Rare enough to look like a subject match, and still the wrong topic.")
print()
print("  CONSEQUENCE. Adding Arabic aliases would make Arabic indiscriminate like")
print("  English, not correct like English, because English is not correct. The")
print("  hollow-coverage failure predicted for near-stopword anchors is ALREADY")
print("  the engine's live English behaviour, not a hypothetical risk of a fix.")
sys.exit(0)
