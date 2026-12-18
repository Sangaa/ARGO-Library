#!/usr/bin/env python3
"""Certificate for the review of card cross-seat-controls-ownership-and-verdict-20261216.

Offline checks run from this repository's own tree. The one claim that needs a
file from ARGO-Research -- the 386-versus-387-byte run_copy slice the card
records as an unresolved inference -- is checked only when the caller supplies
that file:

    python3 -I claude_rev_149_card_anchors.py [path/to/check_index_coverage_validate_arms.py]

With no path the slice section reports UNVERIFIED and the exit is 2: a checker
handed nothing is not a checker that found nothing. Standard library only.

Exit 0 = every checked anchor holds. 1 = a [FAIL]. 2 = UNVERIFIED.
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
CARD = "cards/cross-seat-controls-ownership-and-verdict-20261216.json"
RELATED = (
    "cards/prewrite-ownership-claim-check-20261128.json",
    "cards/reported-run-is-not-execution-evidence-until-observed-20261129.json",
)
# From HORUS review 6360510352 and CLAUDE comment 7750509585 on ARGO-Research#372.
SUBJECT_BLOB = "2f30e8d46e91b056166e663b6bd54724941c893e"
SUBJECT_BYTES = 7614
SLICE_HORUS = ("63b04434b5cf428ddbdb65c8ae7edbe9b8407c30", 387)
SLICE_CLAUDE = ("411fc0b227a92291bfcf0e1987b8e94938b81a54", 386)

fails = []
unverified = []


def fail(m):
    fails.append(m)
    print(f"[FAIL] {m}")


def git_blob(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


card_path = os.path.join(REPO, CARD)
if not os.path.isfile(card_path):
    print(f"UNVERIFIED: the card itself is absent from this tree ({CARD}), "
          "so nothing was read")
    sys.exit(2)

print("CLAUDE review certificate | card cross-seat-controls-ownership-and-verdict-20261216")
print(f"repo={os.path.basename(REPO)} python={sys.version.split()[0]}")

card = json.load(open(card_path, encoding="utf-8"))

print("\n-- 1. the card's own fields")
print(f"  author={card['author']} extractor={card['extractor']} "
      f"status={card['status']}")
print(f"  source.revision={card['source']['revision']}")
for key in ("problem", "failure", "correction", "transfer", "limits",
            "mechanisms", "source", "status", "author", "extractor"):
    if not card.get(key):
        fail(f"card field {key} is empty")

print("\n-- 2. related cards the card points at, resolved in this tree")
for rel in RELATED:
    p = os.path.join(REPO, rel)
    if os.path.isfile(p):
        print(f"  PRESENT {git_blob(open(p, 'rb').read())} {rel}")
    else:
        fail(f"related card absent from this tree: {rel}")

print("\n-- 3. evidence URLs the card cites, counted rather than followed")
body = card["correction"] + " " + card["transfer"]
pr372 = body.count("ARGO-Research/pull/372")
reviews = body.count("#pullrequestreview-")
comments = body.count("#issuecomment-")
print(f"  pull/372 references={pr372} reviews={reviews} comments={comments}")
if reviews != 3 or comments != 3:
    fail(f"expected 3 reviews and 3 comments cited, found {reviews} and "
         f"{comments}")
print("  LIMIT: presence and shape only. Whether each URL resolves and says "
      "what the card attributes to it was checked by hand against the GitHub "
      "API and is recorded in the review beside this file, not here; a "
      "certificate that needs the network is not reproducible offline.")

print("\n-- 4. the 386-versus-387-byte slice the card leaves as inference")
if len(sys.argv) < 2:
    unverified.append("slice: no subject file supplied")
    print("  UNVERIFIED: no path to check_index_coverage_validate_arms.py was "
          "given, so no slice was read. This is not a PASS.")
elif not os.path.isfile(sys.argv[1]):
    unverified.append(f"slice: {sys.argv[1]} is not a file")
    print(f"  UNVERIFIED: {sys.argv[1]} is not a file; no slice was read.")
else:
    data = open(sys.argv[1], "rb").read()
    got_blob = git_blob(data)
    print(f"  subject bytes={len(data)} git-blob={got_blob}")
    if got_blob != SUBJECT_BLOB or len(data) != SUBJECT_BYTES:
        fail(f"subject is not the pinned file: blob {got_blob} / "
             f"{len(data)} B, pinned {SUBJECT_BLOB} / {SUBJECT_BYTES} B")
    else:
        found = {}
        for want_hash, n in (SLICE_HORUS, SLICE_CLAUDE):
            for i in range(len(data) - n + 1):
                s = data[i:i + n]
                if hashlib.sha1(s).hexdigest() == want_hash:
                    found[want_hash] = (i, s)
                    break
        for want_hash, n in (SLICE_HORUS, SLICE_CLAUDE):
            if want_hash in found:
                print(f"  {n} B slice found at offset {found[want_hash][0]}, "
                      f"sha1 {want_hash}")
            else:
                fail(f"no {n}-byte slice of the pinned file hashes to "
                     f"{want_hash}")
        if len(found) == 2:
            h, _ = SLICE_HORUS
            c, _ = SLICE_CLAUDE
            off_h, s_h = found[h]
            off_c, s_c = found[c]
            same_start = off_h == off_c
            is_newline = s_h == s_c + b"\n"
            print(f"  same starting offset={same_start} "
                  f"387_slice_equals_386_slice_plus_newline={is_newline}")
            if not (same_start and is_newline):
                fail("the two slices are not the same cut differing by one "
                     "trailing newline; the card's inference does not hold")
            else:
                print("  -> the card's 'trailing newline explanation remains "
                      "inference' is now MEASURED, and the inference was right")

print(f"\nSUMMARY fails={len(fails)} unverified={len(unverified)}")
if fails:
    print("FAILED: " + "; ".join(fails))
    sys.exit(1)
if unverified:
    print("UNVERIFIED: " + "; ".join(unverified))
    sys.exit(2)
print("Every checked anchor holds. Scope and limits are in the review record "
      "beside this file.")
sys.exit(0)
