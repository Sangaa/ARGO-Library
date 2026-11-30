#!/usr/bin/env python3
"""
CLAUDE R11: the corpus-scope measurement, redone with Arabic normalisation and
with context printed so a reader can tell "the term is present" from "the
question is answered".

R10 reported الجمال السبعة absent from both repositories. The Owner found it.
The file writes it `الجِمال` -- with a kasra between ج and م -- and my probe
compared raw code points, so one diacritic hid a whole research lane. The
Library's own engine was never at fault here: tools/search.py strips harakat and
tatweel and folds alef and alef-maqsura already. MY PROBE did not.

So this pass:
  1. normalises both sides (harakat, tatweel, alef, ya, ta-marbuta, digits),
  2. prints the matching line for every hit, because a term can be present in a
     completely different sense -- `السامري` is a Quranic figure, not Sumerian
     engineering, and `camel` also occurs inside `camelCase`,
  3. separates TERM PRESENT from TOPIC PRESENT, and marks which is which.

Run from anywhere. No network.
"""
import pathlib, re, sys, unicodedata

RESEARCH = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "/home/claude/argo-research")
CARDS = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else "/home/claude/argo-library/cards")

_HARAKAT = re.compile(r"[ً-ْٰـۖ-ۭ]")
_AR_DIGIT = {ord(c): str(i) for i, c in enumerate("٠١٢٣٤٥٦٧٨٩")}
_FOLD = {"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي"}

def normalize_ar(s: str) -> str:
    """Spelling only. Nothing is stemmed and no vocabulary is used."""
    s = unicodedata.normalize("NFKC", s)
    s = _HARAKAT.sub("", s).translate(_AR_DIGIT)
    for a, b in _FOLD.items():
        s = s.replace(a, b)
    return s

AR = r"؀-ۿ"

# Each question carries its distinctive terms, and a note where a term is known
# to occur in a DIFFERENT sense, so the hit is reported and then judged.
QUESTIONS = [
    ("البطاطس",               ["بطاطس", "بطاطا", "potato"], None),
    ("أبحاث الصفر",           ["zero-knowledge", "ابحاث الصفر", "الصفر"], None),
    ("البصيرة والنظر",        ["بصيره", "بصائر"], None),
    ("التعلم الذاتي",         ["التعلم الذاتي", "تعلم ذاتي", "self-learning", "self-taught"], None),
    ("لبن الإبل والماعز",     ["ماعز", "لبن الابل", "camel milk", "goat milk"], None),
    ("الهندسة السامرية",      ["سومري", "Sumerian"], "السامري in the corpus is the Quranic figure, a different subject"),
    ("الظل وقوانينه",         ["الظل", "الظلال", "ظلال"], None),
    ("فيثاغورس ومثلث باسكال", ["باسكال", "فيثاغورس", "Pascal", "Pythag"], None),
    ("الزمن صفر",             ["الزمن صفر", "زمن صفر", "time zero"], None),
    ("الطاقة السوداء",        ["الطاقه السوداء", "dark energy"], None),
    ("الجمال السبعة",         ["الجمال السبعه", "seven-camel", "seven camel"], None),
    ("الكوب الفارغ",          ["الكوب الفارغ", "empty cup"], None),
    ("إسرائيل من هو",         ["اسرائيل", "Israel"], None),
]

SKIP = {".git", "__pycache__", "node_modules", ".pytest_cache"}
OK = {".md", ".json", ".py", ".txt", ".csv", ".yml", ".yaml"}

def load(root):
    docs = []
    for p in root.rglob("*"):
        if p.is_file() and p.suffix.lower() in OK and not any(s in p.parts for s in SKIP):
            try:
                raw = p.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            docs.append((p, raw))
    return docs

def search(docs, terms, root):
    rx = [re.compile(f"(?<![{AR}\\w])(?:{re.escape(normalize_ar(t))})(?![{AR}\\w])",
                     re.IGNORECASE) for t in terms]
    out = {}
    for p, raw in docs:
        for line in normalize_ar(raw).splitlines():
            if any(r.search(line) for r in rx):
                out.setdefault(str(p.relative_to(root)), line.strip()[:110])
                break
        else:
            if any(r.search(normalize_ar(str(p))) for r in rx):
                out.setdefault(str(p.relative_to(root)), "(matched in the path)")
    return out

RES, LIB = load(RESEARCH), load(CARDS)
print(f"research files {len(RES)}   library cards {len(LIB)}\n")
print("=" * 100)
print(f"{'question':<26} {'Research':>9} {'cards':>6}   where it lives")
print("-" * 100)
rows = []
for q, terms, caveat in QUESTIONS:
    r, l = search(RES, terms, RESEARCH), search(LIB, terms, CARDS)
    if r and not l:
        v = "RESEARCH ONLY -- the engine never opens that repo"
    elif r and l:
        v = "in both"
    elif l:
        v = "cards only"
    else:
        v = "absent from both -- a real absence"
    print(f"{q:<26} {len(r):>9} {len(l):>6}   {v}")
    rows.append((q, r, caveat))
print("-" * 100)
print()
print("Evidence for every non-zero count, so a reader can judge whether the TERM")
print("being present means the TOPIC is present:")
for q, r, caveat in rows:
    if not r:
        continue
    print(f"\n  {q}")
    if caveat:
        print(f"      note: {caveat}")
    for f, line in list(r.items())[:2]:
        print(f"      {f}")
        print(f"          {line}")
