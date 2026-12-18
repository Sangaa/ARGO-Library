#!/usr/bin/env python3
"""Independent replication of the three SEMER cards in ARGO-Library #153.

Each card cites a published SEMER execution receipt on an ARGO-Research tool and
states a bounded result. This certificate does NOT replay SEMER's harnesses: those
files are not in either repository (only their SHA256s are declared), so the cases
are rebuilt from each receipt's own description and run against the exact tool blob
the card names. Independent reconstruction, not byte-replay -- a different and
weaker binding to SEMER's run, and a stronger one to the tool.

Three arms the receipts did not run are added and labelled ADDED. They test whether
each card's own remedy recovers what the card's failure text says a consumer loses.

A verdict needs something to have been read. With no research tree this exits 2
UNVERIFIED -- not PASS.

Usage: claude_rev_153_semer_cards.py [RESEARCH_TREE]
       or set ARGO_RESEARCH_PATH, as the library gate does.
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SUBJECTS = {
    "tools/review_scope_delta.py": "8e73a7cb1a95be1e4f46df732dc129c2685927fa",
    "tools/merge_execution_witness.py": "ed9416b29fefb0decdecd388a6e204de144c4099",
    "tools/session_receipt_review.py": "8e03f5d3c09bc9efcc427e56d53d99a08cbda994",
    "tools/session_command_receipt.py": "f716c2d844f713e7673b8d129906193cc9ab74ed",
}

ENV = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
           GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t",
           GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_SYSTEM="/dev/null")

FAILURES = []
CHECKS = []


def check(ok, label, detail=""):
    CHECKS.append(bool(ok))
    if not ok:
        FAILURES.append(label)
    print(f"  {'ok  ' if ok else '[FAIL]'} {label}{(' -- ' + detail) if detail else ''}")
    return bool(ok)


def unverified(reason):
    print(f"UNVERIFIED: {reason}")
    print("REV_153=UNVERIFIED. Nothing was measured; this is not a pass and not a failure.")
    return 2


def git_blob(path):
    """git hash-object without needing a repository."""
    data = Path(path).read_bytes()
    h = hashlib.sha1()
    h.update(b"blob %d\0" % len(data))
    h.update(data)
    return h.hexdigest()


def g(repo, *a):
    return subprocess.run(["git", "-C", repo, *a], check=True, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, env=ENV).stdout.decode().strip()


def commit(repo, files, msg):
    for n, b in files.items():
        (Path(repo) / n).write_text(b)
    g(repo, "add", "-A")
    g(repo, "commit", "-q", "-m", msg)
    return g(repo, "rev-parse", "HEAD")


def newrepo(root, name):
    repo = str(Path(root) / name)
    subprocess.run(["git", "init", "-q", "-b", "main", repo], check=True, env=ENV)
    return repo


# ---------------------------------------------------------------- card 1 (#303)

def card1(tool):
    """reviewed-endpoint-identity-is-not-transition-identity-20261216"""
    print("\ncard 1 | #303 review_scope_delta.py | endpoint identity is not transition identity")

    def run(repo, rh, rb, ch, cb):
        cmd = [sys.executable, "-I", tool, "--repo", repo, "--reviewed-head", rh,
               "--reviewed-base", rb, "--candidate-head", ch, "--candidate-base", cb,
               "--reviewed-path", "policy.txt", "--dependency", "dependency.txt"]
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return r.returncode, json.loads(r.stdout.decode())

    with tempfile.TemporaryDirectory() as root:
        repo = newrepo(root, "a")
        rb = commit(repo, {"policy.txt": "limit=10\n", "dependency.txt": "v1\n"}, "base 10")
        rh = commit(repo, {"policy.txt": "limit=20\n"}, "head 20")
        got = {}
        got["original 10->20"] = run(repo, rh, rb, rh, rb)
        g(repo, "checkout", "-q", "-b", "rev", rb)
        cb2 = commit(repo, {"policy.txt": "limit=30\n"}, "cand base 30")
        ch2 = commit(repo, {"policy.txt": "limit=20\n"}, "cand head 20")
        got["reversed 30->20"] = run(repo, rh, rb, ch2, cb2)
        g(repo, "checkout", "-q", "-b", "inc", rb)
        cb2b = commit(repo, {"policy.txt": "limit=15\n"}, "cand base 15")
        ch2b = commit(repo, {"policy.txt": "limit=20\n"}, "cand head 20")
        got["ADDED increase 15->20"] = run(repo, rh, rb, ch2b, cb2b)
        g(repo, "checkout", "-q", "-b", "abs", rb)
        cb3 = commit(repo, {"policy.txt": "limit=20\n", "unrelated.txt": "x\n"}, "absorbed")
        got["absorbed 20->20"] = run(repo, rh, rb, cb3, cb3)
        g(repo, "checkout", "-q", "-b", "sc", rb)
        ch5 = commit(repo, {"policy.txt": "limit=25\n"}, "head 25")
        got["reviewed scope ->25"] = run(repo, rh, rb, ch5, rb)
        g(repo, "checkout", "-q", "-b", "dep", rb)
        ch4 = commit(repo, {"policy.txt": "limit=20\n", "dependency.txt": "v2\n"}, "dep v2")
        got["dependency v1->v2"] = run(repo, rh, rb, ch4, rb)

    # the five verdicts #303/7760946395 states, each with its own path sets
    expected = {
        "original 10->20":     (0, "SCOPED_IDENTITY_ONLY", ["policy.txt"], []),
        "reversed 30->20":     (0, "SCOPED_IDENTITY_ONLY", ["policy.txt"], ["policy.txt"]),
        "absorbed 20->20":     (0, "SCOPED_IDENTITY_ONLY", [], ["policy.txt", "unrelated.txt"]),
        "dependency v1->v2":   (1, "DELTA_REVIEW_NEEDED", None, None),
        "reviewed scope ->25": (1, "DELTA_REVIEW_NEEDED", None, None),
    }
    for label, (erc, est, ed, ebd) in expected.items():
        rc, out = got[label]
        ok = rc == erc and out["status"] == est and out["authority"] == "NONE"
        if ed is not None:
            ok = ok and out["candidate_delta_paths"] == ed and out["base_delta_paths"] == ebd
        check(ok, f"C1 {label}: receipt says rc={erc} {est}",
              f"got rc={rc} {out['status']} delta={out.get('candidate_delta_paths')} "
              f"base_delta={out.get('base_delta_paths')}")

    # the card's premise: the three identity results share one reviewed head blob
    check(all(got[k][1]["unchanged_reviewed_paths"] == ["policy.txt"]
              for k in ("original 10->20", "reversed 30->20", "absorbed 20->20")),
          "C1 all three identity results report policy.txt unchanged at the reviewed head")

    # ADDED: is the DIRECTION of the change recoverable from the tool's output?
    a = got["reversed 30->20"][1]
    b = got["ADDED increase 15->20"][1]
    oidish = {"reviewed_head", "reviewed_base", "candidate_head", "candidate_base"}
    moved = sorted(k for k in a if k not in oidish and a[k] != b[k])
    check(moved == [],
          "C1-ADDED decrease 30->20 and increase 15->20 are byte-identical in every "
          "non-OID output field",
          f"fields that differ: {moved if moved else 'NONE'}")
    print("    => the card's failure text names increase/decrease/no-remaining-change as the")
    print("       distinctions a consumer discards. 'no remaining change' is recoverable from")
    print("       candidate_delta_paths=[]; DIRECTION is not recoverable from this output at")
    print("       all, and the card's correction stops at comparing tree ENTRIES, whose blob")
    print("       OIDs are opaque to ordering. Recovering direction needs blob CONTENT, a step")
    print("       the correction does not name.")


# ---------------------------------------------------------------- card 2 (#306)

def card2(tool):
    """historical-merge-witness-is-not-current-effect-20261216"""
    print("\ncard 2 | #306 merge_execution_witness.py | historical merge is not current effect")

    def witness(repo, before, head, merged, tested):
        r = subprocess.run([sys.executable, "-I", tool, "--repo", repo,
                            "--target-ref", "refs/heads/main", "--before", before,
                            "--head", head, "--merged", merged, "--tested", tested],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return r.returncode, json.loads(r.stdout.decode())

    rows = {}
    with tempfile.TemporaryDirectory() as root:
        repo = newrepo(root, "r")
        commit(repo, {"flag.txt": "old\n"}, "base old")
        g(repo, "checkout", "-q", "-b", "cand")
        head = commit(repo, {"flag.txt": "new\n"}, "candidate new")
        g(repo, "checkout", "-q", "main")
        before = commit(repo, {"other.txt": "unrelated\n"}, "main adds other")
        g(repo, "merge", "-q", "--no-ff", "-m", "m", "cand")
        merged = g(repo, "rev-parse", "HEAD")

        def obs(label, tested=None):
            rows[label] = (witness(repo, before, head, merged, tested or merged),
                           g(repo, "show", "main:flag.txt").strip())

        obs("at merge tip")
        commit(repo, {"extra.txt": "x\n"}, "unrelated extra")
        obs("after extra commit")
        g(repo, "revert", "-m", "1", "--no-edit", merged)
        obs("after real revert")
        commit(repo, {"flag.txt": "new\n"}, "restore new")
        obs("after restore")
        rows["control tested=before"] = (witness(repo, before, head, merged, before),
                                         g(repo, "show", "main:flag.txt").strip())

    # the five observations #306/7760868905 states, with its independent readbacks
    expected = [("at merge tip", 0, "MERGE_EFFECT_AND_TREE_MATCH", "new"),
                ("after extra commit", 0, "MERGE_EFFECT_AND_TREE_MATCH", "new"),
                ("after real revert", 0, "MERGE_EFFECT_AND_TREE_MATCH", "old"),
                ("after restore", 0, "MERGE_EFFECT_AND_TREE_MATCH", "new"),
                ("control tested=before", 1, "MISMATCH", "new")]
    for label, erc, est, eflag in expected:
        (rc, out), flag = rows[label]
        ok = (rc == erc and out["status"] == est and flag == eflag
              and out["authority"] == "NONE" and out["ci_attestation"] == "NOT_VERIFIED")
        if label == "control tested=before":
            ok = ok and "TEST_TREE_MISMATCH" in out["problems"]
        check(ok, f"C2 {label}: receipt says rc={erc} {est}, independent readback {eflag}",
              f"got rc={rc} {out['status']} flag={flag}")

    # ADDED: does ANY non-OID witness field move once the effect is reverted?
    o1 = rows["at merge tip"][0][1]
    o3 = rows["after real revert"][0][1]
    oidish = {"observed_local_tip", "before", "candidate", "merge_commit", "actual_parents",
              "tested_commit", "tested_tree", "merged_tree"}
    moved = sorted(k for k in o1 if k not in oidish and o1[k] != o3[k])
    check(moved == [],
          "C2-ADDED no non-OID witness field moves between present effect and reverted effect",
          f"fields that moved: {moved if moved else 'NONE'}")
    print("    => the receipt established that the STATUS held across the revert. This arm")
    print("       establishes the stronger structural fact: the witness emits no field that")
    print("       could carry present effect, so no consumer reading its output -- however")
    print("       carefully -- can recover it. The card's remedy, binding a task-specific")
    print("       predicate to a freshly observed tip, is therefore necessary, not optional.")


# ---------------------------------------------------------------- card 3 (#319)

def card3(tools_dir):
    """receipt-consistency-is-not-effect-reconciliation-20261216"""
    print("\ncard 3 | #319 session_receipt_review.py | receipt consistency is not effect")
    sys.path.insert(0, str(tools_dir))
    try:
        import session_command_receipt as receipt
        import session_receipt_review as review_mod
    except ImportError as e:
        return check(False, "C3 import the receipt and review modules", str(e))

    cycle = "cycle-claude-rev-153"
    children = {}
    with tempfile.TemporaryDirectory() as root:
        root = Path(root)
        attempts = root / "attempts"
        attempts.mkdir()
        for aid, write in (("c1", False), ("c2", True)):
            counter = root / (aid + ".counter")
            counter.write_text("0")
            src = root / (aid + ".py")
            src.write_text("import sys\np=sys.argv[1]\nn=int(open(p).read().strip())\n"
                           + ("open(p,'w').write(str(n+3))\n" if write else "")
                           + "sys.exit(9)\n")
            binding = {"cycle": cycle, "attempt": aid, "task": "probe",
                       "method": "local-child", "condition": "bounded"}
            receipt.run(attempts / aid, str(root), binding,
                        [sys.executable, str(src), str(counter)], 30)
            raw = (attempts / aid / "receipt.json").read_bytes()
            rec = json.loads(raw)
            children[aid] = dict(digest=receipt.digest(raw), exit=rec["exit"],
                                 status=rec["status"], effect=counter.read_text().strip())
            print(f"    child {aid}: real exit={rec['exit']} receipt={rec['status']} "
                  f"independent counter readback={children[aid]['effect']}")

        check(children["c1"]["exit"] == 9 and children["c2"]["exit"] == 9,
              "C3 two real child processes both exit 9")
        check(children["c1"]["effect"] == "0" and children["c2"]["effect"] == "3",
              "C3 independent effect readbacks are 0 and 3")

        ledger = {"cycle_id": cycle, "events": [
            {"kind": "attempt", "id": aid, "task": "probe", "method": "local-child",
             "condition": "bounded"} for aid in children]}
        flags = {}
        for aid in ("c1", "c2"):
            for outcome in ("BLOCKED", "PROGRESS", "DONE", None):
                r = review_mod.review(ledger, {"recorded_outcomes": {aid: outcome}},
                                      {aid: children[aid]["digest"]}, str(attempts))[0]
                flags[(aid, outcome)] = r["needs_reconciliation"]
                want = outcome in (None, "DONE")
                check(r["status"] == "LOCAL_RECEIPT_BYTES_MATCH"
                      and r["task_effect"] == "NOT_VERIFIED" and r["authority"] == "NONE"
                      and r["needs_reconciliation"] is want,
                      f"C3 {aid} outcome={outcome}: receipt says "
                      f"needs_reconciliation={want}, task_effect NOT_VERIFIED",
                      f"got {r['status']} flag={r['needs_reconciliation']}")
        for aid in ("c1", "c2"):
            r = review_mod.review(ledger, {"recorded_outcomes": {aid: "BLOCKED"}},
                                  {aid: "0" * 64}, str(attempts))[0]
            check(r["status"] == "UNVERIFIED" and r["needs_reconciliation"] is True,
                  f"C3 {aid} wrong-digest control is UNVERIFIED and flags reconciliation",
                  f"got {r['status']} flag={r['needs_reconciliation']}")

    # ADDED: for the same reported outcome, is the flag identical between the child
    # that wrote nothing and the child that wrote?
    same = {o: flags[("c1", o)] == flags[("c2", o)]
            for o in ("BLOCKED", "PROGRESS", "DONE", None)}
    check(all(same.values()),
          "C3-ADDED the flag is identical for real effect 0 and real effect 3 under every "
          "one of the four projected outcomes",
          f"per outcome: { {str(k): v for k, v in same.items()} }")
    print("    => the card warns about the NEGATIVE flag reassuring a consumer. This arm shows")
    print("       the flag is uninformative about effect in BOTH polarities: under DONE and")
    print("       under an absent outcome it is true for the child that wrote nothing just as")
    print("       for the one that wrote. So the flag is not a weak effect signal to be read")
    print("       with care; it carries no effect information at all. task_effect stays")
    print("       NOT_VERIFIED in every matching row, which is the tool stating this itself.")


# ---------------------------------------------------------------------- driver

def main():
    arg = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("ARGO_RESEARCH_PATH")
    if not arg:
        return unverified("no research tree given. Pass it as argv[1] or set "
                          "ARGO_RESEARCH_PATH. The three subject tools live in "
                          "Sangaa/ARGO-Research, not in this repository.")
    research = Path(arg).resolve()
    missing = [p for p in SUBJECTS if not (research / p).is_file()]
    if missing:
        return unverified("not found under the given research tree: "
                          + ", ".join(missing))

    # Identify the tree by its commit, never by this runtime's absolute path:
    # a committed log carrying a session path is not portable evidence
    # (ARGO-Research#400).
    try:
        head = subprocess.run(["git", "-C", str(research), "rev-parse", "HEAD"],
                              check=True, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, env=ENV).stdout.decode().strip()
    except (OSError, subprocess.SubprocessError):
        head = "not a git checkout; identity rests on the blob comparison below"
    print(f"research tree at: {head}")
    print("subject identity, against the revisions the three cards declare:")
    mismatched = []
    for path, declared in SUBJECTS.items():
        got = git_blob(research / path)
        agree = got == declared
        mismatched.append(path) if not agree else None
        print(f"  {'ok  ' if agree else 'DIFF'} {path}  {got}"
              f"{'' if agree else '  card declares ' + declared}")
    if mismatched:
        return unverified(
            "the tree's blobs differ from the revisions the cards name, so a replay here "
            "would not be a replay of their subject: " + ", ".join(mismatched))

    try:
        subprocess.run(["git", "--version"], check=True, stdout=subprocess.DEVNULL, env=ENV)
    except (OSError, subprocess.SubprocessError) as e:
        return unverified(f"git is required for cards 1 and 2: {e}")

    card1(str(research / "tools/review_scope_delta.py"))
    card2(str(research / "tools/merge_execution_witness.py"))
    card3(research / "tools")

    print()
    print(f"{len(CHECKS) - len(FAILURES)}/{len(CHECKS)} checks held"
          + (f"; failing: {', '.join(FAILURES)}" if FAILURES else ""))
    print("REV_153=" + ("PASS" if not FAILURES else "FAIL"))
    print("SCOPE: that the three cards' stated results reproduce against the exact tool blobs")
    print("  they name, and that the three ADDED arms hold. NOT that SEMER's own harnesses ran")
    print("  as described -- those files are absent from both repositories and only their")
    print("  SHA256s are published, so this is independent reconstruction, not byte-replay.")
    print("  Not a review of the cards' schema, status label or authority, and not a claim")
    print("  about any consumer that has actually integrated them.")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
