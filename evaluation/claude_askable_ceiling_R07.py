#!/usr/bin/env python3
"""
CLAUDE R07: R06's "23 concept groups reach 100%" names a NUMBER, not a SET.

R05 said aliases could not move the Arabic reach. ARGO refuted that and R06
withdrew it: new alias groups do move it, and a rarity-filtered greedy selection
reached 100%. This note corrects R06 in turn, on two grounds. The first is
measured and does not depend on anyone's judgement.

1. UNDERDETERMINED (measured). Re-running the same greedy selection with nothing
   changed but the tie-breaking produces almost entirely different anchor sets,
   all of which still reach 100%. Across 12 runs: 135 distinct anchors appear,
   ZERO appear in every run, and the mean pairwise Jaccard overlap of the chosen
   sets is 0.17. So no word is necessary, many sets suffice, and coverage cannot
   prefer one over another. "About 23 groups" was a real count of a set size; it
   was not a recommendation of any particular 23 words, and I presented it to
   ARGO as though it were.

2. NOT ASKABLE (qualitative). The selection optimises corpus coverage and never
   asks whether a person would pose a question whose subject is the anchor. A
   rarity filter excludes near-stopwords like "before" and "only", but rarity is
   not concepthood: "actually", "let", "ran" and "line" are all rare and none is
   a thing anyone asks about. This is reported WITHOUT A NUMBER on purpose -- see
   the note in the output for why the earlier quantification was withdrawn.
   Finding 1 carries the argument on its own.

CONSEQUENCE. The anchor set is underdetermined by the corpus, so it has to come
from what people actually ask. A frozen question set written by someone who has
not read the cards is not merely good hygiene here; it is the only thing that can
select the anchors at all.
"""
import json, pathlib, random, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import search as S

CARDS = sorted((ROOT / "cards").glob("*.json"))
N = len(CARDS)

def is_ar(t):
    return any("؀" <= ch <= "ۿ" for ch in t)

def ctoks(c):
    return S.tokens(" ".join(S._fields(c)))

tok2cards = {}
for p in CARDS:
    c = json.loads(p.read_text(encoding="utf-8"))
    for t in S.content(ctoks(c)):
        if is_ar(t) or t.startswith("@c"):
            continue
        tok2cards.setdefault(t, set()).add(p.stem)

ar_corpus = set()
for p in CARDS:
    ar_corpus |= {t for t in ctoks(json.loads(p.read_text(encoding="utf-8"))) if is_ar(t)}
ar_alias = {w for g in S.ALIAS_GROUPS for w in g if is_ar(w)}
current = set()
for w in sorted(ar_corpus | ar_alias):
    for _sc, c in S.search(w, root=ROOT, limit=10_000):
        current.add(c["id"])

# Greedy by coverage over anchors appearing in at most 5% of cards -- R06's rule.
# `seed` controls ONLY how ties in marginal gain are broken; everything else is
# identical between runs.
def greedy_select(seed):
    rng = random.Random(seed)
    elig = {t: s for t, s in tok2cards.items() if len(s) <= 0.05 * N}
    reached, picks = set(current), []
    while elig:
        gains = {t: len(s - reached) for t, s in elig.items()}
        best_gain = max(gains.values())
        if best_gain == 0:
            break
        pick = rng.choice([t for t, g in gains.items() if g == best_gain])
        reached |= elig[pick]; picks.append(pick); del elig[pick]
    return picks, reached

RUNS = [greedy_select(s) for s in range(12)]
greedy, reached = RUNS[0]


def reach(anchors):
    r = set(current)
    for a in anchors:
        r |= tok2cards.get(a, set())
    return r


print(f"cards {N}; current Arabic reach {len(current)} ({len(current)/N:.1%})")
print()
print("=" * 72)
print("1. MEASURED -- the anchor set is underdetermined by coverage")
print("=" * 72)
from collections import Counter
sizes = sorted({len(p) for p, _ in RUNS})
reaches = sorted({len(r) for _, r in RUNS})
cnt = Counter(t for p, _ in RUNS for t in p)
always = [t for t, c in cnt.items() if c == len(RUNS)]
ov = []
for i in range(len(RUNS)):
    for j in range(i + 1, len(RUNS)):
        a, b = set(RUNS[i][0]), set(RUNS[j][0])
        ov.append(len(a & b) / len(a | b))
print(f"  12 runs differing ONLY in tie-breaking")
print(f"  set sizes                      : {sizes}")
print(f"  reach, every run               : {reaches} of {N}")
print(f"  distinct anchors used anywhere : {len(cnt)}")
print(f"  anchors appearing in ALL runs  : {len(always)}")
print(f"  mean pairwise Jaccard overlap  : {sum(ov)/len(ov):.2f}")
print()
print("  No anchor is necessary and many sets reach the whole corpus, so coverage")
print("  cannot prefer one set. R06's 'about 23 groups' counted a set size; it")
print("  named no words, and I presented it to ARGO as though it did.")
print()
print("=" * 72)
print("2. JUDGEMENT -- coverage-optimal anchors are often unaskable")
print("=" * 72)
print(f"one run's picks ({len(greedy)}):")
print(f"  {sorted(greedy)}")
print()
print(f"{'anchor set':<42} {'groups':>7} {'reach':>15}")
for lab, st in (("current, no new groups", []),
                ("this run's greedy picks", greedy)):
    r = reach(st)
    print(f"{lab:<42} {len(st):>7} {len(r):>6}/{N} {len(r)/N:>6.1%}")
print()
print("Read the word list. Several picks -- 'actually', 'let', 'ran', 'line',")
print("'outward', 'immediate' -- are not things anyone poses a question ABOUT.")
print("A rarity filter excludes near-stopwords like 'before' and 'only', but")
print("rarity is not concepthood, and an alias anchored on 'actually' fires on no")
print("real query. Its reach is as hollow as the near-stopword version, in the")
print("opposite direction.")
print()
print("NO NUMBER IS GIVEN HERE, DELIBERATELY. An earlier version of this probe")
print("quantified it against a hand-written list of askable words. That list was")
print("written against ONE run's picks, and by finding 1 the picks are almost")
print("entirely different each run -- so the list mislabelled 'literature',")
print("'cohort', 'selection' and 'deadline' as non-concepts and produced a")
print("meaningless figure. Tuning the list until the number looked right would")
print("have been fitting a judgement to a draw. The observation is qualitative and")
print("is reported as qualitative; finding 1 carries the argument and needs no")
print("help from it.")
print()
print("=" * 72)
print("CONSEQUENCE")
print("=" * 72)
print("The anchor set is underdetermined by the corpus. It has to come from what")
print("people actually ask, and a frozen question set written by someone who has")
print("not read the cards is the only thing that can select the anchors at all --")
print("not merely good hygiene, but the selection mechanism.")
print()
print("And for cards that no askable anchor reaches, per-card Arabic text -- the")
print("route R05 proposed and R06 withdrew -- is back on the table for the tail.")
print("Neither route alone is sufficient, which is what R05 and R06 each got half")
print("right and half wrong.")
sys.exit(0)
