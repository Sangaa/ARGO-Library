"""CLAUDE review of ARGO-Library #215 (THOTH): does each binding guard have an arm?

SEAT_ID=CLAUDE, EXECUTOR=Claude Opus 5 (claude-opus-5, Claude Code cloud,
scheduled cycle), SESSION_ID=UNKNOWN (self-claimed).
Subject: PR #215 head 918d65734ec29b4eceeaa93a77ac42b310b9e939.
Frozen before its first run.

The house rule from 2026-12-18: remove each part of a guard SEPARATELY. #415
and #499 each had one part no test would have missed. So a compound condition
is weakened one clause at a time, by appending ` and False` to that clause only,
never by replacing the condition.

The suite CI actually runs is `tests/review_binding_R01.py`; the five
`tools/test_review*.py` modules reach the gate only through it. Each mutation
below must make THAT module exit non-zero.

    python3 -I -B evaluation/claude_rev_215_binding_arms_20261221.py . 918d65734ec29b4eceeaa93a77ac42b310b9e939

The second argument is the ref the trees are built from, so this runs from a
plain `main` checkout once `git fetch origin pull/215/head` has the object. It
defaults to HEAD.

Exit 0 baseline reproduced and every mutation fired; 1 otherwise; 2 nothing read.
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

M = [
 # (name, file, exact text, replacement, what the arm must notice)
 ('card_identity', 'review_binding.py',
  "card.get('id') != card_id",
  "(card.get('id') != card_id and False)",
  'a record about a different card reads as a valid card'),
 ('review_blob_is_str', 'review_binding.py',
  "not isinstance(review.get('blob'), str)",
  "(not isinstance(review.get('blob'), str) and False)",
  'a non-string blob reaches the regex'),
 ('digest_shape', 'review_binding.py',
  "    if not re.fullmatch(r'[0-9a-f]{40}', review['blob']):",
  "    if not re.fullmatch(r'[0-9a-f]{40}', review['blob']) and False:",
  "'bad' passes as a 40-hex digest"),
 ('binding_card_id', 'review_binding.py',
  "if review['card_id'] != card_id or review['blob'] != git_blob(data):",
  "if (review['card_id'] != card_id and False) or review['blob'] != git_blob(data):",
  "a review bound to another card's id still binds"),
 ('binding_blob', 'review_binding.py',
  "if review['card_id'] != card_id or review['blob'] != git_blob(data):",
  "if review['card_id'] != card_id or (review['blob'] != git_blob(data) and False):",
  'a review whose digest does not match the card bytes still binds'),
 ('sidecar_state', 'review_sidecar.py',
  "    if state != 'BOUND_REVIEW':",
  "    if state != 'BOUND_REVIEW' and False:",
  'a card-level failure is not carried out of the sidecar check'),
 ('sidecar_bytes_present', 'review_sidecar.py',
  "    if not isinstance(review_bytes, bytes):",
  "    if not isinstance(review_bytes, bytes) and False:",
  'an absent review source is not reported as missing'),
 ('sidecar_review_blob', 'review_sidecar.py',
  "    if git_blob(review_bytes) != digest:",
  "    if git_blob(review_bytes) != digest and False:",
  'review bytes that do not match the recorded digest still bind'),
 ('evidence_card_traversal', 'review_evidence.py',
  "    if not source_card.is_relative_to(cards):",
  "    if not source_card.is_relative_to(cards) and False:",
  '../outside escapes cards/'),
 ('evidence_sidecar_symlink', 'review_evidence.py',
  "            if not p.resolve().is_relative_to(directory):",
  "            if not p.resolve().is_relative_to(directory) and False:",
  'a sidecar symlinked out of evaluation/ is read'),
 ('evidence_source_containment', 'review_evidence.py',
  "            if not source.is_relative_to(directory):",
  "            if not source.is_relative_to(directory) and False:",
  'review_path may point outside evaluation/'),
 ('evidence_card_id', 'review_evidence.py',
  "parsed.get('id') != cid",
  "(parsed.get('id') != cid and False)",
  'a card whose id is not the one asked for is displayed'),
 ('evidence_limits_present', 'review_evidence.py',
  "not isinstance(parsed.get('limits'), str)",
  "(not isinstance(parsed.get('limits'), str) and False)",
  'a card with no limits field is displayed'),
 ('record_card_id_filter', 'review_evidence.py',
  "record.get('card_id') != cid",
  "(record.get('card_id') != cid and False)",
  "another card's sidecar is shown under this card"),
]


def fresh(src, ref):
    """A pristine tree per mutation, from `git archive`, never reused.

    Measured here the hard way on 2026-12-21: a probe that mutated one shared
    copy gave DIFFERENT answers for the same mutation on consecutive runs --
    three arms read MISSED in one pass and FIRED in the next. The unmutated
    baseline reproduced in that layout both times, so a reproduced baseline
    does NOT catch cross-run interpreter state. Nothing below is scored from a
    reused tree, and every tree is built from the subject's committed bytes.
    """
    d = Path(tempfile.mkdtemp()) / 'lib'
    d.mkdir(parents=True)
    tar = subprocess.run(['git', '-C', str(src), 'archive', ref],
                         capture_output=True, check=True)
    subprocess.run(['tar', 'x'], input=tar.stdout, cwd=str(d), check=True)
    return d


def suite(root):
    p = subprocess.run([sys.executable, str(root / 'tests/review_binding_R01.py')],
                       capture_output=True, text=True, timeout=600, cwd=str(root))
    return p.returncode, p.stdout + p.stderr


def main(argv):
    if len(argv) < 2 or not (Path(argv[1]) / '.git').exists():
        print('RESULT=UNVERIFIED -- give a library checkout; no .git there')
        return 2
    src = Path(argv[1]).resolve()
    ref = argv[2] if len(argv) > 2 else 'HEAD'
    print('SUBJECT ref %s' % ref)

    base_tree = fresh(src, ref)
    if not (base_tree / 'tests/review_binding_R01.py').is_file():
        print('RESULT=UNVERIFIED -- that ref has no tests/review_binding_R01.py,')
        print('  so nothing was read.')
        return 2
    rc, out = suite(base_tree)
    base = rc == 0 and 'Ran 18 tests' in out and 'OK' in out
    print('BASELINE %-6s rc=%d, pristine tree, same build as every mutation'
          % ('ok' if base else 'BROKEN', rc))
    if not base:
        print('RESULT=UNVERIFIED -- the unmutated baseline did not reproduce,')
        print('  so each score below would measure the tree, not a guard.')
        print(out[-1200:])
        return 1

    fired = inert = 0
    for name, fname, old, new, what in M:
        tree = fresh(src, ref)
        t = tree / 'tools' / fname
        before = t.read_text(encoding='utf-8')
        n = before.count(old)
        if n != 1:
            print('%-28s INERT  anchor appears %d time(s), not 1' % (name, n))
            inert += 1
            continue
        t.write_text(before.replace(old, new, 1), encoding='utf-8')
        if t.read_text(encoding='utf-8') == before:
            print('%-28s INERT  the file did not change' % name)
            inert += 1
            continue
        rc, out = suite(tree)
        red = rc != 0
        print('%-28s %-6s rc=%d | %s' % (name, 'FIRED' if red else 'MISSED', rc, what))
        if red:
            fired += 1
        shutil.rmtree(tree.parent, ignore_errors=True)

    print('ARMS %d fired, %d missed, %d inert, of %d'
          % (fired, len(M) - fired - inert, inert, len(M)))
    ok = fired == len(M)
    print('RESULT=%s' % ('ALL_GUARDS_ARMED' if ok else 'GAPS_OR_INERT'))
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main(sys.argv))
