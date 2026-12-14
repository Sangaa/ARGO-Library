"""Selected-card data capsule: real source comparison and offline engine run."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "session_experience_review.py"
EXPORT = ROOT / "tools" / "portable_card_corpus.py"
CAPSULE = ROOT / "portable" / "session-experience-selected-r01.json"
REV = "2333cacc09164b8bc37a9be9e8fc2950c3d0a40d"
OWN = "author-owned-closure-through-cross-seat-reuse-20261214"


def blob(raw):
    return hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()


class PortableReview(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.raw = CAPSULE.read_bytes()

    def run_review(self, raw=None, expected=None, rev=REV, query="merge closure conflict"):
        raw = self.raw if raw is None else raw
        path = self.root / "capsule.json"
        path.write_bytes(raw)
        cmd = [sys.executable, "-I", str(TOOL), "--repo", str(self.root / "absent"),
               "--revision", rev, "--query", query, "--own-author", "HORUS",
               "--own-card", OWN, "--capsule", str(path),
               "--expected-capsule-blob", expected or blob(raw)]
        p = subprocess.run(cmd, cwd=self.root, capture_output=True, text=True)
        return p.returncode, json.loads(p.stdout)

    def test_actual_sources_and_offline_search(self):
        doc = json.loads(self.raw)
        self.assertEqual(len(doc["cards"]), 8)
        for row in doc["cards"]:
            original = subprocess.check_output(["git", "-C", str(ROOT), "show",
                                                REV + ":" + row["path"]])
            self.assertEqual(row["source"].encode(), original)
            self.assertEqual(row["blob"], blob(original))
        code, out = self.run_review()
        self.assertEqual((code, out["status"], out["corpus_scope"], out["cards_read"]),
                         (0, "LEXICAL_CANDIDATES", "SELECTED_CARDS_ONLY", 8))
        self.assertEqual(out["groups"]["own_card_declared"][0]["card_id"], OWN)
        self.assertTrue(all(row["relevance"] == "NOT_ASSESSED"
                            for rows in out["groups"].values() for row in rows))
        self.assertFalse((self.root / ".git").exists())
        print("Selected corpus:", len(self.raw), "bytes, eight exact cards; no target checkout")

    def test_no_hit_is_only_selected_scope(self):
        code, out = self.run_review(query="zzqxunmatchedpollenmarker")
        self.assertEqual((code, out["status"], out["corpus_scope"]),
                         (0, "NO_LEXICAL_HIT_IN_PINNED_CARDS", "SELECTED_CARDS_ONLY"))

    def test_wrong_identity_and_changed_source(self):
        self.assertEqual(self.run_review(expected="a"*40)[0], 2)
        self.assertEqual(self.run_review(rev="b"*40)[0], 2)
        doc = json.loads(self.raw)
        doc["cards"][0]["source"] += "\n "
        self.assertEqual(self.run_review(json.dumps(doc).encode())[0], 2)

    def test_duplicate_path_and_false_scope(self):
        for mode in ("duplicate", "escape", "scope"):
            doc = json.loads(self.raw)
            if mode == "duplicate":
                doc["cards"].append(doc["cards"][0])
            elif mode == "escape":
                doc["cards"][0]["path"] = "../source.json"
            else:
                doc["scope"] = "ENTIRE_LIBRARY"
            self.assertEqual(self.run_review(json.dumps(doc).encode())[0], 2)

    def test_export_and_review_from_real_commit(self):
        path = self.root / "export.json"
        p = subprocess.run([sys.executable, "-I", str(EXPORT), "--repo", str(ROOT),
                            "--revision", REV, "--card", OWN, "--output", str(path)],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        report = json.loads(p.stdout)
        self.assertEqual(report["blob"], blob(path.read_bytes()))
        code, out = self.run_review(path.read_bytes())
        self.assertEqual((code, out["cards_read"]), (0, 1))
        p = subprocess.run([sys.executable, "-I", str(EXPORT), "--repo", str(ROOT),
                            "--revision", REV, "--card", OWN, "--output", str(path)],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)


if __name__ == "__main__":
    unittest.main()
