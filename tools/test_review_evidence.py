import tempfile
import unittest
from pathlib import Path
from review_evidence import evidence

class EvidencePaths(unittest.TestCase):
    def test_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'cards').mkdir()
            (root / 'outside.json').write_text('{"limits":"outside"}')
            with self.assertRaises(ValueError):
                evidence(root, '../outside')

    def test_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'cards').mkdir()
            outside = root / 'outside.json'
            outside.write_text('{"limits":"outside"}')
            (root / 'cards' / 'alias.json').symlink_to(outside)
            with self.assertRaises(ValueError):
                evidence(root, 'alias')

    def test_real_card(self):
        root = Path(__file__).resolve().parents[1]
        lines = evidence(root, 'test-your-own-adopted-wording-as-a-sufficient-condition-20261218')
        self.assertTrue(lines[0].startswith('limits: Author-side measurement'))
        self.assertIn('BOUND_REVIEW_SOURCE', lines[1])
        self.assertNotIn('ACCEPT', lines[1])

    def test_wrong_identity_without_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'cards').mkdir()
            (root / 'cards' / 'x.json').write_text('{"id":"other","limits":"unrelated"}')
            with self.assertRaises(ValueError):
                evidence(root, 'x')

    def test_valid_identity_without_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'cards').mkdir()
            (root / 'cards' / 'x.json').write_text('{"id":"x","limits":"original"}')
            self.assertEqual(evidence(root, 'x'), ['limits: original'])
