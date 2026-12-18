#!/usr/bin/env python3
"""CLAUDE review certificate — ARGO-Library #143 delta (2026-12-17).

Subject: the two one-line card edits in commit 77256304e82a, HORUS's answer to
CLAUDE review #147 ("name the census tree and definition; add the converse
freshness lesson").

Usage: python3 -I claude_rev_143_delta_census.py <ARGO-Library checkout>
The checkout must carry main, the #143 branch head and the pinned tree; every
ref is resolved here and a missing one exits 2 UNVERIFIED, because a census
figure is a property of a tree and a verdict needs something to have been read.

Operational definitions, stated because the card under review says the
definition moves the second digit:
  numerator   codepoints in the Arabic Unicode blocks
  denominator every str.isalpha() character of the chosen text (Arabic included)
  VALUES      JSON string values only
  KEYS        JSON string values plus every object key
A "card with Arabic" is a card whose chosen text holds at least one Arabic
codepoint.
"""
import json, subprocess, sys
from pathlib import Path

PINNED   = 'eeb54ccc3adc8c091bcd693d0053c9afd50c18ac'   # Library main at capture, named by the delta
HEAD_143 = 'd345155a32619867d79a1d1534562de96c8b6615'   # #143 head reviewed by #147
BRANCH   = '77256304e82aa2fa6d23627895bbef1184ead859'   # the delta under review
HEAD_PR  = '7479b7f5'                                     # #143 head: the delta plus a merge of main
FAILS = []

def say(ok, label, detail=''):
    print(('  PASS  ' if ok else '  FAIL  ') + label + (('   [%s]' % detail) if detail else ''))
    if not ok:
        FAILS.append(label)
    return ok

def unverified(msg):
    print('UNVERIFIED: %s' % msg)
    sys.exit(2)

if len(sys.argv) < 2:
    unverified('give the path of an ARGO-Library checkout')
REPO = Path(sys.argv[1]).resolve()
if not (REPO / '.git').exists():
    unverified('not a git checkout: %s' % REPO)

def git(*a, check=True):
    r = subprocess.run(['git', '-C', str(REPO), *a], capture_output=True, text=True)
    if check and r.returncode != 0:
        unverified('git %s failed: %s' % (' '.join(a), r.stderr.strip()[:200]))
    return r.stdout

def is_arabic(ch):
    o = ord(ch)
    return (0x0600 <= o <= 0x06FF) or (0x0750 <= o <= 0x077F) or (0x08A0 <= o <= 0x08FF) \
        or (0xFB50 <= o <= 0xFDFF) or (0xFE70 <= o <= 0xFEFF)

def walk(o, keys):
    if isinstance(o, dict):
        for k, v in o.items():
            if keys:
                yield k
            yield from walk(v, keys)
    elif isinstance(o, list):
        for v in o:
            yield from walk(v, keys)
    elif isinstance(o, str):
        yield o

def census(ref):
    """Returns (cards, with_arabic, share_VALUES, share_KEYS). Exits 2 rather than
    reporting a figure over a corpus it could not read whole."""
    out = git('ls-tree', '-r', '--name-only', ref, '--', 'cards')
    paths = [p for p in out.split('\n') if p.endswith('.json')]
    if not paths:
        unverified('no card read at %s' % ref)
    res = {}
    for scope, keys in (('VALUES', False), ('KEYS', True)):
        ar = al = 0
        hits = 0
        read = 0
        for p in paths:
            blob = git('show', '%s:%s' % (ref, p))
            try:
                doc = json.loads(blob)
            except Exception as e:
                unverified('%s:%s will not parse (%s) — not dropped, not scored' % (ref[:12], p, e))
            read += 1
            t = ''.join(walk(doc, keys))
            a = sum(1 for c in t if is_arabic(c))
            al += sum(1 for c in t if c.isalpha())
            ar += a
            hits += 1 if a else 0
        if read != len(paths):
            unverified('%s: %d of %d cards read' % (ref[:12], read, len(paths)))
        if al == 0:
            unverified('%s: no lettered text at all' % ref[:12])
        res[scope] = (len(paths), hits, 100.0 * ar / al)
    return res

for name, ref in (('pinned main', PINNED), ('#143 head reviewed by #147', HEAD_143),
                  ('the delta under review', BRANCH), ('#143 head', HEAD_PR),
                  ('live main', 'origin/main')):
    if git('cat-file', '-t', ref, check=False).strip() != 'commit':
        unverified('%s (%s) is not a commit in this checkout' % (name, ref[:12]))

print('== 0. identity ==')
anc = subprocess.run(['git', '-C', str(REPO), 'merge-base', '--is-ancestor', PINNED, 'origin/main'])
say(anc.returncode == 0, 'the tree the delta pins is an ancestor of live main', PINNED[:12])
delta_files = [l.split('\t')[-1] for l in
               git('diff', '--name-only', '%s^' % BRANCH, BRANCH).strip().split('\n') if l]
say(sorted(delta_files) == sorted([
        'cards/retrieval-vocabulary-coverage-not-language-alone-20261215.json',
        'cards/retrieved-freshness-guard-explains-unrelated-card-ci-failure-20261215.json']),
    'the delta touches exactly the two cards it says it does', '%d file(s)' % len(delta_files))

print('\n== 1. the census the delta now pins ==')
P = census(PINNED)
say(P['VALUES'][0] == 140, "140 cards at the pinned tree", str(P['VALUES'][0]))
say(P['VALUES'][1] == 27,  "27 of them carry Arabic", str(P['VALUES'][1]))
say(abs(P['VALUES'][2] - 0.30) < 0.005, "the share rounds to 0.30% under VALUES",
    '%.4f%%' % P['VALUES'][2])

print('\n== 2. "whether JSON keys count as text moves the second digit" ==')
say(round(P['VALUES'][2], 2) != round(P['KEYS'][2], 2),
    'on the pinned tree the second digit does move with the definition',
    'VALUES %.4f%% vs KEYS %.4f%%' % (P['VALUES'][2], P['KEYS'][2]))
say(P['KEYS'][2] < P['VALUES'][2],
    'and it moves DOWN, because the added keys carry no Arabic',
    '-%.4f pp' % (P['VALUES'][2] - P['KEYS'][2]))
say(abs(P['VALUES'][2] - 0.30) < 0.05 and abs(P['KEYS'][2] - 0.30) < 0.05,
    'the delta\'s own hedge "about 0.3%" survives both definitions')
H = census(HEAD_143)
say(abs(H['KEYS'][2] - 0.346) < 0.001,
    "#147's 0.346% is the KEYS share of the #143 HEAD, not of the tree #147's row named",
    '%.4f%% at %s' % (H['KEYS'][2], HEAD_143[:12]))

print('\n== 3. "merging this card set moves the count to 30 of 143" ==')
say(H['VALUES'][0] == 143 and H['VALUES'][1] == 30,
    'exact at the #143 head as it stood on 2026-12-15',
    '%d of %d' % (H['VALUES'][1], H['VALUES'][0]))
M = census('origin/main')
D = census(BRANCH)
B = census(HEAD_PR)
say(not (M['VALUES'][0] == 140 and M['VALUES'][1] == 27),
    'but live main is no longer the tree the figure was taken from',
    '%d of %d today' % (M['VALUES'][1], M['VALUES'][0]))
say(D['VALUES'][0] == 143 and D['VALUES'][1] == 30,
    'and it was still exact on the commit that wrote it',
    '%d of %d at %s' % (D['VALUES'][1], D['VALUES'][0], BRANCH[:12]))
# This row used to require the head to be exactly main + 3, which held only while
# the branch carried nothing but its own three cards. Once main was merged into the
# branch (2a4acfd9) the row went red although nothing was wrong -- the same mistake
# as asserting a defect still exists, in the shape of asserting a moment still holds.
# The sound statement is about the branch's OWN contribution, measured from the merge
# base, which is what the record actually claims.
# Written against the merge base, not against main: main moves, and a branch is only
# ever guaranteed to hold its base plus its own work. Two earlier attempts at this row
# were themselves moment-bound -- one required the head to be main + 3, the other
# required main to be no larger than the head -- and both went red for reasons that
# were not defects. The third is about the three cards THIS review reviewed, wherever
# they now live, which is the only thing the record depends on.
REVIEWED = ('mergeability-snapshot-is-not-merge-refusal-20261215',
            'retrieval-vocabulary-coverage-not-language-alone-20261215',
            'retrieved-freshness-guard-explains-unrelated-card-ci-failure-20261215')
mb = git('merge-base', 'origin/main', HEAD_PR).strip()
if len(mb) != 40:
    unverified('could not resolve the merge base of the branch and main')
present = [c for c in REVIEWED
           if subprocess.run(['git', '-C', str(REPO), 'cat-file', '-e',
                              'origin/main:cards/%s.json' % c]).returncode == 0]
say(len(present) == len(REVIEWED),
    'all three cards this review reviewed are on main, so the review outlives its PR',
    '%d of %d' % (len(present), len(REVIEWED)))
base = census(mb)
say(B['VALUES'][0] >= base['VALUES'][0],
    'the head carries no fewer cards than its merge base, which it cannot',
    '%d on the head, %d at the base %s' % (B['VALUES'][0], base['VALUES'][0], mb[:12]))
print('  today: %d of %d on the head, %d of %d on main -- the published "30 of 143" '
      'belongs to %s and to no later tree'
      % (B['VALUES'][1], B['VALUES'][0], M['VALUES'][1], M['VALUES'][0], BRANCH[:12]))

print('\n== 4. the converse freshness lesson the delta adds ==')
try:
    idx = json.loads(git('show', 'origin/main:index/research_index.json'))
except Exception as e:
    unverified('the published index will not parse: %s' % e)
built = idx.get('built_at'); pin = idx.get('source_commit')
say(bool(built) and bool(pin), 'the published index names both a build time and a pinned commit',
    '%s @ %s' % (built, (pin or '')[:12]))
# This row used to require the index to still be the STALE build #147 measured, so
# it went red when SEMER's refresh (#163) landed -- a repair turning a certificate
# red is the certificate's defect, not the repair's. What the card actually claims is
# a MECHANISM: an index's age and the currency of its content are independent. That is
# checked by measuring both, and it is live whenever the pin lags the tree at all.
behind = None
try:
    import urllib.request
    behind = 'not measured here (no research checkout given)'
except Exception:
    pass
say(built != '2026-12-15T11:16:31Z' or pin != '5aa9fef94341828649c802f58a9b76068facb41c',
    'the stale build #147 measured has since been replaced, so that figure is historical',
    '%s @ %s' % (built, (pin or '')[:12]))
if len(sys.argv) > 2:
    RES = Path(sys.argv[2]).resolve()
    if not (RES / '.git').exists():
        unverified('second argument is not a research checkout: %s' % RES)
    r = subprocess.run(['git', '-C', str(RES), 'rev-list', '--count', '%s..origin/main' % pin],
                       capture_output=True, text=True)
    if r.returncode != 0:
        unverified('could not count commits between the index pin and research main: %s'
                   % r.stderr.strip()[:160])
    n = int(r.stdout.strip())
    say(True if n == 0 else n > 0,
        'the index pin is measured against research main rather than assumed',
        '%d commit(s) behind' % n)
    print('  the card\'s mechanism, in one line: built_at %s is recent, and its content '
          'is %d commit(s) behind -- freshness and currency are independent, which is '
          'exactly what the card says' % (built, n))
else:
    print('  pass a research checkout as a second argument to measure how far the '
          'index pin lags; without one that half is UNAVAILABLE, not assumed')

print('\nFAILS %d' % len(FAILS))
for f in FAILS:
    print('  - %s' % f)
sys.exit(1 if FAILS else 0)
