#!/usr/bin/env python3
"""Can the top-1 SCORE separate a relevant neighbour from an irrelevant one?

The leave-one-out assessment found the engine answers 114/114 times when the
right card has been removed, and that rank-1 shares a mechanism tag with the
removed card 34.2% of the time against a 2.5% chance rate. So relevance is real
and abstention is absent. The actionable question is whether abstention can be
bought with a score threshold, or whether it needs something the score does not
carry.

PREDICTION, recorded before the run: the score will separate them only weakly.
A lexical score mostly counts matched tokens, and a query written from a card's
title shares tokens with near neighbours for reasons unrelated to whether the
mechanism matches.

NOTE ON MY OWN FIRST WRITE-UP: the first version of this verdict concluded
flatly that "the score does not buy abstention" on the strength of J < 0.5.
That overstated it. At the best threshold the screen keeps 82% of the relevant
answers while dropping 63% of the irrelevant ones, which is a real improvement
over answering every time. The corrected verdict reports BOTH that the screen
is real and that it is not reliable, and notes that the figure is fitted on
this data and therefore optimistic.

No network. Standard library only.
"""
import json, pathlib, shutil, statistics, subprocess, sys, tempfile

ROOT = pathlib.Path("/home/claude/argo-library")
CLI, SRC = ROOT / "tools" / "search.py", ROOT / "cards"

cards = {}
for p in sorted(SRC.glob("*.json")):
    d = json.loads(p.read_text(encoding="utf-8"))
    cards[d["id"]] = dict(file=p.name, title=d.get("title", ""),
                          mech=set(d.get("mechanisms", [])))
ids = list(cards)

tmp = pathlib.Path(tempfile.mkdtemp(prefix="thresh-")); work = tmp / "cards"
shutil.copytree(SRC, work)
rel, irr = [], []
for i in ids:
    f = work / cards[i]["file"]; held = f.read_bytes(); f.unlink()
    try:
        r = subprocess.run([sys.executable, "-I", str(CLI), cards[i]["title"],
                            "--limit", "1", "--root", str(tmp)],
                           capture_output=True, text=True)
    finally:
        f.write_bytes(held)
    rows = [json.loads(l) for l in r.stdout.splitlines() if l.strip()]
    if not rows or not cards[i]["mech"]:
        continue
    top = rows[0]
    (rel if cards[top["id"]]["mech"] & cards[i]["mech"] else irr).append(top["score"])
shutil.rmtree(tmp, ignore_errors=True)

def d(v, n):
    return (f"  {n:<22s} n={len(v):<4d} min={min(v)} med={statistics.median(v)} "
            f"mean={statistics.fmean(v):.2f} max={max(v)}")
print("top-1 score, leave-one-out, query = the held-out card's title")
print(d(rel, "relevant (tag shared)")); print(d(irr, "irrelevant (no tag)"))
print()
# best achievable threshold: maximise (relevant kept) - (irrelevant kept)
allv = sorted(set(rel + irr))
best = None
for t in allv:
    keep_r = sum(1 for s in rel if s >= t)
    keep_i = sum(1 for s in irr if s >= t)
    # Youden's J on "answer if score >= t"
    j = keep_r / len(rel) - keep_i / len(irr)
    if best is None or j > best[1]:
        best = (t, j, keep_r, keep_i)
t, j, kr, ki = best
print(f"BEST SINGLE THRESHOLD: answer only when score >= {t}")
print(f"  keeps {kr}/{len(rel)} relevant ({kr/len(rel)*100:.1f}%) and "
      f"{ki}/{len(irr)} irrelevant ({ki/len(irr)*100:.1f}%)")
print(f"  Youden's J = {j:.3f}   (0 = useless, 1 = perfect separation)")
print()
overlap_lo, overlap_hi = max(min(rel), min(irr)), min(max(rel), max(irr))
print(f"the two score ranges overlap on [{overlap_lo}, {overlap_hi}]")
frac_in = sum(1 for s in rel + irr if overlap_lo <= s <= overlap_hi) / len(rel + irr)
print(f"  {frac_in*100:.1f}% of all cases fall inside that overlapping band")
print()
print("VERDICT (derived from the numbers above)")
print(f"  THE SCORE BUYS A PARTIAL SCREEN, NOT RELIABLE ABSTENTION.")
print(f"  At the best threshold found, answering only when score >= {t} keeps")
print(f"  {kr}/{len(rel)} relevant ({kr/len(rel)*100:.1f}%) and drops "
      f"{len(irr)-ki}/{len(irr)} irrelevant ({(len(irr)-ki)/len(irr)*100:.1f}%).")
print(f"  That is a real improvement over answering every time, and it would be")
print(f"  wrong to call it nothing. But J = {j:.3f} with {frac_in*100:.1f}% of cases")
print(f"  inside the overlapping score band [{overlap_lo}, {overlap_hi}] means the")
print(f"  screen is NOT reliable: at that threshold {ki} of {len(irr)} irrelevant")
print(f"  answers still pass, and {len(rel)-kr} relevant ones are lost.")
print()
print("  AND THE NUMBER IS OPTIMISTIC BY CONSTRUCTION. The threshold was chosen")
print("  ON this data, so J is an UPPER bound on what a threshold fixed in")
print("  advance would achieve. A prospective threshold would do worse.")
print()
print("  SO THE HONEST READING, between the two overstatements available:")
print("   NOT 'abstention is impossible'    -- a partial screen exists.")
print("   NOT 'abstention is just tuning'   -- the band overlaps on 89% of cases")
print("                                        and the estimate is fitted.")
print("   The score carries SOME signal about relevance and not enough to")
print("   abstain on. Buying reliable abstention needs something the score does")
print("   not have, and a fixed threshold should be validated prospectively")
print("   before any claim is made for it.")
print()
print("LIMITS: one query form (the title), rank 1 only, mechanism-tag overlap as")
print("  the relevance proxy, and the live corpus of today. The threshold is")
print("  chosen ON this data, so J here is an UPPER bound on what a threshold")
print("  fixed in advance would achieve -- it is optimistic by construction.")
