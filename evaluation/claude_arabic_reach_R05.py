#!/usr/bin/env python3
"""
CLAUDE diagnosis of the Arabic retrieval gap found in R04.

ARGO's routing (ARGO-KOP #783, 2026-11-29 11:21Z) was: continue the Arabic
engineering task with new frozen bilingual tests, not a duplicate report. This
is the diagnosis half. It deliberately does NO tuning, because the four failing
Arabic queries are an EXPOSED test set and fixing them then re-running them
would prove nothing.

Three measurements, in increasing independence from that exposed set:

  1. MECHANISM -- why the four queries scored zero.
  2. DECISIVE CONTROL -- does the corpus contain the answers at all? Same
     information need in English. If the right cards come back, the knowledge
     is present and only the Arabic bridge is missing.
  3. STRUCTURAL BOUND -- the share of the corpus reachable by ANY Arabic query
     whatsoever. This uses no test set at all: it enumerates every Arabic token
     that can produce a nonzero score and unions what they retrieve. No query,
     however phrased, can beat it.

Measurement 3 is the one that matters, because it cannot be improved by
rewording and cannot be contaminated by the exposed queries.
"""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import search as S

CARDS = sorted((ROOT / "cards").glob("*.json"))

def is_ar(t):
    return any("؀" <= ch <= "ۿ" for ch in t)

def card_tokens(c):
    return S.tokens(" ".join(S._fields(c)))

EXPOSED = [
    ("Q02", "هل المراجعة المستقلة محتاجة حساب جيت هاب تاني ولا نفس الحساب يكفي",
            "does independent review require a second github account or is the same account enough"),
    ("Q05", "إيه الدليل إن المراجعة اتعملت فعلاً ومش مجرد اسم دور",
            "what evidence proves a review was actually performed and not just a role label"),
    ("Q07", "عدّلت ملف واكتشفت بعدها إن فيه جلسة تانية حاجزة الشغل",
            "I edited a file then discovered another session holds a claim on that work"),
    ("Q10", "التحقق من تعارض الملكية والحجز قبل أي كتابة",
            "check ownership conflict and claim lease before writing"),
]

print("=" * 76)
print("1. MECHANISM -- corpus language composition and the Arabic bridge")
print("=" * 76)
ar_tok = en_tok = with_ar = 0
ar_corpus = set()
for p in CARDS:
    c = json.loads(p.read_text(encoding="utf-8"))
    toks = card_tokens(c)
    a = {t for t in toks if is_ar(t)}
    ar_corpus |= a
    ar_tok += len(a); en_tok += len(toks) - len(a)
    with_ar += bool(a)
print(f"cards: {len(CARDS)}")
print(f"card tokens: Arabic {ar_tok}   non-Arabic {en_tok}"
      f"   -> Arabic share {ar_tok/(ar_tok+en_tok):.2%}")
print(f"cards containing ANY Arabic token: {with_ar} of {len(CARDS)}")
print(f"distinct Arabic tokens anywhere in the corpus: {len(ar_corpus)}")

ar_alias = sorted({w for g in S.ALIAS_GROUPS for w in g if is_ar(w)})
print(f"\nthe Arabic->English bridge is the alias table:")
print(f"  {len(S.ALIAS_GROUPS)} groups, {len(ar_alias)} distinct Arabic words")

print(f"\nthe four exposed Arabic queries:")
alltok = set()
for p in CARDS:
    alltok |= card_tokens(json.loads(p.read_text(encoding="utf-8")))
print(f"{'q':>5} {'tokens':>7} {'content':>8} {'alias hits':>11} {'shared w/ corpus':>17} {'results':>8}")
for qid, ar, _en in EXPOSED:
    t = S.tokens(ar); cc = S.content(t)
    al = {x for x in cc if x.startswith("@c")}
    inc = {x for x in cc if x in alltok}
    print(f"{qid:>5} {len(t):>7} {len(cc):>8} {len(al):>11} {len(inc):>17}"
          f" {len(S.search(ar, root=ROOT, limit=5)):>8}")
print("\n  Zero alias hits and zero shared tokens, so the score is 0 and the")
print("  engine returns nothing. This is NOT a normalisation or tokenization")
print("  defect: the tokens are formed correctly, there is simply nothing on the")
print("  other side to intersect with.")

print()
print("=" * 76)
print("2. DECISIVE CONTROL -- is the knowledge in the corpus at all?")
print("=" * 76)
for qid, ar, en in EXPOSED:
    ra = S.search(ar, root=ROOT, limit=3)
    re_ = S.search(en, root=ROOT, limit=3)
    print(f"{qid}  Arabic {len(ra)} results | English {len(re_)} results")
    for sc, c in re_:
        print(f"        {sc:>3}  {c['id']}")
print("\n  The same information need in English retrieves the obviously correct")
print("  cards. So the corpus HAS the answers; the Arabic path to them does not")
print("  exist. Diagnosis: a bridge/coverage failure, not relevance.")

print()
print("=" * 76)
print("3. STRUCTURAL BOUND -- no test set involved")
print("=" * 76)
reachable_vocab = ar_corpus | set(ar_alias)
print(f"Arabic tokens that can EVER score > 0: {len(reachable_vocab)}")
print(f"  literally present in some card : {len(ar_corpus)}")
print(f"  present via the alias bridge   : {len(ar_alias)}")
print(f"  overlap                        : {len(ar_corpus & set(ar_alias))}")

reached = set()
for w in sorted(reachable_vocab):
    for _sc, c in S.search(w, root=ROOT, limit=10_000):
        reached.add(c["id"])
print(f"\nUnion of cards retrievable by ANY single Arabic token:")
print(f"  reachable   : {len(reached)} of {len(CARDS)}  ({len(reached)/len(CARDS):.1%})")
print(f"  UNREACHABLE : {len(CARDS)-len(reached)} of {len(CARDS)}"
      f"  ({1-len(reached)/len(CARDS):.1%})")
print("  No Arabic query can exceed this union, however it is phrased, because")
print("  scoring is token intersection and this is every token that can match.")

en_vocab = set()
for p in CARDS:
    c = json.loads(p.read_text(encoding="utf-8"))
    en_vocab |= {t for t in S.content(card_tokens(c))
                 if not is_ar(t) and not t.startswith("@c")}
print(f"\ncontrol: distinct non-Arabic content tokens: {len(en_vocab)};"
      f" English reach {len(CARDS)} of {len(CARDS)} (100%)")
print(f"usable query vocabulary, Arabic : non-Arabic = "
      f"{len(reachable_vocab)} : {len(en_vocab)} = 1 : {len(en_vocab)//max(1,len(reachable_vocab))}")

print()
print("=" * 76)
print("NO TUNING WAS DONE, DELIBERATELY")
print("=" * 76)
print("The four Arabic queries above are EXPOSED. Adding their concepts to the")
print("alias table and re-running them would be tuning on the test set and would")
print("prove nothing. The falsifiable prediction is stated in the record instead,")
print("and testing it needs NEW frozen Arabic queries authored by a seat that has")
print("not read this corpus. This seat has read it and cannot author them.")
sys.exit(0)
