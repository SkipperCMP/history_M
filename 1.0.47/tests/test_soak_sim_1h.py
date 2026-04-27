import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class TestSoakSim1hScript(unittest.TestCase):
    def test_soak_sim_1h_dry_run_exits_ok(self):
        # This must stay fast: only validate CLI contract via --dry-run.
        p = subprocess.run(
            [
                sys.executable,
                "-m",
                "scripts.soak_sim_1h",
                "--dry-run",
                "--seconds",
                "1",
                "--interval-sec",
                "0",
                "--runtime-root",
                str(ROOT / "runtime"),
            ],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
        )
        self.assertEqual(p.returncode, 0, msg=f"stdout:\n{p.stdout}\nstderr:\n{p.stderr}")
        self.assertIn("DRY RUN", p.stdout)