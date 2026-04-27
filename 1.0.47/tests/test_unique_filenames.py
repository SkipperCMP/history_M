import os
import unittest
from pathlib import Path


class TestUniqueFilenames(unittest.TestCase):
    def test_no_duplicate_filenames_anywhere(self):
        """
        Invariant:
        - No duplicate filenames across the repository tree (case-insensitive).
        Rationale:
        - Prevents ambiguity, collisions, and accidental shadowing.
        """
        repo_root = Path(__file__).resolve().parents[1]

        # Directories we never scan (artifacts / external / generated)
        skip_dirs = {
            ".git",
            "__pycache__",
            ".pytest_cache",
            ".venv",
            "venv",
            "runtime",
        }

        # Filenames that are allowed to repeat (typical Python packaging structure).
        # Keep this list tiny and explicit.
        allow_dupes = {
            "__init__.py",
        }

        seen: dict[str, Path] = {}

        for root, dirs, files in os.walk(repo_root):
            # prune dirs early
            dirs[:] = [d for d in dirs if d not in skip_dirs]

            root_path = Path(root)
            for fn in files:
                key = fn.lower()

                if key in allow_dupes:
                    continue

                p = root_path / fn

                if key in seen:
                    a = seen[key].as_posix()
                    b = p.as_posix()
                    self.fail(
                        "Duplicate filename is forbidden by INVARIANTS.md\n"
                        f"filename: {fn}\n"
                        f"first:    {a}\n"
                        f"second:   {b}\n"
                        "If this duplicate is truly intentional, add it to allow_dupes with a justification.\n"
                    )

                seen[key] = p
