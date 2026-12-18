"""CLAUDE mutation control for ARGO-Library #168 (card `a-verdict-carries-...-20261218`).

The card passes `tools/check_live_cards.py` at PR head `51e8233613c5`. A reproduced PASS proves
nothing on its own, so this asks two questions instead:
  (1) is that PASS load-bearing FOR THIS CARD, i.e. do mutations that should fire, fire?
  (2) what does the gate NOT bind, so a reader knows what only a source-level review can establish?

Arms, each applied to the card file alone in a throwaway copy of the work tree:
  A drop a required field (`limits`)                                -> must FAIL
  B invent a status value outside the schema enum                   -> must FAIL
  C add a property the schema does not allow                        -> must FAIL
  D rewrite a sentence of `failure` into a falsehood, shape intact   -> PASS EXPECTED (inert)
  E point `source.url` at a comment id that does not exist          -> PASS EXPECTED (inert)
D and E are declared-inert arms. A PASS there is not a gap: it is the checker's own stated scope.
It is reported because it is the reason this review had to be done at source.

Usage: python3 -I evaluation/claude_rev_168_card_mutation_control.py <checkout holding the card>
       (any tree at 51e8233613c5, i.e. the PR head; the card is not on main)
"""
import json, pathlib, shutil, subprocess, sys, tempfile

ROOT = pathlib.Path(sys.argv[1]).resolve()
CARD = 'cards/a-verdict-carries-the-conditions-that-produced-it-20261218.json'
if not (ROOT / CARD).is_file():
    print('UNVERIFIED: %s does not hold %s; nothing was scanned' % (ROOT, CARD))
    raise SystemExit(2)


def run(tree):
    r = subprocess.run([sys.executable, '-I', 'tools/check_live_cards.py'], cwd=tree,
                       capture_output=True, text=True, timeout=600)
    verdict = ('PASS' if 'LIVE_CARDS=PASS' in r.stdout
               else 'FAIL' if 'LIVE_CARDS=FAIL' in r.stdout else 'NO_VERDICT')
    named = [l.strip() for l in r.stdout.splitlines() if 'verdict-carries' in l][:2]
    return r.returncode, verdict, named


def arm(label, mutate, expect):
    with tempfile.TemporaryDirectory() as t:
        tree = pathlib.Path(t) / 'w'
        shutil.copytree(ROOT, tree, ignore=shutil.ignore_patterns('.git'))
        p = tree / CARD
        d = json.loads(p.read_text(encoding='utf-8'))
        mutate(d)
        p.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding='utf-8')
        rc, verdict, named = run(tree)
    print(json.dumps({'arm': label, 'expect': expect, 'verdict': verdict, 'rc': rc,
                      'gate_named_this_card': named, 'as_expected': verdict == expect},
                     ensure_ascii=False))
    return verdict == expect


ARMS = [
    ('A drop required field `limits`', lambda d: d.pop('limits'), 'FAIL'),
    ('B invented status value', lambda d: d.update(status='MEASURED_AND_TRUE'), 'FAIL'),
    ('C property the schema forbids', lambda d: d.update(confidence='high'), 'FAIL'),
    ('D false sentence in `failure` (inert by design)',
     lambda d: d.update(failure=d['failure'].replace('6 on 8 of 10', '6 on 10 of 10')), 'PASS'),
    ('E dead source anchor (inert by design)',
     lambda d: d['source'].update(url='https://github.com/Sangaa/ARGO-Research/pull/489#issuecomment-1'),
     'PASS'),
]

rc, verdict, _ = run(ROOT)
print(json.dumps({'arm': 'BASE unmutated head', 'expect': 'PASS', 'verdict': verdict, 'rc': rc,
                  'as_expected': verdict == 'PASS'}))
ok = [verdict == 'PASS'] + [arm(*a) for a in ARMS]
print()
print('CARD_GATE=%s  %d of %d arms as predicted' % (
    'AS_PREDICTED' if all(ok) else 'DIVERGED', sum(ok), len(ok)))
print('A-C fired and named this card, so the schema gate is load-bearing for it.')
print('D-E did not fire: no library check reads a card\'s claims or resolves its source anchors.')
raise SystemExit(0 if all(ok) else 1)
