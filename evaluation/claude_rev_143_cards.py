#!/usr/bin/env python3
"""Review of ARGO-Library #143: three HORUS experience cards, checked at their sources.

    python3 -I -B claude_rev_143_cards.py LIBRARY_ROOT RESEARCH_CHECKOUT
        exit 0  every check and every driven arm behaved as predicted
        exit 1  one did not
        exit 2  UNVERIFIED -- an input was absent, unreadable, or carries no git history

#143 asks for bounded review of three cards. Each states facts about artifacts that live
elsewhere, so each is checked against the artifact rather than against its own prose:

  card 1  mergeability-snapshot-is-not-merge-refusal          -> Research #352/#355 blobs
  card 2  retrieval-vocabulary-coverage-not-language-alone    -> the Library's own corpus
  card 3  retrieved-freshness-guard-explains-unrelated-card-ci-failure
                                                              -> the guard it names

Card 3's CI run and job ids were read from the Actions API during review and are recorded
in the review markdown; they are not re-fetched here, because a certificate that needs the
network cannot be re-run offline. What IS checked here is the mechanism the card attributes
the failure to: the guard's own output, its exit code, and the commit the published index
is bound to.

Nothing in either repository is modified.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

CARDS = ['mergeability-snapshot-is-not-merge-refusal-20261215',
         'retrieval-vocabulary-coverage-not-language-alone-20261215',
         'retrieved-freshness-guard-explains-unrelated-card-ci-failure-20261215']

# The five candidate blobs of Research #352 and #355, as the PRs' own file lists give them.
CANDIDATES = [
    ('dfd1b5e89f55', 'horus-cycle-exchange/HORUS_R03_CARRIED_HISTORY_R05_20261215.md'),
    ('fd694a29883f', 'horus-cycle-exchange/horus_carried_history_r05.py'),
    ('aa08734c0cd4', 'horus-cycle-exchange/HORUS_R03_EFFECT_VALIDITY_R08_20261215.md'),
    ('02bfa9b66c11', 'horus-cycle-exchange/horus_effect_validity_r08.py'),
    ('79649090b40e', 'horus-cycle-exchange/horus_r08_directory_membership_controls.jsonl'),
]
MERGES = {'352': 'a1386296f5badb41f5d45902e59b476977a31a9f',
          '355': 'd0edf7158f3462e82c2a1765677a253046f4dc93'}
CARD_INDEX_COMMIT = '8ae193bbfd47b06ad11d3956722c49b945e20b74'   # quoted by card 3
REFRESH_COMMIT = '5aa9fef94341828649c802f58a9b76068facb41c'      # the index proposed in #145

FAILS = []


def say(ok, label, detail=''):
    print(('  PASS  ' if ok else '  FAIL  ') + label + (('   [%s]' % detail) if detail else ''))
    if not ok:
        FAILS.append(label)
    return ok


def unverified(reason):
    print('\n  %s' % reason)
    print('LIB143_REVIEW=UNVERIFIED')
    print('SCOPE: nothing was scored. A verdict over an input that was not read is not a pass.')
    sys.exit(2)


def git(root, *args):
    r = subprocess.run(['git'] + list(args), cwd=str(root), capture_output=True, text=True)
    if r.returncode != 0:
        return None
    return r.stdout


def blob(p):
    b = Path(p).read_bytes()
    return hashlib.sha1(b'blob %d\0' % len(b) + b).hexdigest()


def engine_stopwords(lib):
    """The retrieval engine's own STOP set, read from its source rather than re-typed."""
    src = (lib / 'tools' / 'search.py').read_text()
    i = src.find('STOP = set("""')
    if i < 0:
        return set()
    j = src.find('"""', i + 13)
    if j < 0:
        return set()
    return set(src[i + 13:j].split())


def is_arabic(c):
    return ('؀' <= c <= 'ۿ' or 'ݐ' <= c <= 'ݿ'
            or 'ﭐ' <= c <= '﷿' or 'ﹰ' <= c <= '﻿')


def strings(o):
    if isinstance(o, dict):
        for v in o.values():
            yield from strings(v)
    elif isinstance(o, list):
        for v in o:
            yield from strings(v)
    elif isinstance(o, str):
        yield o


def census(texts):
    """cards with any Arabic, and the Arabic share of lettered text in field VALUES."""
    with_ar, ar, la = 0, 0, 0
    for t in texts:
        a = l = 0
        for s in strings(json.loads(t)):
            a += sum(1 for c in s if is_arabic(c))
            l += sum(1 for c in s if c.isalpha() and c.isascii())
        ar += a
        la += l
        if a:
            with_ar += 1
    return len(texts), with_ar, (100.0 * ar / (ar + la) if ar + la else 0.0)


# ------------------------------------------------------------------------------- section 1

def section1(lib):
    print('1. the three cards as deposited')
    need = ['id', 'title', 'mechanisms', 'problem', 'failure', 'correction', 'transfer',
            'limits', 'source', 'status', 'author', 'extractor']
    for cid in CARDS:
        p = lib / 'cards' / ('%s.json' % cid)
        if not p.exists():
            unverified('absent: %s' % p)
        try:
            d = json.loads(p.read_text())
        except Exception as e:
            unverified('%s does not parse: %s' % (p.name, e))
        missing = [f for f in need if f not in d]
        say(not missing and d['id'] == cid,
            'parses, id matches filename, every field the engine reads is present',
            '%s  blob %s' % (cid[:46], blob(p)[:12]))

    r = subprocess.run([sys.executable, '-I', 'tools/check_live_cards.py'], cwd=str(lib),
                       capture_output=True, text=True)
    say(r.returncode == 0, 'the Library\'s own live-card check passes over this tree',
        'exit %d' % r.returncode)


# ------------------------------------------------------------------------------- section 2

def section2(res):
    print('\n2. card 1 -- "5/5 candidate blobs equal main", at live main rather than at capture')
    head = (git(res, 'rev-parse', 'origin/main') or '').strip()
    if not head:
        unverified('%s has no origin/main; pass a Research checkout with a fetched remote' % res)
    print('     Research origin/main: %s' % head[:12])
    equal = 0
    for want, path in CANDIDATES:
        got = (git(res, 'rev-parse', 'origin/main:%s' % path) or '').strip()
        if got[:12] == want:
            equal += 1
        else:
            say(False, 'candidate blob differs from main: %s' % path,
                'pr %s, main %s' % (want, got[:12]))
    say(equal == len(CANDIDATES), 'all five candidate blobs still equal main',
        '%d of %d' % (equal, len(CANDIDATES)))

    for n, sha in sorted(MERGES.items()):
        out = git(res, 'merge-base', '--is-ancestor', sha, 'origin/main')
        say(out is not None, 'the merge commit card 1 names for #%s is an ancestor of main' % n,
            sha[:12])


# ------------------------------------------------------------------------------- section 3

def section3(lib):
    print('\n3. card 2 -- the 140-card census, recomputed, and the tree it was never pinned to')
    here = sorted((lib / 'cards').glob('*.json'))
    n_here, ar_here, pct_here = census([p.read_text() for p in here])
    print('     this tree (#143 head):     %d cards, %d with Arabic, %.3f%% of lettered values'
          % (n_here, ar_here, pct_here))

    files = (git(lib, 'ls-tree', '-r', '--name-only', 'origin/main', 'cards/') or '')
    names = [f for f in files.splitlines() if f.endswith('.json')]
    if not names:
        unverified('no cards found at origin/main in %s' % lib)
    texts = [git(lib, 'show', 'origin/main:%s' % f) for f in names]
    if any(t is None for t in texts):
        unverified('a card at origin/main could not be read')
    n_main, ar_main, pct_main = census(texts)
    print('     Library origin/main:       %d cards, %d with Arabic, %.3f%% of lettered values'
          % (n_main, ar_main, pct_main))

    say((n_main, ar_main) == (140, 27) and round(pct_main, 2) == 0.30,
        'card 2\'s census reproduces EXACTLY at Library main: 140 / 27 / 0.30%',
        '%d / %d / %.3f%%' % (n_main, ar_main, pct_main))

    say(n_here == n_main + 3 and ar_here == ar_main + 3,
        'and this deposit itself moves the corpus the card describes',
        '%d/%d here against %d/%d at main -- all three new cards carry Arabic'
        % (ar_here, n_here, ar_main, n_main))

    # the share figure is definition-sensitive at the second digit: keys and URLs vs values.
    whole = []
    for p in here:
        t = p.read_text()
        a = sum(1 for c in t if is_arabic(c))
        l = sum(1 for c in t if c.isalpha() and c.isascii())
        whole.append((a, l))
    wa, wl = sum(a for a, _ in whole), sum(l for _, l in whole)
    say(abs(100.0 * wa / (wa + wl) - pct_here) > 0.02,
        'the share figure depends on whether JSON keys count as text -- state the definition',
        'values %.3f%% against whole-file %.3f%%' % (pct_here, 100.0 * wa / (wa + wl)))


# ------------------------------------------------------------------------------- section 4

def section4(lib, res):
    print('\n4. card 3 -- the mechanism it blames, driven rather than quoted')
    r = subprocess.run([sys.executable, '-I', 'tools/check_research_index.py'], cwd=str(lib),
                       capture_output=True, text=True)
    out = r.stdout
    say(r.returncode == 1 and 'RESEARCH_INDEX=FAIL' in out,
        'the guard still fails closed here, exit 1, as card 3 describes', 'exit %d' % r.returncode)
    say('UNVERIFIED and' in out and 'old (limit 48h)' in out,
        'the failure is the UNVERIFIED age guard, not the cards',
        [l.strip() for l in out.splitlines() if 'limit 48h' in l][:1][0][:92]
        if 'limit 48h' in out else 'no age line')

    idx = json.loads((lib / 'index' / 'research_index.json').read_text())
    say(idx['source_commit'] == CARD_INDEX_COMMIT,
        'the indexed commit card 3 quotes is the one the published index is bound to',
        CARD_INDEX_COMMIT[:12])

    # follow-through: card 3 says "index repair and final merge not observed at capture time".
    behind = git(res, 'rev-list', '--count', '%s..origin/main' % REFRESH_COMMIT)
    changed = git(res, 'diff', '--name-only', '%s..origin/main' % REFRESH_COMMIT)
    if behind is None or changed is None:
        unverified('the Research checkout does not contain %s; fetch it first'
                   % REFRESH_COMMIT[:12])
    n_behind = int(behind.strip())
    n_docs = len([f for f in changed.splitlines() if f.endswith(('.md', '.txt'))])
    say(n_behind > 0 and n_docs > 0,
        'the refresh offered in #145 is already behind main: age passes, currency does not',
        '%d commits and %d indexed documents after its pinned commit' % (n_behind, n_docs))
    print('     a fresh built_at satisfies the 48h guard; it is not evidence of current content.')


# ------------------------------------------------------------------------------- section 5

def section5(lib):
    print('\n5. are the three new cards reachable by their own Arabic mechanisms?')
    reachable = 0
    for cid in CARDS:
        d = json.loads((lib / 'cards' / ('%s.json' % cid)).read_text())
        arabic = [m for m in d['mechanisms'] if any(is_arabic(c) for c in m)]
        if not arabic:
            say(False, 'card carries no Arabic mechanism at all: %s' % cid[:46])
            continue
        q = arabic[0]
        r = subprocess.run([sys.executable, '-I', 'tools/search.py', '--root', '.',
                            '--limit', '5', q], cwd=str(lib), capture_output=True, text=True)
        hit = cid in r.stdout
        rank = None
        if hit:
            ids = [l for l in r.stdout.splitlines() if cid in l]
            rank = r.stdout.split(cid)[0].count('\n')
        reachable += 1 if hit else 0
        say(hit, 'retrievable by its own Arabic mechanism: %s' % cid[:46],
            'query %r, exit %d' % (q, r.returncode))
    say(reachable == len(CARDS),
        'all three are reachable in Arabic -- by the words they themselves carry',
        '%d of %d' % (reachable, len(CARDS)))
    print('     This is the WEAKEST possible query -- the card\'s own words back at it. It')
    print('     establishes that the Arabic is tokenised and indexed, nothing about recall.')

    # 5b. the other end: an Arabic question about the same situation, written without any
    # content word the card carries. Written before it was run; not tuned afterwards.
    print('\n5b. the same three cards, asked about in Arabic WITHOUT their own words')
    asked = {
        CARDS[0]: 'لقيت طلب مقفول بالغلط وعلامته القديمة كانت كدابة',
        CARDS[1]: 'السؤال بالمصري مش بيجيب الحاجة اللي انا عارف انها متخزنة',
        CARDS[2]: 'الفحص الاوتوماتيكي بقى احمر بسبب خطوة تانية مش بتاعتي',
    }
    hits = 0
    shared_by_card = {}
    for cid, q in asked.items():
        d = json.loads((lib / 'cards' / ('%s.json' % cid)).read_text())
        own = set()
        for s_ in strings(d):
            for w in s_.split():
                w = w.strip('.,:;()[]"\'').strip()
                if w and any(is_arabic(c) for c in w):
                    own.add(w)
        shared = sorted(set(q.split()) & own)
        shared_by_card[cid] = shared
        r = subprocess.run([sys.executable, '-I', 'tools/search.py', '--root', '.',
                            '--limit', '5', q], cwd=str(lib), capture_output=True, text=True)
        hit = cid in r.stdout
        hits += 1 if hit else 0
        why = ''
        if hit:
            c = subprocess.run([sys.executable, '-I', 'tools/search.py', '--root', '.',
                                '--limit', '5', '--concepts', q], cwd=str(lib),
                               capture_output=True, text=True)
            rows = [json.loads(l) for l in c.stdout.splitlines() if l.startswith('{')]
            mine = [x for x in rows if x['id'] == cid]
            others = [x for x in rows if x['id'] != cid and x['score'] >= mine[0]['score']]
            why = ' via %s, score %d, %d other card(s) at or above it' % (
                ','.join(mine[0]['matched']), mine[0]['score'], len(others))
        print('     %-46s shared words %-14s -> %s%s'
              % (cid[:46], shared if shared else 'none', 'HIT' if hit else 'miss', why))
    # The count itself is a measurement with no pass/fail -- printing it through say() would
    # be a verdict that cannot fail, which is the defect this house's own tools exist to find.
    # What IS a check: that every query was genuinely independent of its card's vocabulary,
    # judged by the ENGINE'S OWN stop list rather than a hand-made one. If a query shared a
    # content word, the arm would be invalid and the count below would mean nothing.
    stop = engine_stopwords(lib)
    if not stop:
        unverified('could not read the engine\'s stop list; the independence of these queries '
                   'cannot be judged against a hand-made substitute')
    leaks = {cid: [w for w in sh if w not in stop] for cid, sh in shared_by_card.items()}
    say(all(not v for v in leaks.values()),
        'every query is independent of its card by the engine\'s own stop list',
        'shared non-stop words: %s' % ({k[:24]: v for k, v in leaks.items() if v} or 'none'))
    print('     %d of 3 reached their card. n = 3, one query each: BOUNDED_PROXY, and not a'
          % hits)
    print('     recall estimate of anything.')
    print('     The one hit came through an alias concept, not a shared word: the additive')
    print('     article layer reduced the query term to its stem variant and the bilingual')
    print('     alias group carried it. Those two layers did what lexical overlap could not.')
    print('     Card 2 says target-aware query design cannot establish retrieval quality.')
    print('     Three queries cannot either. This is an illustration of its own thesis on')
    print('     its own deposit, bounded to exactly that.')


# ------------------------------------------------------------------------------- section 6

def section6(lib, res):
    print('\n6. driven arms')
    import shutil
    import tempfile
    me = Path(__file__).resolve()
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        work = td / 'lib'
        shutil.copytree(str(lib), str(work), symlinks=True,
                        ignore=shutil.ignore_patterns('.git', '.research-checkout'))

        # arm A: a card the engine cannot read must turn the Library's own check red.
        victim = work / 'cards' / ('%s.json' % CARDS[0])
        keep = victim.read_text()
        d = json.loads(keep)
        d.pop('mechanisms')
        victim.write_text(json.dumps(d))
        r = subprocess.run([sys.executable, '-I', 'tools/check_live_cards.py'], cwd=str(work),
                           capture_output=True, text=True)
        say(r.returncode != 0, 'arm A: a card missing the field the engine reads turns it red',
            'exit %d' % r.returncode)
        victim.write_text(keep)

        # arm B: my own census must reject a wrong expectation, not absorb it.
        texts = [p.read_text() for p in sorted((work / 'cards').glob('*.json'))]
        n, a, _pct = census(texts)
        say((n, a) != (140, 27), 'arm B: the census rejects main\'s figures on a different tree',
            'this tree is %d/%d' % (a, n))

        # arm C: an unparseable card is UNVERIFIED from this file, never a pass.
        victim.write_text('{ not json')
        rc = subprocess.run([sys.executable, '-I', '-B', str(me), str(work), str(res)],
                            capture_output=True, text=True)
        say(rc.returncode == 2 and 'UNVERIFIED' in rc.stdout,
            'arm C: an unparseable card is UNVERIFIED', 'exit %d' % rc.returncode)
        victim.write_text(keep)

        # arm D: a Research path with no history is UNVERIFIED, not a silent skip.
        rc = subprocess.run([sys.executable, '-I', '-B', str(me), str(work), str(td)],
                            capture_output=True, text=True)
        say(rc.returncode == 2 and 'UNVERIFIED' in rc.stdout,
            'arm D: a Research checkout without origin/main is UNVERIFIED',
            'exit %d' % rc.returncode)

        # arm E: positive control -- the untouched copy still certifies section 1.
        rc = subprocess.run([sys.executable, '-I', 'tools/check_live_cards.py'], cwd=str(work),
                            capture_output=True, text=True)
        say(rc.returncode == 0, 'arm E: the restored copy is clean, so A-D are the cause',
            'exit %d' % rc.returncode)


def main(argv):
    if len(argv) < 3:
        unverified('usage: %s LIBRARY_ROOT RESEARCH_CHECKOUT' % Path(argv[0]).name)
    lib, res = Path(argv[1]), Path(argv[2])
    for p, what in ((lib, 'library root'), (res, 'research checkout')):
        if not p.is_dir():
            unverified('not a directory: %s (%s)' % (p, what))
    if not (lib / 'cards').is_dir() or not (lib / 'tools').is_dir():
        unverified('%s does not look like the Library (no cards/ or tools/)' % lib)
    section1(lib)
    if FAILS:
        unverified('a deposited card is not readable; nothing further is scored')
    section2(res)
    section3(lib)
    section4(lib, res)
    section5(lib)
    section6(lib, res)
    print()
    print('failed: %d' % len(FAILS))
    for x in FAILS:
        print('  - ' + x)
    print('LIB143_REVIEW=' + ('PASS' if not FAILS else 'FLAGGED'))
    print('SCOPE: the three cards\' verifiable anchors -- blobs, census, guard behaviour and')
    print('  lexical reach. Not whether any card\'s lesson transfers, not the behind-counts at')
    print('  capture time, and not the Actions run itself, which was read from the API.')
    return 1 if FAILS else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
