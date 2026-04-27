import unittest
from pathlib import Path
import zipfile
import re
import subprocess
import sys
import shutil

ROOT = Path(__file__).resolve().parents[1]

FORBIDDEN_RX = [
    re.compile(r"(^|/)\.git(/|$)"),
    re.compile(r"(^|/)runtime(/|$)"),
    re.compile(r"(^|/)__pycache__(/|$)"),
    re.compile(r"\.pyc$"),
]

def read_version() -> str:
    # utf-8-sig автоматически убирает BOM
    return (ROOT / "VERSION").read_text(encoding="utf-8-sig").strip()

class TestReleaseZipExcludes(unittest.TestCase):
    def test_release_zip_name_and_excludes(self):
        # Диагностика: чтобы больше не гадать "где ROOT"
        zips_here = sorted([p.name for p in ROOT.glob("*.zip")])
        self.assertTrue((ROOT / "VERSION").exists(), f"VERSION not found at ROOT={ROOT}")
        self.assertTrue((ROOT / "tests").exists(), f"tests/ not found at ROOT={ROOT}")

        version = read_version()
        self.assertTrue(version, f"VERSION is empty at ROOT={ROOT}")

        # строгий semver X.Y.Z
        self.assertRegex(
            version,
            r"^\d+\.\d+\.\d+$",
            f"VERSION is not strict semver X.Y.Z at ROOT={ROOT}: {version!r}",
        )

        # Гарантируем наличие zip: если нет — создаём через скрипт
        zip_path = ROOT / f"{version}.zip"
        if not zip_path.exists():
            # Генерация релизного zip — Windows-ориентированная (PowerShell).
            # На не-Windows окружениях тест остаётся полезным только если zip уже существует.
            if sys.platform != "win32":
                self.skipTest("Release zip build uses PowerShell; skipping on non-Windows when zip artifact is absent.")
            if shutil.which("powershell") is None:
                self.skipTest("PowerShell not found; cannot build release zip in this environment.")

            script = ROOT / "scripts" / "make_release_zip.ps1"
            self.assertTrue(script.exists(), f"make_release_zip.ps1 not found: {script}")

            p = subprocess.run(
                ["powershell", "-ExecutionPolicy", "Bypass", "-File", str(script)],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
            )
            if p.returncode != 0:
                self.fail("Zip build failed:\n" + p.stdout + "\n" + p.stderr)

        if not zip_path.exists():
            self.fail(
                "Release zip not found.\n"
                f"ROOT: {ROOT}\n"
                f"Expected: {zip_path}\n"
                f"Found zips in ROOT: {zips_here}\n"
            )

        with zipfile.ZipFile(zip_path, "r") as z:
            names = z.namelist()

        bad = []
        for n in names:
            for rx in FORBIDDEN_RX:
                if rx.search(n):
                    bad.append(n)
                    break

        self.assertFalse(
            bad,
            "Forbidden entries found in zip:\n" + "\n".join(bad[:50])
        )

if __name__ == "__main__":
    unittest.main()
