import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Ищем конкретные операции записи/append, а не просто "Path("
FORBIDDEN_SUBSTRINGS = [
    ".write_text(",
    ".write_bytes(",
    ".open(\"a\"",
    ".open('a'",
    "open(\"a\"",
    "open('a'",
]

class TestUiNoRuntimeWrites(unittest.TestCase):
    def test_ui_contains_no_file_writes(self):
        ui_dir = ROOT / "ui"
        for p in ui_dir.rglob("*.py"):
            t = p.read_text(encoding="utf-8", errors="replace")
            for f in FORBIDDEN_SUBSTRINGS:
                if f in t:
                    self.fail(f"UI file contains forbidden IO pattern '{f}': {p}")

if __name__ == "__main__":
    unittest.main()
