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
