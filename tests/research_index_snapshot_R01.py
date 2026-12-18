#!/usr/bin/env python3
"""R16: the research index holds only what each source's HEAD commit holds.

HERMUZ, Library #107/#108 (2026-12-01), rebuilt onto the multi-source builder
2026-12-18. The working-tree builder it replaces indexed staged, unstaged and
untracked bytes under a commit that did not contain them (THOTH, Library #105),
and followed a committed symlink out of the repository on a CLEAN tree (HERMUZ,
Library #107, 2026-12-17). It detected the first and could not see the second. Reading
blobs out of the pinned commit prevents both.

Each test builds real Git repositories in a temporary directory with the real
tokenizer. The builder is found from THIS file's location, never from argv or
the current directory (CLAUDE, card
a-test-that-reads-its-own-path-from-argv-only-passes-one-way-20261212).

Named *_R01.py so tests.yml's glob runs it: an unreferenced test is no test.
"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

TOOLS = pathlib.Path(__file__).resolve().parents[1] / "tools"
BUILDER = TOOLS / "build_research_index.py"
sys.path.insert(0, str(TOOLS))
import build_research_index as bri  # noqa: E402


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args],
                                   stderr=subprocess.DEVNULL).decode().strip()


def repo(root, files, remote=None):
    root.mkdir(parents=True, exist_ok=True)
    git(root, "init", "-q")
    git(root, "config", "core.autocrlf", "false")
    git(root, "config", "user.name", "Fixture")
    git(root, "config", "user.email", "fixture@example.invalid")
    if remote:
        git(root, "remote", "add", "origin", remote)
    for rel, data in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    git(root, "add", "-A")
    git(root, "commit", "-qm", "fixture")
    return git(root, "rev-parse", "HEAD")


class ResearchIndexSnapshot(unittest.TestCase):

    def test_fixed_head_reads_only_committed_regular_blobs(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent = pathlib.Path(tmp)
            outside = parent / "outside"
            outside.mkdir()
            (outside / "record.md").write_text("# Outside\nSECRETOUTSIDE evidence",
                                               encoding="utf-8")
            root = parent / "research"
            head = repo(root, {
                ".gitignore": b"ignored.md\n",
                "record.md": b"# Original\r\nCommitted evidence\r\n## Detail\r\n",
                "nested/record.md": b"# Nested\rCommitted text\r",
            }, remote="https://github.com/o/r.git")
            (root / "link.md").symlink_to(outside / "record.md")
            git(root, "add", "link.md")
            git(root, "commit", "-qm", "committed symlink out of the repository")
            head = git(root, "rev-parse", "HEAD")

            clean = bri.build(root)
            self.assertNotIn("SECRETOUTSIDE", json.dumps(clean),
                             "a committed symlink was followed out of the repository")

            (root / "record.md").write_text("# Private\nSTAGEDEDIT", encoding="utf-8")
            git(root, "add", "record.md")
            (root / "record.md").write_text("# Local\nUNSTAGEDEDIT", encoding="utf-8")
            (root / "extra.md").write_text("# Extra UNTRACKEDEDIT", encoding="utf-8")
            (root / "ignored.md").write_text("# IGNOREDEDIT", encoding="utf-8")
            (root / "nested" / "record.md").unlink()
            (root / "nested").rmdir()
            (root / "nested").symlink_to(outside, target_is_directory=True)

            dirty = bri.build(root)
            self.assertEqual(git(root, "rev-parse", "HEAD"), head)
            self.assertEqual(dirty["source_commit"], head)
            self.assertEqual(dirty["input_source"], "committed_blobs")
            self.assertEqual(dirty["documents"], clean["documents"])
            blob = json.dumps(dirty)
            for leak in ("STAGEDEDIT", "UNSTAGEDEDIT", "UNTRACKEDEDIT", "IGNOREDEDIT",
                         "SECRETOUTSIDE"):
                self.assertNotIn(leak, blob, f"{leak} entered the index")
            docs = {d["path"]: d for d in dirty["documents"]}
            self.assertEqual(set(docs), {"record.md", "nested/record.md"})
            self.assertEqual(docs["record.md"]["headings"], ["Original", "Detail"])
            self.assertEqual(docs["record.md"]["excerpt"],
                             "# Original Committed evidence ## Detail")
            self.assertIn("evidence", docs["record.md"]["tokens"])
            self.assertEqual(docs["record.md"]["url"],
                             f"https://github.com/o/r/blob/{head}/record.md")
            self.assertEqual(docs["nested/record.md"]["title"], "Nested")

    def test_a_nested_checkout_in_a_second_source_is_not_indexed(self):
        # CI clones the research repository INTO the Library tree at
        # .research-checkout. The working-tree walk needed nested_repo_dirs()
        # to stop there; committed reading never sees an untracked clone.
        with tempfile.TemporaryDirectory() as tmp:
            parent = pathlib.Path(tmp)
            research = parent / "research"
            repo(research, {"r.md": b"# R\nresearch body\n"})
            library = parent / "library"
            repo(library, {"l.md": b"# L\nlibrary body\n"})
            clone = library / ".research-checkout"
            repo(clone, {"inner.md": b"# Inner\nNESTEDCLONE body\n"})
            idx = bri.build([research, library])
            self.assertEqual([d["path"] for d in idx["documents"]], ["r.md", "l.md"])
            self.assertNotIn("NESTEDCLONE", json.dumps(idx))
            self.assertEqual([s["document_count"] for s in idx["sources"]], [1, 1])

    def test_a_directory_that_is_not_the_repository_root_is_refused(self):
        # SEMER, Library #107 7299888860: `git -C nested` resolves the
        # ancestor's HEAD and ls-tree --full-tree lists the ancestor's tree.
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp) / "repo"
            repo(root, {"outside.md": b"# Outside\nANCESTORONLY\n",
                        "nested/inside.md": b"# Inside\nbody\n"})
            with self.assertRaises(bri.SourceUnverified):
                bri.build(root / "nested")
            plain = pathlib.Path(tmp) / "plain"
            plain.mkdir()
            (plain / "p.md").write_text("# P\nbody\n", encoding="utf-8")
            with self.assertRaises(bri.SourceUnverified):
                bri.build(plain)
            self.assertEqual([d["path"] for d in bri.build(root)["documents"]],
                             ["nested/inside.md", "outside.md"])

    def test_invalid_utf8_blob_preserves_previous_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp) / "repo"
            repo(root, {"valid.md": b"# Valid\nCommitted evidence\n",
                        "invalid.md": b"# Invalid\n\xff\n"})
            output = pathlib.Path(tmp) / "index.json"
            output.write_bytes(b"previous output")
            result = subprocess.run(
                [sys.executable, "-I", "-B", str(BUILDER), str(root), "--only-research",
                 "-o", str(output)],
                capture_output=True, text=True, check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("SOURCE_UNVERIFIED", result.stderr)
            self.assertIn("invalid.md", result.stderr)
            self.assertEqual(output.read_bytes(), b"previous output")

    def test_a_non_utf8_path_is_skipped_if_unindexed_and_refused_if_indexed(self):
        # HORUS, #172 7830050565: a non-UTF-8 NAME crashed the build with a raw
        # traceback even when the file was not an indexed suffix.
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp) / "repo"
            head = repo(root, {"a.md": b"# A\nbody\n"})
            (root / os.fsdecode(b"notes_\xe9.bin")).write_bytes(b"x")
            git(root, "add", "-A")
            git(root, "commit", "-qm", "unindexed non-UTF-8 name")
            self.assertEqual([d["path"] for d in bri.build(root)["documents"]], ["a.md"])
            (root / os.fsdecode(b"bad_\xe9.md")).write_bytes(b"# Bad\nbody\n")
            git(root, "add", "-A")
            git(root, "commit", "-qm", "indexed non-UTF-8 name")
            with self.assertRaises(bri.SourceUnverified):
                bri.build(root)

    def test_the_cli_index_passes_the_checker_shape_rule(self):
        # The checker accepts input_source=committed_blobs with no tree state
        # (check_research_index.py, the R16 branch). Pin that the builder
        # emits exactly that shape, not a working-tree field the checker
        # would grade instead.
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp) / "repo"
            repo(root, {"a.md": b"# A\nbody text\n"})
            out = pathlib.Path(tmp) / "idx.json"
            subprocess.run([sys.executable, "-I", "-B", str(BUILDER), str(root),
                            "--only-research", "-o", str(out)],
                           check=True, capture_output=True)
            idx = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(idx["input_source"], "committed_blobs")
            self.assertNotIn("source_tree_clean", idx)
            self.assertEqual(idx["unreadable_skipped"], 0)


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(ResearchIndexSnapshot)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if result.testsRun == 0:
        print("FAIL: zero tests ran")
        sys.exit(1)
    if result.skipped:
        print("FAIL: a test was skipped")
        sys.exit(1)
    sys.exit(0 if result.wasSuccessful() else 1)
