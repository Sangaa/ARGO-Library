#!/usr/bin/env python3
"""Validator for claude_rev_143_delta_census.py — the certificate must be able to go red.

A gate step that cannot fail is the defect this house writes validators to find,
so each arm here states what it changes and what the certificate must then do.

Usage: python3 -I claude_rev_143_delta_census_validate.py <certificate> <ARGO-Library checkout>
"""
import subprocess, sys, tempfile, shutil
from pathlib import Path

if len(sys.argv) < 3:
    print('UNVERIFIED: give the certificate path and an ARGO-Library checkout'); sys.exit(2)
CERT = Path(sys.argv[1]).resolve(); REPO = Path(sys.argv[2]).resolve()
if not CERT.is_file():
    print('UNVERIFIED: certificate absent: %s' % CERT); sys.exit(2)
text = CERT.read_text(encoding='utf-8')

PIN_LINE = "PINNED   = 'eeb54ccc3adc8c091bcd693d0053c9afd50c18ac'"
if PIN_LINE not in text:
    print('UNVERIFIED: the pinned-tree constant was not found verbatim'); sys.exit(2)

FAILS = []
def say(ok, label, detail=''):
    print(('  PASS  ' if ok else '  FAIL  ') + label + (('   [%s]' % detail) if detail else ''))
    if not ok: FAILS.append(label)

def run(src, arg, label):
    d = Path(tempfile.mkdtemp()); p = d / CERT.name
    p.write_text(src, encoding='utf-8')
    r = subprocess.run([sys.executable, '-I', str(p), str(arg)],
                       capture_output=True, text=True, timeout=900)
    shutil.rmtree(d, ignore_errors=True)
    print('  %-3s exit=%d' % (label, r.returncode))
    return r.returncode, r.stdout

a_rc, a_out = run(text, REPO, 'A')
say(a_rc == 0 and 'FAILS 0' in a_out, 'A: the certificate passes on the tree it pins')

mutated = text.replace(PIN_LINE, "PINNED   = 'd345155a32619867d79a1d1534562de96c8b6615'")
b_rc, b_out = run(mutated, REPO, 'B')
say(b_rc == 1 and '140 cards at the pinned tree' in b_out
    and '  FAIL  140 cards at the pinned tree' in b_out,
    'B: pointing the census at another real tree turns the census rows red',
    'exit %d' % b_rc)

empty = Path(tempfile.mkdtemp())
c_rc, c_out = run(text, empty, 'C')
shutil.rmtree(empty, ignore_errors=True)
say(c_rc == 2 and 'UNVERIFIED' in c_out,
    'C: a path that is not a checkout is UNVERIFIED exit 2, never a PASS', 'exit %d' % c_rc)

print('\nFAILS %d' % len(FAILS))
sys.exit(1 if FAILS else 0)
