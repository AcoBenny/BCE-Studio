"""G16.5 refusal controls; no trained-model substitute or simulated live proof."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import stories260k_probe as p


class Refusals(unittest.TestCase):
    def test_explicit_authorization(self):
        for value in (False, None, 1, 'true'):
            with patch.object(p, 'source_check', side_effect=AssertionError):
                self.assertEqual(p.run('missing', 'missing', authorize=value)['status'],
                                 'NOT_RUN_NOT_AUTHORIZED')

    def test_wrong_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp)/'bad.gguf'
            f.write_bytes(b'bad')
            with self.assertRaisesRegex(ValueError, 'HOLD_STORIES_SOURCE_SIZE_OR_TYPE'):
                p.source_check(f)

    def test_exact_size_wrong_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp)/'bad.gguf'
            with open(f,'wb') as out:
                out.truncate(p.SOURCE_BYTES)
            with self.assertRaises(ValueError):
                p.source_check(f)

    def test_original_fixture_allowlist_unchanged(self):
        b = p.a.Binding(p.BRAIN, p.SOURCE, p.MAP, p.a.RUNTIME)
        self.assertTrue(b.valid())
        self.assertFalse(b.fixture())
        self.assertEqual(p.a.run(b, 'missing', 'missing', authorize=True)['status'],
                         'HOLD_C17_TRAINED_MODEL_UNQUALIFIED')


if __name__ == '__main__':
    unittest.main()
