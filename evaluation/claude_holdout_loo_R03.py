#!/usr/bin/env python3
"""Held-out retrieval assessment on the LIVE card corpus, by leave-one-out.

WHY LEAVE-ONE-OUT. A card published on 2026-11-27 recorded a defect in how this
library was being measured: any query built from a card's own text is matched
verbatim by that card, so recall@1 came out 26/26 with the retrieval layers both
OFF and ON. A measurement that cannot fail cannot inform. The existing suite
answers this by using a FROZEN FIXTURE corpus with hand-written queries, which is
right for regression but says nothing about the live corpus.

Leave-one-out removes the artifact STRUCTURALLY rather than by discipline: the
target card is deleted from the corpus before its own query runs, so a verbatim
self-match is impossible. What is then measured is the question a reader actually
faces -- when the right card is ABSENT, what does the library return, and does it
abstain or does it answer anyway?

OBJECTIVE RELEVANCE PROXY. Whether the returned card is a reasonable neighbour is
judged by SHARED `mechanisms` tags, which are data in the cards, not my opinion.
Every rate is compared against the chance rate computed from the same corpus, so
"above chance" is a measurement and not an impression.

PREDICTIONS, recorded before the run:
  (P1) With the target PRESENT, recall@1 is near-total -- the artifact reproduces
       on the live corpus, not just on the 26 cards where it was first seen.
  (P2) Under leave-one-out the engine will RARELY abstain. A library that always
       answers when the answer is absent is a false-positive machine, and this is
       the number that matters for a reader.
  (P3) Under leave-one-out, mechanism overlap at rank 1 will be ABOVE the chance
       rate -- the corpus has real neighbourhood structure even where it has no
       answer.

No network. Standard library only. Read-only on the corpus except for moving one
card out and back inside a private temporary copy.
"""
import json
import pathlib
import random
import shutil
import statistics
import subprocess
import sys
import tempfile

ROOT = pathlib.Path("/home/claude/argo-library")
CLI = ROOT / "tools" / "search.py"
SRC = ROOT / "cards"

def load():
    out = {}
    for p in sorted(SRC.glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        out[d["id"]] = dict(file=p.name, title=d.get("title", ""),
                            problem=d.get("problem", ""),
                            mech=set(d.get("mechanisms", [])))
    return out

def search(query, root, limit=5):
    p = subprocess.run([sys.executable, "-I", str(CLI), query, "--limit", str(limit),
                        "--root", str(root)], capture_output=True, text=True)
    if p.returncode != 0:
        raise SystemExit(f"CLI failed on {query!r}:\n{p.stderr}")
    return [json.loads(l)["id"] for l in p.stdout.splitlines() if l.strip()]

def main():
    cards = load()
    ids = list(cards)
    n = len(ids)
    print(f"live corpus: {n} cards")
    print(f"relevance proxy: at least one shared `mechanisms` tag (card data)")
    print()

    tmp = pathlib.Path(tempfile.mkdtemp(prefix="holdout-"))
    work = tmp / "cards"
    shutil.copytree(SRC, work)

    # chance baseline: P(a uniformly random OTHER card shares a mechanism)
    chance = []
    for i in ids:
        m = cards[i]["mech"]
        if not m:
            continue
        hits = sum(1 for j in ids if j != i and cards[j]["mech"] & m)
        chance.append(hits / (n - 1))
    chance_rate = statistics.fmean(chance)
    print(f"CHANCE BASELINE: a uniformly random other card shares a mechanism tag")
    print(f"  with the held-out card {chance_rate*100:.1f}% of the time "
          f"(mean over {len(chance)} cards)")
    print()

    results = {}
    for qname, qfn in (("title", lambda c: c["title"]),
                       ("problem", lambda c: c["problem"][:160])):
        # --- contaminated: target present
        present = sum(1 for i in ids
                      if (r := search(qfn(cards[i]), tmp)) and r[0] == i)
        # --- leave-one-out
        empty = 0; overlap = 0; scored = 0; got = 0
        for i in ids:
            f = work / cards[i]["file"]
            held = f.read_bytes()
            f.unlink()
            try:
                rows = search(qfn(cards[i]), tmp)
            finally:
                f.write_bytes(held)
            if not rows:
                empty += 1
                continue
            got += 1
            top = rows[0]
            if cards[i]["mech"]:
                scored += 1
                if cards[top]["mech"] & cards[i]["mech"]:
                    overlap += 1
        results[qname] = dict(present=present, empty=empty, got=got,
                              overlap=overlap, scored=scored)
        print(f"QUERY FORM = card `{qname}`")
        print(f"  target PRESENT   recall@1 = {present}/{n} "
              f"({present/n*100:.1f}%)   <- the artifact")
        print(f"  target REMOVED   returned nothing (abstained) = {empty}/{n} "
              f"({empty/n*100:.1f}%)")
        print(f"                   answered anyway              = {got}/{n} "
              f"({got/n*100:.1f}%)")
        if scored:
            print(f"                   rank-1 shares a mechanism    = "
                  f"{overlap}/{scored} ({overlap/scored*100:.1f}%)   "
                  f"vs chance {chance_rate*100:.1f}%")
        print()

    shutil.rmtree(tmp, ignore_errors=True)

    fails = []
    t = results["title"]
    print("=" * 70)
    print("PREDICTIONS, CHECKED")
    print("=" * 70)
    p1 = t["present"] / len(ids) > 0.9
    print(f"(P1) the artifact reproduces on the live corpus: {p1}  "
          f"({t['present']}/{len(ids)} with the target present)")
    if not p1: fails.append(f"P1 failed: present recall {t['present']}/{len(ids)}")

    p2 = t["empty"] / len(ids) < 0.2
    print(f"(P2) the engine rarely abstains when the answer is absent: {p2}  "
          f"({t['empty']}/{len(ids)} abstained)")
    if not p2:
        print("     PREDICTION REFUTED -- it abstains more often than expected,")
        print("     which is BETTER behaviour than I predicted, not worse.")

    rate = t["overlap"] / t["scored"] if t["scored"] else 0
    p3 = rate > chance_rate
    print(f"(P3) rank-1 relevance beats chance: {p3}  "
          f"({rate*100:.1f}% vs {chance_rate*100:.1f}%)")
    if not p3:
        print("     PREDICTION REFUTED -- the corpus shows no neighbourhood")
        print("     structure above chance under this proxy.")

    print()
    print("=" * 70)
    print("WHAT THIS MEASURES, AND WHAT IT DOES NOT")
    print("=" * 70)
    print("  MEASURES: on the live corpus, how often the engine answers when the")
    print("    right card has been removed, and whether what it returns shares a")
    print("    mechanism tag with the removed card, against the chance rate from")
    print("    the same corpus.")
    print("  DOES NOT MEASURE: whether a returned card is USEFUL to a reader.")
    print("    Shared tags are a proxy chosen because it is in the data; a card")
    print("    can share a tag and still be the wrong answer, and vice versa.")
    print("  DOES NOT MEASURE: performance on queries a reader would actually")
    print("    type. Every query here is derived from the held-out card's own")
    print("    text. Leave-one-out removes the VERBATIM self-match, not the fact")
    print("    that the query was written from the target's vocabulary. A truly")
    print("    independent query set still does not exist, and this does not")
    print("    create one.")
    print("  DOES NOT MEASURE: ranking quality beyond rank 1, or recall anywhere")
    print("    else in the list.")
    print("  EVIDENCE CLASS: MEASURED for every rate above. The chance baseline")
    print("    is MEASURED from the corpus, not assumed.")

    if fails:
        print(f"\nPROBE=FAIL ({len(fails)})")
        for f in fails: print("  -", f)
        return 1
    print("\nPROBE=PASS")
    return 0

if __name__ == "__main__":
    sys.exit(main())
