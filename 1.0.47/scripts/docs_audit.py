from __future__ import annotations
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"

# README.md — точка входа, а не "документ с типом" (специальный случай)
META_ALLOWLIST = {"README.md", "INVARIANTS.md"}

# Эти слова считаем "нормативными маркерами"
NORMATIVE_WORDS = [
    r"\bзапрещено\b",
    r"\bНЕ МОЖЕТ\b",
    r"\bникогда\b",
    r"\bобязан\b",
]

def detect_doc_type(text: str) -> str | None:
    """
    Пытаемся извлечь тип документа из шапки.
    Ожидаемый формат:
      - Тип: нормативный
      - Тип: Reference-only (strategy contracts)
    """
    head = "\n".join(text.splitlines()[:60])
    m = re.search(r"^\s*-\s*Тип:\s*(.+?)\s*$", head, flags=re.MULTILINE)
    return m.group(1).strip() if m else None

def is_type_allows_normative(doc_type: str) -> bool:
    # Нормативные и Reference-only документы могут содержать "обязан/запрещено/..."
    t = doc_type.lower()
    return ("норматив" in t) or ("reference-only" in t)

def main() -> int:
    if not DOCS.exists():
        print("docs/ not found:", DOCS)
        return 2

    files = sorted([p for p in DOCS.glob("*.md") if p.is_file()])
    if not files:
        print("no docs/*.md found in:", DOCS)
        return 2

    ok = True
    all_names = {p.name for p in files}

    # 1) Проверка ссылок вида "см. X.md"
    for p in files:
        t = p.read_text(encoding="utf-8", errors="replace")
        for m in re.findall(r"см\.\s*([A-Za-z0-9_\- ]+\.md)", t):
            if m not in all_names:
                ok = False
                print(f"[BROKEN_REF] {p.name} -> {m}")

    # 2) Проверка "утечек нормативности" только там, где это НЕ разрешено типом
    for p in files:
        if p.name in META_ALLOWLIST:
            continue

        t = p.read_text(encoding="utf-8", errors="replace")
        doc_type = detect_doc_type(t)

        if doc_type is None:
            ok = False
            print(f"[MISSING_TYPE] {p.name} has no '- Тип:' in header (first ~60 lines)")
            # Если тип не объявлен — это ошибка. Но для allowlist мы НЕ считаем нормативные слова "утечкой".
            if p.name not in META_ALLOWLIST:
                for pat in NORMATIVE_WORDS:
                    if re.search(pat, t):
                        print(f"[NORMATIVE_LEAK] {p.name} contains pattern: {pat}")
            continue

        # если тип разрешает нормативность — пропускаем проверку слов-маркеров
        if is_type_allows_normative(doc_type):
            continue

        # иначе — запрещаем нормативные маркеры
        for pat in NORMATIVE_WORDS:
            if re.search(pat, t):
                ok = False
                print(f"[NORMATIVE_LEAK] {p.name} contains pattern: {pat}")

    return 0 if ok else 1

if __name__ == "__main__":
    raise SystemExit(main())
