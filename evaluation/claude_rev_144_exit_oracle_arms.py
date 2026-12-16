#!/usr/bin/env python3
"""Mutation arms for claude_rev_144_exit_oracle.py -- does each check guard anything?

A certificate that passes proves nothing until each of its checks has been made
to fail on purpose. Every arm below mutates ONE thing the certificate reads,
in a throwaway copy, and requires that the named check turn red with a [FAIL]
row rather than a traceback. The repository tree is never mutated.

Each mutation asserts it applied exactly once before its result is believed --
an inert mutation reported as a gap is a false finding, not a finding.

Usage: python3 -I -B claude_rev_144_exit_oracle_arms.py [path-to-certificate]
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CERT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    HERE, "claude_rev_144_exit_oracle.py")

if not os.path.isfile(CERT):
    print(f"[FAIL] certificate not found at {CERT}: UNVERIFIED")
    sys.exit(2)

ORIGINAL = open(CERT).read()

# arm name -> (needle, replacement, the check id that must go red)
ARMS = [
    ("A0 fixture block edited",
     "    seen = []\n    seen.append(4)\n    assert 4 not in seen",
     "    seen = []\n    seen.append(5)\n    assert 5 not in seen",
     "A0"),
    ("A1 a non-raiser declared a raiser",
     '''    peek()
    assert 4 not in seen
f()
""", False),''',
     '''    peek()
    assert 4 not in seen
f()
""", True),''',
     "A1"),
    ("A2 a raiser declared a non-raiser",
     '''    seen.append(4)
    assert 4 not in seen
f()
""", True),''',
     '''    seen.append(4)
    assert 4 not in seen
f()
""", False),''',
     "A2"),
    ("A3 the poisoned fixture made to exit 0 instead",
     '"    add(4)", "    add(4)\\n    raise RuntimeError(\'unrelated\')")',
     '"    add(4)", "    pass")',
     "A3"),
    ("A3b the unrelated error made an assertion instead",
     "raise RuntimeError('unrelated')",
     "assert False, 'x'",
     "A3b"),
    ("A4 the catch removed, so the assertion escapes",
     "    except AssertionError:\n        pass",
     "    except ZeroDivisionError:\n        pass",
     "A4"),
    ("A5 a control's source changed under its published expectation",
     '"assertion": ("assert False\\n", 1, "AssertionError"),',
     '"assertion": ("assert True\\n", 1, "AssertionError"),',
     "A5"),
    ("A6 the unrelated-error control turned into an assertion",
     '"runtime": ("raise RuntimeError(\'not an assertion\')\\n", 1, "RuntimeError"),',
     '"runtime": ("assert False\\n", 1, "AssertionError"),',
     "A6"),
]

results = []
for label, needle, repl, check in ARMS:
    n = ORIGINAL.count(needle)
    if n != 1:
        results.append((label, check, f"MUTATION NOT UNIQUE ({n} matches)", None, None))
        continue
    mutated = ORIGINAL.replace(needle, repl, 1)
    if mutated == ORIGINAL:
        results.append((label, check, "MUTATION INERT", None, None))
        continue
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "cert.py")
        with open(p, "w") as fh:
            fh.write(mutated)
        r = subprocess.run([sys.executable, "-I", "-B", p],
                           capture_output=True, text=True)
    fails = [ln for ln in r.stdout.splitlines() if ln.startswith("[FAIL]")]
    hit = [ln for ln in fails if ln.startswith(f"[FAIL] {check} ")]
    traceback = "Traceback (most recent call last)" in r.stderr
    verdict = ("GUARD FIRES" if (r.returncode == 1 and hit and not traceback)
               else "NO GUARD")
    results.append((label, check, verdict, r.returncode,
                    ("traceback" if traceback else f"{len(fails)} FAIL row(s)")))

print(f"python {sys.version.split()[0]}")
print(f"certificate under test: {os.path.basename(CERT)}")
print(f"baseline bytes: {len(ORIGINAL)}\n")

bad = 0
for label, check, verdict, rc, detail in results:
    if verdict != "GUARD FIRES":
        bad += 1
    print(f"[{'PASS' if verdict == 'GUARD FIRES' else 'FAIL'}] {check} <- {label}: "
          f"{verdict} (exit={rc}, {detail})")

print(f"\nARMS {len(results)-bad} of {len(results)} checks have a guard that fires")
sys.exit(1 if bad else 0)
