# MontrixBot — Product Roadmap

## Статус документа
- Статус: CANONICAL
- Тип: дорожная карта
- Область: продуктовая эволюция
- Уровень: изменяемый только через Governance Decision

---

## Назначение документа

Этот документ описывает **продуктовую эволюцию MontrixBot**:
- какие версии существуют
- что считается завершением версии
- в каком порядке добавляется функциональность

Документ **не описывает**:
- архитектуру системы (см. ARCHITECTURE.md)
- инварианты и правила (см. INVARIANTS.md)
- процесс принятия решений (см. GOVERNANCE.md)

---

## Общий принцип версионирования

### Нормализация: версии = стадии Roadmap

С этого SSOT фиксируется правило: **номер версии проекта обычно следует активной стадии Roadmap**.

Допустимое исключение:
- при переходе между стадиями допускается короткое release window,
  в котором текущая semver-версия ещё остаётся на предыдущей линии,
  а roadmap уже фиксирует следующую продуктовую линию как ACTIVE.

Это исключение должно быть явно отражено в SSOT.

- 🧪 0.0.x — Project Zero → версии `0.0.x`
- 🧪 0.1.x — Core State & Time → версии `0.1.x`
- 🧪 0.2.x — Policy & Permissions → версии `0.2.x`

Примечание: в ранних архивах мог встречаться “исторический номер”, не совпадающий со стадией Roadmap. Начиная с актуального SSOT нумерация приведена в соответствие стадиям.

Усложнение режимов исполнения следует принципу поэтапности:
от менее рискованных к более сложным при наличии наблюдаемости и воспроизводимости.

### Definition of Done (DoD) для версии
Версия считается завершённой, если:
- все пункты раздела «Содержимое» реализованы **или формально перенесены (deferred) с указанием причины**,
- для новых путей поведения есть наблюдаемость и воспроизводимость (events + replay/diagnostics),
- не нарушены инварианты из INVARIANTS.md,
- для новых REAL-возможностей определён безопасный путь отката (rollback path) и сценарий SAFE MODE.

- Версии **0.x.x** — подготовка продукта
- Версия **1.0.0** — первый реальный продукт
- Версии **>1.0.0** — расширение возможностей

Каждая версия:
- имеет чёткую цель
- имеет границу “Done”
- не расширяется после начала реализации

---

## 🧪 0.0.0 — Project Zero

**Цель:** создать скелет системы без бизнес-логики.

### Содержимое
- структура проекта
- архитектурные границы
- базовые контракты слоёв
- отсутствие торговой логики
- smoke-тесты и import-rules
- event bus
- runtime-state + atomic save
- headless режим (без бизнес-логики)
- health-скрипты
- audit & contracts (status / explain / ui)

### Запрещено
- торговые действия
- стратегии
- подключение бирж
- UI с логикой

---

## 🧪 0.1.x — Core State & Time

**Статус стадии:** ✅ CLOSED
**Цель:** зафиксировать основу истины.

### Содержимое
- SSOT state schema
- базовая модель времени и консистентности (без replay/детерминизма)
- базовые события
- reason codes
- Data Source Contract (абстракция источников данных без требований к realtime/market feeds)
- snapshot → UI sync
- runtime persistence

---

## 🧪 0.2.x — Policy & Permissions

**Статус стадии:** ✅ CLOSED
**0.2.0 — Capability Matrix v1 (контракт):**
- формализовать перечень допустимых действий (actions);
- deny-by-default сохраняется;
- неизвестные действия запрещены с reason_code;
- без включения REAL-разрешений.

**0.2.1 — Explicit Allow (sandboxed, read-only):**
- разрешить только READ_SNAPSHOT (read-only);
- READ_STATE остаётся DENY;
- reason_code для ALLOW обязателен;
- тест-гейт: allow-only-что-разрешили.

**0.2.3 — READ_TRACE_TAIL (explainability, read-only):**
- добавить действие READ_TRACE_TAIL в Capability Matrix v1;
- explicit ALLOW для READ_TRACE_TAIL (read-only);
- UI/Explain используют policy_trace_tail из snapshot.status;
- deny-by-default для всего остального сохранён.

**0.2.4 — Snapshot-only (decision freeze):**
- `READ_STATE` остаётся `DENY` в рамках 0.2.x (внешний read-доступ только через snapshot);
- если UI/диагностике нужны данные из state — они должны быть отражены через snapshot/status (read-only enrichment), а не через прямое чтение state;
- тест-гейт: `READ_STATE` должен оставаться `DENY`.

**Цель:** ввести слой разрешений.

### Содержимое
- capability matrix
- policy evaluation
- приоритеты конфликтов
- policy trace
- policy support for SAFE MODE signals (reason codes / флаги блокировки)
- SAFE MODE (SAFE_HARD_LOCK в reason codes)
- decision reason codes
- policy decision priority resolver

> Примечание: реализация risk-ограничений и guard rails (max-loss, max-order, auto-limits, file-based unlock) относится к стадии 0.5.x — Safety & Risk; в 0.2.x — только policy-контур и reason codes.

### Запрещено
- любые действия вне policy
- побочные эффекты при deny (policy не изменяет state)

---

## 🧪 0.3.x — Strategy Sandbox (SIM)

**Статус стадии:** ✅ CLOSED (с v0.3.28)
**Цель:** аналитика без власти.

### Содержимое
- SIM framework
- strategy contracts
- strategy capability declaration
- registry стратегий
- отсутствие REAL
- SIM-движок ордеров и исполнений
- buy / close / panic sell (в SIM)
- TP / SL (market + limit), step-trailing SL, dynamic SL
- TPSL bootstrap + autoloop
- fake tick stream
- EMA / Volume фильтры
- advisor / analytical signals engine (ScoutNotes и аналитические наблюдения, без торговых команд)
- SIM Analytical Framework (канон)
- ScoutNotes & Recommendations (read-only)
- ScoutNotes hygiene (TTL, dedupe, anti-spam)
- стратегия «2 якоря + 1 ракета»
- SIM self-quality metrics
- simulation fidelity levels

---

## 🧪 0.4.x — Replay & Determinism
**Статус стадии:** ✅ CLOSED (v0.5.0)
**Цель:** воспроизводимость поведения.

### Содержимое
- replay engine (полноценный воспроизводимый движок, не равен наличию replay_hash)
- deterministic execution
- decision trace
- сравнение поведения версий
- replay торговых сессий
- deterministic replay with assertions
- incident mode (failure replay)
- time & clock consistency layer (replay-clock, режимы времени, детерминизм времени)
- state migrations для воспроизводимости (миграции snapshot/state между версиями для replay)
- версионирование состояния и миграции

### Spec v0.4.0 (границы replay и детерминизм времени)
- Primary replay mode: **event stream replay** (источник истины — записанный run events).
- Tick stream используется для **recording**, но не является базовым источником истины replay.
- Время в replay должно быть детерминированным (replay-clock); wall-clock не влияет на решения/исполнение.
- Минимальные replay-инварианты для regression: `realized_pnl` + `EventType` sequence + причина закрытия (TP/SL).

---

## 🧪 0.5.x — Safety & Risk
**Статус стадии:** ✅ CLOSED (v0.5.17)
**Цель:** безопасность важнее фич (baseline safety + explainability).

### Содержимое (зафиксировано в 0.5.x)
- SAFE MODE
- risk limits
- degradation states
- data staleness handling
- rate-limit + retry (exponential backoff)
- panic-stop логика
- invariant / contract validation engine
- live consistency checker
- graceful shutdown protocol
- safety trace hardening

> Примечание: задачи “гэпы TP/SL”, “long soak”, “SAFE MODE v2”, “feed latency hardening” перенесены в 0.6.x как расширение.

---

## 🚀 0.6.x — Execution & Market Realism
**Статус стадии:** ✅ CLOSED (v0.6.23)
**Цель:** подготовить REAL execution skeleton и реалистичность исполнения/данных (без авто-торговли по умолчанию).

### 0.6.0 — Execution Skeleton (REAL)
- REAL executor skeleton
- exchange adapter contracts
- отсутствие авто-торговли
- no strategy coupling
- Binance Spot API (REAL)
- fee asset: BNB для оплаты комиссии (настраиваемо)
  - UI/portfolio отображает баланс не только базового актива (USDT/BTC), но и BNB (комиссионный баланс)
  - auto top-up BNB (настройка): если BNB < `bnb_min_balance`, бот автоматически покупает `bnb_topup_amount` (минимально допустимое количество с учётом minQty/minNotional) для оплаты комиссий
  - по умолчанию выключено; любые покупки BNB проходят через policy/arming и должны быть объяснимы (events + reason codes)
- exchange connection wizard
- trade arming gate
- проверки minQty / minNotional
- SIM ↔ REAL режимы
- manual confirm surface (REAL execution, gated)
- operator / automation boundary
- remote command interface (read-only по умолчанию)

### 0.6.x — Hardening (после skeleton)
- корректная обработка гэпов TP / SL
- long soak tests (soak ≥ 1h)
- SAFE MODE v2 (усиленный режим)
- защита от устаревших данных и задержек рыночных фидов

---

## 🧪 0.7.x — One Real Strategy
**Статус стадии:** ✅ CLOSED (v0.7.28)
**Цель:** первый замкнутый торговый контур.

### Содержимое
- ровно **одна** стратегия
- ручное подтверждение
- полный lifecycle сделки
- explain всех действий
- чёткое разделение аналитических (SIM) и исполнительных (REAL) индикаторов
- intent-loop: формирование намерения (decision) → policy evaluation → arming → manual confirm (без прямого автo-исполнения)
- при неопределённости предпочитает бездействие
- полное подчинение Safe Mode и risk limits
- ручные детерминированные условия исполнения

### Запрещено
- несколько стратегий
- автоматическое масштабирование

---

## 🧪 0.8.x — Observability & Explain
**Статус стадии:** ✅ CLOSED (v0.8.48)
**Цель:** прозрачность системы.

### Содержимое
- централизованное логирование / observability layer
- формализованный протокол диагностики cold start
- полноценный desktop UI (визуализация, explain-first UX)
- journal UI (human-readable поверх event storage: фильтры, поиск, экспорт)
- explain UI
- monitoring состояния
- incident mode
- replay анализ
- explain-based диагностика состояния
- system notifications (SAFE MODE, деградации, policy blocks, готовность incident / replay данных)
- фильтры и уровни уведомлений
- история уведомлений
- визуальное объяснение причин SAFE MODE
- индикатор актуальности данных (snapshot age)
- график является главным элементом UI
- визуализация синхронизирована со state snapshots
- UI style: Futuristic Mission Control Dashboard (Dark Neon)
- вкладки / навигация
- диагностика cold start

### Критерии готовности desktop UI в рамках 0.8.x
- существует отдельное desktop window application;
- UI остаётся строго read-only;
- UI получает данные только из runtime snapshot/status surfaces;
- есть refresh/polling цикл без runtime writes;
- оператор видит status / monitoring / notifications / journal / explain surfaces;
- shell-level attention/top-banner UX реально присутствует в desktop shell;
- explain-first landing flow (`attention -> explain summary -> detailed explain`) реально присутствует в desktop shell;
- style-contract `Futuristic Mission Control Dashboard (Dark Neon)` формализован и проверяем для text desktop shell;
- chart-first visual priority и operator-first mission-control hierarchy явно закреплены в desktop shell;
- график является центральным элементом layout;
- headless режим по-прежнему допустим;
- отключение UI не влияет на исполнение системы.
---

## 🚧 0.9.x — Product Hardening
**Статус стадии:** ✅ CLOSED (v0.9.9)
**Цель:** довести систему до безопасного и предсказуемого ядра перед 1.0.

### Содержимое
- строгие правила совместимости схем состояния (fw/bw compatibility) + гейты
- контракт миграций состояния как часть hardening (валидация и контроль изменений)
- state schema versioning (формализация схемы и совместимость)
- invariant validation
- no silent decisions
- behavior change control
- operator workflow stabilization
- full risk execution gate
- performance contracts (cold start < 3s, RAM ≤ 200 MB, FPS ≥ 30)
  - diagnostics scaffold (v0.9.6)
  - runtime enforcement (v0.9.7)
- position recovery after restart
- recovery wizard (minimal guided flow)
---

## 🟢 1.0.x — First Real Product Release Line 🟡 ACTIVE (с v0.9.9)

**Цель:** первый минимальный real-money product release.

### Содержимое
- одна real стратегия
- bounded autotrading для одной real стратегии
- controlled реальные торги
- SAFE / Kill-Switch / Rollback
- explain и replay
- полноценный operator UI / cockpit
- свечной график (OHLC), таймфреймы: Tick / 1m / 5m / 15m / 1h / 3h
- EMA20 / EMA50, RSI, MACD
- toast-уведомления в UI
- portfolio dashboard (единый экран)
- PnL-графики
- live monitoring (read-only sync)
- terminal-first read-only account balance check (`USDT` / `BNB` / `BTC`) через существующий operator CLI
- persistent read-only real account balance in desktop top control strip (`USDT: ... | BNB: ... | BTC: ...`) from snapshot-driven portfolio surface
- explicit desktop snapshot pump for continuous live balance visibility without giving UI direct network/write authority
- dotenv isolation hardening for snapshot/operator scrip- dotenv isolation hardening for snapshot/operator scripts + compact narrow-screen balance badge in desktop top strip — ✅ implemented via explicit `load_local_env` contract for snapshot builder and preserved operator CLI/desktop live pathsts + compact narrow-screen balance badge in desktop top strip
- упрощение control-surface (SIM Start/Stop и REAL Start/Stop как основные)
- двойное подтверждение включения REAL-режима / armed state (`manual confirm` + `execution permit`)
- explain-driven decision analysis
- таблицы позиций / сделок (UI)
- подсветка сделок на графике
- линии Entry / TP / SL (UI-only)

### Запрещено
- multiple strategies
- AI
- портфели
- неограниченные automatic modes без строгих guard rails
- эксперименты

---

### Definition of Done (1.0.x)

Линия версий **1.0.x** считается готовой к первому релизу, если:
- выполнены все версии **0.0.0 – 0.9.x**
- одна REAL-стратегия может торговать в bounded autotrade режиме
- execution path остаётся fail-closed и deny-by-default вне явного allow path
- пройдены soak-тесты и recovery-сценарии
- соблюдены performance-контракты
- отсутствуют известные критические риски
- все действия и отказы объяснимы
- UI обеспечивает operator cockpit для первого real release

---

## 🔒 Scope Freeze Rule

> После начала реализации пути **0.0.0 → 1.0.0**
> новые пункты в roadmap **НЕ добавляются**.

Допускаются только:
- исправления ошибок
- уточнение формулировок без изменения смысла
- документирование уже принятых решений

---

## 🔒 Rollback & Kill-Switch Rule

- существует единый Kill-Switch для REAL
- откат не зависит от UI
- причины отката фиксируются
- отсутствие безопасного отката — блокер релиза

---

## 🔒 Behavior Change Control

- любые поведенческие изменения:
  - явны
  - задокументированы
  - проверены через replay
- тихие изменения поведения запрещены

---

## 🔒 Documentation & Release Notes Contract

- каждая версия имеет release notes
- документация обновляется вместе с релизом
- версия без актуальной документации
  не считается завершённой

---

## 🔵 1.0.x — Product Expansion After First Release

**Цель:** расширение продуктовых возможностей без размывания первого real release.

### Содержимое
- backtest engine (на базе replay, без влияния на REAL/state)
- backtest mode (product layer поверх replay)
- PDF / Excel отчёты
- расширенные XLSX отчёты
- история портфеля
- strategy lifecycle manager
- user-guide (PDF / MD)
- Google Sheets Sync
- live sync (межклиентская синхронизация состояний, read-only)
- one-click SmartTrade (шаблоны сделки)
- подсказки TP / SL

## 🟦 >1.0.0 — Platform & Ecosystem Expansion

### Содержимое
- offline mode (read-only)
- portable .exe
- deposit allocation engine
- Telegram-уведомления (входы, TP / SL, ошибки, PnL)
- Telegram `/ai` (AI-уведомления и команды)
- звуки (опционально)
- multi-account
- разделение портфелей
- configuration versioning & audit trail
- одновременный запуск нескольких стратегий
- UI-конструктор стратегий (drag & drop)
- доли депозита
- auto-rotation
- режимы портфеля: Trio / Top-K / Full-Auto
- профили One-click SmartTrade: Safe / Default / Pro
- fault domain isolation
- custom indicators (Python), TA-Lib
- pump v1
- copy / share стратегий
- news / social analysis
- bandits (ε-greedy / UCB / Thompson Sampling)
- deterministic randomness (seeded)
- auto-switch портфеля
- self-learning
- AI vs Classic
- free / pro / enterprise
- license manager v1
- cloud license v2
- шифрование ключей
- cloud backup & restore
- marketplace стратегий
- marketplace плагинов
- mobile app (beta)
- профиль трейдера
- форум / чат, рейтинги
- multi-exchange: KuCoin, Kraken, Gemini, Bybit, OKX
- multi-strategy orchestration
- automated deposit allocation
- adaptive capital allocation
- automated strategy tuning
- learning engine
- portfolio optimisation

## Финальное правило

> **Roadmap — это контракт, а не список желаний.  
> Если что-то не описано здесь — значит, этого не существует.**
