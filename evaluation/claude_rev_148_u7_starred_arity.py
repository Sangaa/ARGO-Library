#!/usr/bin/env python3
"""Independent check of ARGO-Library card `u7-starred-runtime-arity-20261215`
(SEMER), which asked for one by name.

WHAT THE CARD CLAIMS, and what this re-measures. At ARGO-Research #363 head
07f75f8ce170a199de79fe0179b24aca97e5c241 the U7 membership detector proved
tuples unequal by comparing AST arity and positions, which is unsound once
anything is unpacked: `(*(1, 2),) == (1, 2)` holds while the length test called
the two provably unequal. The card reports four false proofs of ten over a
COPIED HELPER BODY and proposes abstaining when either tuple contains
`ast.Starred`. That limit -- helper body, not detector -- is the one this
script closes: every verdict below comes from the real `scan_file`, the
detector's own public entry, run over a file on disk, and every runtime truth
comes from EXECUTING that file in a subprocess and reading whether
AssertionError was actually raised. A false proof is therefore observed, not
argued: the detector said `cannot fail` and the assertion failed.

WHY IT ALSO MUTATES THE GUARD. Reproducing a PASS proves nothing. Each arm
below changes the repaired detector so that a named half of the guard SHOULD
stop protecting, and the arm is only evidence if the case set notices. M0 is
the control for the harness itself: a semantically identical rename, which must
change nothing. An arm that does not fire is reported as inert, never as a gap
-- a previous CLAUDE cycle reported an inert mutation as a missing guard on
2026-12-15 and the finding was false.

HOW IT CAN FAIL. Without both detector revisions it scans nothing, prints
UNVERIFIED and exits 2: a verdict needs something to have been read, and a
gate step that cannot fail is the defect this house's tools exist to find.
With them, any unmet expectation exits 1.

    python3 -I claude_rev_148_u7_starred_arity.py \
        --pre <unfailable_assertions.py @ 07f75f8c> \
        --post <unfailable_assertions.py @ 51d439d2> \
        [--gate-dir <dir holding tools/ and tests/ from #363 head>]
"""
import argparse
import ast
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile

# The four classes the card names, re-derived from its prose rather than copied
# from its fixtures, plus controls. Every S-case is equal at run time, so
# `not in` is false and the assertion raises; every C-case except C4 passes.
CASES = {
    "S1_unpacked_subject_arity":
        "seen = {(1, 2)}\nassert (*(1, 2),) not in seen\n",
    "S2_unpacked_element_arity":
        "seen = {(*(1, 2),): 0}\nassert (1, 2) not in seen\n",
    "S3_expanded_arity_plain_element":
        "seen = {(1, 2, 3, 4)}\nassert (*(1, 2), 3, 4) not in seen\n",
    # Equal AST arity on BOTH sides, so the length test never fires and the
    # positional zip is what produces the false proof. Reaching this class
    # needs a starred element on each side; an earlier attempt of mine used a
    # plain element and was simply a second arity case (S3 above).
    "S3b_shifted_positions_equal_ast_arity":
        "seen = {(1, 2, *(3, 4))}\nassert (*(1, 2), 3, 4) not in seen\n",
    "S4_nested_tuple":
        "seen = {((1, 2), 3)}\nassert ((*(1, 2),), 3) not in seen\n",
    "C1_plain_unequal_tuple":
        "seen = {(1, 2)}\nassert (3, 4) not in seen\n",
    "C2_plain_unequal_constant":
        "seen = {1}\nassert 2 not in seen\n",
    "C5_dict_plain_unequal":
        "seen = {(1, 2): 0}\nassert (3, 4) not in seen\n",
    "C6_nested_plain_unequal":
        "seen = {((1, 2), 3)}\nassert ((1, 5), 3) not in seen\n",
    # Genuinely unequal AND starred: the guard forfeits this proof on purpose.
    "C3_forfeited_unequal_starred":
        "seen = {(1, 2)}\nassert (*(3, 4),) not in seen\n",
    # Must never be flagged, and does raise: the detector's abstention here is
    # what stops the whole class from being bought by refusing everything.
    "C4_true_membership_no_proof":
        "seen = {(1, 2)}\nassert (1, 2) not in seen\n",
}
SEMER_CLASSES = ["S1_unpacked_subject_arity", "S2_unpacked_element_arity",
                 "S3b_shifted_positions_equal_ast_arity", "S4_nested_tuple"]
PLAIN_CONTROLS = ["C1_plain_unequal_tuple", "C2_plain_unequal_constant",
                  "C5_dict_plain_unequal", "C6_nested_plain_unequal"]

# The guard as it stands at #363 head, and the length test it must precede.
GUARD = ("        if any(isinstance(x, ast.Starred) for x in (*a.elts, *b.elts)):\n"
         "            return False\n")
LEN_TEST = ("        if len(a.elts) != len(b.elts):\n"
            "            return True\n")


def mutants(post_src):
    """Each arm names the half of the guard it switches off."""
    out = {
        "M0_inert_rename": post_src.replace(
            GUARD, GUARD.replace("x", "_x")),
        "M1_left_operand_only": post_src.replace(
            GUARD, "        if any(isinstance(x, ast.Starred) for x in a.elts):\n"
                   "            return False\n"),
        "M2_right_operand_only": post_src.replace(
            GUARD, "        if any(isinstance(x, ast.Starred) for x in b.elts):\n"
                   "            return False\n"),
        "M3_guard_removed": post_src.replace(GUARD, ""),
        "M4_guard_after_length_test": post_src.replace(GUARD, "").replace(
            LEN_TEST, LEN_TEST + GUARD),
        # Abstains on the length path only and keeps reasoning positionally.
        "M5_guard_on_length_path_only": post_src.replace(
            GUARD + LEN_TEST,
            "        if len(a.elts) != len(b.elts):\n"
            "            return not any(isinstance(x, ast.Starred) "
            "for x in (*a.elts, *b.elts))\n"),
    }
    return {k: v for k, v in out.items() if v != post_src or k == "M0_inert_rename"}


def write_cases(d):
    for name, src in CASES.items():
        open(os.path.join(d, name + ".py"), "w").write(src)


def runtime_truth(d):
    """Does the assertion actually raise? Observed, not inferred."""
    truth = {}
    for name in CASES:
        r = subprocess.run([sys.executable, "-I", os.path.join(d, name + ".py")],
                           capture_output=True, text=True)
        truth[name] = "AssertionError" in r.stderr
    return truth


def load(path, modname):
    spec = importlib.util.spec_from_file_location(modname, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def verdicts(detector_path, cases_dir, truth, tag):
    mod = load(detector_path, "ua_" + tag)
    rows, false_proofs, kept, forfeited = [], [], [], []
    for name in sorted(CASES):
        flagged = any(f[1] == "U7" for f in mod.scan_file(
            os.path.join(cases_dir, name + ".py")))
        raises = truth[name]
        if flagged and raises:
            v = "FALSE_PROOF"; false_proofs.append(name)
        elif flagged:
            v = "PROOF_KEPT"; kept.append(name)
        elif raises:
            v = "CORRECT_ABSTAIN"
        else:
            v = "NO_PROOF"; forfeited.append(name)
        rows.append({"case": name, "u7": flagged, "raises": raises, "verdict": v})
    return {"rows": rows, "false_proofs": false_proofs,
            "proofs_kept": kept, "forfeited": forfeited}


def fixture_discrimination(pre_path, post_path):
    """A control only pins a repair if its answer CHANGES across it."""
    pre, post = load(pre_path, "fx_pre"), load(post_path, "fx_post")
    pairs = [("(*(1, 2),)", "(1, 2)"), ("(1, 2)", "(*(1, 2),)"),
             ("((*(1, 2),),)", "((1, 2),)"), ("(*(1,), 2)", "(1, 2)"),
             ("(*(1, 2), 3, 4)", "(1, 2, *(3, 4))")]
    out = []
    for left, right in pairs:
        a = ast.parse(left, mode="eval").body
        b = ast.parse(right, mode="eval").body
        p0, p1 = pre._cannot_equal(a, b), post._cannot_equal(a, b)
        out.append({"pair": "%s vs %s" % (left, right), "pre": p0, "post": p1,
                    "runtime_equal": eval(left) == eval(right),  # noqa: S307
                    "discriminating": p0 != p1})
    return out


_GATE_RUNS = {}


def run_gates(gate_dir, detector_src, tmp):
    """Re-run the repository's own controls against a detector variant.
    Memoised: the same variant is never measured twice, and every run gets a
    directory of its own so a second call cannot collide with the first."""
    if detector_src in _GATE_RUNS:
        return _GATE_RUNS[detector_src]
    work = os.path.join(tmp, "gate-%03d" % len(_GATE_RUNS))
    shutil.copytree(gate_dir, work)
    open(os.path.join(work, "tools", "unfailable_assertions.py"), "w").write(detector_src)
    val = subprocess.run([sys.executable, "-I", "tools/check_unfailable_validate.py"],
                         cwd=work, capture_output=True, text=True)
    tst = subprocess.run([sys.executable, "-I", "tests/test_unfailable_assertions.py"],
                         cwd=work, capture_output=True, text=True)
    out = {"validator_exit": val.returncode, "tests_exit": tst.returncode}
    _GATE_RUNS[detector_src] = out
    return out


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--pre")
    ap.add_argument("--post")
    ap.add_argument("--gate-dir")
    args = ap.parse_args(argv[1:])

    missing = [n for n, p in (("--pre", args.pre), ("--post", args.post))
               if not p or not os.path.isfile(p)]
    if missing:
        print("UNVERIFIED: %s not given or not a file. Nothing was scanned, so "
              "there is no verdict to report." % ", ".join(missing))
        return 2

    failures = []
    with tempfile.TemporaryDirectory() as tmp:
        cases_dir = os.path.join(tmp, "cases")
        os.makedirs(cases_dir)
        write_cases(cases_dir)
        truth = runtime_truth(cases_dir)
        print("== runtime truth, by execution ==")
        for n in sorted(CASES):
            print("  %-42s raises_AssertionError=%s" % (n, truth[n]))
        if not all(truth[c] for c in SEMER_CLASSES):
            failures.append("a case the card names does not actually raise")

        pre = verdicts(args.pre, cases_dir, truth, "pre")
        post = verdicts(args.post, cases_dir, truth, "post")
        for tag, res in (("PRE-REPAIR", pre), ("POST-REPAIR", post)):
            print("\n== %s: the real scan_file over %d cases ==" % (tag, len(CASES)))
            for r in res["rows"]:
                print("  %-42s U7=%-5s raises=%-5s %s"
                      % (r["case"], r["u7"], r["raises"], r["verdict"]))
            print("  FALSE_PROOFS %d OF %d: %s"
                  % (len(res["false_proofs"]), len(CASES), res["false_proofs"]))

        # E1..E4
        for c in SEMER_CLASSES:
            if c not in pre["false_proofs"]:
                failures.append("card class %s did not reproduce pre-repair" % c)
        if post["false_proofs"]:
            failures.append("post-repair still produces false proofs: %s"
                            % post["false_proofs"])
        for c in PLAIN_CONTROLS:
            if c not in post["proofs_kept"]:
                failures.append("post-repair lost the plain control %s" % c)
        if post["forfeited"] != ["C3_forfeited_unequal_starred"]:
            failures.append("forfeiture is not the single starred case: %s"
                            % post["forfeited"])

        print("\n== the suite's own starred controls: does each pin the repair? ==")
        for row in fixture_discrimination(args.pre, args.post):
            print("  %-36s pre=%-5s post=%-5s runtime_equal=%-5s %s"
                  % (row["pair"], row["pre"], row["post"], row["runtime_equal"],
                     "DISCRIMINATING" if row["discriminating"] else "INERT"))

        post_src = open(args.post).read()
        if post_src.count(GUARD) != 1 or post_src.count(LEN_TEST) != 1:
            print("\nUNVERIFIED: the guard or the length test is not where this "
                  "script expects it; the arms would be written against code "
                  "that is not there.")
            return 2
        print("\n== arms: each switches off a named half of the guard ==")
        arm_results = {}
        for name, src in mutants(post_src).items():
            p = os.path.join(tmp, name + ".py")
            open(p, "w").write(src)
            res = verdicts(p, cases_dir, truth, name)
            arm_results[name] = res
            gate = run_gates(args.gate_dir, src, tmp) if args.gate_dir else None
            print("  %-30s FALSE_PROOFS %d: %-62s %s"
                  % (name, len(res["false_proofs"]), str(res["false_proofs"]),
                     "" if gate is None else
                     "gates: validator=%s tests=%s"
                     % (gate["validator_exit"], gate["tests_exit"])))
            if name == "M0_inert_rename":
                if res["false_proofs"]:
                    failures.append("the inert control changed the result, so the "
                                    "harness is sensitive to something other than "
                                    "the guard")
            elif not res["false_proofs"]:
                print("      ^ INERT: this arm changed nothing the case set can "
                      "see. Not reported as a gap.")

        if args.gate_dir:
            clean = run_gates(args.gate_dir, post_src, tmp)
            print("\n  %-30s gates: validator=%s tests=%s"
                  % ("(unmutated #363 head)", clean["validator_exit"],
                     clean["tests_exit"]))
            if clean["validator_exit"] != 0 or clean["tests_exit"] != 0:
                failures.append("the unmutated head does not pass its own gates")
            for name in ("M3_guard_removed", "M1_left_operand_only",
                         "M2_right_operand_only", "M4_guard_after_length_test"):
                g = run_gates(args.gate_dir, mutants(post_src)[name], tmp)
                if g["validator_exit"] == 0 and g["tests_exit"] == 0:
                    failures.append("%s is not caught by either gate" % name)
            m5 = run_gates(args.gate_dir, mutants(post_src)["M5_guard_on_length_path_only"], tmp)
            unpinned = (m5["validator_exit"] == 0 and m5["tests_exit"] == 0
                        and arm_results["M5_guard_on_length_path_only"]["false_proofs"])
            print("\n  FINDING: the positional half of the guard is %s by the "
                  "repository's controls (M5 gates: validator=%s tests=%s, "
                  "false proofs %s)"
                  % ("UNPINNED" if unpinned else "pinned",
                     m5["validator_exit"], m5["tests_exit"],
                     arm_results["M5_guard_on_length_path_only"]["false_proofs"]))

    print()
    if failures:
        for f in failures:
            print("FAIL: %s" % f)
        print("CLAUDE_REV_148=FAIL  %d expectation(s) unmet" % len(failures))
        return 1
    print("CLAUDE_REV_148=PASS  the card's four classes reproduce against the "
          "whole detector, the repair removes all of them, four plain proofs "
          "survive and exactly one starred proof is forfeited")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
