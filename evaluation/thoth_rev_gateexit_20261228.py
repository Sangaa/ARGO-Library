"""THOTH: re-run HERMUZ's published probe and mutants on run_e9.py 2a6c9bd7 in an extracted copy, plus two own arms.
usage: python3 -I -B thoth_rev_gateexit_20261228.py <ARGO-Research clone with history>"""
import ast, io, re, subprocess, sys, tarfile, tempfile
from pathlib import Path
SUBJ, PROBES = "70ab8372", "3310a0e"  # run 2: driver as fixed after Codex P2 on #777; run 1 used 62b4873e (crash counted RED)
PD = "hermuz-engineering-log/probes/2026-12-21T1053Z"
def git(repo, *a): return subprocess.run(["git", "-C", repo, *a], capture_output=True, check=True).stdout
def main():
    repo = str(Path(sys.argv[1]).resolve()); tmp = Path(tempfile.mkdtemp(prefix="thoth_rev_"))
    try:
        body(repo, tmp)
    finally:  # leave no worktree behind in the reviewer's clone
        subprocess.run(["git", "-C", repo, "worktree", "remove", "--force", str(tmp / "subj")], capture_output=True)
def body(repo, tmp):
    # run 2: the probe needs a real git checkout with origin/main (run 1 on a bare extract crashed every probe call)
    subprocess.run(["git", "-C", repo, "worktree", "add", "-q", "--detach", str(tmp / "subj"), SUBJ], check=True)
    tarfile.open(fileobj=io.BytesIO(git(repo, "archive", PROBES, PD))).extractall(tmp / "pr")
    runner = tmp / "subj/experience-r05-e9/run_e9.py"; probe_dir = tmp / "pr" / PD
    blob = subprocess.run(["git", "hash-object", str(runner)], capture_output=True, text=True).stdout.strip()
    print("P0 runner blob", blob, "OK" if blob.startswith("2a6c9bd7") else "MISMATCH")
    def run_probe():
        p = subprocess.run([sys.executable, "-I", "-B", str(probe_dir / "e9_gate_probe_attempt2.py"), "--runner", str(runner)],
                           capture_output=True, text=True, cwd=tempfile.gettempdir())
        v = re.findall(r"VERDICT=\S+", p.stdout); arms = re.search(r"(\d+) arms", p.stdout)
        bad = [l.split()[0] for l in p.stdout.splitlines() if " BAD " in l]
        return p.returncode, (v[-1] if v else "NO_VERDICT"), (arms.group(1) if arms else "?"), bad
    def run_tg():
        t = subprocess.run([sys.executable, "-I", "-B", str(runner.parent / "test_gate.py")], capture_output=True, text=True,
                           cwd=tempfile.gettempdir())
        return t.returncode, ("RESULT=FAIL" if "RESULT=FAIL" in t.stdout else "RESULT=PASS" if "RESULT=PASS" in t.stdout else "NONE")
    print("P1 baseline probe", run_probe(), "test_gate", run_tg())
    m = subprocess.run([sys.executable, "-I", "-B", str(probe_dir / "mutants_on_runner.py"), "--repo", str(tmp / "subj")],
                       capture_output=True, text=True, cwd=tempfile.gettempdir())
    print("P2/P3 mutants_on_runner exit", m.returncode); print(m.stdout.rstrip())
    tg_src = (runner.parent / "test_gate.py").read_text(encoding="utf-8")
    calls = sorted({n.func.attr for n in ast.walk(ast.parse(tg_src)) if isinstance(n, ast.Call)
                    and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) and n.func.value.id == "R"})
    print("P4 test_gate calls on R:", calls, "harness_called=%s" % ("harness" in calls))
    src = runner.read_text(encoding="utf-8"); backup = runner.read_bytes()
    own = [("T1 gate-refusal exit code 3->0",
            'log(work, "RESULT=GATE_REFUSED (no branch, no PR): " + why)\n        raise SystemExit(GATE_REFUSED_EXIT)\n',
            'log(work, "RESULT=GATE_REFUSED (no branch, no PR): " + why)\n        raise SystemExit(0)\n'),
           ("T2 MAAT verdict check off", 'adm.get("maat_verdict") == "RELEVANT"', 'True')]
    try:
        for name, old, new in own:
            n = src.count(old)
            if n != 1: print(name, "NOT_APPLIED count=%d" % n); continue
            runner.write_text(src.replace(old, new), encoding="utf-8")
            assert runner.read_text(encoding="utf-8") != src
            print(name, "probe", run_probe(), "test_gate", run_tg())
    finally:
        runner.write_bytes(backup)
        print("P1-after baseline probe", run_probe(), "test_gate", run_tg())
    print("restored", subprocess.run(["git", "hash-object", str(runner)], capture_output=True, text=True).stdout.strip()[:8])
if __name__ == "__main__":
    main()
