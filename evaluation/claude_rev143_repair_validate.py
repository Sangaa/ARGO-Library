#!/usr/bin/env python3
"""Can the 2026-12-21 repairs of claude_rev_143_cards.py actually fail?

    python3 -I -B claude_rev143_repair_validate.py LIBRARY_ROOT RESEARCH_CHECKOUT
        exit 0  baseline green AND every mutation turned its own row red
        exit 1  a mutation did not fire, or the baseline is not green
        exit 2  an input is missing

A repair is worth nothing until the thing it repaired can be put back and caught. Four
defects were repaired on 2026-12-21, and a fifth arm was added the same day -- three reported by SEMER on 2026-12-19 against head
8db01603, one found by this seat running the certificate from a plain checkout. Each is
reverted here, one at a time, on a pristine copy, and the row that is supposed to notice
must go red -- and the baseline must be green in the SAME layout first, because on
2026-12-18 this seat scored two guards as covered on an exit 1 that came from a probe run
where the subject could not resolve, with no mutation in it at all.
"""
import json, os, pathlib, re, shutil, subprocess, sys, tempfile

CERT = 'claude_rev_143_cards.py'
RESULTS = []


def run_cert(lib, res, script, no_arms=False):
    env = {**os.environ}
    if no_arms:
        env['ARGO_REV143_NO_ARMS'] = '1'
    r = subprocess.run([sys.executable, '-I', '-B', str(script), str(lib), str(res)],
                       capture_output=True, text=True, env=env)
    return r.returncode, r.stdout


def row(out, needle):
    """PASS / FAIL / absent, for the one scored row whose text contains needle."""
    hit = [l.strip() for l in out.splitlines() if needle in l and l.strip()[:4] in ('PASS', 'FAIL')]
    if not hit:
        return 'absent'
    return hit[0][:4]


def record(tag, ok, detail):
    RESULTS.append((tag, ok, detail))
    print('  %-5s %-58s %s' % ('FIRED' if ok else 'MISSED', tag, detail))


def mutate_text(src, dst, old, new, tag):
    """Copy src to dst with exactly one replacement. Refuses an inert edit."""
    s = pathlib.Path(src).read_text()
    if s.count(old) != 1:
        print('  ABORT %s: anchor occurs %d times -- the mutation would be inert, which is '
              'NOT evidence about the guard' % (tag, s.count(old)))
        sys.exit(2)
    pathlib.Path(dst).write_text(s.replace(old, new))


def mutate_text_many(src, dst, pairs, tag):
    """Copy src to dst with several single-occurrence replacements, or abort.

    Added 2026-12-21. M3 needed it: removing the shallow prerequisite ALONE is inert on
    the fixture arm I builds, because a second, independent guard covers the same case,
    and an inert mutation reported as a missed arm is a false finding.
    """
    s = pathlib.Path(src).read_text()
    for old, _new in pairs:
        if s.count(old) != 1:
            print('  ABORT %s: anchor occurs %d times -- the mutation would be inert, which '
                  'is NOT evidence about the guard' % (tag, s.count(old)))
            sys.exit(2)
    for old, new in pairs:
        s = s.replace(old, new)
    pathlib.Path(dst).write_text(s)


def main(argv):
    if len(argv) < 3:
        print('UNVERIFIED: usage: %s LIBRARY_ROOT RESEARCH_CHECKOUT' % pathlib.Path(argv[0]).name)
        return 2
    lib, res = pathlib.Path(argv[1]).resolve(), pathlib.Path(argv[2]).resolve()
    cert = pathlib.Path(__file__).resolve().parent / CERT
    if not cert.is_file() or not (lib / 'cards').is_dir() or not (res / '.git').exists():
        print('UNVERIFIED: need the certificate beside this file, a Library root and a '
              'Research checkout with history')
        return 2
    if subprocess.run(['git', '-C', str(res), 'rev-parse', '--is-shallow-repository'],
                      capture_output=True, text=True).stdout.strip() != 'false':
        print('UNVERIFIED: the Research checkout is shallow; the baseline cannot be green, '
              'so no mutation here would mean anything')
        return 2

    with tempfile.TemporaryDirectory() as td:
        td = pathlib.Path(td)

        print('baseline, same layout, no mutation')
        rc, out = run_cert(lib, res, cert)
        base_ok = rc == 0 and 'LIB143_REVIEW=PASS' in out
        print('  %-5s baseline is green before anything is weakened%s'
              % ('OK' if base_ok else 'BAD', '' if base_ok else '  [exit %d]' % rc))
        if not base_ok:
            print('\nREFUSING TO SCORE: an unmutated baseline that is not green cannot tell a '
                  'caught mutation from a broken layout.')
            print('REPAIR_ARMS=UNVERIFIED')
            return 2

        print('\nM1 (SEMER, section 3): put the aggregate proxy back in the DATA -- strip the')
        print('    Arabic from one of the three named cards and let unrelated cards supply the')
        print('    growth. The old predicate passed this; the per-card one must not.')
        gw = td / 'lib-m1'
        cl = subprocess.run(['git', 'clone', '--quiet', '--no-local', 'file://%s' % lib, str(gw)],
                            capture_output=True, text=True)
        if cl.returncode != 0:
            print('  ABORT M1: could not clone the Library'); return 2
        cards = json.loads((gw / 'cards' / 'mergeability-snapshot-is-not-merge-refusal-20261215.json'
                            ).read_text())
        def de_arabic(o):
            if isinstance(o, dict):
                return {k: de_arabic(v) for k, v in o.items()}
            if isinstance(o, list):
                return [de_arabic(v) for v in o]
            if isinstance(o, str):
                return re.sub(r'[\u0600-\u06ff\u0750-\u077f\ufb50-\ufdff\ufe70-\ufeff]', 'x', o)
            return o
        tgt = gw / 'cards' / 'mergeability-snapshot-is-not-merge-refusal-20261215.json'
        tgt.write_text(json.dumps(de_arabic(cards), ensure_ascii=False))
        # unrelated Arabic, so the AGGREGATE still grows exactly as the old predicate wanted
        donor = json.loads((gw / 'cards' /
                            'retrieval-vocabulary-coverage-not-language-alone-20261215.json').read_text())
        for i in range(3):
            d = dict(donor); d['id'] = 'zz-unrelated-arabic-filler-%d' % i
            (gw / 'cards' / ('%s.json' % d['id'])).write_text(json.dumps(d, ensure_ascii=False))
        rc, out = run_cert(gw, res, cert, no_arms=True)
        r = row(out, 'asked card by card')
        record('M1 section 3 notices a target card without Arabic', r == 'FAIL',
               'row=%s, exit %d' % (r, rc))

        print('\nM2 (SEMER, section 5b): revert narration_5b to the branch that selected on')
        print('    concept evidence. Arm G must go red.')
        m2 = td / 'cert_m2.py'
        mutate_text(cert, m2,
                    """    if hits == 0:
        return 'no-hit'
    if concept_hits:
        return 'hit-with-concept-evidence'
    return 'hit-lexical-only'""",
                    """    if concept_hits:
        return 'hit-with-concept-evidence'
    return 'no-hit'""", 'M2')
        rc, out = run_cert(lib, res, m2)
        r = row(out, 'arm G:')
        record('M2 arm G notices the old concept-selected branch', r == 'FAIL',
               'row=%s, exit %d' % (r, rc))

        print('\nM3 (CLAUDE, section 2): take away section 2\'s protection against an')
        print('    incomplete tree. Arm I must go red -- without it a tree that cannot answer')
        print('    the ancestry question scores card 1 as WRONG instead of unverified.')
        print('    TWO sites, because one is not enough, and that is a measurement:')
        print('      * removing the shallow prerequisite ALONE leaves exit 2 intact on this')
        print('        fixture. Driven 2026-12-21: in the depth-1 clone arm I builds, the')
        print('        merge commit is ABSENT, so git answers 128 ("Not a valid commit name")')
        print('        and the `rc not in (0, 1)` refusal produces the same exit 2 by itself.')
        print('        Reported on 2026-12-19 as "arm I MISSED"; it was an INERT MUTATION, not')
        print('        a dead arm, and the two are different findings.')
        print('      * a fixture where git answers a confident wrong 1 could not be rebuilt')
        print('        today: a fresh depth-50 clone of this repository answers 0, correctly.')
        print('        The boundary set that produced the original 1 was in this session\'s own')
        print('        shallow clone, which has since been unshallowed. So the prerequisite is')
        print('        kept as cheap insurance and its SPECIFIC protection is UNVERIFIED by any')
        print('        fixture this validator can build -- stated, not scored as covered.')
        m3 = td / 'cert_m3.py'
        mutate_text_many(cert, m3, [
            ("""    if shallow != 'false':""", """    if False:"""),
            ("""        if rc not in (0, 1):""", """        if False:"""),
        ], 'M3')
        rc, out = run_cert(lib, res, m3)
        r = row(out, 'arm I:')
        record('M3 arm I notices section 2 losing its incomplete-tree guards', r == 'FAIL',
               'row=%s, exit %d' % (r, rc))

        print('\nM4 (SEMER, section 4): bind card 3 back to the LIVE guard. Arm H must go red')
        print('    once a repaired index can falsify a historical claim.')
        m4 = td / 'cert_m4.py'
        mutate_text(cert, m4,
                    """    say(rc_then == 1 and 'RESEARCH_INDEX=FAIL' in out_then,""",
                    """    _lv = subprocess.run([sys.executable, '-I', 'tools/check_research_index.py'],
                         cwd=str(lib), capture_output=True, text=True)
    say(_lv.returncode == 1 and 'RESEARCH_INDEX=FAIL' in _lv.stdout,""", 'M4')
        rc, out = run_cert(lib, res, m4)
        r = row(out, 'arm H:')
        record('M4 arm H notices card 3 rebound to the live index', r == 'FAIL',
               'row=%s, exit %d' % (r, rc))

        print('\nM5 (SEMER, 2026-12-21 00:02Z, #210 comment 7897191296): defeat the LIVE')
        print('    per-card predicate at its own site. Arm F must go red.')
        print('    Why this arm exists: until 2026-12-21 arm F wrote both predicates INLINE,')
        print('    so it passed on every version of section 3. SEMER mutated')
        print('    all(per_card.values()) -> True and the certificate stayed green with arm F')
        print('    PASS; reproduced here before the repair, and with M1\'s data edit on top the')
        print('    live row went FAIL -> PASS while arm F still read PASS. Finding 2 was')
        print('    protected only by M1. The predicate now lives in one function that the live')
        print('    path and arm F both call, so this mutation reaches both.')
        m5 = td / 'cert_m5.py'
        mutate_text(cert, m5,
                    """    return (len(per) == expect and all(per.values())), per""",
                    """    return (len(per) == expect and True), per""", 'M5')
        rc, out = run_cert(lib, res, m5)
        r = row(out, 'arm F:')
        record('M5 arm F notices the live per-card predicate being defeated', r == 'FAIL',
               'row=%s, exit %d' % (r, rc))

    fired = sum(1 for _, ok, _ in RESULTS if ok)
    print('\n%d of %d mutations were caught by the row meant to catch them.' % (fired, len(RESULTS)))
    print('REPAIR_ARMS=' + ('PASS' if fired == len(RESULTS) else 'FAIL'))
    print('SCOPE: that each repaired row goes red when ITS OWN defect is put back, with a')
    print('  green baseline in the same layout. Not that the certificate is complete, and not')
    print('  that any card\'s lesson transfers.')
    return 0 if fired == len(RESULTS) else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
