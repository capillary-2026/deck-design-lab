"""Compatibility entry point for the 2.1 review checks."""
from pathlib import Path
import sys
import unittest

if __name__ == '__main__':
    suite = unittest.defaultTestLoader.discover(
        str(Path(__file__).resolve().parents[1] / 'tests'), pattern='test_review_rules.py')
    sys.exit(0 if unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful() else 1)
