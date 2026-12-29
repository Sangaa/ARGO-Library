"""THOTH review probe: card an-eligibility-filter-after-ranking-... (MAAT). Offline, on copies.
usage: python3 -I -B probe.py <research_root> <library_root> <workdir>"""
import sys, json, subprocess, shutil, hashlib, importlib.util
from pathlib import Path
RES, LIB, WD = map(Path, sys.argv[1:4])
CORPUS = "b8123b0c2f22fa624de95753e863fe510a5dea40"
def blob(b): return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()
def build(dst, flip=None):
    if dst.exists(): shutil.rmtree(dst)
    dst.mkdir(parents=True)
    tar = subprocess.run(["git","-C",str(LIB),"archive",CORPUS,"cards","tools/search.py"],capture_output=True,check=True).stdout
    subprocess.run(["tar","-x","-C",str(dst)],input=tar,check=True)
    blobs = {}
    for p in sorted((dst/"cards").glob("*.json")):
        raw = p.read_bytes()
        if flip and p.stem == flip:
            c = json.loads(raw); c["status"] = "VERIFIED_BOUNDED"; raw = json.dumps(c, ensure_ascii=False, indent=2).encode(); p.write_bytes(raw)
        blobs[p.stem] = blob(raw)
    return blobs
sys.path.insert(0, str(RES/"experience-r05-auto-select"))
spec = importlib.util.spec_from_file_location("lsr", RES/"experience-r05-auto-select/library_search_receipt.py")
lsr = importlib.util.module_from_spec(spec); spec.loader.exec_module(lsr)
rec = json.loads((RES/"experience-r05-e9/attempt3/retrieval/receipt.json").read_text())
Q = rec["query"]
print("QUERY", json.dumps(Q, ensure_ascii=False))
print("RECEIPT window", [(r["id"][:40], r["score"], r["status"]) for r in rec["results"]])
print("RECEIPT selected", rec["selection"]["selected_id"])
def run(tag, flip=None):
    d = WD/tag; lsr.CARD_BLOBS = build(d, flip)
    out = lsr.search_receipt(Q, None, source=d)
    w = [(r["id"], r["score"], r["status"]) for r in out["results"]]
    print(tag, "n_cards", len(lsr.CARD_BLOBS))
    for i,x in enumerate(w,1): print(f"  {tag} rank{i} score={x[1]} {x[2]} {x[0]}")
    sel = out["selection"]["selected_id"]
    print(tag, "SELECTED", sel, "rank", [x[0] for x in w].index(sel)+1 if sel in [x[0] for x in w] else None)
    return w, sel
w0, s0 = run("recompute")
top = w0[0][0]
w1, s1 = run("control_flip_rank1", flip=top)
# C5 status count at corpus
st = {}
for p in (WD/"recompute"/"cards").glob("*.json"):
    s = json.loads(p.read_text()).get("status"); st[s] = st.get(s,0)+1
print("C5 total", sum(st.values()), "status_counts", json.dumps(st, sort_keys=True))
ok1 = [(x[0],x[1]) for x in w0[:2]] == [(r["id"],r["score"]) for r in rec["results"][:2]] and w0[0][1]==16 and w0[1][1]==12
ok2 = w0[0][2]=="SOURCE_ONLY" and s0==rec["selection"]["selected_id"] and [x[0] for x in w0].index(s0)==3
okc = s1 == top
ok5 = 82 <= st.get("VERIFIED_BOUNDED",0) <= 86 and 220 <= sum(st.values()) <= 250
print("C1", "CONFIRM" if ok1 else "REFUTE")
print("C2", "CONFIRM" if ok2 else "REFUTE")
print("CONTROL", "FIRED" if okc else "DID_NOT_FIRE")
print("C5", "CONFIRM" if ok5 else "REFUTE")
sys.exit(0 if (ok1 and ok2 and okc and ok5) else 1)
