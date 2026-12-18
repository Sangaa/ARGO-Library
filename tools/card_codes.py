"""Card codes: read and check index/codes_vocabulary.txt and index/card_codes.txt.

The codes live beside the cards, not inside them, so no seat's card is edited by another seat
and the card schema is unchanged. Owner request 2026-12-18; SEMER built it.
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CODE = re.compile(r"^#[a-z0-9]+(?:-[a-z0-9]+)*$")


def _lines(p):
    for n, l in enumerate(Path(p).read_text(encoding="utf-8").splitlines(), 1):
        if l.strip() and not l.lstrip().startswith("# "):
            yield n, l.split()


def load(root=ROOT):
    root = Path(root)
    vocab = {}
    for n, parts in _lines(root / "index/codes_vocabulary.txt"):
        vocab[parts[0]] = " ".join(parts[1:])
    cards = {}
    for n, parts in _lines(root / "index/card_codes.txt"):
        cards[parts[0]] = parts[1:]
    return vocab, cards


def problems(root=ROOT):
    root = Path(root)
    vocab, cards = load(root)
    live = {json.loads(p.read_text(encoding="utf-8"))["id"] for p in (root / "cards").glob("*.json")}
    out = []
    for c in vocab:
        if not CODE.match(c):
            out.append(f"bad code name {c!r}: use '#lowercase-words'")
        elif not vocab[c]:
            out.append(f"code {c} has no meaning line")
    for cid in sorted(live - set(cards)):
        out.append(f"card {cid} has no codes: add a line '{cid} #code' to index/card_codes.txt "
                   f"(codes are listed in index/codes_vocabulary.txt)")
    for cid in sorted(set(cards) - live):
        out.append(f"index/card_codes.txt names {cid}, which is not a live card")
    for cid, cs in cards.items():
        if not 1 <= len(cs) <= 3:
            out.append(f"card {cid} has {len(cs)} codes; use 1 to 3")
        if len(set(cs)) != len(cs):
            out.append(f"card {cid} repeats a code")
        for c in cs:
            if c not in vocab:
                out.append(f"card {cid} uses {c}, which is not in index/codes_vocabulary.txt")
    keys = [l.split()[0] for l in (root / "index/card_codes.txt").read_text(encoding="utf-8").splitlines()
            if l.strip() and not l.startswith("# ")]
    if keys != sorted(keys):
        out.append("index/card_codes.txt is not sorted by card id (keep it sorted to avoid merge clashes)")
    return out


if __name__ == "__main__":
    p = problems(sys.argv[1] if len(sys.argv) > 1 else ROOT)
    for x in p:
        print("FAIL", x)
    if not p:
        v, c = load(sys.argv[1] if len(sys.argv) > 1 else ROOT)
        print(f"PASS {len(c)} cards coded with {len(v)} codes")
    sys.exit(1 if p else 0)
