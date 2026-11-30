#!/usr/bin/env python3
"""
CLAUDE: corrected scope measurement.

My first pass matched bare substrings, so generic words carried questions that
have no material at all: "النظر" carried البصيرة, "السبعة" carried الجمال
السبعة, "التعلم" carried التعلم الذاتي, and "لبن" matched inside unrelated
Arabic words. Spot-checking the hit lists exposed it. This pass requires the
DISTINCTIVE term of each question, with Arabic-aware boundaries, and prints the
files so every count can be checked by eye.
"""
import pathlib, re, sys

RESEARCH = pathlib.Path("/home/claude/argo-research")
CARDS = pathlib.Path("/home/claude/argo-library/cards")
AR = r"؀-ۿ"

QUESTIONS = [
    ("البطاطس",                   [r"بطاطس", r"potato"]),
    ("أبحاث الصفر",               [r"zero-?knowledge|الصفر"]),
    ("البصيرة والنظر",            [r"بصيرة|بصائر"]),
    ("التعلم الذاتي",             [r"التعلم الذاتي|self-?learning|self-?taught"]),
    ("لبن الإبل والماعز",          [r"الماعز|ماعز|camel milk|goat milk"]),
    ("الهندسة السامرية",          [r"سامري|سومري|Sumerian"]),
    ("الظل وقوانينه",             [r"الظل|الظلال|ظلال"]),
    ("فيثاغورس ومثلث باسكال",      [r"Pascal|باسكال|Pythag|فيثاغورس"]),
    ("الزمن صفر",                 [r"الزمن صفر|زمن صفر|time zero|t\s*=\s*0"]),
    ("الطاقة السوداء",            [r"الطاقة السوداء|dark energy"]),
    ("الجمال السبعة",             [r"الجمال السبعة|السبع العجاف|سبع بقرات"]),
    ("الكوب الفارغ",              [r"الكوب|empty cup"]),
    ("إسرائيل من هو",             [r"إسرائيل|اسرائيل|Israel"]),
]

SKIP = {".git", "__pycache__", "node_modules", ".pytest_cache"}
OK = {".md", ".json", ".py", ".txt", ".csv", ".yml", ".yaml"}

def load(root):
    out = []
    for p in root.rglob("*"):
        if p.is_file() and p.suffix.lower() in OK and not any(s in p.parts for s in SKIP):
            try:
                out.append((p, p.read_text(encoding="utf-8", errors="ignore")))
            except OSError:
                pass
    return out

RES, LIB = load(RESEARCH), load(CARDS)

def hits(corpus, pats):
    rx = [re.compile(f"(?<![{AR}\\w])(?:{p})(?![{AR}\\w])") for p in pats]
    return {p for p, t in corpus if any(r.search(t) or r.search(str(p)) for r in rx)}

print(f"research files {len(RES)}   library cards {len(LIB)}")
print()
print(f"{'question':<28} {'Research':>9} {'cards':>7}   verdict")
print("-" * 92)
only_res = both = neither = 0
detail = {}
for q, pats in QUESTIONS:
    r, l = hits(RES, pats), hits(LIB, pats)
    if r and not l:
        v = "IN RESEARCH ONLY -- the engine never opens that repo"; only_res += 1
    elif r and l:
        v = "in both"; both += 1
    elif l:
        v = "cards only"
    else:
        v = "absent from both -- a real absence"; neither += 1
    detail[q] = sorted(str(x.relative_to(RESEARCH)) for x in r)[:3]
    print(f"{q:<28} {len(r):>9} {len(l):>7}   {v}")
print("-" * 92)
print(f"IN RESEARCH BUT NOT IN THE CARDS : {only_res}/13")
print(f"in both                          : {both}/13")
print(f"absent from both                 : {neither}/13")
print()
print("sample files behind each non-zero Research count, so the number can be checked:")
for q, fs in detail.items():
    if fs:
        print(f"  {q}")
        for f in fs:
            print(f"      {f}")
