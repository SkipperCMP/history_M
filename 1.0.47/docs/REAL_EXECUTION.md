# MontrixBot — REAL Execution

## Статус документа
- Статус: CANONICAL
- Область: REAL (исполнение и реальные торги)
- Тип: нормативный
- Уровень: изменяемый только через Governance Decision

---

## Назначение документа

Этот документ описывает **подсистему REAL** — слой исполнения торговых действий
и управления риском в MontrixBot.

## Operator Behaviour Model

Этот раздел фиксирует каноническую модель поведения системы
с точки зрения оператора и execution-facing поведения REAL.

Формат правил:

Scenario → Behaviour → Stage

---

SIM startup
→ SIM запускается автоматически
→ 0.0+

REAL startup
→ REAL не активируется автоматически
→ 0.7+

Desktop launch
→ запускается runtime, UI и проверки подключения
→ 0.8+

Exchange unavailable
→ новые REAL сделки запрещены
→ существующие позиции продолжают сопровождение
→ SAFE MODE / diagnostics
→ >=0.9

---

START pressed
→ разрешает новые REAL сделки
→ >=0.9

STOP pressed
→ запрещает новые сделки
→ >=0.9

STOP pressed with open positions
→ существующие позиции продолжают сопровождение
→ >=0.9

STOP effect on strategies
→ стратегии переводятся в режим no-new-entry / manage-only
→ >=0.9

---

Manual close position
→ позиция закрывается оператором
→ >=0.9

Manual close consequence
→ стратегия временно блокируется для данного инструмента
→ >=0.9

Manual close re-entry
→ повторный вход по этому инструменту запрещён
   до снятия блокировки или истечения её условий
→ >=0.9

---

Strategy disabled
→ новые сделки запрещены
→ >=0.9

Strategy disabled with open position
→ стратегия сопровождает позицию до закрытия
→ >=0.9

Strategy manage-only mode
→ сопровождение позиции без открытия новых
→ >=0.9

---

SIM recommendation signal
→ может быть принят в работу, отклонён или истечь
→ >=0.9

Signal processing
→ каждый recommendation signal должен получить наблюдаемую судьбу
→ >=0.9

Signal rejection
→ REAL стратегия может отклонить сигнал,
   но обязана указать explain reason
→ >=0.9

Expired signal handling

Если TTL recommendation signal истёк,
REAL стратегия может переоценить рынок.

Если:

- setup остаётся валидным
- риск допустим
- цена не изменилась существенно

signal может быть принят после повторной проверки.

Explain должен фиксировать:

signal_status = expired
decision = accepted_after_revalidation

Signal conflict
→ REAL стратегия видит полный набор relevant signals
   и сама интерпретирует конфликт / confluence
→ >=0.9

REAL-native setup detection
→ REAL стратегия может обнаружить допустимый setup без сигнала SIM
→ >=1.0

Occupied instrument signal
→ новый сигнал не открывает вторую позицию;
   по умолчанию ignore for entry,
   optionally may be used for management context
→ >=0.9

Occupied instrument signal
→ новый сигнал не открывает вторую позицию
→ по умолчанию ignore for entry
→ сигнал может использоваться для position management

Примеры использования:

- подтверждение тренда
- подготовка выхода
- усиление exit-сигнала

Opposite signal from owner strategy
→ может использоваться как основание для выхода,
   если это допускает логика стратегии
→ >=0.9

Opposite signal from non-owner strategy
→ не может принудительно закрыть позицию
→ >=0.9

---

Position ownership
→ позиция принадлежит стратегии, которая её открыла
→ >=0.9

Ownership protection
→ другая стратегия не может управлять позицией
→ >=0.9

One active position per instrument
→ по инструменту допускается только одна активная позиция во всей системе
→ >=0.9

One entry per position
→ позиция открывается одним входом
→ >=0.9

Position scaling / scale-in
→ не входит в контракт 1.0.0
→ >1.0.0

Position release
→ после закрытия инструмент освобождается
→ >=0.9

Re-entry after normal close
→ допускается, но может зависеть от причины предыдущего выхода
→ >=0.9

---

Multiple strategies per instrument
→ если в будущих версиях существует несколько стратегий,
   одновременное владение одним инструментом несколькими стратегиями запрещено
→ >1.0.0

Strategy conflict
→ при конкуренции нескольких допустимых возможностей
   выбор делает portfolio / risk layer,
   учитывая качество сигнала и риск
→ >1.0.0

Strategy auto-selection
→ система не включает произвольные стратегии автоматически в 1.0.x;
   допустим только bounded autotrade для одной заранее разрешённой REAL-стратегии
→ 1.0.x

Manual strategy block
→ оператор может временно блокировать стратегию
→ >=0.9

---

Risk gate
→ каждая сделка проходит risk / policy gate
→ 0.7+

Full risk execution gate

v0.9.4: Operator workflow stabilization adds a read-only `real_operator_workflow`
digest over `real_operator_gate`, `real_risk_execution_gate`, `real_intent_chain`
and `real_execution_attempt`. It does not add execution authority and does not
change skeleton acceptance semantics.

v0.9.5: Behavior change control adds a read-only `real_behavior_change_control`
diagnostic over replay/explain/workflow surfaces so behavioral drift is explicit
and operator-visible without altering REAL execution semantics.
→ перед REAL execution должен существовать явный risk verdict
→ неизвестный risk reason code запрещает execution
→ любой risk reason code, отличный от `RISK_OK`, запрещает execution
→ >=0.9

Max positions
→ ограничение количества позиций
→ >=0.9

Daily loss limit
→ достижение лимита блокирует новые сделки
→ >=0.9

Portfolio risk
→ учитывается суммарный риск портфеля
→ >=0.9

Capital ownership
→ капитал принадлежит account level,
   стратегии используют логически выделенную часть
→ >=0.9

Capital pre-reservation
→ предварительное резервирование капитала не используется
→ 1.0.0

Simultaneous opportunities with limited capital
→ portfolio / risk layer выбирает сделку,
   signal strength может быть фактором приоритизации
→ >1.0.0

---

Instrument universe
→ universe может задаваться оператором;
   в 1.0.x system-driven universe changes не являются обязательной частью first release
→ >=0.9

Instrument removed from universe with open position
→ новые входы запрещены,
   существующая позиция продолжает сопровождение
→ >=0.9

Strategy capacity
→ количество одновременно торгуемых инструментов
   ограничивается настройками стратегии и risk engine
→ >=0.9

---

Learning engine
→ обучение системы возможно только в post-1.0 stages
→ >1.0.0

Adaptive capital allocation
→ распределение капитала адаптируется
→ >1.0.0

Strategy parameter tuning
→ параметры стратегий могут автоматически изменяться
→ >1.0.0

Portfolio optimisation
→ оптимизация распределения капитала
→ >1.0.0

---

Explain engine
→ система обязана объяснять решения
→ 0.8+

Explain storage
→ полный explain всегда сохраняется
→ 0.8+

Notifications
→ события отправляются в UI
→ 0.8+

External notifications
→ возможна отправка во внешние каналы
→ 0.8+

UI session restore
→ UI восстанавливает состояние
→ 0.8+

Pending changes
→ изменения применяются через Apply
→ 0.8+

---

System restart with open positions
→ бот восстанавливает управление открытыми позициями
→ >=0.9

Restart safety
→ до завершения reconciliation система остаётся в SAFE MODE
→ >=0.9

Restart reconciliation
→ позиции связываются со стратегиями и состоянием системы
→ >=0.9

Reconciliation failure
→ SAFE MODE сохраняется и система периодически повторяет попытку reconciliation
→ >=0.9

Orphan detection
→ позиции без стратегии помечаются
→ >=0.9

### Обновление v1.0.3: bounded autotrade enabled for `rocket_2_anchors`

В линии 1.0.x REAL execution имеет два допустимых режима:

1. Operator-controlled execution
- `initiator="human"`
- `params.manual_confirm=true`
- `params.exec_token=true`
- используется для operator-confirmed действий
- human-controlled REAL path считается dual-confirm only если одновременно выполнены:
  - deterministic manual confirm artifact (`runtime/confirm/<intent_id>.json`)
  - deterministic execution-permit artifact (`runtime/execute/<intent_id>.json`)
- отсутствие execution-permit не должно трактоваться как READY; observability surfaces обязаны показать отдельный blocker второго подтверждения

2. Controlled autotrade (bounded; one strategy only)
- `initiator="system"`
- `params.manual_confirm` не требуется в happy-path autotrade
- `params.exec_token=true` остаётся обязательным
- bounded autotrade разрешён только для `strategy_id="rocket_2_anchors"`
- требует `MB_REAL_AUTOTRADE_ENABLED=1`
- не отменяет SAFE / PANIC / arming / policy / risk gates

Общие обязательные гейты:
- `MB_PANIC_STOP=0`
- `MB_REAL_SAFE_MODE=0`
- `MB_REAL_ARMED=1`
- policy evaluation must ALLOW `REAL_EXECUTE`
- risk execution gate must ALLOW (`ExecutionRequest.reason_code == RISK_OK`)

Текущий controlled live-submit path (`MB_REAL_MODE=binance_spot`):
- собирает минимальный Binance Spot payload из `ExecutionRequest`
- поддерживает `OPEN -> BUY` и `CLOSE -> SELL` по умолчанию, если `params.side` не задан явно
- для `MARKET` требует `quantity/qty` или `quoteOrderQty/quote_qty`
- для не-`MARKET` требует `price + quantity`
- предварительно загружает `exchangeInfo` и затем выполняет `place_order()`

Явные bounded-autotrade outcomes:
- `AUTOTRADE_READY` на intent-loop уровне
- `REAL_AUTOTRADE_DISABLED`
- `REAL_AUTOTRADE_STRATEGY_NOT_ALLOWED`
- `REAL_EXECUTE_TOKEN_REQUIRED`
- `REAL_LIVE_ORDER_SUBMITTED`

Важно:
- bounded autotrade допускается только для одной стратегии
- unattended multi-strategy execution запрещён
- fail-closed / deny-by-default сохраняются
- skeleton path остаётся доступным для diagnostics-first сценариев

### Статус REAL в 🚀 0.6.x (Execution Skeleton)

В стадии 🚀 0.6.x появляется skeleton REAL (gated).

По умолчанию исполнение запрещено.

Разрешение возможно только при выполнении всех условий:
- MB_PANIC_STOP=0
- MB_REAL_SAFE_MODE=0
- MB_REAL_MODE=skeleton
- MB_REAL_ARMED=1
- initiator="human"
- params.manual_confirm=true
- policy evaluation must ALLOW REAL_EXECUTE

В skeleton:
- отсутствуют сетевые вызовы
- отсутствуют side-effects
- любое решение должно иметь reason_code

### Обновление v0.9.3: Full risk execution gate

В версии v0.9.3 REAL execution требует отдельного явного risk gate:

- неизвестный risk reason code (`ExecutionRequest.reason_code`) запрещает execution;
- только `RISK_OK` может пройти к skeleton acceptance;
- любой зарегистрированный deny-level risk reason code блокирует execution;
- `snapshot.status.real_risk_execution_gate` обязан показывать operator-facing blockers и actions;
- gate остаётся read-only / diagnostics-first на уровне snapshot, но enforcement path в executor становится явным.

Важно:
- это не добавляет сетевых вызовов;
- это не добавляет runtime writes;
- это не включает auto-trading;
- deny-by-default сохраняется.

### Обновление v0.6.5: Exchange connection wizard (read-only)

В версии v0.6.5 добавлен read-only wizard для проверки готовности REAL-подключения:
- `scripts/exchange_connection_wizard_cli.py` — печатает JSON-отчёт о гейтах (SAFE/PANIC_STOP/ARMED/MODE), наличии ключей и настройках.
- опциональный `--ping` проверяет соединение через Binance `/api/v3/ping`, но только при строгих REAL-гейтах (deny-by-default).
- опциональный `--balances` выводит selected account balances (`USDT` / `BNB` / `BTC` по умолчанию, список можно переопределить через `--assets`) и дублирует их в compact terminal block `=== ACCOUNT BALANCE ===`.

Важно:
- wizard не размещает ордера и не меняет состояние проекта;
- balance check остаётся strictly read-only и подчиняется тем же REAL network gates, что и ping / portfolio balance fetch;
- UI остаётся строго read-only: wizard — операторский CLI.

### Обновление v0.6.4: Auto top-up fee asset (gated, explainable)

В версии v0.6.4 добавлен gated+explainable workflow для пополнения fee asset (по умолчанию BNB).

Компоненты:
- `real/fee_asset_topup.py` — детерминированная логика построения “плана” top-up (без сети).
- `scripts/fee_asset_topup_cli.py` — CLI, который:
  - собирает balances + цену через Binance Spot adapter (только при REAL-гейтах),
  - печатает explain JSON,
  - по умолчанию НЕ исполняет сделку,
  - исполнение возможно только при `--execute`.

Настройки (env):
- `MB_REAL_FEE_ASSET` (default: `BNB`)
- `MB_REAL_FEE_TOPUP_QUOTE_ASSET` (default: `USDT`) => символ `BNBUSDT`
- `MB_REAL_FEE_TOPUP_MIN_FREE` (default: `0.02`)
- `MB_REAL_FEE_TOPUP_TARGET_FREE` (default: `0.05`)
- `MB_REAL_FEE_TOPUP_BUFFER_PCT` (default: `0.05`)

Инварианты безопасности:
- deny-by-default: без `MB_REAL_MODE=binance_spot` и `MB_REAL_ARMED=1` сетевые вызовы запрещены.
- SAFE first: при `MB_REAL_SAFE_MODE=1` выполнение невозможно.
- PANIC_STOP: при `MB_PANIC_STOP=1` выполнение невозможно.

### Обновление v0.6.3: Fee asset + portfolio balances (read-only, snapshot-driven)

В версии v0.6.3 в `snapshot.status` добавлен блок `real_portfolio` для отображения портфеля в UI (read-only).

Настройки:
- `MB_REAL_FEE_ASSET` — fee asset (по умолчанию `BNB`)
- `MB_BINANCE_API_KEY` / `MB_BINANCE_API_SECRET` — ключи Binance (используются только если включён сбор balances)
- локальный untracked `.env` в корне проекта может использоваться как operator convenience source для этих ключей; explicit process ENV имеет приоритет и не перезаписывается;
- `.env` не должен подхватываться глобально через общий bootstrap/service construction path; он допустим только в explicit operator paths:
  - `python -m scripts.build_snapshot` (CLI path);
  - `python -m scripts.exchange_connection_wizard_cli`;
  - desktop launcher path через `python -m scripts.ui_live --desktop --snapshot-loop-ms ...`;
  - canonical convenience entrypoint `python -m ui.app` также может запускать desktop shell с тем же scripts-layer snapshot pump по умолчанию (`snapshot_loop_ms=2000`), чтобы live portfolio balances были свежими без добавления write authority в UI layer;
- прямой вызов функции `build_snapshot(...)` из тестов/внутреннего кода не должен автоматически заражаться локальным `.env`, если явно не передан `load_local_env=True`.

Инварианты:
- По умолчанию сетевые вызовы запрещены (deny-by-default). `real_portfolio.status` будет `SKIPPED`.
- Сбор balances из Binance возможен только если одновременно:
  - `MB_PANIC_STOP=0`
  - `MB_REAL_SAFE_MODE=0`
  - `MB_REAL_MODE=binance_spot`
  - `MB_REAL_ARMED=1`

UI читает портфель исключительно из snapshot (`real_portfolio`), без прямых вызовов сети.
`real_portfolio` может дополнительно содержать snapshot-only provenance/freshness и summary поля:
- `portfolio_total_usd_raw` — snapshot-built raw USD sum по всем доступным `balances[].usd_value` без UI-side recomputation; предназначено для accounting/diagnostics-facing read paths;
- `portfolio_total_usd_display` — snapshot-built display-consistent USD total, рассчитанный как сумма per-asset display rounding (`round(usd_value, 2)`) и предназначенный для operator-facing compact balance UX;
- `fetched_at_utc` — время последнего успешного live-fetch из Binance для данного snapshot surface;
- `fetch_latency_ms` — длительность последней live-fetch попытки в миллисекундах (для `OK` и `FETCH_FAILED` путей, если запрос действительно был выполнен).

Каждый элемент `real_portfolio.balances[]` может дополнительно содержать:
- `usd_value` — snapshot-built approximate USD valuation данного asset total (`free + locked`) when available; это вычисляется только в scripts-layer snapshot build path и не создаёт UI/network authority.

Desktop top control strip может дополнительно показывать compact selected balances (`USDT` / `BNB` / `BTC`) только как presentation layer поверх `real_portfolio`, не создавая нового authority path.
Desktop top control strip также может рендерить compact aggregated balance UX вида `$TOTAL | USDT ... | BTC ... ($...) | BNB ... ($...) | +N ASSETS ($...)`, если все USD valuation values уже присутствуют в `real_portfolio`; при наличии `real_portfolio.portfolio_total_usd_display` UI должен предпочитать именно это snapshot-built поле вместо собственного повторного расчёта TOTAL.
Desktop `Portfolio` panel может дополнительно рендерить `portfolio_total_usd_raw` / `portfolio_total_usd_display` / `fetched_at_utc` / `fetch_latency_ms`, compact `balance_summary` projection и per-asset `balances[].usd_value` только как read-only presentation layer поверх `real_portfolio`, если это полностью основано на уже существующем snapshot-built `real_portfolio` surface, без прямых UI network calls и без создания нового authority path.

Операторский рецепт:
- создать локальный untracked `.env` в корне проекта рядом с `SSOT.md` / `VERSION` / `pyproject.toml`;
- минимальное содержимое:
  - `MB_PANIC_STOP=0`
  - `MB_REAL_SAFE_MODE=0`
  - `MB_REAL_ARMED=1`
  - `MB_REAL_MODE=binance_spot`
  - `MB_BINANCE_API_KEY=...`
  - `MB_BINANCE_API_SECRET=...`
- для разовой terminal-проверки использовать:
  - `python -m scripts.exchange_connection_wizard_cli --balances`
- для постоянной видимости баланса в desktop UI использовать явный scripts-layer launcher:
  - `python -m scripts.ui_live --desktop --snapshot-loop-ms 2000`
- такой launcher может пересобирать `runtime/status.json` в фоне, но сам UI по-прежнему читает только snapshot/status и не получает direct execution authority.

### Обновление v0.6.2: Pre-flight validation (minQty / minNotional)

В версии v0.6.2 добавлена пред-валидация параметров ордера перед отправкой в Binance:
- minQty/stepSize (LOT_SIZE)
- minNotional (MIN_NOTIONAL)

Валидация выполняется внутри `real/adapters/binance_spot.py` в `place_order()` и по умолчанию включена (`MB_REAL_VALIDATE_FILTERS=1`).
Для работы требуется предварительно загрузить `exchangeInfo` и передать его адаптеру через `set_exchange_info()`.

Если правила по символу отсутствуют — ордер будет отклонён до сетевого запроса (deny-by-default).

### Обновление v0.6.1: Binance Spot adapter (REAL, deny-by-default)

В версии v0.6.1 добавлен модуль `real/adapters/binance_spot.py` (стандартная библиотека, без внешних зависимостей).

Важные инварианты:
- сетевые вызовы **запрещены по умолчанию**
- модуль откажется делать HTTP-запросы, если не выполнены условия безопасности:
  - MB_PANIC_STOP=0
  - MB_REAL_SAFE_MODE=0
  - MB_REAL_MODE=binance_spot
  - MB_REAL_ARMED=1

Примечание: наличие адаптера не означает включение auto-trading — исполнение по-прежнему gated и оператор-ориентировано.

### Статус REAL в 🧪 0.5.x

В стадии 🧪 0.5.x **реального исполнения нет** (см. SSOT).

Тем не менее, слой REAL обязан выдавать детерминированные причины отказа (observability-only):
- `PANIC_STOP_ACTIVE` — аварийная остановка, блокирует любые попытки исполнения (приоритет выше всего).
- `SAFE_MODE_OBSERVABILITY_ONLY` — безопасный режим: исполнение отключено, сохраняется наблюдаемость причин.

Флаги окружения (для тестов/диагностики):
- `MB_PANIC_STOP=1` включает PANIC STOP
- `MB_REAL_SAFE_MODE=0` отключает SAFE MODE (но реальное исполнение всё равно не включается в 0.5.x)

REAL отвечает за:
- execution-facing strategy logic
- выставление и управление ордерами
- контроль рисков
- SAFE MODE и деградации исполнения
- взаимодействие с биржами
- восстановление и сопровождение открытых позиций
- выполнение подтверждённых действий человека

REAL **не отвечает** за:
- роль глобального intelligence-слоя системы
- общесистемную разведку рынка вместо SIM
- подмену SIM как canonical analytical layer

REAL может:
- использовать рекомендации SIM
- отклонять рекомендации SIM
- обнаруживать допустимый setup собственной strategy logic
- принимать execution-facing торговые решения только в пределах
  bounded decision logic и только при прохождении всех обязательных gate-условий

---

## Роль REAL в архитектуре

Нормативные ограничения, полномочия и запреты подсистемы REAL
зафиксированы в **INVARIANTS.md** и не дублируются в данном документе.

Здесь описывается исключительно архитектурная и
исполнительная роль REAL как слоя исполнения.

---

## Основные компоненты REAL

### 1. Executor

Executor отвечает за:
- формирование ордеров
- управление жизненным циклом ордера
- взаимодействие с биржевым адаптером

Executor:
- не знает о стратегиях
- не знает о SIM
- не знает о UI

Он исполняет **только то, что ему разрешено**.

---

### 2. Exchange Adapters

Exchange Adapter:
- является интерфейсом к бирже
- реализует только технический протокол
- не содержит торговой логики

Адаптер:
- может быть заменён
- может быть отключён
- не влияет на поведение стратегии

#### Rate-limit + Retry (exponential backoff)

Внешние вызовы (биржевые адаптеры) обязаны выполняться через:
- rate-limit (детерминированный),
- retry policy (exponential backoff без jitter).

Требования 0.5.x:
- observability-only: наличие механики не означает включение реального трейдинга;
- backoff должен быть детерминированным (без случайного jitter);
- sleep/ожидания должны быть инъекционными для тестов.

---

### 3. Risk Control

Risk Control отвечает за:
- лимиты позиции
- лимиты потерь
- ограничения частоты действий
- аварийную остановку при превышениях

Risk Control:
- имеет приоритет над исполнением
- может блокировать действия
- не зависит от UI

---

### 4. Gates & Manual Confirm

Перед исполнением действия:
- проверяется policy
- проверяется capability
- проверяются риски
- при необходимости — ручное подтверждение

Manual Confirm:
- инициируется через UI
- фиксируется диагностически
- может быть отменён

### Automatic Trade Authorization (>=1.0)

В нормальном автоматическом режиме оператор
не участвует в default per-trade authorization path.

Открытие сделки возможно только если одновременно совпали:

- REAL strategy decision
- Policy ALLOW
- Risk ALLOW
- system / execution readiness
- instrument / ownership constraints
- capital / portfolio constraints

Для execution достаточно первой блокирующей причины.
Для observability система должна сохранять полный известный набор причин отказа.

Manual confirm / human-confirm surfaces,
если они существуют в отдельных execution stages,
являются отдельным controlled mode,
а не default contract автоматической сделки.

### Operator START / STOP semantics (>=0.9)

START разрешает новые REAL сделки.

STOP запрещает новые сделки,
но существующие позиции продолжают сопровождение.

SIM продолжает работать независимо.

---

## SAFE MODE

Поведение SAFE MODE, условия его активации и приоритеты
определены в **INVARIANTS.md**.

В execution-facing смысле SAFE MODE — это защитное состояние,
которое:

- блокирует новые сделки
- сохраняет сопровождение существующих позиций
- сохраняет manual close / risk reduction / observability
- не допускает “тихого” продолжения торговли в условиях неопределённости

SAFE MODE может быть активирован:

- автоматически системой
- вручную оператором

SAFE MODE может быть снят:

- автоматически, если система подтверждает устранение проблемы
- по запросу оператора

Но выход из SAFE MODE допускается
только после повторной проверки safety conditions.

Если проблема сохраняется,
SAFE MODE должен остаться активным,
а система обязана явно показать блокирующую причину.

---

## Rollback и Kill-Switch

### Rollback Budget (обязательное свойство новых REAL-возможностей)
Для любой новой REAL-функции должен быть определён обратимый путь отката (rollback path):
- откат не теряет диагностические данные,
- откат не нарушает инварианты,
- откат доступен независимо от UI,
- наличие rollback path является обязательным условием допуска функции в продукт.

### Kill-Switch

- существует всегда
- не зависит от UI
- не зависит от биржи
- немедленно отключает REAL

---

### Rollback

Rollback:
- не теряет информацию
- фиксирует причины
- позволяет восстановить контроль

Отсутствие rollback —
блокер реального использования.

---

## Ограничения REAL

Полный перечень ограничений и запретов для REAL
зафиксирован в **INVARIANTS.md**.

Нарушение инвариантов рассматривается
как критическая архитектурная ошибка.

### Position Ownership (>=0.9)

Позиция принадлежит стратегии,
которая её открыла.

Другие стратегии не могут:

- закрывать позицию
- менять SL/TP
- перехватывать управление
- использовать свой сигнал как принудительное основание для выхода

Контракт позиции:

- по инструменту допускается только одна активная позиция во всей системе
- одна и та же стратегия не держит две параллельные позиции по одному инструменту
- позиция открывается одним входом
- scale-in не входит в контракт 1.0.0
- новый сигнал по уже занятому инструменту
  не создаёт новую позицию;
  по умолчанию он игнорируется для entry
  и может использоваться только как management context,
  если это явно определено логикой стратегии
- противоположный сигнал может стать основанием для выхода
  только если он исходит от стратегии-владельца позиции
- после закрытия позиция освобождает инструмент,
  но условия повторного входа могут зависеть от причины предыдущего выхода

---

## Поведение при деградациях

При деградации:
- данных
- времени
- состояния
- биржевого соединения
- внутренней логической консистентности

REAL обязан:
- перейти в SAFE MODE
- зафиксировать причину
- запретить новые сделки
- сохранить сопровождение существующих позиций
- не пытаться “доработать” проблему молча

Отдельные правила:

- market data stale / unavailable
  → SAFE MODE, no new trades, positions managed
- exchange unavailable
  → SAFE MODE, no new trades, positions managed
- internal logical inconsistency / impossible state
  → SAFE MODE + diagnostics
- restart reconciliation not completed
  → SAFE MODE until reconciliation success
- reconciliation failed
  → periodic retry while SAFE MODE remains active

Ранние боевые запуски REAL рассматриваются как эксплуатационный полигон для проверки
устойчивости исполнения (rollback / kill-switch / SAFE MODE), а не как целевой режим заработка.

---

### Operator Behaviour Matrix

Strategy lifecycle and conflict rules are canonically defined
in `STRATEGY_CATALOG.md`.

This matrix records behavioural scenarios and stage mapping,
but does not override the strategy catalog.

Scenario → Behaviour → Stage
SIM startup → SIM запускается автоматически → 0.0+
REAL startup → REAL не активируется автоматически → 0.7+
START pressed → разрешает новые REAL сделки → >=0.9
STOP pressed → запрещает новые сделки → >=0.9
STOP with open positions → позиции продолжают сопровождение → >=0.9
Manual close → позиция закрывается оператором → >=0.9
Manual close consequence → стратегия временно блокируется → >=0.9
Strategy disabled → новые сделки запрещены → >=0.9
Manage-only mode → стратегия сопровождает позицию → >=0.9
Signal generation → стратегия генерирует сигнал → 0.7+
SIM signal usage → REAL может использовать сигнал SIM → >=0.9
Signal rejection → стратегия может отклонить сигнал → >=0.9
Position ownership → позиция принадлежит стратегии → >=0.9
Ownership protection → другая стратегия не управляет позицией → >=0.9
Position release → после закрытия инструмент свободен → >=0.9
Multiple strategies per instrument → запрещено → >1.0
Strategy conflict → signal quality / priority / risk → >=1.0
Strategy auto-selection → система может включать стратегии → >1.0
Manual strategy block → оператор может блокировать стратегию → >=0.9
Position reversal → сначала закрыть позицию → >=0.9
Partial close → допускается частичное закрытие → >=0.9
One position per instrument → ограничение → >=0.9
Risk gate → каждая сделка проходит risk / policy → 0.7+
Max positions → лимит позиций → >=0.9
Daily loss limit → новые сделки запрещаются → >=0.9
Portfolio risk → учитывается суммарный риск → >=0.9
Deposit insufficient → позиция уменьшается → >=0.9
Deposit insufficient hard → сделка отклоняется → >=0.9
Capital release → депозит освобождается → >=0.9
Deposit allocation automatic → распределение капитала → >1.0
Deposit reserve → часть депозита резервируется → >1.0
Position scaling → размер зависит от депозита → >1.0
Strategy competition for capital → распределение по сигналу → >1.0
Learning engine → обучение системы → >1.0.0
Adaptive capital allocation → адаптивное распределение → >1.0.0
Strategy parameter tuning → автонастройка стратегий → >1.0.0
Portfolio optimisation → оптимизация портфеля → >1.0.0
Explain engine → система объясняет решения → 0.8+
Explain levels → UI показывает уровни explain → 0.8+
Explain storage → полный explain сохраняется → 0.8+
Notifications → события отправляются в UI → 0.8+
External notifications → Telegram → 0.8+
UI session restore → UI восстанавливает состояние → 0.8+
Pending changes → настройки применяются через Apply → 0.8+
System restart → бот восстанавливает позиции → >=0.9
Restart reconciliation → позиции связываются со стратегиями → >=0.9
Orphan detection → позиции без стратегии помечаются → >=0.9

## Strategy Instance Runtime Foundation (v1.0.28)

Начиная с v1.0.28, для REAL допускается архитектурно выделенный
stateful strategy foundation в слое `real/`, если он:

- остаётся fail-closed;
- не даёт UI прямых execution/network полномочий;
- не нарушает слойность;
- не превращает recovery в эвристику без явной диагностики.

Обязательные правила foundation:

- стратегия может иметь **instance-level identity** (`strategy_id`, `instance_id`);
- ownership/recovery должны опираться прежде всего на **exchange-first evidence**;
- локальный state допустим только как вспомогательный слой, а не как источник истины поверх биржи;
- `clientOrderId` должен поддерживать канонический префикс:
  `mb:{strategy_id}:{instance_id}:{leg_id}:{order_role}:{seq}`;
- recovery/readback API адаптера может читать:
  - открытые ордера,
  - детальную информацию по ордеру,
  - историю ордеров,
  - историю сделок,
  - баланс по конкретному активу;
- при неполной или противоречивой картине стратегия обязана уходить
  в safe review / restore path, а не «догадываться» молча.

Этот foundation сам по себе не означает unattended multi-strategy trading.
В рамках 1.0.x он является технической базой для одной product-grade REAL-стратегии
при сохранении bounded/fail-closed discipline.

## Rocket + 2 Anchors Stateful Handler (v1.0.29)

Начиная с v1.0.29, `rocket_2_anchors` обязан жить не только как intent producer,
но и как отдельный strategy-specific handler поверх общего REAL foundation.

Правила v1.0.29:

- handler обязан работать с `instance_id` и persisted instance-state;
- handler обязан пробрасывать в intent:
  - `instance_id`,
  - `origin_state`,
  - `target_state`,
  - `symbols`,
  - `target_weights`,
  - `client_order_id_prefix`;
- недопустимые FSM-переходы должны fail-closed блокироваться до execution path;
- `real/intent_runner.py` больше не должен жёстко полагаться на прямой strategy-specific producer,
  а должен вызывать handler через strategy registry;
- legacy producer-wrapper допустим только как thin compatibility layer для старых тестов и вызовов.

Это не завершает recovery/replace/restore execution logic целиком,
но фиксирует обязательный stateful orchestration layer для первой REAL-стратегии
в линии 1.0.x.

## Recovery Metadata Visibility (v1.0.31)

Начиная с v1.0.31 persisted `StrategyInstanceState` может дополнительно нести
read-only recovery metadata (`reconcile_status`, `safe_to_resume`,
`owned_confidence`, `external_mutation_detected`, `recommended_action`, `details`).

Правила v1.0.31:

- recovery metadata в instance state является **диагностическим persisted context**,
  а не заменой exchange-first reconcile;
- `rocket_2_anchors` handler может seed-ить recovery metadata в `PENDING`
  до полноценного reconcile path;
- snapshot/status может публиковать:
  - `real_strategy_instances`
  - `real_strategy_recovery`
  как read-only operator surfaces;
- эти surfaces не дают UI authority и не разрешают execution сами по себе.

Полноценный exchange-backed recovery остаётся следующим шагом,
но persisted recovery visibility уже обязана быть наблюдаема оператору.

## Reconcile Engine v1 (v1.0.32)

Начиная с v1.0.32 generic REAL kernel получает первый persisted reconcile primitive:

- `reconcile_instance(...)` остаётся чистой exchange-first классификацией instance state;
- `build_recovery_view(...)` преобразует результат reconcile в persisted `StrategyRecoveryView`;
- `reconcile_and_persist_instance(...)` сохраняет updated recovery block обратно в `StrategyInstanceState`.

Правила v1.0.32:

- reconcile по-прежнему **не выполняет corrective trading actions**;
- reconcile использует exchange snapshot как источник факта, а local state — как источник смысла;
- recovery metadata после reconcile может переходить из `PENDING` в:
  - `OK`
  - `PARTIAL`
  - `DIVERGED`
  - `EXTERNAL_MUTATION`
  - `UNSAFE`
- `safe_to_resume=true` допускается только для `OK`;
- snapshot/UI surfaces продолжают оставаться read-only и лишь отображают persisted reconcile outcome.

Таким образом v1.0.32 фиксирует именно **detect + classify + persist**,
но ещё не вводит automatic restore / replace / controlled-close execution.

## Persisted Reconcile Barrier (v1.0.33)

Начиная с v1.0.33 execution path может использовать persisted reconcile truth
как fail-closed barrier перед фактическим submit/accept path.

Правила v1.0.33:

- barrier применяется только там, где стратегия уже продолжает/сопровождает
  существующий instance lifecycle (`MANAGE`, `RESTORE`, `REPLACE`, `CLOSE`,
  `CONTROLLED_CLOSE`);
- для первичного `OPEN` path barrier не мешает initial entry flow;
- если persisted `recovery.safe_to_resume != true` или
  `recovery.reconcile_status != OK`, execution блокируется с
  `REAL_RECONCILE_REQUIRED`;
- execution-request telemetry обязана публиковать:
  - `reconcile_gate_ok`
  - `reconcile_gate_source`
  - `reconcile_gate_details`
- UI и snapshot остаются strictly read-only; v1.0.33 не добавляет
  corrective trading actions и не подменяет exchange-first recovery
  локальным guesswork.

Таким образом v1.0.33 связывает reconcile truth с execution discipline:
system больше не просто наблюдает recovery outcome, а использует его
как fail-closed gate для strategy instance continuation path.

## Persisted Ownership Barrier (v1.0.34)

Начиная с v1.0.34 generic REAL kernel получает первый ownership guardrail
для strategy instance continuation path.

Правила v1.0.34:

- persisted `StrategyInstanceState` может дополнительно нести `ownership` block:
  - `owner_type`
  - `owner_strategy_id`
  - `owner_instance_id`
  - `ownership_status`
  - `takeover_required`
  - `details`
- continuation lifecycle (`MANAGE`, `RESTORE`, `REPLACE`, `CLOSE`,
  `CONTROLLED_CLOSE`) теперь обязан пройти ownership barrier перед execution;
- execution допускается только если persisted ownership подтверждает:
  - `owner_type=STRATEGY`
  - `owner_strategy_id == intent.strategy_id`
  - `owner_instance_id == instance_id`
  - `takeover_required != true`
  либо если задан explicit `ownership_takeover=true`;
- при ownership mismatch execution блокируется с
  `REAL_OWNERSHIP_REQUIRED`;
- snapshot/UI могут публиковать read-only ownership visibility:
  - `real_strategy_ownership`
- UI остаётся strictly read-only; v1.0.34 не добавляет corrective trading actions
  и не подменяет ownership/operator decisions скрытой автомагией.

Таким образом v1.0.34 фиксирует первый ownership invariant:
system теперь не только знает reconcile truth, но и требует, чтобы
strategy instance был явным владельцем continuation execution path.

## Protective-Order Linkage v1 (v1.0.35)

Начиная с v1.0.35 generic REAL kernel получает первый persisted protective-order linkage layer.

Правила v1.0.35:

- persisted `StrategyInstanceState` может дополнительно нести `protective_orders[]`;
- каждая protective link обязана содержать:
  - `parent_leg_id`
  - `symbol`
  - `protective_role` (`STOP` / `TP`)
  - `client_order_id`
  - `status`
  - `parent_client_order_id`
- `rocket_2_anchors` handler может seed-ить protective linkage для каждой ноги
  как planned protective topology;
- exchange-backed reconcile теперь обязан отдельно диагностировать
  case `PROTECTIVE_MISSING`, если стратегия находится в active lifecycle,
  позиция присутствует, а active protective orders не обнаружены;
- при `PROTECTIVE_MISSING`:
  - `safe_to_resume = false`
  - `recommended_action = RESTORE_PROTECTION`
- snapshot/UI могут публиковать read-only protective visibility:
  - `real_strategy_protection`
- UI остаётся strictly read-only; v1.0.35 не добавляет automatic stop/tp placement,
  corrective trading actions или скрытую protective automation.

Таким образом v1.0.35 фиксирует первый fail-closed protective invariant:
position presence без active protection больше не считается silently acceptable.

## Archive / Allocator / Final Base Acceptance v1 (v1.0.42)

Начиная с v1.0.42 базовый REAL engine получает два инфраструктурных инварианта:
- active/archive split для persisted strategy state
- allocator hardening против double-spend и reservation drift

Правила v1.0.42:

- persisted state делится на:
  - `real_strategy_state` — active
  - `real_strategy_state_archive` — archived terminal instances
- terminal states (`CLOSED`, `ERROR_HALT`) должны автоматически уходить в archive storage;
- active state lookup не должен возвращать archived instances;
- archived lookup выполняется только через explicit archive API;
- allocator reservation для одного `instance_id` должна быть upsert-операцией, а не additive double-count;
- allocator обязан отклонять reuse одного `instance_id` для другой стратегии с reason code:
  - `RESERVE_INSTANCE_STRATEGY_MISMATCH`
- available capital не должен становиться отрицательным;
- v1.0.42 фиксирует final base acceptance базового REAL engine scope:
  - active state truth
  - archive history truth
  - reservation discipline
  - no silent double-spend path

Таким образом v1.0.42 фиксирует storage/capital invariant:
terminal lifecycle history отделена от active execution truth,
а allocator не допускает скрытого повторного резервирования одного и того же instance.

## Recovery / Protective / Offline Hardening v1 (v1.0.41)

Начиная с v1.0.41 recovery/protective layer становится более fail-closed
и explicitly observable для offline / stale / timeout сценариев.

Вводятся policy / reason codes:
- `ENTRY_TIMEOUT`
- `RECOVERY_TIMEOUT`
- `RECONCILE_DATA_TOO_OLD`

Правила v1.0.41:

- stale exchange snapshot больше не считается silently usable для reconcile;
- `reconcile_instance(...)` обязан surfaced `RECONCILE_DATA_TOO_OLD`,
  если exchange snapshot устарел;
- strategy instance в `ENTERING` без активов и без подтверждённого прогресса
  за пределами timeout должен surfaced `ENTRY_TIMEOUT`;
- strategy instance в `RESTORE_PENDING` / `REPLACE_PENDING` /
  `CONTROLLED_CLOSE` за пределами timeout должен surfaced `RECOVERY_TIMEOUT`;
- если tracked STOP/TP оказался `FILLED` в `all_orders` / `trades`
  при offline/restart reconcile, recovery обязан surfaced
  `PROTECTIVE_TRIGGERED_OFFLINE` и не помечать instance как safe-to-resume;
- `real_strategy_recovery` и `real_strategy_protection` публикуют
  read-only hardening fields:
  - `snapshot_freshness_status`
  - `snapshot_age_sec`
  - `state_age_sec`
  - `offline_protective_fill_detected`
  - `triggered_protective_order_ids_count`
- UI остаётся strictly read-only.

Таким образом v1.0.41 фиксирует hardening invariant:
offline protective / stale / timeout scenarios должны быть first-class surfaced
в recovery truth и не могут silently проходить как normal resume case.

## Operator / Snapshot / UI Completion v1 (v1.0.40)

Начиная с v1.0.40 snapshot/UI закрывают недостающий operator-facing read-only слой
для REAL strategy engine.

Вводятся surfaces:

- `real_strategy_operator_mode`
- `real_strategy_triple`
- `real_orphan_positions`
- `real_strategy_manual_assets`
- `real_strategy_ambiguous_ownership`
- `portfolio_ownership_summary`

Правила v1.0.40:

- `real_strategy_triple` показывает strategy-level triple shape
  (`rocket`, `anchor_a`, `anchor_b`, target weights, allocated qty,
  protective counts, safe_to_resume) без UI authority;
- `real_orphan_positions` показывает non-owned account balances,
  которые persisted strategy state не смог классифицировать как strategy-owned;
- `real_strategy_manual_assets` показывает manual/unclaimed balances как
  operator-facing ownership warning;
- `real_strategy_ambiguous_ownership` показывает balances, на которые
  претендует более одного strategy instance;
- `portfolio_ownership_summary` показывает:
  - total equity
  - free capital
  - reserved capital
  - capital by strategy
  - strategy-owned / manual / orphan / ambiguous / service / dust counts;
- `real_strategy_operator_mode` показывает read-only visibility для
  `OBSERVE_ONLY` / `MANAGE_ONLY` / `AUTOTRADE`;
- `real_strategy_operator_summary` может дополнительно публиковать
  `strategy_requires_attention`, `included_in_operator_attention`,
  `attention_source_scope` как alignment-bridge между strategy-level triage
  и operator attention model;
- UI остаётся strictly read-only и не получает execution authority.

Таким образом v1.0.40 фиксирует operator-visibility invariant:
operator должен видеть не только strategy instance/recovery details,
но и account-level ownership / orphan / reserved-capital truth без ручной агрегации.

## Rocket+2Anchors Full Decomposition v1 (v1.0.39)

Начиная с v1.0.39 strategy-specific слой `rocket_2_anchors` больше не держит
sizing / recovery / events helper-логику внутри одного handler-файла.

Вводятся отдельные strategy-specific модули:

- `real/strategies/rocket2_anchor_sizing.py`
- `real/strategies/rocket2_anchor_recovery.py`
- `real/strategies/rocket2_anchor_events.py`

Правила v1.0.39:

- strategy-specific symbol normalization / owned-assets derivation /
  default target-weight mapping живут в `rocket2_anchor_sizing.py`;
- strategy-specific instance resolution / deterministic instance-id seed /
  seed recovery view / default protective linkage живут в
  `rocket2_anchor_recovery.py`;
- strategy-specific explain/event helper-логика живёт в
  `rocket2_anchor_events.py`;
- `real/strategies/rocket2_anchor_handler.py` остаётся orchestration-only
  поверх foundation v1 и strategy-specific modules;
- совместимый import path `real/strategies/rocket_2_anchors_strategy.py`
  сохраняется и остаётся thin wrapper без новой execution authority.

Таким образом v1.0.39 фиксирует decomposition invariant:
generic foundation и strategy-specific logic должны быть разделены
архитектурно, а не смешаны в одном handler glue-layer.

## Generic REAL Foundation v1 (v1.0.38)

Начиная с v1.0.38 generic REAL kernel получает недостающий foundation-layer
как набор отдельных архитектурно цельных модулей:

- `real/strategy_sizing.py`
- `real/strategy_order_planner.py`
- `real/strategy_protection.py`
- `real/strategy_events.py`
- `real/strategy_locks.py`
- `real/strategy_allocator.py`
- `real/strategy_state_migrations.py`

Правила v1.0.38:

- sizing / order planning выносятся в generic layer, а не остаются скрытыми
  внутри strategy-specific handler logic;
- `RealIntent` получает first-class correlation fields:
  - `instance_id`
  - `leg_id`
  - `order_role`
  - `restart_reconcile`
  - `origin_state`
- persisted strategy state проходит explicit migration / compatibility gate
  перед загрузкой;
- allocator foundation резервирует капитал на уровне strategy instance
  и может fail-closed вернуть `RESERVE_EXHAUSTED`;
- locking foundation вводит instance-level lock primitive как base-layer,
  не разрешая считать параллельные recovery/entry path “неявно безопасными”;
- protection foundation остаётся fail-closed и не даёт continuation path
  silently идти дальше без recovery/protection readiness.

Таким образом v1.0.38 фиксирует foundation invariant:
generic REAL strategy capabilities должны жить в отдельных reusable modules,
а не оставаться размазанными по handler/runtime glue-коду.

## REAL Strategy Operator Summary Surface v1 (v1.0.37)

Начиная с v1.0.37 snapshot/UI могут публиковать отдельный aggregated read-only surface
`real_strategy_operator_summary`.

Правила v1.0.37:

- summary surface строится только из уже существующих:
  - `real_strategy_instances`
  - `real_strategy_ownership`
  - `real_strategy_protection`
  - `real_strategy_recovery`
- surface может агрегировать:
  - `instances_count`
  - `attention_count`
  - `safe_to_resume_count`
  - `protection_alerts_count`
  - `recovery_alerts_count`
  - `recommended_operator_action`
- summary surface не подменяет detail-level truth и не отменяет необходимость underlying panels;
- ownership / protection / recovery attention не должны теряться при агрегации;
- UI остаётся strictly read-only; v1.0.37 не добавляет execution authority,
  corrective trading actions, ownership takeover или hidden automation.

Таким образом v1.0.37 фиксирует первый operator-cohesion invariant:
operator должен видеть общий REAL strategy status одним summary block поверх
уже существующих detail surfaces.

## Strategy Intelligence Layer v1 (v1.0.43)

Начиная с v1.0.43 REAL execution stack получает отдельный
read-only intelligence layer поверх archive/base foundation:

- `real/strategy_outcomes.py` фиксирует persisted outcomes per instance
  (`pnl_quote`, `duration_sec`, `success`, `exit_reason`);
- `real/strategy_scoring.py` агрегирует outcome history в deterministic metrics
  (`win_rate`, `avg_pnl`, `max_drawdown`, `risk_adjusted_return`);
- `real/strategy_ranking.py` строит deterministic ranking без hidden tie-breaks;
- `real/strategy_selection.py` публикует bounded selection recommendations
  с учётом top-N и лимита активных стратегий.

Правила v1.0.43:

- `snapshot.status.strategy_intelligence` публикуется только как read-only surface;
- ranking / `selection_decisions` остаются operator-visible diagnostics,
  а не silent execution triggers;
- patch не меняет allocator reservations, recovery semantics или executor path;
- ML / signal inference в v1.0.43 отсутствуют; intelligence layer остаётся
  deterministic foundation для следующих патчей.

Таким образом v1.0.43 фиксирует intelligence invariant:
система может сравнивать стратегии и публиковать selection truth,
не нарушая read-only / snapshot-only authority boundaries.

## ML / Signaling Foundation v1 (v1.0.45)

Начиная с v1.0.45 REAL stack получает отдельный deterministic
signaling foundation поверх `strategy_intelligence`:

- `real/strategy_features.py` извлекает explainable feature snapshot
  из `market_chart_surface`, `strategy_intelligence`, `monitoring_state`,
  `real_strategy_operator_mode`, `real_strategy_instances`;
- `real/strategy_regime.py` строит deterministic regime assessment
  (`TREND_UP`, `TREND_DOWN`, `RANGE`, `UNKNOWN`, `UNSAFE`);
- `real/strategy_signal_scoring.py` строит ranked signal candidates
  с `signal_confidence`, `signal_strength`, `recommended_action`;
- `real/strategy_signaling.py` публикует read-only
  `snapshot.status.strategy_signaling`.

Правила v1.0.45:

- `strategy_signaling` остаётся diagnostics-only surface;
- patch не пишет `real_strategy_signal` и не меняет executor path;
- patch не добавляет model weights, external inference или hidden ML authority;
- signal recommendations остаются operator-visible and explainable;
- fail-closed discipline сохраняется: `UNSAFE` / `UNKNOWN` regime не превращаются
  в silent strategy execution trigger.

Таким образом v1.0.45 фиксирует signaling invariant:
система может публиковать explainable strategy signaling truth,
не расширяя runtime mutation или execution authority.

## Latency / Final Acceptance v1 (v1.0.46)

Начиная с v1.0.46 REAL stack получает отдельный final-acceptance surface:

- `core/health/real_final_acceptance.py` агрегирует:
  - `real_operator_gate`
  - `real_risk_execution_gate`
  - `real_operator_workflow`
  - `real_execution_attempt`
  - `real_strategy_operator_mode`
  - `strategy_signaling`
  - `performance_contracts`
  - `market_latency_summary`
- `snapshot.status.real_final_acceptance` публикует:
  - bounded-autonomy readiness
  - latency decision
  - overload protection status
  - serial batching mode
  - explicit cancel/replace mode
  - operator-facing recommended action

Правила v1.0.46:

- surface остаётся diagnostics-only;
- patch не добавляет hidden batching executor и не делает parallel execution;
- patch не добавляет implicit cancel/replace authority вне уже существующего lifecycle;
- final acceptance не подменяет operator gate / risk gate / execution token;
- bounded autonomous REAL trading считается readiness-complete только при явном `real_final_acceptance.status=READY`.

Таким образом v1.0.46 фиксирует final-acceptance invariant:
готовность к autonomous REAL trading должна быть explainable,
latency-aware и bounded, а не неявной.

## Связь с Roadmap

- До версии **0.6.x** REAL отсутствует
- В **0.6.x** появляется skeleton REAL
- В **0.7.x** допускается одна стратегия
- В **1.0.0** REAL считается продуктовым
Рекомендуется начинать боевые контуры с менее рискованных режимов исполнения
(например, спотовый рынок) и расширяться к более сложным инструментам по мере стабилизации
наблюдаемости.

---

## Изменение REAL Execution

Любые изменения REAL:
- не могут ослаблять SAFE
- не могут расширять полномочия
- не могут нарушать INVARIANTS.md

Существенные изменения:
- требуют Governance Decision
- должны быть отражены здесь

---

## Итог

REAL Execution существует для того, чтобы:
- исполнение было под контролем
- риски были ограничены
- человек сохранял приоритет
- ошибки не приводили к катастрофам

**REAL является исполнительным слоем системы.**

---

## Appendix A — Gate Evidence Contract (Legacy)

Для принятия решения об исполнении REAL допускаются
**только следующие источники evidence**:

- Policy evaluation result
- Risk limits status
- Data freshness (staleness check)
- Strategy capability declaration
- Manual confirmation (если требуется)
- SAFE MODE status

Запрещено использовать:
- UI-состояние как evidence
- эвристики без фиксации
- “молчаливые” сигналы

Этот список является **исчерпывающим**.

---

## Appendix B — Command Surface (Legacy)

Командный протокол REAL включает следующие действия:

- REQUEST_EXECUTION
- CONFIRM_EXECUTION
- CANCEL_EXECUTION
- ABORT_ALL (Kill-Switch)

Каждая команда обязана иметь:
- command_id
- ts_utc
- reason_code
- инициатора (human / system)
- результат (allowed / denied)

Отсутствие любого поля считается ошибкой контракта.
