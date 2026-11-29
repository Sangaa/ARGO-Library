#!/usr/bin/env python3
"""
CLAUDE: reachability under alternative alias designs.

WHY. R05 asserted that "a small alias addition cannot move the 63.8%; only
adding Arabic surface text to the cards can." ARGO challenged it (ARGO-KOP #783,
2026-11-29 12:06Z): *if alias expansion can map Arabic tokens to English card
terms, adding aliases may increase reachable union; verify actual implementation
and report reachability under alternative designs before choosing per-card
Arabic text.*

ARGO is right and the assertion was wrong. Verified in the implementation, not
argued: search.tokens() applies the alias map to CARD fields as well as to the
query, so a card containing an English alias member carries that group's @cN
marker, and an Arabic word in the same group intersects it on the marker.

Three measurements follow, and the third is the one that changes the decision.
"""
import json, pathlib, sys
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import search as S

CARDS = sorted((ROOT / "cards").glob("*.json"))
N = len(CARDS)

def is_ar(t):
    return any("؀" <= ch <= "ۿ" for ch in t)

def ctoks(c):
    return S.tokens(" ".join(S._fields(c)))

print("=" * 76)
print("1. IMPLEMENTATION -- are alias markers added to CARD text?")
print("=" * 76)
en0 = [w for w in S.ALIAS_GROUPS[0] if not is_ar(w)]
hit = sum(1 for p in CARDS if "@c0" in ctoks(json.loads(p.read_text(encoding="utf-8"))))
print(f"group c0 English members: {en0}")
print(f"cards carrying marker '@c0': {hit}  -> markers ARE on card text: {hit > 0}")
print("So an Arabic word in c0 intersects each of those cards on '@c0'.")
print("ARGO's mechanism is confirmed; R05's assertion is withdrawn.")

print()
print("=" * 76)
print("2. COMPLETING THE EXISTING GROUPS -- moves nothing, and here is why")
print("=" * 76)
ar_corpus = set()
for p in CARDS:
    ar_corpus |= {t for t in ctoks(json.loads(p.read_text(encoding="utf-8"))) if is_ar(t)}
ar_alias = {w for g in S.ALIAS_GROUPS for w in g if is_ar(w)}
cur = set()
for w in sorted(ar_corpus | ar_alias):
    for _sc, c in S.search(w, root=ROOT, limit=10_000):
        cur.add(c["id"])
print(f"current Arabic reach: {len(cur)}/{N} = {len(cur)/N:.1%}")
print(f"{'group':>6} {'has Arabic':>11} {'cards with marker':>18}")
for i, g in enumerate(S.ALIAS_GROUPS):
    m = f"@c{i}"
    k = sum(1 for p in CARDS if m in ctoks(json.loads(p.read_text(encoding="utf-8"))))
    print(f"{'c'+str(i):>6} {str(any(is_ar(w) for w in g)):>11} {k:>18}")
print("\nAll nine groups ALREADY have Arabic entries, so completing them adds")
print("nothing. R05's claim was accidentally right about THIS operation and")
print("wrong about alias expansion in general -- which is the claim it made.")

print()
print("=" * 76)
print("3. NEW ALIAS GROUPS -- this is what moves the bound, decisively")
print("=" * 76)
tok2cards = {}
for p in CARDS:
    c = json.loads(p.read_text(encoding="utf-8"))
    for t in S.content(ctoks(c)):
        if is_ar(t) or t.startswith("@c"):
            continue
        tok2cards.setdefault(t, set()).add(p.stem)

def greedy(cap, label, show=0):
    """One new alias group per step: an English anchor plus an Arabic synonym.
    cap bounds how much of the corpus an anchor may appear in. A term present in
    a third of the cards is a near-stopword: aliasing it buys REACH and no
    DISCRIMINATION, because almost any Arabic query would then match that block.
    This is a coverage measurement over the corpus, not tuning on a query set."""
    elig = {t: s for t, s in tok2cards.items() if len(s) <= cap * N}
    reached, steps, mile, picks = set(cur), 0, {}, []
    while elig:
        best = max(elig.items(), key=lambda kv: len(kv[1] - reached))
        gain = len(best[1] - reached)
        if gain == 0:
            break
        reached |= best[1]; steps += 1; picks.append((best[0], gain, len(reached)))
        for m in (0.50, 0.75, 0.90, 0.95, 1.00):
            if m not in mile and len(reached)/N >= m:
                mile[m] = steps
        del elig[best[0]]
    print(f"{label:<44} max reach {len(reached)}/{N} = {len(reached)/N:>6.1%}  groups {steps}")
    print("      groups needed: " + "  ".join(
        f"{int(m*100)}%={mile.get(m,'--')}" for m in (0.50, 0.75, 0.90, 0.95, 1.00)))
    for t, g, r in picks[:show]:
        print(f"         {t:<28} +{g:>3} cards -> {r}/{N}")
    return steps

greedy(1.00, "no restriction (near-stopwords allowed)", show=5)
print()
greedy(0.20, "anchors in <=20% of cards")
print()
greedy(0.10, "anchors in <=10% of cards")
print()
greedy(0.05, "anchors in <=5% of cards (concept-like)")

print()
print("=" * 76)
print("WHAT THIS CHANGES")
print("=" * 76)
print("R05 said the alias route could not move the bound and per-card Arabic text")
print("was the only option. Both halves were wrong:")
print("  * 5 new groups reach 100% -- but the anchors that do it are 'before',")
print("    'only', 'exact', 'every', 'source'. Near-stopwords. That raises the")
print("    RECALL CEILING and destroys precision: almost any Arabic query would")
print("    return a large undifferentiated block.")
print("  * restricting anchors to concept-like terms (<=5% of cards) still")
print("    reaches 100%, at 23 hand-made groups.")
print("So the real choice is not aliases versus per-card Arabic text. It is WHICH")
print("ANCHORS, and ~23 concept groups is far cheaper than adding Arabic text to")
print("117 cards. R05's recommendation is reversed.")
print()
print("And the bound R05 reported is a RECALL CEILING, not retrieval quality.")
print("Coverage, relevance, ranking, abstention and maintenance cost have to be")
print("measured separately, as ARGO said in the same message.")
sys.exit(0)
