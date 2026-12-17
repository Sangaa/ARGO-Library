#!/usr/bin/env python3
"""Controls for claude_rev_143_card2_census.py: does it count, or does it print?

A census whose figures happen to match the record it checks proves nothing until
the figures are shown to MOVE with the input. Each arm builds a real Git
repository whose correct answer is known by hand, runs the census on it, and
compares. One arm must make it refuse.

    python3 -I evaluation/claude_rev_143_card2_census_validate.py
"""
import json, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CENSUS = os.path.join(HERE, "claude_rev_143_card2_census.py")
OUT = re.compile(r'cards_with_arabic=(\d+) of (\d+) \| values_only=([\d.]+)% \| '
                 r'keys_inclusive=([\d.]+)%')


def build(td, cards, other=()):
    root = os.path.join(td, "repo")
    os.makedirs(os.path.join(root, "cards"))
    for rel in other:
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("x\n")
    for name, body in cards.items():
        path = os.path.join(root, "cards", name)
        with open(path, "w", encoding="utf-8") as fh:
            if isinstance(body, str):
                fh.write(body)
            else:
                json.dump(body, fh, ensure_ascii=False)
    for args in (["init", "-q"], ["config", "user.email", "a@b"],
                 ["config", "user.name", "a"], ["add", "-A"],
                 ["commit", "-qm", "fixture"]):
        subprocess.run(["git", "-C", root] + args, capture_output=True, check=True)
    return root


def census(root):
    p = subprocess.run([sys.executable, "-I", CENSUS, root, "HEAD"],
                       capture_output=True, text=True, timeout=300)
    return p.returncode, p.stdout + p.stderr


def arm(label, root, want_rc, want=None):
    rc, out = census(root)
    ok = rc == want_rc
    note = "rc=%d" % rc
    if want is not None:
        m = OUT.search(out)
        if not m:
            ok = False
            note += " no figures"
        else:
            got = (int(m.group(1)), int(m.group(2)),
                   round(float(m.group(3)), 2), round(float(m.group(4)), 2))
            ok = ok and got == want
            note += " got=%s want=%s" % (got, want)
    print("%-16s %-46s %s" % ("AS PREDICTED" if ok else "NOT AS PREDICTED", label, note))
    return ok


def main():
    results = []
    # Three Latin letters in a value, no Arabic anywhere: 0 of 1, 0.00% both ways.
    with tempfile.TemporaryDirectory() as td:
        root = build(td, {"a.json": {"t": "abc"}})
        results.append(arm("A1 no Arabic anywhere", root, 0, (0, 1, 0.00, 0.00)))
    # One card of two carries Arabic. Values: 3 Arabic of 6 letters = 50%.
    # Keys are single Latin letters, one per card, so keys-inclusive = 3/8 = 37.5%.
    with tempfile.TemporaryDirectory() as td:
        root = build(td, {"a.json": {"t": "abc"}, "b.json": {"t": "محا"}})
        results.append(arm("A2 one of two cards, share halves", root, 0,
                           (1, 2, 50.00, 37.50)))
    # Arabic in the KEY only: the card counts, and only the keys-inclusive share moves.
    with tempfile.TemporaryDirectory() as td:
        root = build(td, {"a.json": {"مفتاح": "abc"}})
        results.append(arm("A3 Arabic in a key only", root, 0, (1, 1, 0.00, 62.50)))
    # A6 is the arm the first version of the census did not have, and the reason
    # it shipped a share above 100%. "ا،١" is letter + Arabic comma + Arabic-Indic
    # one: three Arabic-block characters, one of them a letter. The card counts as
    # carrying Arabic (the broad check), while the share counts the letter only:
    # 1 of 1 letter in the values = 100%, and 1 of 2 with the single-letter key
    # counted = 50%. Before the repair this arm read 300% / 150% and exited 0.
    with tempfile.TemporaryDirectory() as td:
        root = build(td, {"a.json": {"t": "ا،١"}})
        results.append(arm("A6 Arabic non-letters never inflate the share", root, 0,
                           (1, 1, 100.00, 50.00)))

    # MUST REFUSE: no cards at all. An empty population is never a result.
    with tempfile.TemporaryDirectory() as td:
        # A tracked repository that simply holds no card. README.md keeps the
        # commit non-empty; `cards/` is empty, which is the condition under test.
        root = build(td, {}, other=("README.md",))
        results.append(arm("A4 MUST REFUSE: no cards to read", root, 2))
    # MUST REFUSE: a card that will not parse is not silently skipped.
    with tempfile.TemporaryDirectory() as td:
        root = build(td, {"a.json": {"t": "محا"}, "broken.json": "{not json"})
        results.append(arm("A5 MUST REFUSE: an unparseable card", root, 2))
    print()
    print("arms: %d | as predicted: %d | not as predicted: %d"
          % (len(results), sum(results), len(results) - sum(results)))
    if not all(results):
        print("RESULT=NOT_DISCRIMINATING")
        return 1
    print("RESULT=DISCRIMINATING on all %d arms. These show the census responds to "
          "its input and refuses an empty or unreadable one. They are NOT a claim "
          "about any real card tree." % len(results))
    return 0


if __name__ == '__main__':
    sys.exit(main())
