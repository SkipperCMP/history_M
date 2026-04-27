import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Ловим:
# - import x
# - import x.y as z
# - from x import y
# - from x.y import z
IMPORT_RE = re.compile(r"^\s*(import|from)\s+([a-zA-Z0-9_\.]+)", re.MULTILINE)

def read_text(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="replace")

def imports_in_file(text: str) -> set[str]:
    out = set()
    for _, mod in IMPORT_RE.findall(text):
        root = mod.split(".")[0]
        out.add(root)
    return out

def py_files_under(rel_dir: str) -> list[Path]:
    d = ROOT / rel_dir
    if not d.exists():
        return []
    return [p for p in d.rglob("*.py") if p.is_file()]

class TestImportBoundaries(unittest.TestCase):
    def assert_no_imports(self, rel_dir: str, forbidden: set[str]) -> None:
        for p in py_files_under(rel_dir):
            text = read_text(p)
            imps = imports_in_file(text)
            bad = sorted(set(imps) & set(forbidden))
            if bad:
                self.fail(f"{rel_dir}: запрещённые импорты {bad} в файле {p}")

    def test_sim_boundaries(self):
        # SIM не должен зависеть от REAL/UI напрямую
        self.assert_no_imports("sim", {"real", "ui"})

    def test_real_boundaries(self):
        # REAL не должен зависеть от SIM/UI напрямую
        self.assert_no_imports("real", {"sim", "ui"})

    def test_policy_boundaries(self):
        # Policy не зависит от UI/SIM/REAL/Runtime/Bootstrap/Infra
        self.assert_no_imports("policy", {"ui", "sim", "real", "runtime", "bootstrap", "infra"})

    def test_core_boundaries(self):
        # Core не зависит от остальных слоёв
        self.assert_no_imports("core", {"ui", "sim", "real", "policy", "runtime", "bootstrap", "infra"})

    def test_runtime_boundaries(self):
        # Runtime — инфраструктура, не тянет доменные слои
        self.assert_no_imports("runtime", {"ui", "sim", "real", "policy", "core", "bootstrap"})

    def test_infra_boundaries(self):
        # Infra — единственное место для побочных эффектов. Не должна тянуть доменные слои.
        self.assert_no_imports("infra", {"ui", "sim", "real", "policy", "core", "bootstrap", "runtime"})

    def test_ui_boundaries(self):
        # UI не импортирует исполнительные/инфраструктурные слои напрямую
        # (Core сейчас допускаем, т.к. UI-скелет читает snapshot через StatusService)
        self.assert_no_imports("ui", {"real", "runtime", "policy", "bootstrap", "infra"})

    def test_no_sys_path_hacks_in_layers(self):
        # Запрещаем "обход архитектуры" через sys.path и importlib внутри слоёв.
        # Исключение: scripts/ и bootstrap/ — там допустима системная сборка/запуск.
        forbidden_snippets = [
            "sys.path.append",
            "sys.path.insert",
            "site.addsitedir",
            "importlib.import_module",
        ]

        checked_dirs = ["core", "policy", "sim", "real", "ui", "runtime", "infra", "contracts"]
        for rel in checked_dirs:
            for p in py_files_under(rel):
                text = read_text(p)
                for s in forbidden_snippets:
                    if s in text:
                        self.fail(f"{rel}: запрещённый path/import hack '{s}' в файле {p}")

if __name__ == "__main__":
    unittest.main()
