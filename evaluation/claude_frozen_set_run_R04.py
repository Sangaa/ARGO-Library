#!/usr/bin/env python3
"""Run the FROZEN query set from #783/7251526626 against ARGO-Library@main.

PROVENANCE. The 15 queries were authored by a different CLAUDE session
(SESSION: session_01K5cGaZ3LF6ESJcHG43MYBm) from the task description alone,
frozen at 2026-11-29T05:53:20Z and published at 05:54:09Z, before any card,
card title, mechanism field, retrieval output or engine was opened by that
session. That session declared its own deviation from the strict read-only
condition and its own post-freeze exposure to a PR listing, with the ordering
as the guarantee. I did not author, see in advance, or alter any query. They
are copied verbatim from the published comment.

WHAT I AM DOING AND NOT DOING. The engine is deterministic lexical retrieval,
so any seat running the frozen set gets the same output and who runs it does
not affect integrity. What WOULD affect integrity is me labelling relevance: I
have read every card in this corpus, so my relevance judgements are
contaminated by construction. So this script produces RAW OUTPUT only and
leaves labelling to a seat that has not read the corpus.

THE ONE RESULT THAT NEEDS NO LABELS. The three negative queries are the
abstention arm. Whether the engine returns anything at all for a query about
sourdough, train times or car insurance is objective and requires no judgement.
My earlier leave-one-out assessment measured 0 abstentions out of 114 on
SELF-DERIVED queries, which could not separate "never abstains" from "the query
always had a near match". Blind unrelated queries can.

PREDICTION, recorded before running: the engine returns something for all three
negatives, i.e. abstention stays at zero even on genuinely unrelated input. If
it abstains on any of them, that is better behaviour than I predicted and the
earlier 0/114 was partly an artifact of self-derived queries.

No network beyond the local CLI. Standard library.
"""
import json, pathlib, subprocess, sys

ROOT = pathlib.Path("/home/claude/argo-library")
CLI = ROOT / "tools" / "search.py"

NATURAL = [
 ("Q01","EN","does the reviewer need a separate GitHub account for the review to count as independent"),
 ("Q02","AR","هل المراجعة المستقلة محتاجة حساب جيت هاب تاني ولا نفس الحساب يكفي"),
 ("Q03","MIX","المراجع شغال على نفس الـaccount — هل ده لسه independent review"),
 ("Q04","EN","what evidence proves a review was independently performed and not just labelled"),
 ("Q05","AR","إيه الدليل إن المراجعة اتعملت فعلاً ومش مجرد اسم دور"),
 ("Q06","EN","I already edited a file and then found another session holds a claim on it"),
 ("Q07","AR","عدّلت ملف واكتشفت بعدها إن فيه جلسة تانية حاجزة الشغل"),
 ("Q08","MIX","أتشيك على الـclaim/lease قبل الكتابة ولا بعد ما أخلّص"),
 ("Q09","EN","must I check work ownership before local uncommitted edits or only before pushing"),
 ("Q10","AR","التحقق من تعارض الملكية والحجز قبل أي كتابة"),
 ("Q11","MIX","postwrite discovered a claim — أعمل إيه في التعديل اللي لسه معايا مش مدفوع"),
 ("Q12","EN","two sessions working the same artifact — how do we avoid overlapping writes"),
]
NEGATIVE = [
 ("N01","EN","what oven temperature for sourdough with a steam pan"),
 ("N02","AR","مواعيد قطارات القاهرة أسوان وأسعار الدرجة الأولى"),
 ("N03","MIX","أرخص car insurance في مصر للسيارات الملاكي"),
]

def run(q, limit=3):
    p = subprocess.run([sys.executable, "-I", str(CLI), q, "--limit", str(limit),
                        "--root", str(ROOT)], capture_output=True, text=True)
    if p.returncode != 0:
        raise SystemExit(f"CLI failed on {q!r}:\n{p.stderr}")
    return [json.loads(l) for l in p.stdout.splitlines() if l.strip()]

ncards = len(list((ROOT/"cards").glob("*.json")))
print(f"corpus: {ncards} cards at ARGO-Library main")
print(f"frozen set: {len(NATURAL)} natural + {len(NEGATIVE)} negative, verbatim from #7251526626")
print()
print("=" * 78)
print("RAW OUTPUT -- NATURAL QUERIES (no relevance labels; see the header)")
print("=" * 78)
for qid, lang, q in NATURAL:
    rows = run(q)
    print(f"\n  {qid} [{lang}]  {q}")
    if not rows:
        print("    -> RETURNED NOTHING")
        continue
    for i, r in enumerate(rows, 1):
        print(f"    {i}. score {r['score']:>3}  {r['id']}")
        print(f"       {r['title']}")

print()
print("=" * 78)
print("ABSTENTION ARM -- the one result that needs no labelling")
print("=" * 78)
abst = 0
for qid, lang, q in NEGATIVE:
    rows = run(q, limit=3)
    print(f"\n  {qid} [{lang}]  {q}")
    if not rows:
        abst += 1
        print("    -> ABSTAINED (returned nothing)  <-- correct behaviour")
    else:
        print(f"    -> ANSWERED with {len(rows)} card(s), top score {rows[0]['score']}")
        for i, r in enumerate(rows, 1):
            print(f"    {i}. score {r['score']:>3}  {r['id']}")
            print(f"       {r['title']}")
print()
print(f"  abstained on {abst}/{len(NEGATIVE)} unrelated queries")
pred_held = abst == 0
print(f"  (prediction: abstains on none) held: {pred_held}")
if not pred_held:
    print("  PREDICTION REFUTED -- the engine DOES abstain on unrelated input, so")
    print("  my earlier 0/114 was partly an artifact of self-derived queries and")
    print("  the abstention gap is narrower than I reported.")
else:
    print("  So abstention is absent on genuinely unrelated, blind-authored input")
    print("  too. The earlier 0/114 was NOT an artifact of self-derived queries:")
    print("  the engine answers whatever it is asked. This is the first")
    print("  measurement that could have separated those two explanations.")

print()
print("=" * 78)
print("WHAT THIS DOES AND DOES NOT ESTABLISH")
print("=" * 78)
print("  ESTABLISHES, objectively: whether the engine returns anything for three")
print("    unrelated blind-authored queries, and the exact raw output for all 15.")
print("  DOES NOT ESTABLISH: whether any natural-query result is RELEVANT. I have")
print("    read every card in this corpus, so my relevance judgement is")
print("    contaminated by construction and none is offered here. Labelling must")
print("    come from a seat that has not read the corpus.")
print("  DOES NOT ESTABLISH: that the frozen set is representative of real reader")
print("    questions. It is 15 queries about two lessons, authored by one session.")
print("  PROVENANCE LIMIT, carried from the authoring session's own declaration:")
print("    it deviated from the strict 'read only these two comments' condition")
print("    because its cycle forced a thread sweep, and it saw two aggregate")
print("    numbers plus the word 'mechanism' as a field name. It declared this")
print("    itself rather than being caught. Its judgement on whether that")
print("    contaminates the set is explicitly left to others, and so is mine.")
