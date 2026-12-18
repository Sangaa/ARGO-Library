#!/usr/bin/env python3
"""Review certificate for ARGO-Library #154 -- HORUS's rejection-control card.

WHAT IT ASKS. The card says HORUS's integrated receipt experiment "rejected a
tampered batch containing three rows when two were required", and that "the
rejection did not isolate signature checking because identity count could reject
first". Both halves are statements about a fixture that exists in the repository,
so both can be measured rather than believed. This file measures them, then
attacks the correction the card offers: each of the four assertions in
`tamper_control.py` is put under a mutation of the subject that SHOULD fire it.

WHY A POSITIVE CONTROL IS HERE. Reporting "no identity confound" is worthless if
the probe could not see one. Row C3 builds the three-row batch the card describes
and requires the identity gate to refuse it. Without that row, C1-C2 are a blind
probe, and a blind probe's silence is not evidence.

WHY THE SUBJECT IS TRUNCATED. `integrated_probe.py` runs its whole suite at import
time, so a mutation that breaks `accept()` fires that suite's own assertion before
`tamper_control.py` reaches an arm of its own. The function definitions are
therefore taken VERBATIM from the file, cut at the driver line, and the control's
assertion sequence is replayed against them in a fresh tree per arm. That is a
real narrowing: it attributes an arm to the control rather than to the import, and
it does not prove the shipped file exits zero. That claim is separate and is made
by re-running the shipped file and diffing its stdout against the committed log,
which this seat did and which rows A1-A2 pin by blob identity instead.

INPUT. A checkout containing `tools/horus_receipt_integration/`:

    python3 claude_rev_154_rejection_control.py <research-checkout>

With no argument it looks for a sibling research checkout by relative path only;
no absolute path is printed or stored, so the log reproduces from any root.
A missing tree, an unparsable fixture or a mutation that changes no byte is
UNVERIFIED with exit 2 -- never a pass. A verdict needs something to have been read.

EXIT: 0 every row ok | 1 one or more [FAIL] | 2 UNVERIFIED.
"""
import ast, hashlib, os, pathlib, subprocess, sys, tempfile

CARD_SOURCE_BLOB = "c21d7f10917c56e4171f1826aa6a8b703163dd10"
CARD_LOG_BLOB = "6837062eeb86a9cad09010e4fd53e1f4c208f43c"
SUBDIR = pathlib.PurePosixPath("tools/horus_receipt_integration")
rows = []


def row(tag, ok, detail):
    rows.append((tag, bool(ok)))
    print(f"[{'ok  ' if ok else 'FAIL'}] {tag}: {detail}")


def unverified(why):
    print(f"\nUNVERIFIED: {why}")
    print("RESULT=UNVERIFIED. Not a pass and not a failure: nothing was measured.")
    sys.exit(2)


def blob_hash(b: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()


def find_tree(argv):
    """An EXPLICIT argument is never replaced by a guess.

    The first version of this file fell back to a sibling checkout when the path
    it was GIVEN did not exist, so `... /nonexistent` returned a clean PASS over a
    tree the caller never named. Its own must-fail arm caught that. A named root
    that contributed nothing is UNVERIFIED, which is the rule these tools encode.
    """
    here = pathlib.Path(__file__).resolve().parent
    if len(argv) > 1:
        c = pathlib.Path(argv[1])
        c = c if c.name == "horus_receipt_integration" else c / SUBDIR
        return c if (c / "integrated_probe.py").is_file() else None
    for c in (here.parent / SUBDIR, here.parent.parent / "ARGO-Research" / SUBDIR):
        if (c / "integrated_probe.py").is_file():
            return c
    return None


def tamper_rows(src_text):
    """Row count of the 'tamper' case, read from the literal rather than grepped."""
    tree = ast.parse(src_text)
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(
                getattr(t, "id", None) == "cases" for t in node.targets):
            for elt in node.value.elts:
                if isinstance(elt.elts[0], ast.Constant) and elt.elts[0].value == "tamper":
                    return len(elt.elts[1].elts)
    return None


HARNESS = '''
import pathlib, sqlite3, sys, tempfile
from subject_lib import run, accept, sign
with tempfile.TemporaryDirectory() as d:
    db = pathlib.Path(d)/'state.db'
    with sqlite3.connect(db) as con:
        con.execute('CREATE TABLE used(c TEXT,i TEXT,PRIMARY KEY(c,i))')
    a,b = [run(i,'fresh') for i in ('A','B')]
    fake = {**b[0], 'stdout':'fake'}
    try: assert not accept(db,[a,(fake,b[1])],'fresh')
    except AssertionError: print('ARM1_REJECTION'); sys.exit(1)
    with sqlite3.connect(db) as con:
        try: assert con.execute('SELECT count(*) FROM used').fetchone()[0]==0
        except AssertionError: print('ARM2_NO_SIDE_EFFECT'); sys.exit(1)
    try: assert accept(db,[a,b],'fresh')
    except AssertionError: print('ARM3_RECOVERY'); sys.exit(1)
    x,y = [run(i,'next') for i in ('A','B')]
    forged = {**y[0], 'stdout':'fake'}
    try: assert accept(db,[x,(forged,sign(forged))],'next')
    except AssertionError: print('ARM4_FORGERY_ACCEPTED'); sys.exit(1)
    print('BASELINE_GREEN')
'''

ATTRIB = '''
import hmac, sys
import subject_lib as S
a,b=[S.run(i,'1') for i in S.plan]; x,y=[S.run(i,'2') for i in S.plan]
fake={**y[0],'stdout':'fake'}
def report(rows,c,label):
    idgate = sorted(r['id'] for r,t in rows)==sorted(S.plan)
    bad=[]
    for r,t in rows:
        if r['cycle']!=c: bad.append('cycle')
        if r['rc']!=0: bad.append('rc')
        if r['source']!=S.digest(S.plan[r['id']].encode()): bad.append('source')
        if not hmac.compare_digest(t,S.sign(r)): bad.append('hmac')
    print(f"{label}|rows={len(rows)}|idgate={idgate}|failing={sorted(set(bad))}")
report([(fake,y[1]),x],'2','FIXTURE')       # the shipped tamper case, verbatim
report([(fake,y[1]),x,a],'2','POSCONTROL')  # the three-row batch the card describes
'''

MUTATIONS = {
    "M1_drop_hmac_verification": ("and hmac.compare_digest(t,sign(r))", "and True",
                                  "ARM1_REJECTION"),
    "M2_insert_before_validation": (
        "if sorted(r['id'] for r,t in rows)!=sorted(plan): return False",
        "con0=sqlite3.connect(db)\n try:\n  con0.executemany('INSERT INTO used VALUES (?,?)',"
        "[(c,r['id']) for r,t in rows]); con0.commit()\n except Exception: pass\n con0.close()\n"
        " if sorted(r['id'] for r,t in rows)!=sorted(plan): return False",
        "ARM2_NO_SIDE_EFFECT"),
    "M3_break_identity_gate": (
        "if sorted(r['id'] for r,t in rows)!=sorted(plan): return False",
        "if True: return False", "ARM3_RECOVERY"),
    "M4_close_forgery_hole": (
        "and hmac.compare_digest(t,sign(r))",
        "and hmac.compare_digest(t,sign(r)) and r['stdout']==digest(subprocess.run("
        "[sys.executable,'-I','-c',plan[r['id']]],capture_output=True).stdout)",
        "ARM4_FORGERY_ACCEPTED"),
}


def run_in(tree, lib_src, script):
    with tempfile.TemporaryDirectory() as t:
        (pathlib.Path(t) / "subject_lib.py").write_text(lib_src)
        (pathlib.Path(t) / "h.py").write_text(script)
        p = subprocess.run([sys.executable, "h.py"], cwd=t, capture_output=True, text=True)
        out = (p.stdout + p.stderr).strip().splitlines()
        return p.returncode, (out[-1] if out else "")


def main():
    tree = find_tree(sys.argv)
    if tree is None:
        unverified("no checkout containing tools/horus_receipt_integration/ was given or found")
    ip = tree / "integrated_probe.py"
    tc = tree / "tamper_control.py"
    lg = tree / "tamper_control.log"
    for f in (ip, tc, lg):
        if not f.is_file():
            unverified(f"missing {f.name}")

    print(f"subject    : {SUBDIR}/  (read by relative path; no absolute path recorded)")
    print(f"python     : {sys.version.split()[0]}\n")

    # A. the card's own anchors
    row("A1 tamper_control.py blob == card", blob_hash(tc.read_bytes()) == CARD_SOURCE_BLOB,
        f"measured {blob_hash(tc.read_bytes())[:12]}, card cites {CARD_SOURCE_BLOB[:12]}")
    row("A2 tamper_control.log blob == card", blob_hash(lg.read_bytes()) == CARD_LOG_BLOB,
        f"measured {blob_hash(lg.read_bytes())[:12]}, card cites {CARD_LOG_BLOB[:12]}")

    # B. the card's factual claim about the fixture
    src = ip.read_text()
    n = tamper_rows(src)
    if n is None:
        unverified("the 'tamper' case could not be parsed out of integrated_probe.py")
    row("B1 tamper fixture row count", n == 2,
        f"the shipped fixture carries {n} row(s); the card says three")

    lib = src.split("with tempfile.TemporaryDirectory() as d:")[0]
    if lib == src or "def accept" not in lib:
        unverified("integrated_probe.py did not split into functions and driver as expected")
    fields = {}
    with tempfile.TemporaryDirectory() as t:
        (pathlib.Path(t) / "subject_lib.py").write_text(lib)
        (pathlib.Path(t) / "h.py").write_text(ATTRIB)
        p = subprocess.run([sys.executable, "h.py"], cwd=t, capture_output=True, text=True)
        if p.returncode != 0:
            unverified("the predicate-attribution probe did not run")
        for ln in p.stdout.strip().splitlines():
            k, *rest = ln.split("|")
            fields[k] = dict(x.split("=", 1) for x in rest)
    if "FIXTURE" not in fields or "POSCONTROL" not in fields:
        unverified("the attribution probe produced no FIXTURE/POSCONTROL line")

    f = fields["FIXTURE"]
    row("C1 identity gate passes on the fixture", f["idgate"] == "True",
        f"idgate={f['idgate']} -- so identity count cannot reject first, as the card says it could")
    row("C2 HMAC is the only refusing predicate", f["failing"] == "['hmac']",
        f"failing predicates = {f['failing']}")
    pc = fields["POSCONTROL"]
    row("C3 POSITIVE CONTROL: probe can see a confound", pc["idgate"] == "False",
        f"three-row batch -> idgate={pc['idgate']}; C1-C2 are therefore not blind")

    # D. the correction's four arms, each under a mutation that should fire it
    rc0, got0 = run_in(tree, lib, HARNESS)
    row("D0 baseline: all four arms green", rc0 == 0 and got0 == "BASELINE_GREEN",
        f"exit={rc0} {got0}")
    for name, (old, new, expect) in MUTATIONS.items():
        if lib.count(old) != 1:
            unverified(f"{name}: anchor is not unique ({lib.count(old)} occurrences)")
        mut = lib.replace(old, new)
        if mut == lib:
            unverified(f"{name}: MUTATION INERT -- changed no byte")
        rcm, gotm = run_in(tree, mut, HARNESS)
        row(f"D {name}", rcm == 1 and gotm == expect,
            f"exit={rcm} fired={gotm or '(none)'}, expected {expect}")

    bad = [t for t, ok in rows if not ok]
    print(f"\n{len(rows) - len(bad)}/{len(rows)} rows ok")
    print("SCOPE: blob identity, the fixture's row count and refusing predicate, and whether")
    print("  each of the control's four assertions is load-bearing. It says NOTHING about the")
    print("  HMAC construction, the other probes in the lane, the card's antecedent credits,")
    print("  or any Python other than the one printed above.")
    print(f"REV_154={'PASS' if not bad else f'FAIL ({len(bad)})'}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
