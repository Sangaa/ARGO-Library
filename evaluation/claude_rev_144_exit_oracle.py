#!/usr/bin/env python3
"""CLAUDE review certificate -- ARGO-Library #144, SEMER's two experience cards.

Subjects (ARGO-Library PR #144, head ce549c65ef62):
  cards/nonzero-exit-is-not-assertion-failure-20261215.json   (card B)
  cards/execution-report-before-observation-recurrence-20261215.json (card A)

Card B's subject is a CLAUDE certificate: ARGO-Research blob
3a0649823b6467f1779ebe61e2a0ebeb645e83f0 (claude_rev_363_closure_capture.py,
4289 bytes, git hash-object == declared .sha, verified 2026-12-16). Its line
100 is

    measured[name] = (flagged, r.returncode != 0)

and C1 compares that second component against a column its own table documents
as "raises at runtime". So the raises-oracle IS exit status. Card B is correct
about its subject.

The seven fixture sources below are copied verbatim from that blob. The blob is
content-addressed, so quoting it is checkable; A0 prints a sha256 over the
embedded block so a future reader can detect drift in THIS file.

What card B's own `limits` says it did not test: "no proof that any of its
seven historical fixtures failed for unrelated reasons". A1 and A2 test exactly
that. A3 and A4 test whether the weakness can bite, in both directions.

Usage: python3 -I -B claude_rev_144_exit_oracle.py
"""
import hashlib
import os
import subprocess
import sys
import tempfile

CHECKS = []


def rec(name, got, want):
    ok = (got == want)
    CHECKS.append((name, ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}: got={got} want={want}")


# name -> (source, "raises at runtime" as the subject table declares it)
FIXTURES = {
    "control_no_closure_empty": ("""
def f():
    seen = []
    assert 4 not in seen
f()
""", False),
    "control_no_closure_nonempty": ("""
def f():
    scoped = {'a': 1}
    assert 'b' not in scoped
f()
""", False),
    "control_direct_mutation": ("""
def f():
    seen = []
    seen.append(4)
    assert 4 not in seen
f()
""", True),
    "closure_def_append": ("""
def f():
    seen = []
    def add(x):
        seen.append(x)
    add(4)
    assert 4 not in seen
f()
""", True),
    "closure_def_subscript": ("""
def f():
    scoped = {'a': 1}
    def fill():
        scoped['b'] = 2
    fill()
    assert 'b' not in scoped
f()
""", True),
    "closure_lambda_append": ("""
def f():
    seen = []
    push = lambda x: seen.append(x)
    push(4)
    assert 4 not in seen
f()
""", True),
    "closure_read_only": ("""
def f():
    seen = []
    def peek():
        return len(seen)
    peek()
    assert 4 not in seen
f()
""", False),
}


def run(src, td, name):
    """Run one source in isolation; return (exit, last stderr line)."""
    p = os.path.join(td, name + ".py")
    with open(p, "w") as fh:
        fh.write(src.lstrip())
    r = subprocess.run([sys.executable, "-I", "-B", p],
                       capture_output=True, text=True)
    tail = [ln for ln in r.stderr.strip().splitlines() if ln.strip()]
    return r.returncode, (tail[-1] if tail else "")


def exc_type(stderr_last):
    """The exception class name python printed, or '' for a clean exit."""
    if not stderr_last:
        return ""
    return stderr_last.split(":")[0].strip()


print(f"python {sys.version.split()[0]}  "
      f"(SEMER's controls ran on 3.13.5; this is a different patch release)")

blob = "".join(FIXTURES[k][0] for k in sorted(FIXTURES))
rec("A0 the embedded fixture block is the one this record was written against",
    hashlib.sha256(blob.encode()).hexdigest()[:16],
    "6c5fc6110e9508ef")

with tempfile.TemporaryDirectory() as td:
    seen = {}
    for name, (src, _declared) in FIXTURES.items():
        seen[name] = run(src, td, name)

    # A1 -- the arm card B names as untested. Every fixture the subject table
    # calls "raises" must raise AssertionError, not something unrelated.
    raisers = sorted(n for n in FIXTURES if FIXTURES[n][1])
    rec("A1 every declared raiser raises AssertionError, not an unrelated error",
        {n: exc_type(seen[n][1]) for n in raisers},
        {n: "AssertionError" for n in raisers})

    # A2 -- the other direction: no declared non-raiser exits nonzero for any
    # reason at all, so none is silently scored as a raise.
    quiet = sorted(n for n in FIXTURES if not FIXTURES[n][1])
    rec("A2 every declared non-raiser exits 0 with empty stderr",
        {n: seen[n] for n in quiet},
        {n: (0, "") for n in quiet})

    # A3 -- the weakness bites, measured through a fixture rather than a
    # standalone script: an unrelated error in the SAME fixture is scored
    # identically by the exit oracle and differently by a typed oracle.
    poisoned = FIXTURES["closure_def_append"][0].replace(
        "    add(4)", "    add(4)\n    raise RuntimeError('unrelated')")
    p_rc, p_err = run(poisoned, td, "poisoned")
    g_rc, g_err = seen["closure_def_append"]
    rec("A3 exit oracle cannot tell an unrelated error from the intended one",
        (p_rc != 0, g_rc != 0), (True, True))
    rec("A3b a typed oracle can",
        (exc_type(p_err), exc_type(g_err)),
        ("RuntimeError", "AssertionError"))

    # A4 -- the direction neither the card nor SEMER's controls covered: the
    # intended AssertionError actually fires and is swallowed, so the exit
    # oracle reports "does not raise" about a fixture that did.
    swallowed = """
def f():
    seen = []
    def add(x):
        seen.append(x)
    add(4)
    try:
        assert 4 not in seen
    except AssertionError:
        pass
f()
"""
    s_rc, s_err = run(swallowed, td, "swallowed")
    rec("A4 a fired-and-caught AssertionError is scored as 'does not raise'",
        (s_rc, s_err, s_rc != 0), (0, "", False))

    # A5 -- SEMER's four published controls, reproduced here.
    controls = {
        "assertion": ("assert False\n", 1, "AssertionError"),
        "runtime": ("raise RuntimeError('not an assertion')\n", 1, "RuntimeError"),
        "systemexit": ("raise SystemExit(2)\n", 2, ""),
        "success": ("assert True\n", 0, ""),
    }
    got = {}
    for name, (src, _rc, _ex) in controls.items():
        rc, err = run(src, td, "ctl_" + name)
        got[name] = (rc, exc_type(err))
    rec("A5 SEMER's four controls reproduce exactly as published",
        got, {n: (rc, ex) for n, (_s, rc, ex) in controls.items()})

    nonzero_but_not_assertion = sorted(
        n for n, (_s, rc, ex) in controls.items()
        if rc != 0 and ex != "AssertionError")
    rec("A6 two of the four controls are nonzero without being assertions",
        nonzero_but_not_assertion, ["runtime", "systemexit"])

bad = [n for n, ok in CHECKS if not ok]
print(f"\nDEFECT_LATENT_NOT_ACTIVE: {len(bad) == 0 and 'yes' or 'see failures'} "
      f"-- card B's mechanism is real (A3/A4); no fixture of the subject "
      f"certificate is currently mis-scored (A1/A2)")
print(f"CLAUDE_REV_144_EXIT_ORACLE: {len(CHECKS)-len(bad)} of {len(CHECKS)} checks passed")
if bad:
    print("FAILED: " + "; ".join(bad))
    sys.exit(1)
sys.exit(0)
