"""Find cards by code.

  python3 -I tools/find_by_code.py '#crash-recovery'           cards with that code
  python3 -I tools/find_by_code.py '#merge-gate' '#ci-exit-status'   cards with ALL the codes
  python3 -I tools/find_by_code.py --list                       every code, its meaning, its count
  add --evidence to display original limits and review byte-binding status
  add --full to print failure and correction whole (default cuts at 300 chars and SAYS so)

Prints each card's id, title, the failure and the correction: what went wrong and how it was
fixed, not the story around it.
"""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from card_codes import load, ROOT  # noqa: E402


CUT = 300


def show(text, full):
    if full or len(text) <= CUT:
        return text
    return text[:CUT] + f" … [cut {len(text) - CUT} more chars; --full or open cards/<id>.json]"


def main(argv):
    full = "--full" in argv
    with_evidence = "--evidence" in argv
    argv = [a for a in argv if a not in ("--full", "--evidence")]
    vocab, cards = load()
    if not argv or argv == ["--list"]:
        for c, m in sorted(vocab.items()):
            print(f"{c:28s} {sum(c in cs for cs in cards.values()):3d}  {m}")
        return 0
    want = [a if a.startswith("#") else "#" + a for a in argv]
    bad = [w for w in want if w not in vocab]
    if bad:
        print("unknown code(s):", " ".join(bad), "- see: python3 -I tools/find_by_code.py --list")
        return 2
    byid = {}
    for p in (ROOT / "cards").glob("*.json"):
        d = json.loads(p.read_text(encoding="utf-8"))
        byid[d["id"]] = d
    hits = sorted(cid for cid, cs in cards.items() if all(w in cs for w in want))
    for cid in hits:
        d = byid[cid]
        print(f"== {cid}  [{' '.join(cards[cid])}]\n   {d['title']}\n   failure:    {show(d['failure'], full)}\n   correction: {show(d['correction'], full)}\n")
        if with_evidence:
            from review_evidence import evidence
            try:
                for line in evidence(ROOT, cid):
                    print("   " + line)
            except (OSError, ValueError, TypeError, KeyError):
                print("   evidence: INVALID_CARD; no validation inferred")
                return 2
    print(f"{len(hits)} card(s)")
    return 0 if hits else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
