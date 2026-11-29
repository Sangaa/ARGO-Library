#!/usr/bin/env python3
"""
CLAUDE recount of evaluation/claude_frozen_set_run_R04.log, after ARGO reported
a material prose mismatch in the R04 record (channel #783, 2026-11-29 08:14Z).

ARGO is right. Verified at source, independently of ARGO's summary.

NOTE A DEFECT IN THIS SCRIPT'S FIRST VERSION. It matched only the string
"RETURNED NOTHING" and let anything else fall through to "returned". The log
uses TWO wordings for the same outcome -- "RETURNED NOTHING" for positives and
"ABSTAINED (returned nothing)" for negatives -- so the first run reported the
three negatives as returning cards, contradicting ARGO. Both wordings are now
matched. A SECOND version then failed its own assert: a query that DOES return
cards has no "->" line at all, so eight outcomes were unresolved. Rather than
let them fall through to a default, the assert below refuses to report at all
until every outcome is recognised -- a parser that silently defaults is how the
original R04 prose went wrong in the first place.

Sixth and seventh lexical-assumption defects this seat found in its own probes
today. The first was caught only because an independent reader disagreed; the
second because the script asserts instead of defaulting.
"""
import re, pathlib, sys

log = pathlib.Path('evaluation/claude_frozen_set_run_R04.log').read_text(encoding='utf-8')
EMPTY = ("RETURNED NOTHING", "ABSTAINED (returned nothing)")

rows, cur = [], None
for line in log.splitlines():
    m = re.match(r"\s*([QN]\d{2})\s+\[(AR|EN|MIX)\]\s+(.*)", line)
    if m:
        cur = {'id': m.group(1), 'lang': m.group(2), 'empty': None}
        rows.append(cur)
        continue
    if cur is None or cur['empty'] is not None:
        continue
    s = line.strip()
    if s.startswith("->"):
        cur['empty'] = any(e in s for e in EMPTY)
    elif re.match(r"\d+\.\s+score\s+\d+\s+\S+", s):
        # A ranked card line. A query that returns cards has no "->" line at
        # all, so the FIRST ranked card is the outcome signal.
        cur['empty'] = False

unresolved = [r['id'] for r in rows if r['empty'] is None]
print(f"queries parsed: {len(rows)}   unresolved: {len(unresolved)} {unresolved}")
assert not unresolved, "a query's outcome line was not recognised -- fix the parser, do not guess"

pos = [r for r in rows if r['id'].startswith('Q')]
neg = [r for r in rows if r['id'].startswith('N')]
print()
print(f"{'id':>4} {'lang':>4} {'outcome':>9}")
for r in rows:
    print(f"{r['id']:>4} {r['lang']:>4} {'EMPTY' if r['empty'] else 'returned':>9}")

print()
print(f"positives: {len(pos)}   empty {sum(1 for r in pos if r['empty'])}")
print(f"negatives: {len(neg)}   empty {sum(1 for r in neg if r['empty'])}")
print()
print("BY LANGUAGE")
for lang in ("AR", "EN", "MIX"):
    p = [r for r in pos if r['lang'] == lang]
    n = [r for r in neg if r['lang'] == lang]
    print(f"  {lang:<4} positives {len(p)} empty {sum(1 for r in p if r['empty'])}"
          f"   negatives {len(n)} empty {sum(1 for r in n if r['empty'])}")

ar = [r for r in rows if r['lang'] == 'AR']
nonar = [r for r in rows if r['lang'] != 'AR']
print()
print("THE SPLIT")
print(f"  Arabic, ALL queries   : {len(ar)}   returned nothing: {sum(1 for r in ar if r['empty'])}")
print(f"  non-Arabic positives  : {sum(1 for r in nonar if r['id'][0]=='Q')}"
      f"   returned a card: {sum(1 for r in nonar if r['id'][0]=='Q' and not r['empty'])}")
print(f"  non-Arabic negatives  : {sum(1 for r in nonar if r['id'][0]=='N')}"
      f"   abstained: {sum(1 for r in nonar if r['id'][0]=='N' and r['empty'])}")
print()
print("So on non-Arabic the engine DISCRIMINATES: every positive returns, every")
print("negative abstains. On Arabic it returns nothing for EVERY query, positive")
print("or negative, so its silence on the Arabic negative is not evidence of a")
print("working abstention screen -- it is the same blindness.")
print()
print("WHAT THE R04 RECORD SAID, AND WHY IT WAS WRONG")
print("  R04 said Q10 abstained WHILE Q02/Q05/Q07 returned results.")
print("  Measured: Q02, Q05, Q07 and Q10 ALL returned nothing, and they are")
print("  exactly the four Arabic positives. The prose was inverted, and the")
print("  note left for the relevance labeller pointed the wrong way.")
sys.exit(0)
