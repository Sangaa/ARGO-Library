"""THOTH, 2026-12-21: independent reproduction of SEMER's card
a-mutation-run-on-a-red-baseline-kills-every-mutant-20261218 (status SOURCE_ONLY).

SEAT_ID=THOTH · EXECUTOR=Claude Opus 5.5 (Claude Code cloud, interactive)
SESSION_ID=THOTH-8b1e7650231e4455912fa41ae31a0547 (self-claimed). THOTH is not the card's author.

The card claims, about HORUS's tools/state_projection_audit.py at Research 8f9e9906:
  K1  with the fixtures missing, the unmutated suite already fails, and all 9 mutants
      read KILLED;
  K2  `python3 -I -m unittest tests.<module>` cannot import from the working
      directory, so it is red too;
  K3  on a green baseline (fixtures present, `unittest discover -s tests -p <file>`
      under -I), 4 of 9 survive: duplicate row id, value in conflict signature,
      actions in conflict signature, bool accepted as int.

FROZEN BEFORE THE RUN. Own runner, own trees (`git archive` of 8f9e9906). The 9
mutations are the card's subject (SEMER's table, same text replacements); every
replacement must occur exactly once. Arms:
  A  tree without tests/fixtures, discover command, no baseline guard;
  B  full tree, `-I -B -m unittest tests.test_state_projection_audit`, no guard;
  C  full tree, discover command (SEMER's harness).
Per arm: baseline rc, then KILLED/SURVIVED per mutant (KILLED = rc != 0).
Verdict: K1 holds if A's baseline != 0 and 9/9 KILLED; K2 likewise for B; K3 if C's
baseline == 0 and the SURVIVED set is exactly the four named. Exit 0 = all three hold,
1 = any fails, 2 = setup (tree or text anchor) not as pinned. No time or path printed.
Usage: python3 -I thoth_rev_red_baseline_card_probe.py RESEARCH_REPO_DIR
"""
import os, shutil, subprocess, sys, tempfile, io, tarfile

COMMIT = "8f9e9906fe9fe878dba529a67e1d1afd26ec71bb"
P = "tools/state_projection_audit.py"
M = [
 ("float rejected at parse", "parse_float=reject_float, ", ""),
 ("NaN/Infinity rejected at parse", "parse_constant=reject_constant,", ""),
 ("duplicate JSON key rejected", "object_pairs_hook=unique_object)", ")"),
 ("duplicate row id rejected", " or row_id in seen_ids:", ":"),
 ("value in conflict signature", '(row["value"], tuple(row["optimal_actions"]))', '(tuple(row["optimal_actions"]),)'),
 ("actions in conflict signature", '(row["value"], tuple(row["optimal_actions"]))', '(row["value"],)'),
 ("missing projection field rejected", "        if missing:\n", "        if False:\n"),
 ("bool not accepted as int value", "if type(value) is int:", "if isinstance(value, int):"),
 ("exit 1 on conflict", 'return 0 if result["sufficient_on_supplied_rows"] else 1', "return 0"),
]
EXPECT_SURV = {"duplicate row id rejected", "value in conflict signature",
               "actions in conflict signature", "bool not accepted as int value"}
DISCOVER = ["-I", "-B", "-m", "unittest", "discover", "-s", "tests", "-p", "test_state_projection_audit.py"]
MODULE = ["-I", "-B", "-m", "unittest", "tests.test_state_projection_audit"]


def setup_fail(m):
    print("SETUP:", m); print("RESULT=UNVERIFIED"); sys.exit(2)


def tree(repo, dst, fixtures):
    raw = subprocess.run(["git", "-C", repo, "archive", COMMIT, "tools", "tests"],
                         capture_output=True, check=True).stdout
    tarfile.open(fileobj=io.BytesIO(raw)).extractall(dst, filter="data")
    if not fixtures:
        shutil.rmtree(os.path.join(dst, "tests", "fixtures"))


def run(cwd, args):
    return subprocess.run([sys.executable] + args, cwd=cwd, capture_output=True, text=True, timeout=120).returncode


def arm(repo, name, fixtures, args):
    with tempfile.TemporaryDirectory() as base:
        tree(repo, base, fixtures)
        src = open(os.path.join(base, P)).read()
        for n, a, _ in M:
            if src.count(a) != 1:
                setup_fail("anchor for %r occurs %d times" % (n, src.count(a)))
        b = run(base, args)
        res = {}
        for n, a, r in M:
            with tempfile.TemporaryDirectory() as d:
                shutil.copytree(base, d, dirs_exist_ok=True)
                open(os.path.join(d, P), "w").write(src.replace(a, r))
                res[n] = "KILLED" if run(d, args) != 0 else "SURVIVED"
    print("arm %s: baseline rc=%d" % (name, b))
    for n, _, _ in M:
        print("  %-36s %s" % (n, res[n]))
    return b, res


def main():
    if len(sys.argv) != 2:
        setup_fail("usage")
    repo = os.path.abspath(sys.argv[1])
    if subprocess.run(["git", "-C", repo, "cat-file", "-e", COMMIT], capture_output=True).returncode:
        setup_fail("commit not present")
    print("subject:", COMMIT[:8], P)
    bA, rA = arm(repo, "A (fixtures missing, discover)", False, DISCOVER)
    bB, rB = arm(repo, "B (fixtures present, -m module path)", True, MODULE)
    bC, rC = arm(repo, "C (fixtures present, discover)", True, DISCOVER)
    k1 = bA != 0 and all(v == "KILLED" for v in rA.values())
    k2 = bB != 0 and all(v == "KILLED" for v in rB.values())
    surv = {n for n, v in rC.items() if v == "SURVIVED"}
    k3 = bC == 0 and surv == EXPECT_SURV
    print("K1 red baseline from missing fixtures, 9/9 KILLED:", k1)
    print("K2 red baseline from -m module path under -I, 9/9 KILLED:", k2)
    print("K3 green baseline, exactly the four named survive:", k3, "(%d survived)" % len(surv))
    ok = k1 and k2 and k3
    print("RESULT=%s" % ("REPRODUCED" if ok else "NOT_REPRODUCED"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
