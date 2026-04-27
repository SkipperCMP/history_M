# MontrixBot — SIM Framework

## Статус документа
- Статус: CANONICAL
- Область: SIM (Simulation / Intelligence)
- Тип: нормативный
- Уровень: изменяемый только через Governance Decision

---

## Назначение документа

Этот документ описывает **SIM-подсистему MontrixBot**.

SIM отвечает за:
- анализ данных
- генерацию сигналов и предложений
- разведывательную аналитику
- воспроизводимость поведения
- подготовку стратегий к возможной реализации

SIM **не отвечает** за:
- исполнение торговых действий
- управление REAL
- принятие окончательных решений

---

## Роль SIM в архитектуре

Ограничения и инварианты поведения SIM
определены в **INVARIANTS.md** и намеренно
не дублируются в данном документе.

В этом разделе описывается исключительно
функциональная и аналитическая роль SIM
в рамках общей архитектуры системы.

### SIM Independence

SIM работает независимо от REAL.

SIM выполняет:

analysis
signal generation
simulation

REAL может использовать recommendation signals SIM,
но SIM не зависит от REAL
и не управляет его действиями автоматически.

### Market Scanning Model

SIM использует гибридную модель сканирования рынка.

Система может иметь:

core universe
+
exploration scan

Core universe анализируется полноценно.

Внешний рынок может анализироваться облегчёнными scanners
для обнаружения новых возможностей.

Если во внешнем рынке обнаружена интересная возможность,
инструмент может быть автоматически добавлен в universe.

---

## Основные компоненты SIM

### Architecture of SIM Intelligence Layer

SIM работает как гибридная система разведки рынка.

SIM может использовать несколько типов аналитики:

- индикаторы
- статистические метрики
- market regime detection
- anomaly detection
- специализированные SIM scanners

Архитектурная модель SIM:

Market Data
→ Shared Metrics Layer
→ SIM Scanners
→ Signal Aggregator
→ Ranked Recommendation Signals

Shared Metrics Layer вычисляет базовые метрики один раз
и предоставляет их всем scanners.

Примеры shared metrics:

- EMA
- ATR
- volatility
- liquidity
- spread
- market regime

Scanners могут вычислять собственные специализированные метрики
поверх shared metrics.

### 1. Аналитическое ядро

SIM обрабатывает:
- рыночные данные
- агрегированные состояния
- исторические срезы

Цель аналитики:
- выявление условий
- генерация гипотез
- подготовка сигналов

SIM не “думает за рынок”,  
SIM **структурирует наблюдения**.

### SIM Scanners

SIM использует набор специализированных scanners.

Каждый scanner ищет определённый тип рыночных возможностей.

Примеры scanners:

- Trend Scanner
- Breakout Scanner
- Range Scanner
- Momentum Scanner
- Liquidity Scanner
- Stop-Hunt Scanner
- Pump Detector
- Anomaly Scanner

Scanners работают независимо,
но используют общий Shared Metrics Layer.

Каждый scanner может генерировать recommendation signals.

### Аналитические метрики SIM (канонический каталог)

SIM может вычислять и публиковать **только аналитические метрики**.
Ни одна метрика не является сигналом, командой или рекомендацией.

#### Market Regime & Structure
- trend_strength_index
- range_compression_ratio
- structure_break_detected
- higher_highs_lower_lows_ratio
- regime_confidence_score

#### Volatility
- atr_normalized
- volatility_expansion_rate
- volatility_contraction_flag
- intrabar_noise_ratio

#### Liquidity & Microstructure
- spread_percentile
- orderbook_thinness_score
- liquidity_vacuum_detected
- slippage_risk_estimate

#### Momentum & Exhaustion
- impulse_velocity
- impulse_decay_rate
- momentum_divergence_detected

**Rule:**  
Метрики публикуются исключительно как аналитический контекст  
и не могут напрямую использоваться для принятия торговых решений.

---

### 2. ScoutNotes

ScoutNotes — это **единицы аналитического вывода**.

ScoutNote:
- является результатом анализа
- имеет TTL
- имеет источник данных
- может быть отозвана или устареть

ScoutNotes:
- не являются командами
- не инициируют действия
- служат материалом для стратегий

#### Контракт ScoutNotes (уточнение)

ScoutNotes — структурированный аналитический отчёт SIM.

##### Обязательные поля
- timestamp
- asset / market scope
- regime_summary
- key_metrics_snapshot
- anomaly_flags
- confidence_level
- ttl_seconds

##### TTL
- ScoutNotes имеет ограниченный срок жизни (TTL)
- По истечении TTL ScoutNotes считается устаревшим

##### Запрещённое содержимое
- Entry / Exit цены
- BUY / SELL / HOLD
- Directional bias
- Target / Stop значения

**Invariant:**  
ScoutNotes не может использоваться как прямой вход для REAL.

---

### Signal Aggregator

Результаты scanners обрабатываются компонентом Signal Aggregator.

Aggregator выполняет:

- объединение сигналов
- расчёт confluence
- ранжирование сигналов
- управление signal memory

Aggregator может публиковать:

individual signals
+
confluence score

### 3. Recommendation Signals

Начиная с execution-facing stages,
SIM может формировать recommendation signals для REAL.

SIM recommendation signal:

- является рекомендацией, а не приказом
- не имеет execution authority
- не может открыть сделку напрямую
- может быть принят REAL в работу
- может быть отклонён REAL
- может истечь по TTL

Минимальный контракт recommendation signal:

- source_strategy_id
- instrument
- created_at
- ttl / validity window
- recommendation payload
- explain context

TTL не является глобально фиксированным.
SIM может поддерживать кратковременную память сигналов (signal memory).

Signal memory используется для:

- обновления сигналов
- повышения confidence
- снижения signal spam

Типичное окно памяти:

signal_memory_window = 5–10 минут

Если один и тот же setup обнаруживается повторно,
SIM может обновить существующий сигнал
вместо публикации нового.
TTL может зависеть от:

- стратегии
- режима стратегии
- класса сигнала

Если TTL истёк, recommendation signal
больше не может быть принят в работу REAL.

Несколько SIM стратегий могут одновременно
выдавать сигналы по одному инструменту.

Если несколько scanners обнаружили одну возможность,
SIM может вычислять confluence score.

Confluence отражает количество независимых scanners,
которые подтвердили opportunity.

Пример:

instrument: BTC
direction: LONG
sources:
- breakout_scanner
- momentum_scanner
- liquidity_scanner

confluence_score увеличивает уверенность сигнала,
но не создаёт execution authority.

Допустимы:

- совпадающие сигналы
- конфликтующие сигналы
- signal confluence

Совпадение нескольких сигналов может повышать значимость идеи,
но не создаёт execution authority автоматически.

По умолчанию SIM signals не агрегируются в единый “общесистемный” сигнал.
REAL стратегия обязана видеть полный набор relevant signals
и самостоятельно интерпретировать их.

### 4. Аналитические наблюдения (не сигналы)

Помимо recommendation signals
SIM может формировать чисто аналитические наблюдения.

SIM может использоваться как широкая «разведка возможностей» (opportunity scouting):
поиск аномалий, режимов и потенциальных сетапов
без обязательного формирования recommendation signal.

SIM может формировать **аналитические наблюдения**, которые:
- описывают состояние рынка
- фиксируют изменения режима
- выявляют аномалии или риски
- агрегируют вычисленные метрики

Допустимые формы аналитических наблюдений:
- regime_change_detected
- volatility_expansion / contraction
- liquidity_thin / liquidity_vacuum
- anomaly_detected
- confidence_drop
- metric_out_of_bounds

Аналитические наблюдения:
- **не содержат** entry / exit / TP / SL как торговую команду
- **не инициируют** REAL execution
- **не используются** как execution authority

SIM публикует наблюдения исключительно как **context**
для диагностики, explainability и последующего анализа человеком.

**Invariant:**  
SIM ≠ источник execution authority.

---

## Стратегии в SIM

SIM является **средой исполнения стратегий**.

Стратегия в SIM:
- реализуется как контракт
- детерминирована
- объяснима
- воспроизводима

Стратегия в SIM:
- не имеет побочных эффектов
- не исполняет ордера
- не знает о REAL

Связь со стратегиями:
- допустимые стратегии фиксируются в STRATEGY_CATALOG.md
- реализация подчиняется PRODUCT_ROADMAP.md

---

## Replay и воспроизводимость

Replay — **обязательный механизм SIM** и источник истины для анализа поведения
(см. `docs/INVARIANTS.md`: Replay как источник истины + Behavior Change Control).

### Границы replay: что реплеим

**Primary mode (v0.4.x): event stream replay.**

Replay воспроизводит **упорядоченный event stream конкретного run**:
- события `SIM_*` + их порядок
- входные наблюдения (`SIM_OBSERVATION`) как фактический контекст, использованный в run
- результаты исполнения в SIM (`SIM_ORDER / SIM_EXECUTION / SIM_POSITION`) как фактические исходы run

**Tick stream** рассматривается как **вход для первичного прогона** (recording),
но **не является источником истины replay** в базовом режиме:
- replay не “пересимулирует рынок”, а воспроизводит записанное поведение run
- сравнение версий строится на одинаковом recorded event stream / artifact

### Детерминизм времени (replay-clock)

В replay все компоненты, влияющие на решения/исполнение, должны использовать
**детерминированное время** (replay-clock), а не wall-clock.

Требования:
- решение/исполнение не должны зависеть от `utcnow()`/реального времени
- в replay время выводится из артефакта run (например, индекс события/тика, recorded timestamps)
- допустимо иметь “display-only” timestamps для UI/логов, но они не влияют на поведение

### Минимальные replay-инварианты (v0.4.x старт)

Replay одного и того же run должен воспроизводить:
- `realized_pnl`
- последовательность типов событий (`EventType` sequence)
- причину закрытия позиции (например, TP/SL)

Это минимальная база для regression gates и контроля “тихих изменений поведения”.

### Replay торговых сессий (v0.4.11)

Для контроля поведения на уровне “сделка/позиция” используется **trade sessions manifest**,
производный от event stream run (SIM-only).

Артефакт:
- `runtime_root/replays/<run_id>.sessions.json`

Сессия определяется как окно событий между:
- `SIM_POSITION` c `state=OPEN` (старт)
- `SIM_POSITION` c `state=CLOSED` (конец)

Для каждой сессии фиксируются стабильные assertions:
- `event_type_sequence_hash` для окна сессии
- `realized_pnl` сессии (cashflow по `SIM_EXECUTION`)
- `closed_by` (TP/SL/MANUAL)

Replay runner валидирует manifest, если в meta присутствуют `sessions_*` поля.

---

## Контроль поведения SIM

SIM подчиняется:
- No Silent Decisions
- Behavior Change Control

Любое изменение логики SIM:
- должно быть задокументировано
- должно быть проверяемо через replay
- не может быть “тихим”

---

## Диагностика SIM

SIM обязана:
- уметь диагностировать свои сбои
- явно фиксировать деградации
- корректно прекращать работу при нарушениях данных

SIM не маскирует проблемы
и не “додумывает” данные.

### Failure Modes SIM (детекция деградаций)

SIM обязан выявлять и явно фиксировать собственные сбои.

Возможные failure modes:
- data_staleness_exceeded
- indicator_desync_detected
- metric_inconsistency_detected
- missing_input_stream
- computation_timeout
- confidence_drop_below_threshold

**Поведение:**
- SIM продолжает работу в degraded / silent mode
- публикуется диагностическое событие
- SIM не влияет на REAL

### Self-Quality Metrics SIM

SIM отслеживает качество собственной аналитики.

Метрики качества:
- data_coverage_ratio
- metric_completeness_score
- computation_latency_ms
- scoutnote_validity_ratio
- stale_output_ratio

**Назначение:**  
Используются исключительно для observability и диагностики SIM.

---

## Ограничения SIM

SIM **НЕ МОЖЕТ**:
- управлять REAL
- обходить policy
- инициировать действия
- писать в runtime напрямую

Любая попытка нарушения —
архитектурная ошибка.

---

## Изменение SIM Framework

Изменения SIM:
- не могут нарушать INVARIANTS.md
- не могут расширять полномочия SIM
- требуют обновления этого документа

Существенные изменения:
- требуют Governance Decision

---

## Итог

SIM Framework существует для того, чтобы:
- интеллект был изолирован от власти
- стратегии развивались безопасно
- система оставалась объяснимой
- поведение было воспроизводимым

> **SIM может ошибаться.  
> SIM не может вредить.**
