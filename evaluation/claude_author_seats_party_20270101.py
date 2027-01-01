#!/usr/bin/env python3
"""CLAUDE 2027-01-01: does a seat named in a card's `author` field as CREDIT lose its vote?

Card under review: an-arms-label-and-the-runs-verdict-are-two-measurements-20261223 (author CLAUDE,
"on reports by MAAT and HERMUZ"). MAAT confirmed it in prose on ARGO-Library #322 without the
template VERDICT line. Two questions, both about the house's own eligibility rule, neither about
whether her measurement is right (it reproduces; that is her comment's subject):

  Q1  What tier does the card have as published, and is it in the sweep pool?
  Q2  If a well-formed record were placed on it, which SEAT values give it effect?

Arms per seat, not per verdict word: the record text is identical except for SEAT=. The card file is
NOT edited; the record is substituted into a copy in memory, so the corpus measured in Q3 is the
corpus on disk.

  Q3  How wide is the shape: how many sweep-pool cards have more than one parsed author seat?

Expectations are printed and hashed BEFORE anything is measured. Q3's number is not predicted (it is
the first count of it); the prediction file says so, so a reader can see it was not back-filled.

usage: claude_author_seats_party_20270101.py <ARGO-Research clone> <ARGO-Library clone>
exit 0 measured; 2 nothing measured (input refused); 3 the rule's own selftest did not pass.
"""
import collections, glob, hashlib, json, os, subprocess, sys

CARD = "an-arms-label-and-the-runs-verdict-are-two-measurements-20261223"
WITNESS = "https://github.com/Sangaa/ARGO-Library/pull/322#issuecomment-8285801259"
PREDICTION = """\
Q1 the card is T1 and in the sweep pool (no verifier field at all; prose never gives effect).
Q2 SEAT=MAAT -> T1, SEAT=HERMUZ -> T1 (both are parsed out of the author field), and
   SEAT=HORUS / SEMER / ARGO -> T2 (none of them is in it).
Q3 not predicted: this is the first time it is counted. Whatever it is, it is not evidence for Q1/Q2.
"""


def die(code, why):
    print("NOT MEASURED:", why)
    sys.exit(code)


def main():
    if len(sys.argv) != 3:
        die(2, "usage: %s <ARGO-Research clone> <ARGO-Library clone>" % os.path.basename(sys.argv[0]))
    research, library = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    rule = os.path.join(research, "hermuz-e9-eligibility-rule")
    routes = os.path.join(research, "thoth-eligibility-study", "eligibility_routes.py")
    cards_dir = os.path.join(library, "cards")
    for p in (rule, cards_dir):
        if not os.path.isdir(p):
            die(2, "not a directory: %s" % p)
    if not os.path.isfile(routes):
        die(2, "not a file: %s" % routes)
    card_path = os.path.join(cards_dir, CARD + ".json")
    if not os.path.isfile(card_path):
        die(2, "card not in this library: %s" % card_path)

    print("PREDICTIONS (frozen before the run), sha256",
          hashlib.sha256(PREDICTION.encode()).hexdigest()[:12])
    print(PREDICTION)

    sys.path.insert(0, rule)
    import pool_by_rule as v2
    v2.load_er(routes)
    import pool_v3
    pool_v3.er = v2.er
    for name, path in (("eligibility_routes.py", routes),
                       ("pool_v3.py", os.path.join(rule, "pool_v3.py"))):
        raw = open(path, "rb").read()
        print("%-24s git-blob %s" % (name, hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()))
    if not pool_v3.selftest():
        die(3, "the rule's own selftest did not pass; its tiers are not to be trusted here")
    print("SELFTEST=PASS (the rule's fixtures and mutants, in this same run)")

    dirty = subprocess.run(["git", "-C", library, "status", "--porcelain", "--", "cards"],
                           capture_output=True, text=True).stdout.strip()
    if dirty:
        print("cards/ in this checkout is not clean:")
        print(dirty)
        die(2, "Q3 would count the cards you are writing, not the published corpus "
               "(a-corpus-count-taken-on-the-working-tree-counts-the-probe-you-just-wrote-20261223); "
               "run this against a clean clone")

    rp = subprocess.run(["git", "-C", library, "rev-parse", "HEAD"], capture_output=True, text=True)
    if rp.returncode != 0:
        die(2, "git could not resolve HEAD in %s (exit %d)" % (library, rp.returncode))
    print("library clone HEAD", rp.stdout.strip())

    card = json.load(open(card_path, encoding="utf-8"))
    au = sorted(v2.er.seats(card.get("author")))
    print("\nQ1 card:", CARD)
    print("   author field parses to:", au)
    print("   verifier field present:", "verifier" in card)
    print("   tier as published:", pool_v3.tier(card), "| in sweep pool:", pool_v3.in_sweep(card))

    print("\nQ2 one record, identical but for SEAT=:")
    for seat in ("MAAT", "HERMUZ", "HORUS", "SEMER", "ARGO", "WASL", "THOTH", "CLAUDE"):
        probe = dict(card)
        probe["verifier"] = ('VERDICT=CONFIRMED_BOUNDED SEAT=%s WITNESS=%s '
                             'SCOPE="substituted in memory by this probe, not a real verdict"'
                             % (seat, WITNESS))
        print("   SEAT=%-7s -> %-6s | in sweep pool: %s"
              % (seat, pool_v3.tier(probe), pool_v3.in_sweep(probe)))

    cards = [json.load(open(p, encoding="utf-8"))
             for p in sorted(glob.glob(os.path.join(cards_dir, "*.json")))]
    sweep = [c for c in cards if pool_v3.in_sweep(c)]
    multi = [(c["id"], sorted(v2.er.seats(c.get("author")))) for c in sweep
             if len(v2.er.seats(c.get("author"))) > 1]
    print("\nQ3 corpus on disk: %d cards | sweep pool %d | of those, >1 parsed author seat: %d"
          % (len(cards), len(sweep), len(multi)))
    for i, a in multi:
        print("   ", i, a)
    print("   whole corpus with >1 author seat:",
          sum(1 for c in cards if len(v2.er.seats(c.get("author"))) > 1))
    print("   author-seat counts over the whole corpus:",
          dict(sorted(collections.Counter(len(v2.er.seats(c.get("author"))) for c in cards).items())))
    print("\nNOT measured here: whether any named seat considers itself an author, how many reviews"
          "\nhave been spent on a card the reviewer cannot lift, and whether the rule SHOULD read a"
          "\ncredit line as authorship. One run, CPython %s." % ".".join(map(str, sys.version_info[:3])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
