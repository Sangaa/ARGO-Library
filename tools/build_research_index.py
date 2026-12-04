#!/usr/bin/env python3
"""
Build the Library's index of the research repository.

WHY THIS EXISTS. The retrieval engine could only ever read `../cards`. The
Owner asked thirteen questions in Arabic; five of them had material in
`Sangaa/ARGO-Research` and none of it was reachable, because the engine never
opens that repository. His instruction: make the Library search the research
repo, so experience is not rediscovered and the same mistakes are not repeated.

WHAT IT PRODUCES. `index/research_index.json` -- one entry per research
document, holding its path, title, headings, the SET of content tokens of the
WHOLE document, and a short display excerpt, plus the exact commit the index was
built from.

A token set, not an excerpt. The first version of this indexer stored the first
1500 characters of each document, and 87% of the documents were longer than
that -- so a term appearing deeper in a file could never be matched, which is
exactly the failure the Owner asked to prevent. A set of tokens matches anywhere
in the document, costs under 2 MB for the whole repository, and destroys order,
so it is an index and not a copy: the document cannot be reconstructed from it.

WHAT IT DELIBERATELY DOES NOT DO.
  - It does not store document text beyond a short display excerpt. The token
    set is unordered and deduplicated.
  - It reads regular blobs from the caller's pinned HEAD commit. A local HEAD
    may be unpublished. Publish only indexes built from verified public input.
    The scheduled refresh checks out public Sangaa/ARGO-Research main.
  - It does not rank. Ranking stays in search.py, so there is one scorer.

Usage:
    python3 -I tools/build_research_index.py [path-to-ARGO-Research] [-o out.json]
Default research path: $ARGO_RESEARCH_PATH, else a sibling `argo-research`.
"""
import argparse, json, os, pathlib, re, subprocess, sys, tempfile, datetime

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import search as _engine   # one tokenizer for the whole Library, never a second one

EXCERPT_CHARS = 240            # display only; matching uses the token set
INDEXED_SUFFIX = {".md", ".txt"}
SKIP_PARTS = {".git", "__pycache__", "node_modules", ".pytest_cache", ".github"}
HEADING = re.compile(r"^(#{1,4})\s+(.+?)\s*#*$", re.M)


def default_research_path() -> pathlib.Path:
    env = os.environ.get("ARGO_RESEARCH_PATH")
    if env:
        return pathlib.Path(env)
    here = pathlib.Path(__file__).resolve().parent.parent
    for cand in (here.parent / "argo-research", here.parent / "ARGO-Research"):
        if cand.is_dir():
            return cand
    return here.parent / "argo-research"


def git(root: pathlib.Path, *args: str) -> str:
    try:
        return subprocess.run(["git", "-C", str(root), *args],
                              capture_output=True, text=True, timeout=60,
                              check=True).stdout.strip()
    except (subprocess.SubprocessError, OSError):
        return ""


def title_of(text: str, path: pathlib.PurePath) -> str:
    m = HEADING.search(text)
    if m and len(m.group(1)) == 1:
        return m.group(2).strip()
    return path.stem.replace("_", " ")


def dirty_paths(root: pathlib.Path):
    """Tracked or untracked changes in the source tree.

    The builder reads the WORKING TREE, so an index can contain uncommitted or
    untracked bytes while naming a commit that does not hold them. THOTH
    demonstrated exactly that (Library #105, 2026-11-30): a dirty tracked file
    and an untracked document were both indexed under an unchanged HEAD and the
    checker still returned PASS. The index is not wrong about its commit -- it
    is wrong about what it contains.

    So the state is recorded rather than guessed at, and the checker refuses an
    index built from a dirty tree.
    """
    out = git(root, "status", "--porcelain")
    return [l[3:] for l in out.splitlines() if l.strip()][:50]


def github_blob_base(remote: str) -> str | None:
    """https blob base for a github remote, or None when it is not one.

    Accepts the https and ssh spellings and an optional .git suffix. Case is
    preserved exactly as the remote spells it: the remote is the only evidence
    of the real owner/repo here, and silently re-casing it would reintroduce
    the guess this function exists to remove.
    """
    if not remote:
        return None
    m = re.match(r"(?:https://github\.com/|git@github\.com:)([^/]+)/(.+?)(?:\.git)?/?$",
                 remote.strip())
    return f"https://github.com/{m.group(1)}/{m.group(2)}/blob" if m else None


def build(research: pathlib.Path) -> dict:
    if not research.is_dir():
        sys.exit(f"research repository not found: {research}\n"
                 f"pass it as an argument or set ARGO_RESEARCH_PATH")
    commit = git(research, "rev-parse", "HEAD^{commit}")
    if not commit:
        raise ValueError("research repository has no resolvable HEAD commit")
    remote = git(research, "config", "--get", "remote.origin.url")
    # Every document url used to be hardcoded to Sangaa/ARGO-Research while this
    # remote decided source_repository, so an index built against any other
    # checkout silently attributed its documents to ARGO-Research. Derive both
    # from the same string, and emit no url at all when it cannot be derived --
    # a missing link is recoverable, a confidently wrong one is not.
    blob_base = github_blob_base(remote)
    dirty = dirty_paths(research)
    docs, skipped = [], 0
    git_command = ["git", "--no-replace-objects", "-C", str(research)]
    entries = subprocess.check_output(
        [*git_command, "ls-tree", "-r", "-z", "--full-tree", commit], timeout=60
    )
    for entry in entries.split(b"\0")[:-1]:
        metadata, name = entry.split(b"\t", 1)
        mode, _, oid = metadata.split()
        if mode not in (b"100644", b"100755"):
            continue
        rel = name.decode("utf-8")
        p = pathlib.PurePosixPath(rel)
        if p.suffix.lower() not in INDEXED_SUFFIX or SKIP_PARTS.intersection(p.parts):
            continue
        raw = subprocess.check_output(
            [*git_command, "cat-file", "blob", oid.decode("ascii")], timeout=60
        )
        try:
            text = raw.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
        except UnicodeDecodeError:
            skipped += 1
            continue
        heads = [m.group(2).strip() for m in HEADING.finditer(text)][:40]
        body = re.sub(r"\s+", " ", text).strip()
        toks = sorted(_engine.content(_engine.tokens(text)))
        docs.append({
            "path": rel,
            "title": title_of(text, p),
            "headings": heads,
            "tokens": toks,
            "excerpt": body[:EXCERPT_CHARS],
            "chars": len(body),
            "url": (f"{blob_base}/{commit}/{rel}"
                    if commit and blob_base else None),
        })
    return {
        "schema": "ARGO-LIBRARY-RESEARCH-INDEX/V1",
        "source_repository": remote or "Sangaa/ARGO-Research",
        "source_commit": commit,
        "built_at": datetime.datetime.now(datetime.timezone.utc)
                      .replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "excerpt_chars": EXCERPT_CHARS,
        "match_basis": "token_set_of_whole_document",
        "indexed_suffixes": sorted(INDEXED_SUFFIX),
        "document_count": len(docs),
        "unreadable_skipped": skipped,
        "input_source": "working_tree",
        "source_tree_clean": not dirty,
        "source_tree_dirty_paths": dirty,
        "scope_note": ("An index, not a copy. Matching uses the UNORDERED SET of "
                       "content tokens of the whole document, so a term is found "
                       "wherever it appears; the document cannot be reconstructed "
                       "from the set. The excerpt is for display only and plays no "
                       "part in matching. The source file at source_commit remains "
                       "authoritative, and this index goes stale the moment that "
                       "commit is not current."),
        "documents": docs,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("research", nargs="?", default=None)
    ap.add_argument("-o", "--out", default=None)
    a = ap.parse_args()
    research = pathlib.Path(a.research) if a.research else default_research_path()
    out = pathlib.Path(a.out) if a.out else (
        pathlib.Path(__file__).resolve().parent.parent / "index" / "research_index.json")
    idx = build(research.resolve())
    out.parent.mkdir(parents=True, exist_ok=True)
    # Atomic. A direct write interrupted part-way leaves a truncated JSON file
    # where a valid index used to be, and every search then fails on a file that
    # looks like ours. THOTH showed the five cases (Library #105): staged writes
    # preserve the old bytes on interruption, a direct write destroys them.
    fd, tmp = tempfile.mkstemp(dir=str(out.parent), prefix=".index-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(idx, ensure_ascii=False, indent=1) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        json.loads(pathlib.Path(tmp).read_text(encoding="utf-8"))   # never publish unparseable
        os.replace(tmp, out)
    finally:
        pathlib.Path(tmp).unlink(missing_ok=True)
    ntok = sum(len(d["tokens"]) for d in idx["documents"])
    print(f"indexed {idx['document_count']} documents from {research}")
    print(f"  commit      {idx['source_commit']}")
    print(f"  tokens      {ntok} across the corpus, "
          f"{ntok//max(1,idx['document_count'])} per document on average")
    print(f"  basis       whole document, not an excerpt")
    print(f"  unreadable  {idx['unreadable_skipped']}")
    if idx.get("source_tree_clean") is False:
        print(f"  SOURCE TREE DIRTY: {len(idx['source_tree_dirty_paths'])} path(s). The index")
        print(f"    names commit {idx['source_commit'][:12]} but holds working-tree bytes that")
        print(f"    commit does not contain. check_research_index.py will refuse it.")
    print(f"  written     {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
