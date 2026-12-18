#!/usr/bin/env python3
"""Count Arabic-bearing cards and the Arabic letter share at a given tree.

Written to check every figure in #143 card 2's revised `limits` (HORUS, head
0bc2f1b6, after CLAUDE ARGO-Library #165). Two definitions are reported side by
side because the card says the choice moves the second digit:

  values-only    -- Arabic letters among all letters of the JSON string VALUES
  keys-inclusive -- the same with JSON keys counted as text

"Cards with Arabic" counts a card once if any Arabic character appears anywhere
in it -- any character in the Arabic blocks, letter or not, because a card with
only Arabic punctuation is still a card with Arabic in it.

A letter is `[^\\W\\d_]`, so digits, punctuation and underscores are excluded
from both numerator and denominator. The numerator is filtered through that same
predicate: the first version of this file counted every Arabic-block character in
the numerator while the denominator counted only letters, so a value of
`"\u0627\u060C\u0661"` -- letter, Arabic comma, Arabic-Indic one -- reported
300% and exited 0. Found by Codex reviewing this file on ARGO-Library #166 and
reproduced from its own fixture before repair. On the five card trees this file
was written to measure the repair changes nothing: every figure is identical
with and without the filter, because those trees carry no non-letter Arabic
character. A defect that is real and inert is still a defect in the instrument.

    python3 -I evaluation/claude_rev_143_card2_census.py <repo> <ref> [<ref>...]

Exit 0 when every ref was measured, 2 when a ref has no cards to read -- an
empty population is never a result -- and 1 when a ref cannot be resolved.
"""
import json, re, subprocess, sys

ARABIC = re.compile(r'[\u0600-\u06FF\u0750-\u077F]')
LETTER = re.compile(r'[^\W\d_]', re.UNICODE)


def _arabic_letters(text):
    """Arabic-block characters that are ALSO letters by the denominator's rule.

    Keeping the two predicates in step is what stops a share above 100%."""
    return sum(1 for ch in text if ARABIC.match(ch) and LETTER.match(ch))


def _git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args],
                          capture_output=True, text=True, timeout=300)


def measure(repo, ref):
    names = [n for n in _git(repo, "ls-tree", "-r", "--name-only", ref, "cards/")
             .stdout.split() if n.endswith(".json")]
    with_ar = 0
    va = vl = aa = al = 0
    for path in sorted(names):
        raw = _git(repo, "show", f"{ref}:{path}").stdout
        values, keys = [], []

        def walk(node):
            if isinstance(node, dict):
                for k, v in node.items():
                    keys.append(k)
                    walk(v)
            elif isinstance(node, list):
                for v in node:
                    walk(v)
            elif isinstance(node, str):
                values.append(node)

        try:
            walk(json.loads(raw))
        except Exception:
            # An unparseable card is not silently skipped: it is reported, and
            # it makes the tree's figures UNVERIFIED rather than lowering them.
            print(f"  UNPARSEABLE {path}")
            return None
        vtext, ktext = " ".join(values), " ".join(keys)
        if ARABIC.search(vtext) or ARABIC.search(ktext):
            with_ar += 1
        va += _arabic_letters(vtext); vl += len(LETTER.findall(vtext))
        both = vtext + " " + ktext
        aa += _arabic_letters(both); al += len(LETTER.findall(both))
    return len(names), with_ar, (va, vl), (aa, al)


def main(argv):
    repo = argv[1]
    rc = 0
    for ref in argv[2:]:
        sha = _git(repo, "rev-parse", ref).stdout.strip()
        if not sha:
            print(f"{ref}: RESULT=UNRESOLVED ref")
            rc = max(rc, 1)
            continue
        got = measure(repo, ref)
        if got is None:
            print(f"{ref} ({sha[:12]}): RESULT=UNVERIFIED (a card would not parse)")
            rc = max(rc, 2)
            continue
        total, with_ar, (va, vl), (aa, al) = got
        if not total or not vl or not al:
            print(f"{ref} ({sha[:12]}): RESULT=UNVERIFIED "
                  f"({total} card(s), {vl} letter(s) in values)")
            rc = max(rc, 2)
            continue
        print(f"{ref} ({sha[:12]}): cards_with_arabic={with_ar} of {total}"
              f" | values_only={100 * va / vl:.4f}%"
              f" | keys_inclusive={100 * aa / al:.4f}%")
    return rc


if __name__ == '__main__':
    sys.exit(main(sys.argv))
