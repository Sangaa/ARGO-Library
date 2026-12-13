"""Local deterministic lexical retrieval; no network, no learning claim.

Bilingual since 2026-11-26 (CLAUDE, issue #1, ARGO baseline
evaluation/BILINGUAL_BASELINE_2026-11-26.md, which assigns search solution
exploration to CLAUDE and asks for conservative normalisation, bilingual concept
aliases and semantic ranking to be kept SEPARATE).

So each repair is its own layer with its own flag, and every layer can be turned
off independently, because a change you cannot switch off is a change you cannot
measure. Defaults reproduce the recommended configuration; `--layers` overrides
it, and `--layers none` reproduces the ORIGINAL pre-2026-11-26 engine exactly, so
the before/after comparison is run rather than remembered.

LAYER 1  norm      conservative Unicode normalisation of Arabic (NOT prefix
                   stripping): unify the alef forms, drop tatweel, drop harakat,
                   unify alef maqsura. This is what makes إختبار match اختبار.
LAYER 2  article   the definite article, handled ADDITIVELY: a token beginning
                   ال also indexes its remainder, so الصلاحيات matches صلاحيات
                   WITHOUT destroying الله, اللغة or any word whose ال is part of
                   the stem -- the original token is always kept. ARGO's baseline
                   says do not blindly strip prefixes; adding a variant is not
                   stripping one.
LAYER 3  stop      discount function words in both languages before scoring.
LAYER 4  content   a card must share at least one MEANING-CARRYING token with the
                   query to be returned at all, whatever its score. Function words
                   do not count; an explicit alias concept does. Without this,
                   matching on articles alone returns the whole corpus (card
                   stopword-scoring-20261126).
LAYER 5  alias     explicit bilingual concept aliases, and ONLY where the concepts
                   are the same concept. authentication/مصادقة are aliases;
                   authorization/تخويل are aliases; the two groups are NOT
                   connected, because ARGO's baseline says not to conflate them
                   and fixtures fx-authn / fx-authz exist to catch it.

Also new: --root. The engine previously derived its corpus from its own file
location, so it could only ever read ../cards and could NOT be pointed at a test
corpus -- which is why it had never been evaluated against one. Its own test
harness found this by returning live cards while claiming to query a fixture.
An engine that cannot be aimed at a corpus cannot be measured on one.

No semantic ranking. No embeddings. No network. Nothing is learned or stored.
"""
import argparse
import json
import math
import os
import subprocess
import sys
import re
import pathlib
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

ALL_LAYERS = ("norm", "article", "stop", "content", "alias")
DEFAULT_LAYERS = frozenset(ALL_LAYERS)

# ---------------------------------------------------------------- layer 1: norm
_HARAKAT = re.compile(r"[ؐ-ًؚ-ٰٟۖ-ۭ]")
_TATWEEL = "ـ"
_ALEF_MAP = str.maketrans({
    "أ": "ا", "إ": "ا", "آ": "ا",  # أ إ آ -> ا
    "ٱ": "ا",                                          # ٱ   -> ا
    "ى": "ي",                                          # ى   -> ي
})
# ة -> ه is deliberately NOT applied: it merges distinct words often enough that
# it belongs with aliases, not with conservative normalisation.


def normalize_ar(s):
    s = unicodedata.normalize("NFKC", s)
    s = s.replace(_TATWEEL, "")
    s = _HARAKAT.sub("", s)
    return s.translate(_ALEF_MAP)


# ------------------------------------------------------------- layer 3: stop
STOP = set("""
a an the is are was were be been being am do does did of to in into on at as by
for from with without that this these those there here it its his her their our
your my not no and or but if else than then so such which who whom whose what
when where why how can could may might must shall should will would have has had
i you he she we they me him us them one two also very more most much many
هل ما مش لا ولا و في من على عن الى إلى ده دي ديه دا اللي الذي التي يا كده كدة
برضه بس انا أنا انت أنت هو هي احنا إحنا هم هما كان كانت يكون تكون ان أن إن
عشان علشان لأن لان بعد قبل مع عند لو كل بعض اي أي ايه إيه فيه فيها له لها
""".split())

# ------------------------------------------------------------ layer 5: alias
# Each group is ONE concept in two languages. Groups are NEVER merged: ARGO's
# baseline says not to conflate authentication with authorization, and fixtures
# fx-authn / fx-authz exist to catch it if a change does.
#
# WHAT IS DELIBERATELY NOT HERE, and why. The first version of this list included
# the generic English words `scope`, `test`, `direct` and `measure`. Measured
# against the live 7-card corpus, those appear in 3, 4, 4 and 4 cards
# respectively -- because every research card has a SCOPE field, describes a
# TEST, contrasts DIRECT with indirect, and reports a MEASUREMENT. The alias layer
# turned each of them into a false-positive generator: a query for صلاحيات
# returned two of TOTO's number-theory cards on the strength of the token `scope`
# alone, with no real shared term.
#
# The 5-card fixture could not have caught it -- none of its cards used those
# words in a research sense -- which is the "a 5-card corpus cannot measure
# ranking quality" limitation in this suite's own PASS message, biting within
# minutes of being written. A live-corpus precision check is now part of
# tests/retrieval_bilingual_R02.py so the next one is caught by measurement.
#
# RULE: an alias term must be unambiguous IN THIS CORPUS. A term that appears in
# half the cards is not a concept marker, it is a stopword with ambitions.
ALIAS_GROUPS = [
    {"authentication", "authenticate", "authn", "مصادقة", "هوية",
     "login", "signin", "تسجيل-دخول"},
    {"authorization", "authorize", "authz", "تخويل", "permission", "permissions",
     "صلاحيات", "privilege"},
    {"capability", "قدرة", "قدرات"},
    {"اختبار", "تجربة", "فحص"},
    {"مباشر", "مباشرة"},
    {"وسيط", "غير-مباشر"},
    {"retrieval", "استرجاع", "بحث"},
    {"قياس", "مقياس"},
    {"reproducibility", "deterministic", "determinism", "تكرار", "استنساخ"},
]
_ALIAS = {}
for _i, _grp in enumerate(ALIAS_GROUPS):
    for _w in _grp:
        _ALIAS.setdefault(_w, set()).add(f"@c{_i}")


def tokens(s, layers=DEFAULT_LAYERS):
    """Token set for a string, under the enabled layers."""
    if "norm" in layers:
        s = normalize_ar(s)
    out = set(re.findall(r"\w+", s.casefold()))
    if "article" in layers:
        # additive: keep the original token AND its article-stripped remainder
        for t in list(out):
            if t.startswith("ال") and len(t) > 4:
                out.add(t[2:])
    if "alias" in layers:
        for t in list(out):
            out |= _ALIAS.get(t, set())
    return out


def content(toks, layers=DEFAULT_LAYERS):
    """Tokens that carry meaning: function words and alias markers removed."""
    if "stop" not in layers:
        return toks
    return {t for t in toks if t not in STOP}


def _fields(c):
    return (" ".join(c["mechanisms"]),
            c["title"],
            " ".join(c[k] for k in ("problem", "failure", "correction", "transfer")))


def search(query, root=ROOT, limit=5, layers=DEFAULT_LAYERS, with_concepts=False):
    """Ranked cards.

    Returns (score, card) pairs, as it always has. `with_concepts=True` returns
    (score, card, matched) triples instead.

    The signature is backward compatible on purpose. An earlier draft of this
    change returned triples unconditionally, which broke
    tests/retrieval_soundness_R01.py on the first run and would silently have
    broken any other seat's consumer the same way. A shared tool does not get to
    change the shape of its return value to add a feature.
    """
    layers = frozenset(layers)
    q = tokens(query, layers)
    qc = content(q, layers)
    results = []
    for p in sorted((root / "cards").glob("*.json")):
        c = json.loads(p.read_text(encoding="utf-8"))
        mech, title, body = (tokens(x, layers) for x in _fields(c))
        if "stop" in layers:
            mech, title, body = (content(x, layers) for x in (mech, title, body))
            qq = qc
        else:
            qq = q
        score = 3 * len(qq & mech) + 2 * len(qq & title) + len(qq & body)
        if not score:
            continue
        shared = qq & (mech | title | body)
        if "content" in layers:
            # A card must share something that CARRIES MEANING. An alias marker
            # counts: it is an explicit concept identity, which is the opposite of
            # a function word.
            #
            # It did not, at first. The content requirement demanded a literal
            # shared token and rejected alias-only matches, which blocked exactly
            # the case the alias layer exists for -- so layer 5 measured zero
            # benefit and was inert. Two layers written in the same change
            # contradicting each other; found by probing whether the alias layer
            # did anything at all rather than by assuming it did.
            if not shared:
                continue
        results.append((score, c, sorted(shared)))
    results.sort(key=lambda x: (-x[0], x[1]["id"]))
    results = results[:limit]
    if with_concepts:
        return results
    return [(s_, c_) for s_, c_, _ in results]


# ------------------------------------------- the research repository corpus
#
# The engine could only ever read `../cards`. The Owner asked thirteen questions
# in Arabic; five had material in Sangaa/ARGO-Research and none of it was
# reachable, because this engine never opened that repository. His instruction
# was to make the Library search it, so experience is not rediscovered and the
# same mistakes are not repeated.
#
# This is a SEPARATE function on purpose. `search()` keeps its signature and its
# return shape exactly as they were: an earlier change here returned triples
# unconditionally and broke another seat's consumer, and the lesson written into
# that docstring applies to this change too. A caller that wants research hits
# asks for them.

RESEARCH_INDEX = ROOT / "index" / "research_index.json"
_RESEARCH_CACHE = {}


def _research_checkout():
    """A local ARGO-Research working tree, if one is reachable. Else None."""
    env = os.environ.get("ARGO_RESEARCH_PATH")
    cands = [pathlib.Path(env)] if env else []
    cands += [ROOT.parent / "argo-research", ROOT.parent / "ARGO-Research"]
    for c in cands:
        if (c / ".git").exists():
            return c
    return None


def _head_of(root):
    try:
        r = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"],
                           capture_output=True, text=True, timeout=30, check=True)
        return r.stdout.strip() or None
    except (subprocess.SubprocessError, OSError):
        return None


def refresh_research_index(path=None, research=None):
    """Rebuild the index from a local research checkout. Returns the new index,
    or None if it could not be built.

    Never raises into a search. A failed refresh leaves whatever index was
    already there, which is the safer of the two wrong answers: a stale index
    that says which commit it is from beats no results at all, and the staleness
    is reported rather than hidden.
    """
    research = research or _research_checkout()
    if research is None:
        return None
    path = pathlib.Path(path) if path else RESEARCH_INDEX
    builder = pathlib.Path(__file__).resolve().parent / "build_research_index.py"
    if not builder.is_file():
        return None
    try:
        subprocess.run([sys.executable, "-I", str(builder), str(research),
                        "-o", str(path)],
                       capture_output=True, text=True, timeout=600, check=True)
    except (subprocess.SubprocessError, OSError):
        return None
    _RESEARCH_CACHE.pop(str(path), None)
    return load_research_index(path, auto_refresh=False)


def load_research_index(path=None, auto_refresh=None):
    """The index built by tools/build_research_index.py, or None if absent.

    Absent is a normal state -- a checkout without the index still has a working
    card search -- so this returns None rather than raising. It never silently
    substitutes an empty index for a missing one: None and an index of zero
    documents are different answers and callers can tell them apart.

    SELF-UPDATING. A snapshot index goes stale silently, and the Owner asked
    that nobody have to remember to refresh it. So when a local research
    checkout is reachable and its HEAD is not the commit this index was built
    from, the index is rebuilt here, on the spot, before the search runs. One
    `git rev-parse` decides it, the rebuild happens only when the commit has
    actually moved, and the result is cached for the process.

    Set ARGO_LIBRARY_NO_AUTO_INDEX=1 to turn this off -- a measurement that
    needs a fixed corpus must be able to pin one, and a tool that silently
    rebuilds the thing you are measuring is a tool that cannot be measured.
    """
    path = pathlib.Path(path) if path else RESEARCH_INDEX
    key = str(path)
    if key not in _RESEARCH_CACHE:
        _RESEARCH_CACHE[key] = (json.loads(path.read_text(encoding="utf-8"))
                                if path.is_file() else None)
    idx = _RESEARCH_CACHE[key]

    if auto_refresh is None:
        auto_refresh = os.environ.get("ARGO_LIBRARY_NO_AUTO_INDEX", "") != "1"
    if not auto_refresh or key in _REFRESH_ATTEMPTED:
        return idx

    research = _research_checkout()
    if research is None:
        return idx                      # nothing to compare against; say nothing
    head = _head_of(research)
    if head is None or (idx is not None and head == idx.get("source_commit")):
        return idx

    _REFRESH_ATTEMPTED.add(key)         # one attempt per process, never a loop
    rebuilt = refresh_research_index(path, research)
    return rebuilt if rebuilt is not None else idx


_REFRESH_ATTEMPTED = set()


def _document_frequency(idx):
    """How many documents each token appears in. Cached per index object.

    The cards are scored by counting shared tokens, which is fine for 120 short
    hand-written records. Over 584 research documents it is not: a long question
    like "الفرق بين لبن الإبل والماعز" shares a common word with hundreds of
    documents, and every one of them scores. Measured on the Owner's thirteen
    questions, plain counting returned 47 research hits of which 16 contained
    the question's own term -- 34% precision, with five questions returning
    nothing but noise.

    So a shared token is weighted by how rare it is, which is read off this
    corpus rather than chosen by hand. A word in most documents carries almost
    no evidence that this document is the one; a word in three documents carries
    a lot.

    FROM ONE REFERENCE COLLECTION, since 2026-12-13, and this is not a
    refinement -- how df is computed decides what the engine can find at all.

    The Library's own records were added to the corpus that day. They are
    documents ABOUT queries: its retrieval evaluations quote the very terms
    they study. Pooling them with the research corpus measured this, exactly:

      الظل    research alone  df 6/645  weight 4.68  -> admitted
              pooled          df 11/664 weight 4.10  -> REJECTED
              (5 of the 11 are Library documents discussing the term)

      بطاطس   research alone  df 0      -> correctly returns nothing
              pooled          df 4/664  weight 5.11  -> ADMITTED,
              and all four are Library documents using it as the worked
              example of a word nothing contains.

    So pooling suppressed the term a reader is looking for and surfaced the one
    chosen because it is absent.

    Per-source df was tried next and is also wrong, measured the same way: the
    Library collection is 19 documents, and IDF over 19 documents is noise --
    a term in 5 of them looks "common", so the Library's own evaluation records
    became unfindable by the very words they are about.

    What is actually needed is a REFERENCE collection: df is read off the
    research corpus alone, and every document is scored with those weights.
    Rarity then means "rare in the body of research", which is the question a
    reader is really asking, and a small satellite collection becomes
    searchable without voting on what counts as rare. A term absent from the
    research corpus gets weight 0 and admits nothing, which is what keeps
    بطاطس returning nothing even though four Library documents name it.
    """
    key = id(idx)
    if key not in _DF_CACHE:
        srcs = [s.get("name") for s in (idx.get("sources") or []) if s.get("name")]
        reference = srcs[0] if srcs else None       # the first source is the corpus proper
        ref_docs = [d for d in idx["documents"] if d.get("source") == reference] \
            if reference else idx["documents"]
        if not ref_docs:                            # a V1 index, or labels missing
            ref_docs = idx["documents"]
        df = {}
        for d in ref_docs:
            for t in set(d["tokens"]) | tokens(d["title"]) | tokens(" ".join(d["headings"])):
                df[t] = df.get(t, 0) + 1
        _DF_CACHE[key] = (df, max(1, len(ref_docs)))
    return _DF_CACHE[key]


_DF_CACHE = {}
#: A token in more than this share of the corpus is treated as carrying no
#: evidence of relevance on its own. Not tuned against a labelled set -- there
#: is none -- so it is set at the point where a token stops distinguishing
#: documents at all, and the precision it buys is measured and reported rather
#: than asserted.
COMMON_TOKEN_SHARE = 0.20


def search_research(query, limit=5, layers=DEFAULT_LAYERS, index=None,
                    min_token_evidence=4.5, with_concepts=False):
    """Ranked research documents. Returns (score, document) pairs.

    Fields: 3x a heading match, 2x a title match, 1x anywhere in the document.
    The third is the whole document's token set, so a term is found wherever it
    appears and not only near the top -- the first indexer stored a 1500
    character excerpt and 87% of the documents were longer than that.

    Each shared token contributes log(N / df) rather than 1, so a word that is
    everywhere adds almost nothing and a rare word decides the ranking.

    Admission is on the STRONGEST shared token, not on the sum. Summing was
    tried first and measured worse: raising a sum threshold dropped relevant
    documents faster than noise, because a document matching one genuinely rare
    term -- الظل, in 9 documents of 584, weight 4.2 -- scores below a document
    matching four ordinary words. Precision fell from 34% to 15%. So a document
    is admitted only if it shares at least ONE token distinctive enough to be
    evidence, and the weighted sum then ranks what was admitted.

    A document is NOT a card. It is a research record with its own lane,
    authority and scope, and it carries no `status`, no `limits` and no
    extractor. Callers must not present a research hit as a library card.
    """
    idx = load_research_index(index)
    if idx is None:
        return []
    layers = frozenset(layers)
    df, N = _document_frequency(idx)
    q = tokens(query, layers)
    qq = content(q, layers) if "stop" in layers else q

    def weight(t):
        n = df.get(t, 0)
        if n == 0 or n > COMMON_TOKEN_SHARE * N:
            return 0.0
        return math.log(N / n)

    out = []
    for d in idx["documents"]:
        title = tokens(d["title"], layers)
        heads = tokens(" ".join(d["headings"]), layers)
        body = set(d["tokens"])
        if "stop" in layers:
            title, heads = content(title, layers), content(heads, layers)
            body = content(body, layers)
        score = (3 * sum(weight(t) for t in qq & heads)
                 + 2 * sum(weight(t) for t in qq & title)
                 + sum(weight(t) for t in qq & body))
        shared = {t for t in qq & (heads | title | body) if weight(t) > 0}
        if not shared or max(weight(t) for t in shared) < min_token_evidence:
            continue
        if "content" in layers and not shared:
            continue
        out.append((round(score, 3), d, sorted(shared, key=lambda t: -weight(t))))
    out.sort(key=lambda x: (-x[0], x[1]["path"]))
    out = out[:limit]
    if with_concepts:
        return out
    return [(sc, d) for sc, d, _ in out]


def search_all(query, limit=5, layers=DEFAULT_LAYERS):
    """Both corpora, kept apart.

    Returns {"cards": [...], "research": [...], "research_index": {...}|None}.
    They are NOT merged into one ranked list: a card is a distilled, classified
    lesson with a status and stated limits, a research document is a record in
    its own lane, and one score does not mean the same thing in both. The
    research_index block carries the source commit, so a caller can see how
    stale the research side is.
    """
    idx = load_research_index()
    meta = None if idx is None else {
        "source_repository": idx.get("source_repository"),
        "source_commit": idx.get("source_commit"),
        "built_at": idx.get("built_at"),
        "document_count": idx.get("document_count"),
    }
    return {"cards": search(query, limit=limit, layers=layers),
            "research": search_research(query, limit=limit, layers=layers),
            "research_index": meta}


def parse_layers(spec):
    if spec is None:
        return DEFAULT_LAYERS
    spec = spec.strip().lower()
    if spec in ("none", "off", "original"):
        return frozenset()
    if spec == "all":
        return DEFAULT_LAYERS
    chosen = {s.strip() for s in spec.split(",") if s.strip()}
    bad = chosen - set(ALL_LAYERS)
    if bad:
        raise SystemExit(f"unknown layer(s): {sorted(bad)}; "
                         f"choose from {list(ALL_LAYERS)}, 'all', or 'none'")
    return frozenset(chosen)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("query")
    a.add_argument("--limit", type=int, default=5)
    a.add_argument("--layers", default=None,
                   help="comma list of %s, or 'all' (default), or 'none' to "
                        "reproduce the original engine" % (list(ALL_LAYERS),))
    a.add_argument("--concepts", action="store_true",
                   help="print the matched tokens/concepts instead of the card")
    a.add_argument("--research", action="store_true",
                   help="also search the research repository index, if built "
                        "(index/research_index.json). Research documents are "
                        "printed under a separate heading and are NOT cards: "
                        "they carry no status, no limits and no extractor.")
    a.add_argument("--research-only", action="store_true",
                   help="search only the research repository index")
    a.add_argument("--root", default=None,
                   help="corpus root containing cards/ (default: the repository "
                        "root next to this script)")
    args = a.parse_args()
    layers = parse_layers(args.layers)
    root = Path(args.root).resolve() if args.root else ROOT
    if not args.research_only and not (root / "cards").is_dir():
        raise SystemExit(f"no cards/ directory under {root}")

    if args.research or args.research_only:
        idx = load_research_index()
        if idx is None:
            print(json.dumps({"research": "NO INDEX -- run "
                                          "tools/build_research_index.py"},
                             ensure_ascii=False))
        else:
            print(json.dumps({"research_index": {
                "source_commit": idx["source_commit"],
                "built_at": idx["built_at"],
                "documents": idx["document_count"],
                "note": "a snapshot; the source repository is authoritative"}},
                ensure_ascii=False))
            for score, doc, shared in search_research(
                    args.query, limit=args.limit, layers=layers,
                    with_concepts=True):
                print(json.dumps({"score": score, "research_document": doc["path"],
                                  "title": doc["title"], "url": doc["url"],
                                  "matched": shared, "excerpt": doc["excerpt"]},
                                 ensure_ascii=False))
    if args.research_only:
        raise SystemExit(0)

    for score, card, shared in search(args.query, root=root, limit=args.limit,
                                      layers=layers, with_concepts=True):
        if args.concepts:
            print(json.dumps({"score": score, "id": card["id"],
                              "matched": shared}, ensure_ascii=False))
        else:
            print(json.dumps({"score": score, **card}, ensure_ascii=False))
