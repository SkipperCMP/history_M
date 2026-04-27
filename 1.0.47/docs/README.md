## Статус документа
- Статус: CANONICAL
- Тип: мета-описательный (canonical entry point)
- Область: канонический набор документов проекта
- Уровень: неизменяемый без Governance Decision

---

## Canonical Project Entry (SSOT)

MontrixBot — это торговая система, построенная как
**набор контрактов, инвариантов и разрешений**,
а не как набор идей или фич.

Ключевой принцип: разделение контуров обнаружения возможностей (SIM) и исполнения (REAL),
с приоритетом наблюдаемости, SAFE MODE и поэтапного усложнения боевых режимов.

Проект прошёл полный **RESET & CONSOLIDATION**.
Все legacy-документы, STEP-эпоха и дублирующие описания удалены.
Текущий набор документов является **единственным источником истины (SSOT)**.

---

## Текущая стадия Roadmap

Текущая стадия и ближайший целевой шаг
фиксируются в `SSOT.md`.

README не дублирует stage/status,
чтобы не создавать расхождение между
canonical entry point и актуальным SSOT.

Правило: номера версий проекта синхронизированы с этапами `PRODUCT_ROADMAP.md`.

## Canonical Documents (SSOT)

Проект MontrixBot имеет **жёстко зафиксированный канон из 10 документов**.
Этот список является **единственным источником нормативных правил (SSOT)**.

### Canonical Set (Read Order)

1. **README.md**  
   Точка входа. Правила чтения канона и его границы.

2. **ARCHITECTURE.md**  
   Архитектурный скелет системы и границы компонентов.

3. **INVARIANTS.md**  
   Абсолютные законы системы. Выше архитектуры и реализации.

4. **GOVERNANCE.md**  
   Как принимаются решения и как меняется канон.

5. **PRODUCT_ROADMAP.md**  
   Когда и в каком объёме допускается реализация функциональности.

6. **STRATEGY_CATALOG.md**  
   Канонический набор стратегий как детерминированных контрактов.

7. **SIM_FRAMEWORK.md**  
   Аналитическая подсистема SIM. Интеллект без власти.

8. **REAL_EXECUTION.md**  
   Исполнение сделок, SAFE / STOP / PANIC, ручной контроль.

9. **UI_CONTRACT.md**  
   Контракт пользовательского интерфейса. UI = read-only control surface.

10. **OBSERVABILITY_AND_DIAGNOSTICS.md**  
    Наблюдаемость, аудит, диагностика и replay.

---

## Canonical Lock (Hard Rule)

**Создание новых документов с нормативными правилами запрещено.**

Допускается:
- добавление или уточнение правил **только внутри этих 10 канонических документов**
- строго в рамках их ответственности
- с соблюдением `INVARIANTS.md` и `GOVERNANCE.md`

Запрещается:
- создание новых `.md` файлов с правилами, контрактами или ограничениями
- вынос правил в `note`, `appendix`, `concept`, `draft` и аналогичные документы
- наличие параллельных источников истины

Если правило не помещается ни в один из этих 10 документов —
**оно не может существовать в проекте**.

---

## Mandatory Archive Read (Process Rule)

Любые предложения изменений в коде, тестах или документации проекта MontrixBot
допускаются только после **полного прочтения актуального архива проекта (SSOT snapshot)**.

Обязательные требования к процессу:

- ассистент/участник обязан открыть и изучить весь архив проекта целиком;
- архив является единственным источником истины для предлагаемых изменений;
- запрещено предлагать патчи на основе предположений или частичного контекста;
- любые расхождения, вызванные неполным чтением архива, считаются процессной ошибкой.

Цель правила: исключить хождение по кругу, догадки и несогласованные правки;
обеспечить корректные патчи «с первого раза» на основе реального состояния проекта.

Изменение состава канона возможно **только через Governance Decision**.

---

## Core Principles

- **Contracts over ideas**  
- **Invariants over convenience**
- **SIM ≠ REAL**
- **UI does not control execution**
- **No silent decisions**
- **Human override always wins**
- **Architectural cohesion over both god-files and file-fragmentation**
- **New paths are allowed only when they represent a real architectural responsibility**

### Operator Workflow (summary)

MontrixBot starts in SIM mode and requires explicit operator action
to enable REAL execution.

In normal automatic operation, the operator is not part of the per-trade
authorization path; operator control is exercised through modes,
gates, SAFE MODE, manual intervention and diagnostics.

The UI acts primarily as an observability surface and participates
in operator workflow only through controlled human-in-the-loop actions.

---

## What This README Is Not

- Это **не roadmap**
- Это **не архитектурное описание**
- Это **не инструкция по торговле**
- Это **не разрешение на реализацию**

Все разрешения и ограничения находятся
в соответствующих канонических документах.

---

## Status

Проект находится в **PRODUCT-MODE**.  
Реализация допускается только в рамках `PRODUCT_ROADMAP.md`
и с соблюдением `INVARIANTS.md` и `GOVERNANCE.md`.

---

## Final Note

Если документа нет в этом списке —
он **не имеет нормативного смысла** для проекта MontrixBot.
