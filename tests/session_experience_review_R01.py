"""Task-scoped retrieval fixture; execute the actual CLI and search engine."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[1] / "tools" / "session_experience_review.py"


class ExperienceReview(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name)
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Synthetic test")
        self.git("config", "commit.gpgsign", "false")
        (self.repo / "cards").mkdir()
        (self.repo / "cards" / "README.md").write_text("Card index\n", encoding="utf-8")
        self.write("own", "HORUS")
        self.write("other", "CLAUDE")
        self.write("mixed", "HORUS; CLAUDE")
        self.write("other-two", "THOTH")
        self.git("add", "-A")
        self.git("commit", "-qm", "pinned fixture")
        self.head = self.git("rev-parse", "HEAD")

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args],
                                       text=True, stderr=subprocess.PIPE).strip()

    def write(self, cid, author, **kw):
        c = dict(id=cid, author=author, extractor="fixture", status="VERIFIED_BOUNDED",
                 title="merge conflict", mechanisms=["merge", "conflict"], problem="merge",
                 failure="stale", correction="preserve", transfer="preserve",
                 limits="synthetic", source={"url": "https://example.invalid", "visibility": "public"})
        c.update(kw)
        (self.repo / "cards" / (cid+".json")).write_text(json.dumps(c), encoding="utf-8")

    def run_tool(self, *extra, query="merge conflict", rev=None, limit=3):
        args = [sys.executable, "-I", str(TOOL), "--repo", str(self.repo),
                "--revision", rev or self.head, "--query", query,
                "--own-author", "HORUS", "--limit", str(limit), *extra]
        p = subprocess.run(args, capture_output=True, text=True)
        return p.returncode, json.loads(p.stdout)

    def test_partition_and_no_application_claim(self):
        code, out = self.run_tool("--own-card", "mixed")
        self.assertEqual(code, 0)
        self.assertEqual(out["matching_counts"], {"own_author_exact": 1,
                         "own_card_declared": 1, "other_or_mixed_author": 2})
        for rows in out["groups"].values():
            for row in rows:
                self.assertEqual((row["reuse_status"], row["outcome"], row["relevance"]),
                                 ("RETRIEVED", "NOT_APPLIED", "NOT_ASSESSED"))
                self.assertEqual(row["revision"], self.head)

    def test_mixed_not_inferred_as_own(self):
        code, out = self.run_tool()
        self.assertEqual(code, 0)
        self.assertEqual(out["matching_counts"]["own_card_declared"], 0)
        self.assertIn("mixed", [r["card_id"] for r in out["groups"]["other_or_mixed_author"]])

    def test_limit_preserves_own_and_other(self):
        code, out = self.run_tool(limit=1)
        self.assertEqual(code, 0)
        self.assertEqual(len(out["groups"]["own_author_exact"]), 1)
        self.assertEqual(len(out["groups"]["other_or_mixed_author"]), 1)
        self.assertEqual(out["matching_counts"]["other_or_mixed_author"], 3)

    def test_no_lexical_hit(self):
        code, out = self.run_tool(query="zxqwvunrelated")
        self.assertEqual((code, out["status"]), (0, "NO_LEXICAL_HIT_IN_PINNED_CARDS"))
        self.assertEqual(out["cards_read"], 4)

    def test_worktree_and_later_commit_do_not_rewrite_snapshot(self):
        self.write("own", "CHANGED")
        self.write("new", "HORUS")
        self.git("add", "-A")
        self.git("commit", "-qm", "later")
        code, out = self.run_tool()
        self.assertEqual(code, 0)
        self.assertEqual(out["cards_read"], 4)
        self.assertEqual(out["groups"]["own_author_exact"][0]["author_label"], "HORUS")

    def test_invalid_revisions_and_own_id(self):
        blob = self.git("rev-parse", "HEAD:cards/own.json")
        for rev in (blob, "a"*40, "HEAD"):
            code, out = self.run_tool(rev=rev)
            self.assertEqual((code, out["status"]), (2, "UNAVAILABLE"))
        code, out = self.run_tool("--own-card", "missing")
        self.assertEqual((code, out["status"]), (2, "UNAVAILABLE"))

    def test_malformed_committed_card_is_not_no_hit(self):
        self.write("bad", "THOTH", status="invented")
        self.git("add", "-A")
        self.git("commit", "-qm", "bad card")
        code, out = self.run_tool(rev=self.git("rev-parse", "HEAD"))
        self.assertEqual((code, out["status"]), (2, "UNAVAILABLE"))


if __name__ == "__main__":
    unittest.main()
