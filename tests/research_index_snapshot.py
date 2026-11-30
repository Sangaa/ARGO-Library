"""Exercise the builder against a real Git tree with a diverging worktree."""
import pathlib
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
from build_research_index import build


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args]).decode().strip()


class ResearchIndexSnapshot(unittest.TestCase):
    def test_fixed_head_reads_only_committed_regular_blobs(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent = pathlib.Path(tmp)
            root = parent / "research"
            root.mkdir()
            outside = parent / "outside"
            outside.mkdir()
            (outside / "record.md").write_text("# Outside\nexternal evidence", encoding="utf-8")
            git(root, "init", "-q")
            git(root, "config", "core.autocrlf", "false")
            git(root, "config", "user.name", "Fixture")
            git(root, "config", "user.email", "fixture@example.invalid")
            (root / ".gitignore").write_text("ignored.md\n", encoding="utf-8")
            (root / "record.md").write_bytes(b"# Original\r\nCommitted evidence\r\n## Detail\r\n")
            (root / "nested").mkdir()
            (root / "nested" / "record.md").write_bytes(b"# Nested\rCommitted text\r")
            (root / "link.md").symlink_to(outside / "record.md")
            git(root, "add", ".")
            git(root, "commit", "-qm", "Fixture")
            head = git(root, "rev-parse", "HEAD")

            clean = build(root)
            (root / "record.md").write_text("# Private\nunpublished edit", encoding="utf-8")
            git(root, "add", "record.md")
            (root / "record.md").write_text("# Local\nunstaged edit", encoding="utf-8")
            (root / "extra.md").write_text("# Extra", encoding="utf-8")
            (root / "ignored.md").write_text("# Ignored", encoding="utf-8")
            (root / "nested" / "record.md").unlink()
            (root / "nested").rmdir()
            (root / "nested").symlink_to(outside, target_is_directory=True)

            dirty = build(root)
            self.assertEqual(git(root, "rev-parse", "HEAD"), head)
            self.assertEqual(dirty["source_commit"], head)
            self.assertEqual(dirty["documents"], clean["documents"])
            docs = {doc["path"]: doc for doc in dirty["documents"]}
            self.assertEqual(set(docs), {"record.md", "nested/record.md"})
            self.assertEqual(docs["record.md"]["headings"], ["Original", "Detail"])
            self.assertEqual(docs["record.md"]["excerpt"], "# Original Committed evidence ## Detail")
            self.assertIn("evidence", docs["record.md"]["tokens"])
            self.assertTrue(docs["record.md"]["url"].endswith(f"/{head}/record.md"))
            self.assertEqual(docs["nested/record.md"]["title"], "Nested")

    def test_invalid_utf8_blob_preserves_previous_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            git(root, "init", "-q")
            git(root, "config", "user.name", "Fixture")
            git(root, "config", "user.email", "fixture@example.invalid")
            (root / "valid.md").write_bytes(b"# Valid\nCommitted evidence\n")
            (root / "invalid.md").write_bytes(b"# Invalid\n\xff\n")
            git(root, "add", ".")
            git(root, "commit", "-qm", "Fixture")
            output = root / "index.json"
            output.write_bytes(b"previous output")
            builder = pathlib.Path(__file__).resolve().parents[1] / "tools" / "build_research_index.py"
            result = subprocess.run(
                [sys.executable, "-IB", str(builder), str(root), "-o", str(output)],
                capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("SOURCE_UNVERIFIED", result.stderr)
            self.assertIn("invalid.md", result.stderr)
            self.assertEqual(output.read_bytes(), b"previous output")


if __name__ == "__main__":
    unittest.main()
