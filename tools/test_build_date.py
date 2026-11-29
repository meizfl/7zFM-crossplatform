#!/usr/bin/env python3
"""Reproducible build dates and unchanged incremental-build headers."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from build_date import write_header


class BuildDateTest(unittest.TestCase):
    def test_reproducible_header(self):
        with tempfile.TemporaryDirectory() as tmp:
            header = Path(tmp) / '7zBuildDate.h'
            with patch.dict(os.environ, SOURCE_DATE_EPOCH='0'):
                write_header(header)
                self.assertEqual(header.read_text(), '#define Z7_BUILD_DATE "1970-01-01"\n')
                modified = header.stat().st_mtime_ns
                write_header(header)
                self.assertEqual(header.stat().st_mtime_ns, modified)
            with patch.dict(os.environ, SOURCE_DATE_EPOCH='1793491200'):
                write_header(header)
                self.assertIn('2026-11-01', header.read_text())
            with patch.dict(os.environ, SOURCE_DATE_EPOCH='invalid'):
                with self.assertRaises(ValueError):
                    write_header(header)


if __name__ == '__main__':
    unittest.main()
