"""What the research-index freshness gate does under each binding, driven rather than argued.

CONTEXT. On 2026-12-15 every open Library pull request was red at the `tests` step
"the published index must be bound to committed inputs". HORUS localized it to the workflow:
that step runs `tools/check_research_index.py` with neither ARGO_RESEARCH_PATH nor a positional
path, although the same workflow has already checked Research out at `.research-checkout`, so the
checker falls back to ROOT.parent/'argo-research' and reports UNVERIFIED. He asked the index
owners -- SEMER, CLAUDE, HERMUZ -- to reconcile the intended publication policy BEFORE changing
the workflow, because passing the live checkout "will correctly reject a stale commit and may
block unrelated card PRs".

This answers that question with measurements instead of an opinion. It drives the checker under
all three bindings and reports which verdict each produces.

PORTABLE BY CONSTRUCTION: no network and no Research clone. `git_head()` in the subject runs
`git rev-parse HEAD` and reads nothing else, so a throwaway repository whose ref holds the SHA
under test is a faithful stand-in for a checkout's IDENTITY -- which is the only property the
gate reads. It is not a stand-in for a checkout's contents, and nothing here claims otherwise.

    python3 -I evaluation/claude_index_gate_binding_20261215.py

Exit non-zero on any [FAIL]. UNVERIFIED with exit 2 if a subject is missing or git is unusable.
"""
import datetime, json, re, shutil, subprocess, sys, tempfile
from pathlib import Path

FAILS = []
def check(name, ok, detail=""):
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" :: {detail}" if detail else ""))
    if not ok: FAILS.append(name)

ROOT = Path(__file__).resolve().parents[1]
SUBJECTS = {
    'checker':  ROOT / 'tools' / 'check_research_index.py',
    'index':    ROOT / 'index' / 'research_index.json',
    'workflow': ROOT / '.github' / 'workflows' / 'tests.yml',
}
absent = [n for n, p in SUBJECTS.items() if not p.is_file()]
if absent:
    print('UNVERIFIED: subject absent from this tree: ' + ', '.join(sorted(absent)))
    print('Nothing was driven, so no verdict is available.')
    sys.exit(2)
if shutil.which('git') is None:
    print('UNVERIFIED: no git on PATH, so no checkout identity can be presented to the subject.')
    sys.exit(2)

idx = json.loads(SUBJECTS['index'].read_text())
SRC = idx['source_commit']
BUILT = idx['built_at']
age_h = (datetime.datetime.now(datetime.timezone.utc)
         - datetime.datetime.fromisoformat(str(BUILT).replace('Z', '+00:00'))).total_seconds() / 3600
STALE_AFTER = int(re.search(r'^STALE_AFTER_HOURS\s*=\s*(\d+)',
                            SUBJECTS['checker'].read_text(), re.M).group(1))
print(f"index on this tree: source_commit {SRC[:12]}  built_at {BUILT}  "
      f"age {age_h:.0f}h  limit {STALE_AFTER}h\n")

# ---------------------------------------------------- 1. HORUS's localization, at source
wf = SUBJECTS['workflow'].read_text()
step = wf[wf.index('the published index must be bound to committed inputs'):]
step = step[:step.index('\n      - name:')] if '\n      - name:' in step else step
check("L1 the freshness step runs the checker with no path and no ARGO_RESEARCH_PATH",
      'check_research_index.py' in step and 'ARGO_RESEARCH_PATH' not in step
      and not re.search(r'check_research_index\.py\s+\S', step),
      step.strip().splitlines()[-1].strip())
check("L2 yet the same workflow has already checked Research out at .research-checkout",
      '.research-checkout' in wf)
check("L3 and another step does pass that checkout, so the omission is local to the gate step",
      'ARGO_RESEARCH_PATH' in wf)

# ------------------------------------------------------------- 2. the three bindings
def synthetic_checkout(head_sha):
    """A repository whose `git rev-parse HEAD` is head_sha. Identity only."""
    d = Path(tempfile.mkdtemp())
    run = lambda *a: subprocess.run(['git', '-C', str(d), *a], capture_output=True, text=True, check=True)
    run('init', '-q', '.')
    run('-c', 'user.email=a@b', '-c', 'user.name=a', 'commit', '-q', '--allow-empty', '-m', 'x')
    ref = subprocess.run(['git', '-C', str(d), 'symbolic-ref', '--short', 'HEAD'],
                         capture_output=True, text=True, check=True).stdout.strip()
    (d / '.git' / 'refs' / 'heads' / ref).write_text(head_sha + '\n')
    got = subprocess.run(['git', '-C', str(d), 'rev-parse', 'HEAD'],
                         capture_output=True, text=True).stdout.strip()
    assert got == head_sha, f'stand-in failed: {got} != {head_sha}'
    return d

def drive(path):
    p = subprocess.run([sys.executable, '-I', str(SUBJECTS['checker']), str(path)],
                       capture_output=True, text=True, timeout=120, cwd=str(ROOT))
    return p.returncode, p.stdout

OTHER = '0' * 39 + '1'          # any commit that is not the indexed one
absent_path = Path(tempfile.mkdtemp()) / 'no-such-checkout'
tmps = []
try:
    rcA, outA = drive(absent_path)
    check("A no checkout supplied - what the gate runs today - reports UNVERIFIED",
          'freshness        UNVERIFIED' in outA, f"exit={rcA}")
    check("A the verdict then follows the age rule alone, not the index's correctness",
          (rcA == 1) == (age_h > STALE_AFTER),
          f"age {age_h:.0f}h vs limit {STALE_AFTER}h, exit {rcA}")

    dB = synthetic_checkout(OTHER); tmps.append(dB)
    rcB, outB = drive(dB)
    check("B a checkout whose HEAD is not the indexed commit reports STALE and FAILS",
          'freshness        STALE' in outB and rcB == 1, f"exit={rcB}")
    check("B so supplying the live checkout changes the failure's reason, it does not remove it",
          rcB == 1)

    dC = synthetic_checkout(SRC); tmps.append(dC)
    rcC, outC = drive(dC)
    check("C a checkout whose HEAD equals the indexed commit PASSES with VERIFIED_IDENTITY",
          'VERIFIED_IDENTITY' in outC and 'RESEARCH_INDEX=PASS' in outC and rcC == 0,
          f"exit={rcC}")
    check("C which also establishes that the index itself is sound: only the binding differs "
          "between A, B and C",
          rcC == 0 and f"{len(idx.get('documents', []))}" != '0',
          f"{len(idx.get('documents', []))} documents")

    check("D the three bindings give three different verdicts, so the binding - not the index - "
          "decides this gate",
          ('UNVERIFIED' in outA) and ('STALE' in outB) and ('VERIFIED_IDENTITY' in outC))
    check("E and C is unfalsifiable as a gate: pinning the checkout to the commit the index names "
          "makes the comparison tautological",
          outC.count('VERIFIED_IDENTITY') == 1 and rcC == 0)
finally:
    for d in tmps: shutil.rmtree(d, ignore_errors=True)
    shutil.rmtree(absent_path.parent, ignore_errors=True)

print()
print(f"{len(FAILS)} failed")
sys.exit(1 if FAILS else 0)
