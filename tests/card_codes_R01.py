"""Card codes gate: every live card carries 1-3 known codes. Each arm below breaks one rule
in a copy and must be caught, so the check is shown to be able to fail."""
import shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from card_codes import problems  # noqa: E402

fails = 0
def check(name, cond):
    global fails
    print(("ok  " if cond else "FAIL"), name); fails += not cond

check("live tree has no code problems", problems(ROOT) == [])

def arm(name, edit):
    with tempfile.TemporaryDirectory() as d:
        for sub in ("cards", "index"):
            shutil.copytree(ROOT / sub, Path(d) / sub)
        edit(Path(d))
        check(f"arm caught: {name}", problems(d) != [])

cc = lambda d: d / "index/card_codes.txt"
def drop_first(d):
    L = cc(d).read_text().splitlines(); i = next(i for i, l in enumerate(L) if l and not l.startswith("# "))
    del L[i]; cc(d).write_text("\n".join(L) + "\n")
def unknown(d): cc(d).write_text(cc(d).read_text().replace("#guard-design", "#guard-desing", 1))
def four(d):
    L = cc(d).read_text().splitlines(); i = next(i for i, l in enumerate(L) if l and not l.startswith("# "))
    L[i] += " #retrieval #off-by-one #unicode #scale-phase"; cc(d).write_text("\n".join(L) + "\n")
def stale(d): cc(d).write_text(cc(d).read_text() + "zz-no-such-card #retrieval\n")
def unsorted(d):
    L = cc(d).read_text().splitlines(); body = [l for l in L if l and not l.startswith("# ")]
    hdr = [l for l in L if l.startswith("# ")]; cc(d).write_text("\n".join(hdr + body[::-1]) + "\n")
def newcard(d):
    src = next((d / "cards").glob("*.json")); t = src.read_text().replace('"id": "', '"id": "zz-new-', 1)
    (d / "cards/zz-new.json").write_text(t)
for n, f in [("a live card with no codes", drop_first), ("a misspelt code", unknown), ("more than 3 codes", four),
             ("a coded id that is not a live card", stale), ("unsorted file", unsorted), ("a new card added without codes", newcard)]:
    arm(n, f)

r = subprocess.run([sys.executable, "-I", str(ROOT / "tools/find_by_code.py"), "#crash-recovery"], capture_output=True, text=True)
check("find_by_code returns cards for #crash-recovery", r.returncode == 0 and "card(s)" in r.stdout)
r = subprocess.run([sys.executable, "-I", str(ROOT / "tools/find_by_code.py"), "#no-such-code"], capture_output=True, text=True)
check("find_by_code refuses an unknown code", r.returncode == 2)
r = subprocess.run([sys.executable, "-I", str(ROOT / "tools/find_by_code.py"), "#arabic-search"], capture_output=True, text=True)
check("a cut text says it was cut (WASL, #190 review)", "[cut " in r.stdout)
r2 = subprocess.run([sys.executable, "-I", str(ROOT / "tools/find_by_code.py"), "#arabic-search", "--full"], capture_output=True, text=True)
check("--full prints the whole text", "[cut " not in r2.stdout and len(r2.stdout) > len(r.stdout))
print("PASS" if not fails else f"{fails} FAILED"); sys.exit(1 if fails else 0)
