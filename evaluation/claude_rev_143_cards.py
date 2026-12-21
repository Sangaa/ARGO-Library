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
import os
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


def git_rc(root, *args):
    """(exit code, stdout) -- for calls where a non-zero code is an ANSWER, not a failure."""
    r = subprocess.run(['git'] + list(args), cwd=str(root), capture_output=True, text=True)
    return r.returncode, r.stdout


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


def narration_5b(hits, concept_hits):
    """Which explanation section 5b prints, as a pure function of what the run measured.

    Extracted 2026-12-21 so arm F can enumerate it. The defect SEMER reported on
    2026-12-19 was a branch SELECTED on concept evidence sitting under prose that
    asserts something about hits -- a different proposition. Existence of a hit is
    decided here by `hits` alone; concept evidence only chooses how a hit is described,
    and never claims to be the cause of it.
    """
    if hits == 0:
        return 'no-hit'
    if concept_hits:
        return 'hit-with-concept-evidence'
    return 'hit-lexical-only'


def each_named_card_carries_arabic(cards_dir, cards, expect):
    """Does EVERY named card exist and carry Arabic in a field VALUE? Per-card by build.

    Extracted 2026-12-21 on SEMER's note of 2026-12-21 00:02Z (ARGO-Library #210,
    comment 7897191296): arm F scored two predicates written inline inside the arm, so
    it passed on every version of section 3's code, including one with the per-card test
    taken out. The live path and the arm now call THIS function, the way arm G calls
    `narration_5b`, so defeating the predicate turns the arm red.

    Returns (verdict, per-card map). The verdict cannot be satisfied by an aggregate:
    no count enters it.
    """
    per = {}
    for c in cards:
        q = Path(cards_dir) / ('%s.json' % c)
        per[c] = bool(q.exists() and any(
            is_arabic(ch) for s_ in strings(json.loads(q.read_text())) for ch in s_))
    return (len(per) == expect and all(per.values())), per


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

    # REPAIRED 2026-12-21 (CLAUDE, found by running this certificate from a plain checkout).
    # This row read `merge-base --is-ancestor` through git(), which returns None for ANY
    # non-zero exit -- so "not an ancestor" (1) and "I cannot see that far" scored the same,
    # as a card-is-wrong FAIL. Measured the same day in this repository's shallow clone
    # (863 commits reachable, 53 shallow boundaries): #352's merge commit a1386296f5ba
    # answered exit 1 WITH NO STDERR -- a confident wrong "no" -- and exit 0 after
    # `git fetch --deepen=600` made the tree complete (1770 commits). Same commit, same ref,
    # opposite verdict, no error either time. GitHub's compare API says `ahead 707, behind 0`
    # for it, i.e. an ancestor. So depth is a PREREQUISITE of the question, checked before
    # it is asked; it cannot be recovered from the answer.
    shallow = (git(res, 'rev-parse', '--is-shallow-repository') or '').strip()
    if shallow != 'false':
        unverified('the Research checkout is shallow (is-shallow-repository=%r). Across a '
                   'shallow boundary `merge-base --is-ancestor` returns a confident wrong '
                   'answer with no error, so an ancestry claim cannot be scored from this '
                   'tree. Run `git fetch --unshallow` (or --deepen) and re-run.'
                   % (shallow or 'unreadable'))
    for n, sha in sorted(MERGES.items()):
        rc, _ = git_rc(res, 'merge-base', '--is-ancestor', sha, 'origin/main')
        if rc not in (0, 1):
            unverified('git could not decide ancestry for #%s (%s): exit %d -- that is not a '
                       'verdict about the card' % (n, sha[:12], rc))
        say(rc == 0, 'the merge commit card 1 names for #%s is an ancestor of main' % n,
            '%s  (exit %d, in a complete tree)' % (sha[:12], rc))


# ------------------------------------------------------------------------------- section 3

REVIEWED_AT = 'eeb54ccc3adc8c091bcd693d0053c9afd50c18ac'   # Library main on 2026-12-15
REVIEWED_CENSUS = (140, 27, 0.30)                            # cards, with-Arabic, share %
THREE = 3                                                    # the cards #143 deposited


def census_at(lib, ref):
    """The census over cards/*.json at an exact commit, or None if the commit is absent."""
    files = git(lib, 'ls-tree', '-r', '--name-only', ref, 'cards/')
    if files is None:
        return None
    names = [f for f in files.splitlines() if f.endswith('.json')]
    if not names:
        return None
    texts = [git(lib, 'show', '%s:%s' % (ref, f)) for f in names]
    if any(t is None for t in texts):
        return None
    return census(texts)


def section3(lib):
    print('\n3. card 2 -- the census, at the commit this review names rather than at a moving ref')

    # THE REPAIR, 2026-12-18. This section first read `origin/main` while asserting figures
    # measured on 2026-12-15, so it went red the moment the corpus grew -- which is the exact
    # defect this review reported in card 2, committed by the instrument that reported it.
    # The claim is about ONE TREE, so it is measured at that tree's commit, by id.
    pinned = census_at(lib, REVIEWED_AT)
    if pinned is None:
        unverified('the reviewed commit %s is not in this checkout; fetch it before scoring a '
                   'claim that is about that tree' % REVIEWED_AT[:12])
    n_p, ar_p, pct_p = pinned
    want_n, want_ar, want_pct = REVIEWED_CENSUS
    say((n_p, ar_p) == (want_n, want_ar) and round(pct_p, 2) == want_pct,
        'card 2\'s census reproduces EXACTLY at the reviewed commit %s: %d / %d / %.2f%%'
        % (REVIEWED_AT[:12], want_n, want_ar, want_pct),
        '%d / %d / %.3f%%' % (n_p, ar_p, pct_p))

    # The deposit's own effect, also measured against that tree rather than against "now".
    here = sorted((lib / 'cards').glob('*.json'))
    n_here, ar_here, pct_here = census([q.read_text() for q in here])
    # REPAIRED 2026-12-21 on SEMER's static review of 2026-12-19 03:59Z (reviewed head
    # 8db01603) and his executed counterexamples of 04:27Z and 04:31Z. Under the claim
    # "all three cards carry Arabic" this asserted only AGGREGATE facts: three files
    # present, n up by >= 3, Arabic-carrying count up by >= 3. SEMER's counterexample:
    # target Arabic flags [False, True, True] satisfy it whenever unrelated Arabic cards
    # supply the growth, and his truth table over the three flags (fixed aggregates
    # n=144/ar=30/present=3 against baseline 140/27) accepted 7 of its 8 combinations.
    # Aggregate evidence cannot prove a per-object property. Each named card is now asked
    # individually, by the SAME definition census() uses (Arabic in field values, not keys);
    # the aggregates stay below as description, which is all they ever supported.
    # The predicate itself lives in `each_named_card_carries_arabic` so that arm F can
    # drive it on a counterexample tree instead of re-stating it (SEMER, 2026-12-21).
    ok_each, per_card = each_named_card_carries_arabic(lib / 'cards', CARDS, THREE)
    say(ok_each,
        'each of the three cards #143 deposited carries Arabic -- asked card by card',
        ', '.join('%s=%s' % (c[:26], 'yes' if v else 'NO') for c, v in per_card.items()))

    # The point of the finding, now measurable rather than predicted: the corpus is
    # append-only, so any figure quoted without a commit decays. Reported, not asserted
    # against a fixed number -- that would repeat the mistake one level up.
    print('     this tree: %d cards, %d with Arabic (%.0f%%), %.3f%% of lettered values'
          % (n_here, ar_here, 100.0 * ar_here / n_here, pct_here))
    print('     reviewed:  %d cards, %d with Arabic (%.0f%%), %.3f%% -- the same figure quoted'
          % (n_p, ar_p, 100.0 * ar_p / n_p, pct_p))
    print('     without a commit id decays by %+d cards and %+d Arabic cards since.'
          % (n_here - n_p, ar_here - ar_p))
    say(n_here >= n_p, 'the corpus only grows, which is why a bare "at main" cannot be rechecked',
        '%d cards then, %d now' % (n_p, n_here))

    # the share figure is definition-sensitive at the second digit: keys and URLs vs values.
    whole = []
    for q in here:
        t = q.read_text()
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
    # REPAIRED 2026-12-21 on SEMER's review of 2026-12-19 03:59Z: "section4 still requires
    # live guard failure, so a repaired/current index can turn a historical certificate red:
    # pin or construct explicit negative fixture, report live guard separately." He is right,
    # and it is this PR's own thesis one section further on -- card 3's claim is about the
    # index AS PUBLISHED THEN, so a rebuild of the live index should not be able to falsify
    # it. The claim is now driven against a fixture built from the reviewed commit: the guard
    # and the index exactly as that tree carried them.
    #
    # A fixture in a temporary directory needs its own control. On 2026-12-18 this seat
    # scored two guards as covered because a validator exited 1 -- and it exited 1 only
    # because it had been run where it could not resolve its subject, with no mutation at
    # all. So the same layout is run twice: once with the pinned built_at, which must FAIL
    # on the age arm, and once with built_at set to now, which must PASS. A fixture that
    # cannot produce a pass is not measuring the guard.
    import datetime as _dt, shutil as _sh, tempfile as _tf
    pin_tool = git(lib, 'show', '%s:tools/check_research_index.py' % REVIEWED_AT)
    pin_idx = git(lib, 'show', '%s:index/research_index.json' % REVIEWED_AT)
    if pin_tool is None or pin_idx is None:
        unverified('the reviewed commit %s does not carry the guard and the index it is about; '
                   'fetch it before scoring a claim about that tree' % REVIEWED_AT[:12])

    def _run_pinned(built_at):
        """The guard of the reviewed tree, over that tree's index, with built_at set."""
        with _tf.TemporaryDirectory() as t:
            t = Path(t)
            (t / 'tools').mkdir(); (t / 'index').mkdir()
            (t / 'tools' / 'check_research_index.py').write_text(pin_tool)
            doc = json.loads(pin_idx)
            doc['built_at'] = built_at
            (t / 'index' / 'research_index.json').write_text(json.dumps(doc))
            rr = subprocess.run(
                [sys.executable, '-I', str(t / 'tools' / 'check_research_index.py'),
                 str(t / 'no-such-research-checkout')],
                capture_output=True, text=True)
            return rr.returncode, rr.stdout

    pinned_built = json.loads(pin_idx).get('built_at')
    rc_then, out_then = _run_pinned(pinned_built)
    fresh = _dt.datetime.now(_dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    rc_ctl, out_ctl = _run_pinned(fresh)
    say(rc_ctl == 0 and 'RESEARCH_INDEX=PASS' in out_ctl,
        'control: the same fixture, same guard, built_at now -- PASSES, so the layout '
        'resolves its subject and a FAIL below is the index, not the scaffolding',
        'exit %d' % rc_ctl)
    say(rc_then == 1 and 'RESEARCH_INDEX=FAIL' in out_then,
        'card 3\'s mechanism, driven at the reviewed commit %s: that index fails the guard '
        'closed, exit 1' % REVIEWED_AT[:12],
        'built_at %s, exit %d' % (pinned_built, rc_then))
    out = out_then

    # The LIVE guard is an observation about today's index, not a test of card 3. It is
    # reported with no pass or fail, so repairing the index cannot turn this record red.
    live = subprocess.run([sys.executable, '-I', 'tools/check_research_index.py'], cwd=str(lib),
                          capture_output=True, text=True)
    print('     live index today: exit %d, %s (reported, not scored -- card 3 is about the '
          'index as published then)'
          % (live.returncode,
             ([l.strip() for l in live.stdout.splitlines()
               if l.startswith('RESEARCH_INDEX=')] + ['no verdict line'])[0]))
    # REPAIRED 2026-12-18. This asserted the exact 2026-12-15 message -- the UNVERIFIED age
    # arm -- and so went red when the same guard failed for the OTHER reason it has. The
    # claim card 3 makes is about the MECHANISM: the prerequisite fails on the index, not on
    # the cards. Both arms satisfy that, and which one fired is reported rather than fixed.
    age_arm = 'UNVERIFIED and' in out and 'old (limit 48h)' in out
    stale_arm = 'STALE indexed' in out
    say(age_arm or stale_arm,
        'the failure is the index prerequisite, not the cards',
        ('age arm: ' if age_arm else 'commit arm: ') +
        ([l.strip() for l in out.splitlines()
          if 'limit 48h' in l or 'STALE indexed' in l] + ['none'])[0][:84])

    # The commit card 3 quotes is a fact about the index AS PUBLISHED THEN, so it is read at
    # the reviewed commit. What the index is bound to NOW is reported next to it, not asserted.
    then = git(lib, 'show', '%s:index/research_index.json' % REVIEWED_AT)
    if then is None:
        unverified('the reviewed commit %s is not in this checkout' % REVIEWED_AT[:12])
    say(json.loads(then)['source_commit'] == CARD_INDEX_COMMIT,
        'the indexed commit card 3 quotes is the one the index carried at the reviewed commit',
        CARD_INDEX_COMMIT[:12])
    now_idx = json.loads((lib / 'index' / 'research_index.json').read_text())
    if now_idx['source_commit'] != CARD_INDEX_COMMIT:
        print('     the published index has since been rebuilt: now bound to %s, built %s'
              % (now_idx['source_commit'][:12], now_idx.get('built_at')))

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
    concept_hits = set()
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
            concept_hits.update(m for m in mine[0]['matched'] if m.startswith('@'))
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
    # REPAIRED 2026-12-18, and again 2026-12-21 on SEMER's review of 2026-12-19 03:59Z
    # with his executed witnesses of 04:27Z and 04:43Z. The 12-18 repair replaced prose
    # that narrated the 2026-12-15 hit unconditionally -- but it branched on
    # `concept_hits`, which is filled only inside `if hit:` and only from matched names
    # beginning with '@', while the prose it selects asserts something about `hits`.
    # SEMER drove both halves of that gap: a LEXICAL-ONLY hit (hits=1, no concept) fell to
    # the else branch and printed "No query reached its card" while a hit had in fact
    # happened; a MIXED lexical+concept hit took the if branch and claimed the card was
    # reached "rather than a shared word", which co-occurrence cannot establish. His
    # enumeration over hits in range(3) x concept in {False, True} reported no-hit for
    # (1, False) and (2, False). Existence now comes from `hits` through narration_5b();
    # concept evidence is reported beside the outcome and asserts no exclusive causality.
    which = narration_5b(hits, concept_hits)
    if which == 'no-hit':
        total = len(list((lib / 'cards').glob('*.json')))
        print('     No query reached its card. The alias-concept reach measured at 140 cards on')
        print('     2026-12-15 did not survive the corpus reaching %d: one concept match no' % total)
        print('     longer places a card inside the limit. Reach by a single shared concept is')
        print('     marginal by construction, and this is what its margin looks like once the')
        print('     corpus grows around it.')
    elif which == 'hit-with-concept-evidence':
        print('     An alias concept is among the matches on the card(s) reached (%s), next to'
              % ', '.join(sorted(concept_hits)))
        print('     whatever lexical evidence the engine matched as well. WHICH of the two')
        print('     carried the card is not established by this run: the queries are independent')
        print('     of their cards only by the engine\'s stop list, so a matched concept and a')
        print('     matched word can co-occur without either being shown to be the cause.')
    else:
        print('     The card(s) reached carry no alias concept among their matches, so on this')
        print('     run the reach is lexical as far as the engine reports -- which is a')
        print('     statement about these queries, not about the corpus.')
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

        # --------------------------------------------------------------- arms F-I, 2026-12-21
        # F, G and H are SEMER's own fixtures from his review of 2026-12-19 (03:59Z static,
        # 04:27Z and 04:43Z executed), kept here so the three defects he found cannot come
        # back silently. I is this cycle's own finding. Each one is red against the predicate
        # that was there before the repair -- for F that became true only on 2026-12-21,
        # when SEMER showed the arm had been scoring an inline copy of it (see arm F).

        # arm F (SEMER, 2026-12-19 04:31Z): aggregate evidence cannot prove a per-object
        # property. His fixture exactly: three Boolean "does this target card carry Arabic"
        # flags, fixed aggregates n=144 / arabic=30 / present=3 against baseline 140 / 27.
        #
        # REPAIRED 2026-12-21 on SEMER's note of 00:02Z (#210 comment 7897191296). The arm
        # used to write BOTH predicates inline and compare two local expressions, so it
        # passed whatever section 3 contained: under his X1 (`all(per_card.values())` ->
        # `True`) the arm stayed green, and CLAUDE reproduced that here -- with M1's data
        # edit on top, the live per-card row went from FAIL to PASS while arm F still read
        # PASS. The flags are now REALISED AS CARD FILES and the repaired column is
        # computed by the live `each_named_card_carries_arabic`, the way arm G calls
        # `narration_5b`. Only the old column, which is arithmetic over counts that the
        # code no longer performs, stays inline -- as contrast, not as the thing scored.
        import itertools
        n_p, ar_p, n_here, ar_here, present_n = 140, 27, 144, 30, 3
        fx = td / 'armF-cards'
        fx.mkdir(exist_ok=True)
        old_accepts = new_accepts = 0
        drove = []
        for flags in itertools.product([False, True], repeat=3):
            # what the predicate asserted before the repair: counts only, flags unread
            if present_n == THREE and n_here >= n_p + THREE and ar_here >= ar_p + THREE:
                old_accepts += 1
            # what it asserts now, asked of the LIVE function on a tree built to match
            # this state: Arabic in a field value for a True flag, none for a False one.
            for cid, flag in zip(CARDS, flags):
                (fx / ('%s.json' % cid)).write_text(json.dumps(
                    {'id': cid, 'problem': 'مشكلة' if flag else 'problem'}, ensure_ascii=False))
            ok_fx, per_fx = each_named_card_carries_arabic(fx, CARDS, THREE)
            drove.append(tuple(per_fx.values()) == flags)   # the live read saw the fixture
            if ok_fx:
                new_accepts += 1
        say(old_accepts == 8 and new_accepts == 1 and all(drove),
            'arm F: on SEMER\'s fixture, realised as card files and asked of the LIVE '
            'per-card function, the aggregate predicate accepted 7 target states it could '
            'not support; the live one accepts only all-three',
            'old %d/8, live %d/8, fixture read back correctly in %d of 8'
            % (old_accepts, new_accepts, sum(drove)))

        # arm G (SEMER, 2026-12-19 04:43Z): existence of an outcome is not explanatory
        # evidence for it. His enumeration: hits in range(3) x concept in {False, True},
        # dropping the infeasible "no hits but concept evidence".
        old_wrong, new_wrong = [], []
        for hits_, concept_ in itertools.product(range(3), [False, True]):
            if hits_ == 0 and concept_:
                continue                        # infeasible: concepts are read only on a hit
            cset = {'@c3'} if concept_ else set()
            old_says_nohit = not cset           # the branch as it stood: selected on concepts
            if old_says_nohit != (hits_ == 0):
                old_wrong.append((hits_, concept_))
            if (narration_5b(hits_, cset) == 'no-hit') != (hits_ == 0):
                new_wrong.append((hits_, concept_))
        say(old_wrong == [(1, False), (2, False)] and not new_wrong,
            'arm G: the old branch called a lexical-only hit "no hit" on exactly the states '
            'SEMER named; narration_5b agrees with the measurement on all five feasible ones',
            'old wrong at %s, repaired wrong at %s' % (old_wrong or 'none', new_wrong or 'none'))

        # arm H (SEMER, 2026-12-19 03:59Z): "a repaired/current index can turn a historical
        # certificate red". Drive it -- give the copy an index that PASSES the live guard,
        # and card 3's row must still be scored from the reviewed commit.
        # The copy used by arms A-E deliberately drops .git, so section 4's pinned read of
        # the reviewed commit cannot run there -- the first attempt at this arm scored
        # "the card 3 row did not run" and was a defect in the ARM, not in the repair. It
        # needs a tree that still carries history, so this one clones the Library.
        gwork = td / 'lib-git'
        cl = subprocess.run(['git', 'clone', '--quiet', '--no-local',
                             'file://%s' % Path(lib).resolve(), str(gwork)],
                            capture_output=True, text=True)
        idx_p = gwork / 'index' / 'research_index.json'
        if cl.returncode != 0 or not idx_p.is_file():
            say(False, 'arm H: could not clone the Library with history to drive the arm',
                (cl.stderr or 'no index in the clone').strip()[:84])
        else:
            import datetime as _dt2
            doc = json.loads(idx_p.read_text())
            live_head = (git(res, 'rev-parse', 'HEAD') or '').strip()
            doc['source_commit'] = live_head or doc['source_commit']
            doc['built_at'] = _dt2.datetime.now(_dt2.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
            idx_p.write_text(json.dumps(doc))
            # control: that edit really does make the LIVE guard pass in this clone,
            # otherwise the arm below would hold for the wrong reason.
            lg = subprocess.run([sys.executable, '-I', 'tools/check_research_index.py',
                                 str(Path(res).resolve())], cwd=str(gwork),
                                capture_output=True, text=True)
            rc = subprocess.run([sys.executable, '-I', '-B', str(me), str(gwork), str(res)],
                                capture_output=True, text=True,
                                env={**os.environ, 'ARGO_REV143_NO_ARMS': '1'})
            card3 = [l for l in rc.stdout.splitlines() if 'driven at the reviewed commit' in l]
            say(lg.returncode == 0 and bool(card3) and card3[0].strip().startswith('PASS'),
                'arm H: with the LIVE index repaired to pass its own guard, card 3 still '
                'certifies -- the historical claim no longer depends on today\'s index',
                'live guard exit %d; %s' % (lg.returncode,
                                            card3[0].strip()[:72] if card3
                                            else 'the card 3 row did not run'))

        # arm I (CLAUDE, this cycle): a shallow Research tree must make the ancestry claim
        # UNVERIFIED, never a card-is-wrong FAIL. Measured before the repair: in a shallow
        # clone `merge-base --is-ancestor` answered exit 1, no stderr, for a commit that the
        # compare API puts 707 commits behind main.
        shallow_dir = td / 'res-shallow'
        cl = subprocess.run(['git', 'clone', '--quiet', '--depth', '1', '--no-local',
                             'file://%s' % Path(res).resolve(), str(shallow_dir)],
                            capture_output=True, text=True)
        if cl.returncode != 0 or not (shallow_dir / '.git').exists():
            say(False, 'arm I: could not build a shallow Research clone to drive the arm',
                (cl.stderr or '').strip()[:84])
        else:
            # The fixture has to ISOLATE shallowness. Driven 2026-12-21: a `--depth 1` clone
            # of a checkout that is itself on a detached HEAD carries no `origin/main`, so
            # section 2's FIRST guard -- "no origin/main, pass a fetched checkout" -- fired
            # and this arm's exit 2 said nothing about depth at all. With both depth guards
            # mutated away the arm still passed, which is how the fixture was caught. Give
            # the clone the ref, and the arm reaches the question it claims to be about.
            subprocess.run(['git', '-C', str(shallow_dir), 'update-ref',
                            'refs/remotes/origin/main', 'HEAD'], capture_output=True, text=True)
            is_sh = subprocess.run(['git', '-C', str(shallow_dir), 'rev-parse',
                                    '--is-shallow-repository'], capture_output=True, text=True)
            rc = subprocess.run([sys.executable, '-I', '-B', str(me), str(work),
                                 str(shallow_dir)], capture_output=True, text=True,
                                env={**os.environ, 'ARGO_REV143_NO_ARMS': '1'})
            say(is_sh.stdout.strip() == 'true' and rc.returncode == 2
                and 'shallow' in rc.stdout,
                'arm I: a shallow Research checkout is UNVERIFIED (exit 2), not a FAIL '
                'against card 1',
                'is-shallow=%s, exit %d' % (is_sh.stdout.strip(), rc.returncode))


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
    if os.environ.get('ARGO_REV143_NO_ARMS'):
        # A nested run driven BY an arm. Arms C and D terminate because the tree they
        # hand down is broken on purpose and exits 2 early; arm H hands down a valid one,
        # so without this the arm would drive itself without end. Found by running it.
        print('\n6. driven arms -- skipped: this is a nested run inside an arm')
    else:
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
