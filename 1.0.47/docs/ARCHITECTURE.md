# MontrixBot — Architecture

## Статус документа
- Статус: CANONICAL
- Область: архитектура системы
- Тип: архитектурный
- Уровень: неизменяемый без Governance Decision

---

## Назначение документа

Этот документ описывает **архитектурное устройство MontrixBot**:
- какие слои существуют в системе
- за что каждый слой отвечает
- какие между ними допустимы связи
- где проходят жёсткие границы

Документ **не описывает**:
- продуктовую эволюцию (см. PRODUCT_ROADMAP.md)
- правила поведения (см. INVARIANTS.md)
- процесс принятия решений (см. GOVERNANCE.md)

---

## Архитектурный принцип

Архитектура MontrixBot основана на строгом
структурном разделении слоёв и явных точках их соединения.

Нормативные ограничения ролей и полномочий слоёв
определены в **INVARIANTS.md**.

### Architectural Cohesion of Files

Нормативное правило:
- держать файлы архитектурно цельными;
- выносить естественные подответственности;
- не создавать ни god-files, ни file-fragmentation.

Файлы и модули должны оставаться **архитектурно цельными**:
- один файл может содержать несколько тесно связанных функций/классов,
  если они образуют одну bounded responsibility;
- при появлении **естественной подответственности**
  (отдельный контракт, отдельная derivation-ветка, отдельный renderer,
  отдельный adapter/helper с собственной тестируемой ролью)
  эта подответственность должна выноситься в отдельный модуль;
- запрещены оба перекоса:
  - **god-files** — чрезмерная концентрация разнородной логики в одном файле;
  - **file-fragmentation** — искусственное дробление на множество мелких файлов
    без самостоятельной архитектурной роли.

Правило разбиения:
- файл делится **по границе ответственности**, а не по числу строк как таковому;
- вынос допустим только тогда, когда новая единица имеет
  явное назначение, имя, интерфейс и место в архитектурном слое;
- если логика образует одну цельную цепочку чтения/понимания,
  её не следует дробить без необходимости;
- создание нового пути (директории / модуля / файла) допустимо,
  если новая единица действительно образует самостоятельную
  архитектурную подответственность и не нарушает границы слоя.

Архитектурный запрет относится не к самим новым путям,
а к **необоснованным** новым путям:
- нельзя выдумывать структуру, отсутствующую в архиве;
- нельзя создавать новые пути без явного назначения;
- нельзя дробить код на новые пути без самостоятельной роли.

---

### Active / Archive Split for REAL Strategy State (v1.0.42)

Начиная с v1.0.42 persisted REAL strategy state логически делится на два bounded storage-domain:

- `real_strategy_state` — active instances
- `real_strategy_state_archive` — terminal instances (`CLOSED`, `ERROR_HALT`)

Архитектурные правила:
- active lookup использует только active-state storage;
- archive lookup использует только archive-state storage;
- terminal instance не должен оставаться одновременно в active и archive;
- перевод terminal instance в archive является частью state-store responsibility;
- allocator / snapshot / recovery слой не должны вручную догадываться,
  active или archived instance перед ними — это обязанность state-store.

Это разделение вводится для:
- уменьшения шума в active operator surfaces;
- явного отделения lifecycle history от active execution truth;
- подготовки final base acceptance REAL engine без смешения active/runtime и terminal/history сущностей.

## Decision, Time and Universe Model

### Trade Authorization Pipeline

Торговое разрешение в MontrixBot не принадлежит одному компоненту.

Сделка считается разрешённой только если одновременно совпали
все обязательные условия:

- REAL strategy decision
- Policy approval
- Risk approval
- system / execution readiness
- portfolio arbitration (если одновременно конкурируют несколько допустимых возможностей)

Pipeline:

SIM recommendations and/or REAL-native setup detection
→ REAL strategy decision
→ Policy gate
→ Risk gate
→ System state / execution readiness gate
→ Portfolio arbitration
→ Execution

Если капитал ограничен,
система выбирает только лучшую opportunity.

Разделение капитала между несколькими возможностями
не используется в базовой модели.

В нормальном автоматическом режиме оператор
не входит в per-trade authorization path.
Оператор управляет режимами системы, но не подтверждает каждую сделку по умолчанию.

### Opportunity Arbitration

Если одновременно существует несколько допустимых возможностей,
система выполняет opportunity arbitration.

Каждая возможность получает оценку:

opportunity_score = signal_strength / expected_risk

Если несколько стратегий хотят использовать один сигнал,
система сравнивает opportunity_score.

Выбирается возможность с наибольшим score.

Tie-breaker правила:

1. меньший expected risk
2. больший potential profit

### Primary Reason vs Full Reason Set

Для исполнения достаточно первой блокирующей причины.
Для observability система должна сохранять полный известный набор причин отказа.

### System Time Model

Каноническое внутреннее время системы — UTC.

UTC используется для:

- событий
- журналов
- snapshot
- replay
- explain / diagnostics

Время биржи используется для:

- синхронизации
- latency / freshness checks
- валидации исполнения

Время биржи не заменяет каноническое внутреннее время системы.

### Instrument Universe Model

Universe инструментов может определяться:

- оператором
- системой автоматически, если включён режим auto-selection

Архитектурное правило:

- universe управляет только новыми входами
- уже открытая позиция продолжает сопровождаться даже если инструмент удалён из universe

## Архитектурные слои

### 1. Core

**Назначение:** фундамент системы.

Core содержит:
- модель состояния (SSOT)
- время и консистентность
- события и причины решений
- диагностику и проверку целостности
- контракты источников данных

Core не имеет прямых зависимостей
от пользовательского интерфейса,
исполнительных и аналитических слоёв.

Core — это **чистая логика и контракты**, не бизнес-поведение.

---

### 2. Policy

**Назначение:** принятие разрешений и ограничений.

Policy отвечает за:
- capability matrix (что системе разрешено)
- policy evaluation
- приоритеты конфликтов
- трассировку решений (trace)

Policy:
- зависит только от Core
- не исполняет торговые действия
- не анализирует рынок

Policy — это **мозг разрешений**, а не исполнитель.

---

### 3. SIM (Simulation / Intelligence)

**Назначение:** аналитика без власти.

SIM отвечает за:
- анализ данных
- генерацию сигналов и предложений
- scoutnotes и гигиену сигналов
- replay и воспроизводимость

SIM читает данные Core и результаты Policy
и формирует аналитические сигналы и предложения.

Ограничения полномочий SIM
зафиксированы в **INVARIANTS.md**.

---

### 4. REAL (Execution)

**Назначение:** execution authority с bounded decision logic.

REAL отвечает за:
- собственную execution-facing strategy logic
- выставление ордеров
- управление рисками
- SAFE MODE
- arming / manual confirm
- взаимодействие с биржами
- восстановление и сопровождение открытых позиций

REAL может:
- использовать рекомендации SIM
- отклонять рекомендации SIM
- обнаруживать допустимый setup собственной стратегией

REAL не является глобальным intelligence-слоем
и не заменяет SIM как слой аналитики и scouting.

REAL использует данные Core, решения Policy
и собственную strategy logic
для исполнения только разрешённых действий.

Ограничения роли и полномочий REAL
зафиксированы в **INVARIANTS.md**.

---

### 5. UI

**Назначение:** наблюдение и управление человеком.

UI отвечает за:
- отображение состояния
- объяснение решений
- ручные подтверждения (через разрешённые интерфейсы)
- мониторинг

UI предоставляет интерфейс наблюдения,
объяснимости и ручного взаимодействия человека
с системой.

Ограничения роли UI
определены в **INVARIANTS.md**.

---

### 5.1 Operator Observability Workflow (v0.8.x)

На стадии 0.8.x операторский workflow рассматривается как часть
observability и explainability слоя, а не как расширение
исполнительной логики системы.

UI может:

- показывать readiness / blockers
- показывать operator hints
- визуализировать pending operator requests
- отображать manual-confirm surfaces
- показывать explain цепочку решений

UI не получает новых исполнительных полномочий.

Все действия остаются под контролем:

SAFE
Policy
Manual confirm
Execution gates

UI выступает как:

observability surface
explain surface
operator request surface

---

### 5.2 Operator Control Architecture (>=0.9)

Начиная со стадии >=0.9 система расширяет операторскую модель
до полноценного operator control layer.

Контрольный слой включает:

Strategy Manager
Deposit Manager
Position Manager
Risk Manager (execution gate)
Explain Engine
Learning Engine

Цепочка исполнения:

signal
→ strategy manager
→ risk / policy
→ executor
→ exchange adapter

Принципы:

- стратегия владеет своей позицией
- позиция не может быть перехвачена другой стратегией
- UI не исполняет действия напрямую
- operator actions проходят через policy gates

---

### 6. Bootstrap (Composition Root)

**Назначение:** единственная точка склейки.

Bootstrap:
- создаёт и связывает объекты
- выбирает режим запуска (ui / headless / sim-only)
- активирует kill-switch и rollback

Bootstrap выполняет исключительно
функцию композиции и инициализации слоёв.

Это **единственное место**, где слои “встречаются”.

### CoreServices (DI container)

Core получает зависимости через контейнер `core/services.py::CoreServices`,
содержащий только абстракции из `contracts/*` (например `Clock`, `Storage`).

Конкретные реализации (например `infra/storage/FileRuntimeIO`, `SystemClock`)
создаются исключительно в `bootstrap/wiring.py` и передаются в Core через `CoreServices`.

UI читает текущее состояние через `core/status_service.py` (read-only).
StatusService использует Storage через CoreServices и не знает про infra/runtime пути.
StatusService предоставляет read-only доступ к snapshot и к recent events.

Практический учёт портфеля может вестись в выбранной базовой валюте (по умолчанию USDT)
для упрощения операционных расчётов; архитектура не жёстко привязана к одной базе и допускает
расширение к мультивалютному учёту (например, BTC/ETH) без изменения слоёв.

### Core Health (Self-check / Liveness / Readiness)

Подсистема `core/health/*` предназначена для:
- проверок работоспособности (liveness)
- проверок готовности (readiness)
- self-check и диагностических проверок Core

`core/health/*`:
- не является UI-фасадом
- не предназначен для прямого использования из UI
- не содержит побочных эффектов и не зависит от `infra/*`

Правило нейминга:
- файлы в `core/health/*` используют явные имена (например `health_status_service.py`)
- имена не должны пересекаться с UI/Core фасадами (например `status_service.py`)

---

### 7. Infra (Infrastructure / Adapters)

**Назначение:** побочные эффекты и внешние интеграции.

Infra содержит реализации для:
- файлового IO (runtime-артефакты, снапшоты, журналы)
- внешних адаптеров (биржи, уведомления и т.п.)

Infra:
- зависит только от **contracts** и стандартной библиотеки
- не тянет доменные слои (core/policy/sim/real/ui)

Infra реализует контракты и подключается через Bootstrap.

Storage is accessed by Core exclusively via contracts/storage.py.
Concrete implementations live in infra/storage and are wired in Bootstrap.

---

### Strategy Intelligence Layer v1 (v1.0.43)

Начиная с v1.0.43 над already-existing REAL strategy foundation
добавляется отдельный intelligence layer, который **не** получает
execution authority и **не** подменяет recovery / allocator truth.

Вводятся отдельные модули:

- `real/strategy_outcomes.py`
- `real/strategy_scoring.py`
- `real/strategy_ranking.py`
- `real/strategy_selection.py`

Правила v1.0.43:

- intelligence layer работает только на persisted strategy outcomes
  и snapshot-visible strategy state;
- scoring / ranking / selection остаются deterministic и explainable;
- selection layer публикует recommendation truth, но не запускает execution сам по себе;
- active-strategy limit и ranking decisions не ослабляют fail-closed invariant;
- allocator / recovery / execution остаются отдельными слоями и не получают
  hidden coupling с intelligence logic.

Таким образом v1.0.43 фиксирует architecture invariant:
strategy intelligence является надстройкой над REAL foundation,
а не новой execution authority.

### ML / Signaling Foundation v1 (v1.0.45)

Начиная с v1.0.45 над already-existing strategy intelligence layer
добавляется отдельный signaling foundation layer, который остаётся
deterministic, explainable и read-only.

Вводятся отдельные модули:

- `real/strategy_features.py`
- `real/strategy_regime.py`
- `real/strategy_signal_scoring.py`
- `real/strategy_signaling.py`

Правила v1.0.45:

- signaling layer извлекает features только из snapshot-visible surfaces;
- regime detection остаётся deterministic и explainable;
- signal scoring публикует operator-facing diagnostics, а не execution authority;
- `snapshot.status.strategy_signaling` не подменяет `real_strategy_signal`
  и не запускает silent autotrading path;
- patch не добавляет ML weights / model artifacts / hidden inference;
- patch не меняет execution / recovery / allocator layers.

Таким образом v1.0.45 фиксирует architecture invariant:
signaling foundation является explainable read-only слоем между
strategy intelligence и будущими advanced signaling capabilities,
не расширяя execution authority.

### Latency / Final Acceptance v1 (v1.0.46)

Начиная с v1.0.46 линия 1.0.x получает отдельный final-acceptance слой,
который суммирует readiness bounded autonomous REAL trading без расширения
execution authority.

Вводятся:

- `core/health/real_final_acceptance.py`
- derived surface `snapshot.status.real_final_acceptance`

Правила v1.0.46:

- final acceptance остаётся полностью read-only;
- batching фиксируется как serial single-strategy contract (`SERIAL_SINGLE_STRATEGY_V1`);
- cancel/replace остаётся explicit lifecycle-level mode (`EXPLICIT_REPLACE_CLOSE_ONLY`);
- overload protection агрегируется только из уже существующих latency / performance / risk surfaces;
- final acceptance не запускает execution и не подменяет policy / risk / operator gates;
- patch закрывает release-acceptance контур линии 1.0.x без hidden runtime mutation.

Таким образом v1.0.46 фиксирует architecture invariant:
финальная готовность к bounded autonomous REAL trading должна быть
явно наблюдаема через snapshot/status, а не выводиться неявно.

## Runtime слой

Runtime — это **инфраструктурный слой**, а не доменная логика.

Runtime содержит:
- файлы состояния
- логи
- снапшоты
- диагностические артефакты

Правила работы с runtime-слоем
и допустимые интерфейсы
зафиксированы в **INVARIANTS.md**.

---

## Структура проекта (v0.0.0)

Физическая структура проекта отражает архитектурные границы
и используется для их enforcement.

Подробное дерево проекта фиксируется отдельно
и считается частью архитектурного канона.

---

## Гарантии архитектуры

Архитектурные границы и зависимости
описаны в данном документе.

Поведенческие гарантии системы
зафиксированы в **INVARIANTS.md**.

---

## Изменения архитектуры

Любые изменения:
- слоёв
- границ
- разрешённых зависимостей

допускаются **только через Governance Decision**
и требуют обновления этого документа.

---

## Итог

MontrixBot — это система с явным
архитектурным разделением слоёв
и формализованными точками взаимодействия.

---

## Appendix — Legacy UI Artifacts

Следующие UI-артефакты сохранены **для справки**:

- LEGACY_UI_INDEX.md
- LEGACY_UI_PATTERNS.md
- LEGACY_MOONBOT_UI.md
- aegiron_ui_prototype.html

Эти материалы:
- не являются нормативными
- не определяют текущий UI
- используются только для исторического контекста
