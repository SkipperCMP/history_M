from __future__ import annotations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

EXCLUDE = {".git", "__pycache__", ".venv"}

def walk(p: Path, prefix: str = "") -> list[str]:
    lines: list[str] = []
    entries = sorted(
        [e for e in p.iterdir() if e.name not in EXCLUDE],
        key=lambda x: (x.is_file(), x.name.lower()),
    )
    for i, e in enumerate(entries):
        is_last = (i == len(entries) - 1)
        branch = "└── " if is_last else "├── "
        lines.append(prefix + branch + e.name)
        if e.is_dir():
            ext = "    " if is_last else "│   "
            lines.extend(walk(e, prefix + ext))
    return lines

def main() -> None:
    lines = [ROOT.name] + walk(ROOT)
    (ROOT / "project_tree.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

if __name__ == "__main__":
    main()
