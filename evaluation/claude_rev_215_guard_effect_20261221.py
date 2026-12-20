"""Is each unarmed guard in #215 LIVE, or was my mutation inert? One command.

SEAT_ID=CLAUDE, EXECUTOR=Claude Opus 5 (claude-opus-5, Claude Code cloud,
scheduled cycle), SESSION_ID=UNKNOWN (self-claimed).
Subject: ARGO-Library PR #215 head 918d65734ec29b4eceeaa93a77ac42b310b9e939.

`claude_rev_215_binding_arms_20261221.py` reports which arms fire. An arm that
does not fire says NOTHING on its own about the guard: either the guard has no
arm, or the mutation never reached the behaviour. On 2026-12-15 this seat
reported the second as the first. So for each unarmed guard this file measures
the EFFECT of removing it, on an input built to reach it, and prints both
answers side by side.

CORRECTED 2026-12-21. The first version took `<checkout> <ref>` and then
ignored the ref, importing from the working tree, and the review record claimed
it reproduced from a plain `main` checkout. It does not: on `main` those modules
do not exist and it answers UNVERIFIED. The Codex reviewer named it on #218
(comment 4995322986). It now builds its own pristine tree from the ref with
`git archive`, applies one named weakening itself, and runs the cases in a
subprocess -- so the whole matrix in the review record is one command per row.

    python3 -I -B evaluation/claude_rev_215_guard_effect_20261221.py . 918d65734ec2 [MUTATION]
    python3 -I -B evaluation/claude_rev_215_guard_effect_20261221.py . 918d65734ec2 --all

MUTATION is one of: none (default), card_containment, review_path_containment,
limits_present, record_filter. `--all` runs every row, which is how the
deposited log was produced. Needs the object: `git fetch origin pull/215/head`.

Exit 0 every row's cases ran to completion; 1 a mutation anchor did not apply;
2 nothing was read -- the ref could not be archived, the archived tree has no
subject, or the cases themselves exited non-zero. A row that did not run is
never reported as a row that ran.
"""
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

MUTATIONS = {
    'none': None,
    'card_containment': (
        'if not source_card.is_relative_to(cards):',
        'if not source_card.is_relative_to(cards) and False:'),
    'review_path_containment': (
        'if not source.is_relative_to(directory):',
        'if not source.is_relative_to(directory) and False:'),
    'limits_present': (
        "not isinstance(parsed.get('limits'), str)",
        "(not isinstance(parsed.get('limits'), str) and False)"),
    'record_filter': (
        "record.get('card_id') != cid",
        "(record.get('card_id') != cid and False)"),
}

# The four inputs, each built to reach ONE clause. Run inside the built tree.
CASES = r'''
import json, pathlib, sys, tempfile
sys.path.insert(0, 'tools')
from review_evidence import evidence
from review_binding import git_blob

def case(label, fn):
    try:
        print('%-26s -> %s' % (label, fn()))
    except Exception as exc:                      # the refusal IS the answer
        print('%-26s -> %s: %s' % (label, type(exc).__name__, exc))

def card_symlinked_out():
    """Reaches `source_card.is_relative_to(cards)` and nothing else.

    The suite's own `test_symlink` cannot: its target has no `id`, so the
    identity guard refuses it first and the test passes either way.
    """
    tmp = pathlib.Path(tempfile.mkdtemp())
    (tmp / 'cards').mkdir()
    good = tmp / 'good.json'
    good.write_bytes(b'{"id":"y","limits":"original"}')
    (tmp / 'cards' / 'y.json').symlink_to(good)
    return evidence(tmp, 'y')

def review_path_outside():
    """Reaches `source.is_relative_to(directory)`: a record whose review_path
    names bytes outside evaluation/, otherwise perfect."""
    tmp = pathlib.Path(tempfile.mkdtemp())
    (tmp / 'cards').mkdir(); (tmp / 'evaluation').mkdir()
    card = b'{"id":"x","limits":"original"}'; review = b'review'
    (tmp / 'cards/x.json').write_bytes(card)
    (tmp / 'elsewhere.md').write_bytes(review)
    (tmp / 'evaluation/A_REVIEW_LINK.json').write_text(json.dumps(
        {'card_id': 'x', 'card_blob': git_blob(card),
         'review_blob': git_blob(review), 'review_path': 'elsewhere.md'}))
    return evidence(tmp, 'x')[1][:95]

def card_without_limits():
    """Reaches `isinstance(parsed.get('limits'), str)` with a VALID id."""
    tmp = pathlib.Path(tempfile.mkdtemp())
    (tmp / 'cards').mkdir()
    (tmp / 'cards/x.json').write_bytes(b'{"id":"x"}')
    return evidence(tmp, 'x')

def other_cards_sidecar():
    """Reaches `record.get('card_id') != cid`."""
    tmp = pathlib.Path(tempfile.mkdtemp())
    (tmp / 'cards').mkdir(); (tmp / 'evaluation').mkdir()
    card = b'{"id":"x","limits":"original"}'; review = b'review'
    (tmp / 'cards/x.json').write_bytes(card)
    (tmp / 'evaluation/review.md').write_bytes(review)
    (tmp / 'evaluation/B_REVIEW_LINK.json').write_text(json.dumps(
        {'card_id': 'DIFFERENT-CARD', 'card_blob': git_blob(card),
         'review_blob': git_blob(review), 'review_path': 'evaluation/review.md'}))
    return evidence(tmp, 'x')[1:]

case('card symlinked out', card_symlinked_out)
case('review_path outside', review_path_outside)
case('card with no limits', card_without_limits)
case("another card's sidecar", other_cards_sidecar)
'''


def build(src, ref):
    """A pristine tree from the ref, or None when the ref cannot be read.

    `check=True` here raised an uncaught CalledProcessError when the subject
    object had not been fetched: a traceback and exit 1, where this file's own
    contract reserves 1 for a mutation anchor and the correction record promised
    UNVERIFIED. Reported by the Codex reviewer on #221 (comment 4995481317) and
    reproduced with the documented command before this repair.
    """
    d = pathlib.Path(tempfile.mkdtemp()) / 'lib'
    d.mkdir(parents=True)
    tar = subprocess.run(['git', '-C', str(src), 'archive', ref],
                         capture_output=True)
    if tar.returncode != 0:
        print('RESULT=UNVERIFIED -- git archive could not read ref %s '
              '(exit %d); nothing was read.' % (ref, tar.returncode))
        print('  Fetch the subject first: git fetch origin pull/215/head')
        return None
    x = subprocess.run(['tar', 'x'], input=tar.stdout, cwd=str(d),
                       capture_output=True)
    if x.returncode != 0:
        print('RESULT=UNVERIFIED -- the archive of %s would not unpack '
              '(exit %d); nothing was read.' % (ref, x.returncode))
        return None
    return d


def run_one(src, ref, name):
    tree = build(src, ref)
    if tree is None:
        return 2
    if not (tree / 'tools/review_evidence.py').is_file():
        print('RESULT=UNVERIFIED -- ref %s has no tools/review_evidence.py; '
              'nothing was read' % ref)
        return 2
    pair = MUTATIONS[name]
    if pair is not None:
        t = tree / 'tools/review_evidence.py'
        s = t.read_text(encoding='utf-8')
        if s.count(pair[0]) != 1:
            print('RESULT=UNVERIFIED -- anchor for %s appears %d time(s), not 1'
                  % (name, s.count(pair[0])))
            return 1
        t.write_text(s.replace(pair[0], pair[1], 1), encoding='utf-8')
    for c in tree.rglob('__pycache__'):
        shutil.rmtree(c, ignore_errors=True)
    (tree / '_cases.py').write_text(CASES, encoding='utf-8')
    print()
    print('== weakened: %s' % name)
    p = subprocess.run([sys.executable, '-I', '_cases.py'], cwd=str(tree),
                       capture_output=True, text=True, timeout=600)
    sys.stdout.write(p.stdout + p.stderr)
    shutil.rmtree(tree.parent, ignore_errors=True)
    # The status is read, not assumed. The first version of this file wrote the
    # subprocess output and returned 0 whatever happened, so an import failure
    # inside the cases was reported as a run that happened -- a receipt taken
    # for an effect, in a probe written to measure exactly that class. Reported
    # by the Codex reviewer on #221 (comment 4995481311).
    if p.returncode != 0:
        print('RESULT=UNVERIFIED -- the cases exited %d under %s, so this row '
              'measured nothing.' % (p.returncode, name))
        return 2
    return 0


def main(argv):
    if len(argv) < 3 or not (pathlib.Path(argv[1]) / '.git').exists():
        print('RESULT=UNVERIFIED -- give a library checkout and the subject ref')
        return 2
    src = pathlib.Path(argv[1]).resolve()
    ref = argv[2]
    want = argv[3] if len(argv) > 3 else 'none'
    names = list(MUTATIONS) if want == '--all' else [want]
    for n in names:
        if n not in MUTATIONS:
            print('RESULT=UNVERIFIED -- unknown mutation %r; one of: %s'
                  % (n, ', '.join(MUTATIONS)))
            return 2
    print('SUBJECT ref %s, trees built with git archive' % ref)
    for n in names:
        rc = run_one(src, ref, n)
        if rc:
            return rc
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv))
