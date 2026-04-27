import os
import unittest
from pathlib import Path


class TestNoTemporaryFixes(unittest.TestCase):
    def test_no_temp_markers_in_code(self):
        """
        Prevent 'temporary hacks' from living forever.
        Disallowed markers include common task/fix/hack/temp words and a few RU phrases.
        """
        repo_root = Path(__file__).resolve().parents[1]
        skip_dirs = {".git", "__pycache__", "runtime", ".venv", "venv"}

        banned_markers = [
            "TO" "DO",
            "FIX" "ME",
            "HA" "CK",
            "TE" "MP",
            "quick " "fix",
            "потом " "исправим",
            "кос" "тыль",
        ]

        for root, dirs, files in os.walk(repo_root):
            dirs[:] = [d for d in dirs if d not in skip_dirs]
            for fn in files:
                if not fn.endswith(".py"):
                    continue
                p = Path(root) / fn
                text = p.read_text(encoding="utf-8", errors="ignore")
                for marker in banned_markers:
                    self.assertNotIn(
                        marker,
                        text,
                        f"Temporary marker '{marker}' found in {p.as_posix()}",
                    )
