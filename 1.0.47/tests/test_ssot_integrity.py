import unittest
from pathlib import Path


class TestSSOTIntegrity(unittest.TestCase):
    def test_core_skeleton_integrity(self):
        repo_root = Path(__file__).resolve().parents[1]

        required_paths = [
            repo_root / "core" / "services.py",
            repo_root / "contracts" / "storage.py",
            repo_root / "infra" / "storage" / "file_runtime_io.py",
            repo_root / "bootstrap" / "wiring.py",
            repo_root / "VERSION",
            repo_root / "pyproject.toml",
            repo_root / "SSOT.md",
        ]

        for p in required_paths:
            self.assertTrue(p.exists(), f"Required path missing (degradation): {p}")

    def test_version_consistency(self):
        repo_root = Path(__file__).resolve().parents[1]
        version_txt = (repo_root / "VERSION").read_text(encoding="utf-8", errors="ignore").lstrip("\ufeff").strip()

        pyproject = (repo_root / "pyproject.toml").read_text(encoding="utf-8", errors="ignore")
        self.assertIn(f'version = "{version_txt}"', pyproject, "pyproject.toml version mismatch")

        ssot = (repo_root / "SSOT.md").read_text(encoding="utf-8", errors="ignore")
        self.assertIn(f"v{version_txt}", ssot, "SSOT.md version mismatch")


    def test_ssot_has_next_section(self):
        repo_root = Path(__file__).resolve().parents[1]
        ssot = (repo_root / "SSOT.md").read_text(encoding="utf-8", errors="ignore")
        self.assertIn("\n## Next\n", ssot, "SSOT.md must contain a '## Next' section (process anti-degradation)")

    def test_ssot_header_matches_version(self):
        """
        Gate: SSOT header must match VERSION exactly.
        Prevents drift like: header v0.1.0 while VERSION=0.1.1.
        """
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        version = (root / "VERSION").read_text(encoding="utf-8", errors="ignore").lstrip("\ufeff").strip()

        ssot = (root / "SSOT.md").read_text(encoding="utf-8").splitlines()
        self.assertTrue(ssot, "SSOT.md is empty")

        expected = f"# SSOT — MontrixBot v{version}"
        actual = ssot[0].lstrip("\ufeff").strip()
        self.assertEqual(
            actual,
            expected,
            f"SSOT header mismatch: expected '{expected}', got '{ssot[0].strip()}'",
        )
