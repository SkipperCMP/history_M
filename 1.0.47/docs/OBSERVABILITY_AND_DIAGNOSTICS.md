# MontrixBot — Observability & Diagnostics

## Статус документа
- Статус: CANONICAL
- Область: наблюдаемость, диагностика, аудит
- Тип: нормативный
- Уровень: изменяемый только через Governance Decision

---

## Назначение документа

Этот документ определяет **как система наблюдается, диагностируется и проверяется**.

Observability & Diagnostics отвечают за:
- прозрачность поведения системы
- обнаружение деградаций и ошибок
- воспроизводимость инцидентов
- аудит действий и решений
- подтверждение корректности работы

Документ **не описывает**:
- архитектуру (см. ARCHITECTURE.md)
- инварианты (см. INVARIANTS.md)
- продуктовую эволюцию (см. PRODUCT_ROADMAP.md)
- UI-поведение (см. UI_CONTRACT.md)

---

## Базовый принцип наблюдаемости

> **Если поведение нельзя увидеть, зафиксировать и воспроизвести —  
> считается, что система работает некорректно.**

Наблюдаемость важнее удобства и производительности.

---

## Уровни наблюдаемости

### 1. Состояние системы

Система обязана предоставлять:
- текущее состояние (snapshot)
- активные режимы (SAFE, degraded)
- ключевые параметры исполнения

Состояние:
- читаемо
- однозначно
- доступно без UI

---

### 2. Решения и причины

Каждое решение системы:
- имеет reason code
- имеет контекст
- может быть объяснено постфактум

Для Policy-слоя reason code должен быть **только из зарегистрированного реестра** (ReasonCode Registry v1).
Реестр должен быть доступен для диагностики через `snapshot.status` (read-only), чтобы UI мог отображать
человекочитаемое описание причин без импорта policy-слоя в UI/core.

Execution-facing правило:

- для исполнения достаточно primary blocking reason
- для observability должен сохраняться весь известный набор причин отказа

Отсутствие причины —
диагностическая ошибка.

Opportunity arbitration diagnostics

Система должна сохранять explain для выбора сделки.

Explain может содержать:

- opportunity_score
- signal_strength
- expected_risk
- confluence_score
- arbitration_reason

---

### 3. Действия и отказы

Фиксируются:
- выполненные действия
- запрещённые действия
- отказы и блокировки
- судьба recommendation signals
- причины неисполненных торговых возможностей

Отказы **так же важны**, как и действия.

Минимально наблюдаемые outcomes для recommendation signals:

- accepted
- rejected
- expired
- ignored_for_entry
- used_for_management

---

## Логирование

### Принципы логирования

Логи:
- структурированы
- кратки
- не двусмысленны

Запрещено:
- “красивые” логи без смысла
- логирование без reason codes
- сокрытие ошибок

---

### Уровни логов

Минимально поддерживаются:
- INFO — факт события
- WARN — деградация или риск
- ERROR — нарушение или отказ

---

## Диагностика

### Snapshot incompatibility (v0.4.13)

Если `runtime/status.json` содержит `schema_version`, который **выше** поддерживаемого (future schema),
это считается **INCOMPATIBLE** и должно быть видно в explain/health:

- `snapshot_artifact_status = INCOMPATIBLE`
- `snapshot_reject_reason = FUTURE_SCHEMA`
- `snapshot_observed_schema_version`
- `snapshot_supported_schema_version`

Важно: запрещён “тихий” деградирующий путь без указания причины.

### State incompatibility (v0.9.1)

Если `runtime/state.json` содержит `schema_version`, который **выше** поддерживаемого (future schema),
или если для состояния отсутствует допустимый путь миграции,
это считается **INCOMPATIBLE** и должно быть видно в `snapshot.status` / explain / health:

- `state_artifact_status = INCOMPATIBLE`
- `state_reject_reason = FUTURE_SCHEMA | INCOMPATIBLE`
- `state_observed_schema_version`
- `state_supported_schema_version`

Если `state.json` несовместим, система не должна тихо трактовать это как обычный `CORRUPT`.
При отсутствии `snapshot` и отсутствии replay fallback это должно подниматься как `STATE_INCOMPATIBLE`.

### Invariant Validation Surface (v0.9.2)

Diagnostics-only (read-only; snapshot-only):
- в `snapshot.status` добавляется derived поле:
  - `invariant_validation`
- UI/explain используют только `snapshot.status.invariant_validation`.

Минимальный контракт:
- `version`
- `status: OK | ATTENTION | BLOCKED`
- `summary`
- `primary_reason_code`
- `recommended_operator_action`
- `issue_count`
- `violations[]`
- `invariants_checked[]`

Минимальный набор детерминированных проверок для hardening:
- `SNAPSHOT_INCOMPATIBLE_REQUIRES_REASON`
- `STATE_INCOMPATIBLE_REQUIRES_REASON`
- `LAST_EVENT_REQUIRES_REASON_CODE`
- `NOTIFICATION_REQUIRES_CODE`
- `ACTIVITY_ITEM_REQUIRES_REASON_CODE`

Примеры нарушений, которые должны surfaced явно, без silent degradation:
- `SNAPSHOT_INCOMPATIBLE_WITHOUT_REASON`
- `STATE_INCOMPATIBLE_WITHOUT_REASON`
- `LAST_EVENT_WITHOUT_REASON_CODE`
- `NOTIFICATION_WITHOUT_CODE`
- `ACTIVITY_ITEM_WITHOUT_REASON_CODE`

Принципы:
- surface строится только из уже существующих `snapshot/status`, `notification_history`, `activity_feed_surface` и `last_event`;
- не меняет execution / replay / incident path;
- не пишет в runtime artifacts;
- служит только для read-only hardening / invariant diagnostics;
- нарушения инвариантов должны быть видимы оператору и не могут скрываться как “обычный degraded without reason”.

### REAL Risk Execution Gate Surface (v0.9.3)

Diagnostics-only (read-only; snapshot-only):
- в `snapshot.status` добавляется derived поле:
  - `real_risk_execution_gate`

Минимальный контракт:
- `version`
- `schema_version`
- `status: READY | BLOCKED`
- `ready`
- `summary`
- `risk_reason_code`
- `operator_gate_ready`
- `blockers[]`
- `actions[]`

Правила:
- gate использует уже существующие `real_operator_gate`, `risk_precheck`, `risk_precheck_validation`;
- если operator gate не готов — должен появляться blocker `OPERATOR_GATE_NOT_READY`;
- если `risk_precheck_validation.ok != true` — должен появляться blocker `RISK_PRECHECK_CONTRACT_INVALID`;
- если есть `risk_precheck.violations[]`, их `reason_code` должны surfaced как blockers без silent collapsing;
- `StatusService` должен поднимать эти blockers в notifications как `REAL_RISK_GATE_*`.

Принципы:
- surface не пишет в runtime artifacts;
- surface не делает network calls;
- surface служит для operator-facing explain / hardening;
- executor обязан иметь явный deny-path для unknown / non-OK risk reason codes.

### SAFE MODE & Degradation Signals (v0.5.1)

SAFE MODE и деградации должны быть видимы в `snapshot.status` (read-only) и пригодны для explain/health.

Минимальный контракт полей:
- `safe_mode: bool`
- `safe_mode_status: NORMAL | DEGRADED`
- `safe_mode_reasons: list[str]`
- `primary_reason_code: str`
- `safe_mode_v2` (v0.6.23; diagnostics-only scaffold):
  - `version: 2`
  - `status: NORMAL | DEGRADED`
  - `signals: list[{ code, count, severity, priority }]`
  - `primary_reason: str | None`
  - `primary_reason_code: str`
  - `reason_priority_version: int`
  - `reason_priority_inventory: list[str]`
  - `enforcement_preview` (preview-only; не влияет на поведение)

Принцип:
- любое состояние, отличное от “полностью OK”, должно иметь явные причины деградации;
- причины должны быть детерминированными и не зависеть от UI.

### Risk Limits Contract & Reason Registry (v0.5.2)

Risk limits на стадии 0.5.x — это **контракт + диагностика**, без исполнения.

UI и оператор должны видеть в `snapshot.status` (read-only):
- `risk_limits_contract` (версия и список лимитов/порогов)
- `risk_reason_registry` (версия и mapping `code -> description`)

Инвариант наблюдаемости:
- любые risk reason codes, которые появятся в дальнейшем (в REAL), обязаны быть зарегистрированы заранее,
  иначе это считается диагностической ошибкой.

### Data Staleness / Feed Latency Diagnostics (v0.5.3)

Contract-only (без исполнения):
- `data_staleness_sec` и `feed_latency_ms` вычисляются детерминированно из replay window.
- v0.6.6: добавлены market-based метрики по последнему `SIM_TICK.payload.ts_tick_utc`:
  - `market_last_tick_ts_utc`, `market_data_staleness_sec`, `market_feed_latency_ms`
  - risk_precheck предпочитает market-based измерения для лимитов staleness/latency (fallback на replay-based).
- v0.6.7: добавлен агрегат `market_latency_summary` (explain-only) в `snapshot.status`:
  - `decision: OK|WARN|HARD`, `reason_code`, `measured.source` (market|replay_fallback|none)
  - `violations[]` согласованы с `risk_precheck.violations` (без enforcement).
- v0.6.9: `market_latency_summary.threshold` уточнён (explain-only):
  - `hard` = дефолтные пороги из `RISK_LIMITS_CONTRACT_V1`, `warn` = `null` (не задан контрактом)
  - добавлен `threshold_source` для explain/traceability.
- v0.6.10: добавлен `market_latency_summary.violations_echo`:
  - точная копия `risk_precheck.violations` (без трансформаций), для explain/replay стабильности.
- v0.6.11: добавлены режимы исполнения в `snapshot.status` (diagnostics-only):
  - `runtime_mode: SIM|REAL`, `execution_mode: PANIC|SAFE|ARMED|DISARMED|READ_ONLY`, `system_boot_mode`, `mode_source`
  - UI Health panel отображает режимы (read-only).
- v0.6.12: добавлен `mode_consistency` (diagnostics-only, без enforcement):
  - `decision: OK|WARN`, `reasons[]` (коды несостыковок env/режимов)
  - UI Health panel отображает `mode_consistency`.
- v0.6.14: улучшен вывод `mode_consistency` (diagnostics-only):
  - UI Health panel показывает `top_detail` (trim) для первой причины
  - тестом закреплена причина `MODE_PANIC_STOP_ACTIVE` при `MB_PANIC_STOP=1`.
- v0.6.15: стабилизирован порядок `mode_consistency.reasons[]` (diagnostics-only):
  - причины сортируются по приоритету, чтобы “top reason” в UI был детерминированным
  - тестом закреплено: при нескольких причинах первым идёт `MODE_PANIC_STOP_ACTIVE`.
- v0.6.16: расширен `mode_consistency` (diagnostics-only):
  - добавлены `reason_priority_version`, `top_priority`, `top_priority_source`
  - UI Health panel показывает `prio` для top reason.
- v0.6.17: нормализован schema `mode_consistency.reasons[]` (diagnostics-only):
  - `code` гарантированно непустая строка, `detail` строка (не `None`)
  - фильтрация не-dict/пустых причин, сохранение сортировки по приоритету.
- v0.6.18: расширен `mode_consistency` (diagnostics-only):
  - добавлены `reason_priority_inventory_version`, `reason_priority_inventory` (инвентарь кодов/приоритетов, отсортирован)
- v0.6.19: добавлен `mode_consistency.top_reason` (diagnostics-only):
  - явный объект `{code, detail, priority}` (или `null` при OK) для стабильного UI/downstream.
- v0.6.20: добавлен `gap_diagnostics` (diagnostics-only; scaffold):
  - стабильная schema для будущей корректной обработки гэпов TP/SL (без enforcement)
  - UI Health panel отображает `gap_diag`.
- `risk_precheck` (dry-run) формирует `violations[]` с `reason_code` из risk reason registry.

Связь с SAFE MODE:
- наличие `risk_precheck.violations` является degradation signal и должно отражаться в `safe_mode_reasons`.
Валидация контракта (v0.5.8; diagnostics-only):
- `risk_precheck_validation: { version, ok, issues[] }`
- `issues[]` — список кратких диагностических ошибок контракта (`path`, `code`, `message`), детерминированно сформированный.

Связь с SAFE MODE (v0.5.9):
- если `risk_precheck_validation.ok == false`, это degradation signal и добавляется причина
  `RISK_PRECHECK_CONTRACT_INVALID` в `safe_mode_reasons` (diagnostics-only; не enforcement).
Агрегаты (v0.5.4):
- `risk_precheck_violation_count` — обязателен, детерминированен, равен `len(risk_precheck.violations)`.
- `safe_mode_reason_counts` — mapping `reason_code -> count` для degradation signals (сырые сигналы до дедупликации).

Severity/Primary (v0.5.5):
- `risk_precheck_severity: OK|WARN|HARD` — компактная оценка тяжести precheck (contract-only).
- `safe_mode_primary_reason` — детерминированная “главная причина” SAFE MODE для UI/ops.

Приоритет `safe_mode_primary_reason` фиксирован (v0.5.9):
1) `SNAPSHOT_INCOMPATIBLE`
2) `SNAPSHOT_CORRUPT`
3) `STATE_CORRUPT`
4) `STATE_INCOMPATIBLE`
5) `RISK_DATA_STALE`
6) `RISK_PRECHECK_CONTRACT_INVALID`
7) `RISK_FEED_LATENCY_HIGH`

### Live Consistency Checker (v0.5.12)

Diagnostics-only (без enforcement):
- В `snapshot.status` добавляется поле:
  - `live_consistency_check: { version, ok, issues[] }`
- При каждом build_snapshot фиксируется событие в `events.jsonl`:
  - `type = CONSISTENCY_CHECK`
  - `source = CORE`
  - `correlation_id = CID_CONSISTENCY_CHECK`
  - `reason_code = CONSISTENCY_OK | CONSISTENCY_VIOLATION`
  - payload v1: `{ ok, issues_count, ts_snapshot_utc }`
  
### Incident / Replay Readiness Surface

Diagnostics-only (read-only; snapshot-only):
- В `snapshot.status` добавляется derived поле:
  - `incident_replay_readiness`
- Источник derivation:
  - runtime artifact store (`replays/*.meta.json`, `replays/*.events.jsonl`,
    `replays/*.decision_trace.jsonl`, `replays/compare_*.json`,
    `replays/incidents/incident_*.json`)
- Минимальный контракт:
  - `version`
  - `status: EMPTY | PARTIAL | READY | UNAVAILABLE`
  - `summary`
  - `replays_dir_exists`
  - `incidents_dir_exists`
  - `replay_meta_count`
  - `replay_events_count`
  - `decision_trace_count`
  - `compare_report_count`
  - `incident_count`
  - `latest_compare_report` (или `null`)
  - `latest_incident` (или `null`)

Принципы:
- surface носит исключительно операторско-диагностический характер;
- не влияет на policy / arming / execution;
- UI использует только `snapshot.status.incident_replay_readiness`;
- отсутствие artifact store не считается ошибкой исполнения и должно отображаться честно как `UNAVAILABLE` или `EMPTY`.

Принцип:
- проверка детерминированна для replay window;
- не зависит от UI и wall-clock;
- ошибки не скрываются, но не запускают автоматическое действие на стадии 0.5.x.

### Cold Start Diagnostics

При запуске система обязана:
- проверить целостность состояния
- проверить актуальность данных
- зафиксировать стартовые условия

Если проверки не пройдены —
система обязана деградировать.

### Cold Start Diagnostics Surface

Diagnostics-only (read-only; snapshot-only):
- в `snapshot.status` добавляется derived поле:
  - `cold_start_diagnostics`

Минимальный контракт:
- `version`
- `status: READY | DEGRADED | BLOCKED | UNKNOWN`
- `startup_path: SNAPSHOT | STATE_RESTORED | EVENT_REPLAY | SNAPSHOT_INCOMPATIBLE | UNKNOWN`
- `summary`
- `primary_reason_code`
- `snapshot_present`
- `state_present`
- `replay_used`
- `snapshot_artifact_status`
- `state_artifact_status`
- `blockers[]`

Принципы:
- surface детерминированно выводится из уже имеющегося состояния/reason_code;
- не пишет в runtime artifacts;
- не меняет execution path;
- служит только для операторской диагностики cold start / restore / replay fallback;
- UI использует только `snapshot.status.cold_start_diagnostics`.

### SAFE MODE Explain Surface

Diagnostics-only (read-only; snapshot-only):
- в `snapshot.status` добавляется derived поле:
  - `safe_mode_explain`

Минимальный контракт:
- `version`
- `status: NORMAL | DEGRADED`
- `summary`
- `primary_reason_code`
- `primary_reason_text`
- `recommended_operator_action`
- `reasons[]`:
  - `code`
  - `text`
  - `severity`
  - `count`
  - `priority`

Принципы:
- surface строится только из уже существующих `safe_mode_v2` и `policy_reason_registry`;
- не меняет SAFE MODE enforcement;
- не пишет в runtime artifacts;
- служит только для explain/diagnostics оператора;
- UI использует только `snapshot.status.safe_mode_explain`.

### Operator Status Overview Surface

Diagnostics-only (read-only; snapshot-only):
- в `snapshot.status` добавляется derived поле:
  - `operator_status_overview`

Минимальный контракт:
- `version`
- `status: READY | ATTENTION | DEGRADED | BLOCKED`
- `focus_area: NORMAL | SAFE_MODE | COLD_START | INCIDENT_REPLAY`
- `summary`
- `headline`
- `primary_reason_code`
- `recommended_operator_action`
- `active_blockers[]`
- `requires_operator_attention`
- `snapshot_freshness`

Принципы:
- surface строится только из уже существующих `safe_mode_explain`, `cold_start_diagnostics`,
  `incident_replay_readiness`, `real_operator_gate`, `snapshot_freshness`;
- не меняет execution / policy / SAFE MODE enforcement;
- не пишет в runtime artifacts;
- служит только для операторской визуализации текущего системного состояния;
- UI использует только `snapshot.status.operator_status_overview`.

### Replay Analysis Surface

Diagnostics-only (read-only; snapshot-only):
- в `snapshot.status` добавляется derived поле:
  - `replay_analysis`

Минимальный контракт:
- `version`
- `status: READY | ATTENTION | MISMATCH | UNAVAILABLE`
- `replay_used`
- `investigation_ready`
- `summary`
- `primary_reason_code`
- `recommended_operator_action`
- `latest_compare_status`
- `latest_incident_status`
- `latest_compare_diffs[]`

Принципы:
- surface строится только из уже существующих `incident_replay_readiness`,
  `cold_start_diagnostics`, `operator_status_overview`;
- не меняет execution / replay / incident path;
- не пишет в runtime artifacts;
- служит только для read-only анализа replay path и investigation readiness;
- UI использует только `snapshot.status.replay_analysis`.

### Incident Mode Surface

Diagnostics-only (read-only; snapshot-only):
- в `snapshot.status` добавляется derived поле:
  - `incident_mode`

Минимальный контракт:
- `version`
- `status: INACTIVE | ACTIVE`
- `active`
- `trigger`
- `summary`
- `primary_reason_code`
- `recommended_operator_action`
- `investigation_ready`
- `runtime_effect`

Принципы:
- surface строится только из уже существующих `replay_analysis` и `operator_status_overview`;
- не меняет execution / replay / incident path;
- не пишет в runtime artifacts;
- явно фиксирует `runtime_effect = NONE` и служит только для explain-first investigation UX;
- UI использует только `snapshot.status.incident_mode`.

### Incident Timeline Surface

Diagnostics-only (read-only; snapshot-only):
- в `snapshot.status` добавляется derived поле:
  - `incident_timeline`

Минимальный контракт:
- `version`
- `status: READY | ATTENTION | EMPTY`
- `summary`
- `primary_reason_code`
- `recommended_operator_action`
- `item_count`
- `items[]` со строками timeline (`kind`, `ts_utc`, `status`, `title`, `details`)

Принципы:
- surface строится только из уже существующих `incident_replay_readiness`, `replay_analysis`, `incident_mode`;
- не меняет execution / replay / incident path;
- не пишет в runtime artifacts;
- служит только для read-only timeline / explain UX расследования;
- UI использует только `snapshot.status.incident_timeline`.

### Explain Consistency Surface

Diagnostics-only (read-only; snapshot-only):
- в `snapshot.status` добавляется derived поле:
  - `explain_consistency`

Минимальный контракт:
- `version`
- `status: CONSISTENT | ATTENTION`
- `summary`
- `primary_reason_code`
- `recommended_operator_action`
- `issue_count`
- `issues[]`
- `surfaces_checked[]`

Принципы:
- surface строится только из уже существующих `safe_mode_explain`, `operator_status_overview`, `incident_replay_readiness`, `replay_analysis`, `incident_mode`, `incident_timeline`;
- не меняет execution / replay / incident path;
- не пишет в runtime artifacts;
- служит только для read-only explain integrity / operator trust UX;
- UI использует только `snapshot.status.explain_consistency`.

### REAL Operator Workflow Surface (v0.9.4)

Diagnostics-only (read-only; snapshot-only):
- в `snapshot.status` добавляется derived поле:
  - `real_operator_workflow`

Минимальный контракт:
- `version`
- `schema_version`
- `status: IDLE | WAIT_CONFIRM | WAIT_OPERATOR_GATE | WAIT_RISK_GATE | READY | EXECUTION_DECIDED`
- `summary`
- `intent_id`
- `confirm_status`
- `operator_gate_ready`
- `risk_gate_ready`
- `execution_status`
- `last_step_type`
- `blockers[]`
- `next_action`
- `sources[]`

Принципы:
- surface строится только из уже существующих `real_operator_gate`, `real_risk_execution_gate`, `real_intent_chain`, `real_execution_attempt`;
- не меняет execution / replay / incident path;
- не пишет в runtime artifacts;
- служит только для стабилизации operator-facing REAL workflow contract;
- `WAIT_CONFIRM` должен быть выделен отдельно от общих gate blockers;
- `READY` допустим только когда operator gate и risk gate одновременно готовы;
- UI использует только `snapshot.status.real_operator_workflow` как read-only digest, не получая execution authority.

### Behavior Change Control Surface (v0.9.5)

Diagnostics-only (read-only; snapshot-only):
- в `snapshot.status` добавляется derived поле:
  - `real_behavior_change_control`

Минимальный контракт:
- `version`
- `status: STABLE | ATTENTION`
- `checkpoint: STABLE | REPLAY_DRIFT | EXPLAIN_DRIFT | EXECUTION_PATH_DRIFT`
- `requires_attention`
- `summary`
- `primary_reason_code`
- `recommended_operator_action`
- `sources_checked[]`

Принципы:
- surface строится только из уже существующих `replay_analysis`, `explain_consistency`, `real_operator_workflow`, `real_execution_attempt`;
- не меняет execution / replay / incident path;
- не пишет в runtime artifacts;
- служит только для явной фиксации behavioral drift / parity risk;
- `REPLAY_DRIFT` и `EXPLAIN_DRIFT` должны выделяться отдельно;
- UI использует только `snapshot.status.real_behavior_change_control` как read-only diagnostics.

### Operator Explain Summary Surface

Diagnostics-only (read-only; snapshot-only):
- в `snapshot.status` добавляется derived поле:
  - `operator_explain_summary`

Минимальный контракт:
- `version`
- `status: OK | ATTENTION`
- `operator_priority: NORMAL | MEDIUM | HIGH`
- `requires_attention`
- `headline`
- `summary`
- `primary_reason_code`
- `recommended_operator_action`
- `workflow_status: IDLE | INTENT_ACTIVE | READY | BLOCKED | EXECUTION`
- `workflow_stage: NONE | INTENT | CONFIRM | GATE | EXECUTION`
- `workflow_intent_id`
- `workflow_execution_status`
- `workflow_last_step_type`
- `workflow_blockers[]`
- `workflow_actions_preview[]`
- `workflow_checkpoint`
- `workflow_ready_for_execution`
- `workflow_next_action`
- `behavior_checkpoint`
- `behavior_requires_attention`
- `behavior_summary`
- `sources[]`

Принципы:
- surface строится только из уже существующих `operator_status_overview`, `replay_analysis`, `incident_mode`, `incident_timeline`, `explain_consistency`, `real_operator_gate`, `real_risk_execution_gate`, `real_operator_workflow`, `real_behavior_change_control`, `real_intent_chain`, `real_execution_attempt`;
- не меняет execution / replay / incident path;
- не пишет в runtime artifacts;
- служит только для compact operator-facing explain UX;
- для human-controlled REAL path обязан явно различать `confirm_status` и `execution_permit_status`, чтобы второе подтверждение было наблюдаемым отдельным checkpoint/blocker.
- может нести compact REAL workflow digest (`intent -> confirm -> execute_permit -> gate -> execution`) поверх уже существующих read-only surfaces, не добавляя execution authority;
- desktop shell `Strategies` tab может использовать `Operator Attention` как shell-level focus bridge перед `operator_explain_summary`, чтобы explain-first flow был `attention -> explain summary -> detailed explain`, оставаясь строго read-only;
- UI использует только `snapshot.status.operator_explain_summary`.

### Explain Readiness Surface

Diagnostics-only (read-only; snapshot-only):
- в `snapshot.status` добавляется derived поле:
  - `explain_readiness`

Минимальный контракт:
- `version`
- `status: READY | ATTENTION`
- `ready`
- `coverage_ratio`
- `missing_surfaces[]`
- `summary`
- `primary_reason_code`
- `recommended_operator_action`
- `surfaces_checked[]`

Принципы:
- surface строится только из уже существующих `safe_mode_explain`, `cold_start_diagnostics`, `incident_replay_readiness`, `operator_status_overview`, `replay_analysis`, `incident_mode`, `incident_timeline`, `explain_consistency`, `operator_explain_summary`;
- не меняет execution / replay / incident path;
- не пишет в runtime artifacts;
- служит только для read-only readiness / operator trust UX;
- UI использует только `snapshot.status.explain_readiness`.

### Explain Completeness Surface

Diagnostics-only (read-only; snapshot-only):
- в `snapshot.status` добавляется derived поле:
  - `explain_completeness`

Минимальный контракт:
- `version`
- `status: COMPLETE | ATTENTION`
- `coverage_ratio`
- `missing_dimensions[]`
- `summary`
- `primary_reason_code`
- `recommended_operator_action`
- `dimensions_checked[]`

Где `dimensions_checked[]` фиксирует operator explain completeness dimensions:
- `signal_reason`
- `strategy_selection_reason`
- `risk_denial_reason`
- `position_sizing_reason`
- `policy_gate_reason`

Принципы:
- surface строится только из уже существующих `explain_readiness`, `sim_strategy_tail`, `risk_precheck`, `risk_precheck_validation`, `risk_precheck_severity`, `policy_last_decision`, `policy_reason_registry`;
- не меняет execution / replay / incident path;
- не пишет в runtime artifacts;
- служит только для read-only completeness / operator trust UX;
- UI использует только `snapshot.status.explain_completeness`.

---

### Runtime Diagnostics

Во время работы система:
- отслеживает деградации
- проверяет инварианты
- фиксирует аномалии

Диагностика:
- не маскируется
- не отключается ради UX

### Explain Source Matrix Surface

Diagnostics-only (read-only; snapshot-only):
- в `snapshot.status` добавляется derived поле:
  - `explain_source_matrix`

Минимальный контракт:
- `version`
- `status: COMPLETE | ATTENTION`
- `coverage_ratio`
- `missing_sources[]`
- `summary`
- `primary_reason_code`
- `recommended_operator_action`
- `sources_checked[]`
- `source_statuses{}`

Где `sources_checked[]` фиксирует explain source surfaces:
- `safe_mode_explain`
- `cold_start_diagnostics`
- `incident_replay_readiness`
- `operator_status_overview`
- `replay_analysis`
- `incident_mode`
- `incident_timeline`
- `explain_consistency`
- `operator_explain_summary`
- `explain_readiness`
- `explain_completeness`

Принципы:
- surface строится только из уже существующих explain/diagnostics surfaces;
- не меняет execution / replay / incident path;
- не пишет в runtime artifacts;
- служит только для operator trust / source provenance UX;
- UI использует только `snapshot.status.explain_source_matrix`.

### Explain Reason Registry Coverage Surface

Diagnostics-only (read-only; snapshot-only):
- в `snapshot.status` добавляется derived поле:
  - `explain_reason_registry_coverage`

Минимальный контракт:
- `version`
- `status: COMPLETE | ATTENTION`
- `coverage_ratio`
- `missing_reason_codes[]`
- `summary`
- `primary_reason_code`
- `recommended_operator_action`
- `reason_codes_checked[]`
- `covered_reason_codes[]`

Принципы:
- surface строится только из уже существующих snapshot-facing explain inputs и registry surfaces;
- не меняет execution / replay / incident path;
- не пишет в runtime artifacts;
- служит только для operator trust / explain diagnostics UX;
- UI использует только `snapshot.status.explain_reason_registry_coverage`.

### Explain Freshness Surface

Diagnostics-only (read-only; snapshot-only):
- в `snapshot.status` добавляется derived поле:
  - `explain_freshness`

Минимальный контракт:
- `version`
- `status: FRESH | STALE | ATTENTION`
- `snapshot_age_sec`
- `snapshot_age_bucket`
- `latest_signal_age_sec`
- `latest_signal_age_bucket`
- `summary`
- `primary_reason_code`
- `recommended_operator_action`
- `sources_checked[]`

Принципы:
- surface строится только из уже существующих snapshot-facing explain inputs;
- использует диагностическую свежесть snapshot и последнего explain-driving signal;
- не меняет execution / replay / incident path;
- не пишет в runtime artifacts;
- служит только для operator trust / explain freshness UX;
- UI использует только `snapshot.status.explain_freshness`.

### Market Chart Surface

Diagnostics-only (read-only; snapshot-only):
- в `snapshot.status` добавляется derived поле:
  - `market_chart_surface`

Минимальный контракт:
- `version`
- `status: EMPTY | PARTIAL | READY`
- `symbol`
- `timeframe`
- `latest_price`
- `latest_close`
- `trend: UP | DOWN | FLAT | UNKNOWN`
- `points_count`
- `points[]`
- `summary`
- `primary_reason_code`
- `recommended_operator_action`
- `sources_checked[]`

Принципы:
- surface строится только из event-backed `SIM_OBSERVATION` данных и остаётся read-only;
- visual/layout слой использует только `snapshot.status.market_chart_surface`;
- не меняет execution / replay / incident path;
- не пишет в runtime artifacts;
- служит только для chart-first operator UX внутри desktop shell.
- desktop shell может показывать operator-facing empty/stale/degraded banner, вычисленный только из уже существующих `market_chart_surface.status`, `snapshot_freshness`, `monitoring_state.status`; новый state authority не вводится.

### SIM Paper Trading Surfaces

Diagnostics-only (read-only; snapshot-only):
- в `snapshot.status` добавляются derived поля:
  - `sim_positions_surface`
  - `sim_trades_surface`
  - `sim_portfolio_surface`

Минимальный контракт:

`sim_positions_surface`
- `version`
- `status: EMPTY | PARTIAL | READY`
- `open_positions_count`
- `gross_exposure`
- `positions[]`
- `summary`
- `primary_reason_code`
- `recommended_operator_action`
- `sources_checked[]`

`sim_trades_surface`
- `version`
- `status: EMPTY | PARTIAL | READY`
- `trades_count`
- `recent_trades[]`
- `realized_pnl_closed_total`
- `summary`
- `primary_reason_code`
- `recommended_operator_action`
- `sources_checked[]`

`sim_portfolio_surface`
- `version`
- `status: EMPTY | PARTIAL | READY`
- `activity_state: IDLE | ACTIVE | OPEN_POSITIONS`
- `operator_headline`
- `operator_summary`
- `open_positions_count`
- `closed_trades_count`
- `executions_count`
- `gross_exposure`
- `realized_pnl_closed_total`
- `symbols_seen[]`
- `warnings[]`
- `summary`
- `primary_reason_code`
- `recommended_operator_action`
- `sources_checked[]`

Принципы:
- surfaces строятся только из event-backed `SIM_ORDER`, `SIM_EXECUTION`, `SIM_POSITION` данных;
- это операторский read model поверх уже существующей SIM telemetry;
- `activity_state`, `operator_headline`, `operator_summary` являются derived UX-полями только для operator-facing observability;
- не меняют execution / replay / incident path;
- не пишут в runtime artifacts;
- UI использует только `snapshot.status.sim_positions_surface`, `snapshot.status.sim_trades_surface`, `snapshot.status.sim_portfolio_surface`.
- desktop shell может показывать operator-facing empty/partial/active banners поверх уже существующих `sim_*_surface.status` и `sim_portfolio_surface.activity_state`, без новых runtime effects.

### REAL Operator Cockpit Surfaces

Diagnostics-only (read-only; snapshot-only):
- в `snapshot.status` добавляются derived поля:
  - `real_positions_surface`
  - `real_trades_surface`

Минимальный контракт:

`real_positions_surface`
- `version`
- `status: EMPTY | PARTIAL | READY`
- `open_positions_count`
- `positions[]`
- `warnings[]`
- `summary`
- `primary_reason_code`
- `recommended_operator_action`
- `sources_checked[]`

`real_trades_surface`
- `version`
- `status: EMPTY | PARTIAL | READY`
- `trades_count`
- `recent_trades[]`
- `warnings[]`
- `summary`
- `primary_reason_code`
- `recommended_operator_action`
- `sources_checked[]`

Принципы:
- surfaces строятся только из event-backed `REAL_EXECUTION_REQUESTED` и `REAL_EXECUTION_DECIDED` данных;
- это операторский read model поверх уже существующего REAL execution telemetry;
- surfaces не дают execution authority и не изменяют runtime/state;
- не пишут в runtime artifacts;
- UI использует только `snapshot.status.real_positions_surface` и `snapshot.status.real_trades_surface`.
- desktop shell может показывать operator-facing empty/partial/active banners поверх уже существующих `real_*_surface.status`, без новых runtime effects.

### Signals / Narrative Explain Surface

Diagnostics-only (read-only; snapshot-only):
- в `snapshot.status` добавляется derived поле:
  - `signals_explain_surface`

Минимальный контракт:
- `version`
- `status`
- `market_status`
- `market_trend`
- `latest_price`
- `sim_activity`
- `recent_activity_events`
- `narrative_summary`
- `primary_reason_code`
- `recommended_operator_action`
- `sources_checked[]`

Принципы:
- surface строится только из уже-derived read-only surfaces:
  - `snapshot.status.market_chart_surface`
  - `snapshot.status.sim_portfolio_surface`
  - `snapshot.status.activity_feed_surface`
- это operator-facing explain layer поверх уже существующей observability model;
- не меняет execution / replay / incident path;
- не пишет в runtime artifacts;
- UI использует только `snapshot.status.signals_explain_surface`.

### Operator Activity Feed Surface

Diagnostics-only (read-only; snapshot-only):
- в `snapshot.status` добавляется derived поле:
  - `activity_feed_surface`

Минимальный контракт:
- `version`
- `status: EMPTY | READY`
- `items_count`
- `items[]`
- `summary`
- `primary_reason_code`
- `recommended_operator_action`
- `sources_checked[]`

Каждый `items[]` элемент содержит read-only summary operator-relevant event activity:
- `ts_utc`
- `event_type`
- `reason_code`
- `source`
- `summary`

Принципы:
- surface строится только из event-backed `SYSTEM_BOOT`, `SIM_OBSERVATION`, `SIM_ORDER`, `SIM_EXECUTION`, `SIM_POSITION` данных;
- это operator-facing narrative surface поверх уже существующего event stream;
- не меняет execution / replay / incident path;
- не пишет в runtime artifacts;
- UI использует только `snapshot.status.activity_feed_surface`.

### Operator Attention Surface

Diagnostics-only (read-only; snapshot-only):
- в `snapshot.status` добавляется derived поле:
  - `operator_attention_surface`

Минимальный контракт:
- `version`
- `status: OK | ATTENTION`
- `focus_zone: MARKET | SIM | SYSTEM`
- `priority: NORMAL | MEDIUM | HIGH`
- `headline`
- `why_now`
- `recommended_operator_action`
- `attention_targets[]`
- `navigation_hints[]` (`target` -> `panel_key` -> `tab_key` -> `tab_name` -> `panel_title`)
- `primary_navigation_hint`
- `primary_reason_code`
- `sources_checked[]`
- `summary`

Принципы:
- surface строится только из уже-derived read-only surfaces:
  - `monitoring_state`
  - `operator_status_overview`
  - `operator_explain_summary`
  - `market_chart_surface`
  - `sim_portfolio_surface`
  - `activity_feed_surface`
  - `signals_explain_surface`
  - `real_operator_gate`
  - `real_intent_chain`
- служит только для выделения главной operator-facing зоны desktop shell (`MARKET | SIM | SYSTEM`);
- если `real_operator_gate` / `real_intent_chain` указывают на активный operator-bound REAL workflow, surface может поднимать `OPERATOR_HINTS`, `SYSTEM_STATUS_SUMMARY` и `EXPLAIN` как primary attention targets, оставаясь строго read-only и не меняя execution authority;
- каждый `attention_targets[]` элемент должен иметь канонический navigation hint к устойчивой operator-facing панели desktop shell без двусмысленности; для этого `navigation_hints[]` и `primary_navigation_hint` обязаны нести стабильные `panel_key`, `tab_key` и `tab_name` помимо human-readable `panel_title`;
- `navigation_hints[]` и `primary_navigation_hint` строятся только из уже выбранных canonical target-кодов и не являются интерактивной властью UI;
- desktop shell может дополнительно рендерить compact attention-strip / top-banner, вычисленный только из `operator_attention_surface.focus_zone`, `priority`, `headline`, `primary_reason_code`, `attention_targets[]`, `navigation_hints[]`, `primary_navigation_hint`, `recommended_operator_action`;
- desktop shell header/top zone также может отражать shell-level focus (`priority`, `focus_zone`, `primary_reason_code`) поверх primary entry-point contract, оставаясь строго derived/read-only;
- desktop shell может auto-select the canonical tab named by `primary_navigation_hint`, если hint указывает на известный canonical tab из desktop registry; это read-only focus sync поверх уже derived snapshot/status data, без runtime writes и без execution authority;
- не меняет execution / replay / incident path;
- не пишет в runtime artifacts;
- UI использует только `snapshot.status.operator_attention_surface`.

### Recovery Wizard Surface (v0.9.9)

Diagnostics-only (read-only; snapshot-only):
- в `snapshot.status` добавляется derived поле:
  - `recovery_wizard`

Минимальный контракт:
- `version`
- `status: READY | ATTENTION | BLOCKED`
- `wizard_step: NONE | VERIFY | INVESTIGATE | COMPLETE`
- `headline`
- `summary`
- `primary_reason_code`
- `recommended_operator_action`
- `next_steps[]`
- `navigation_hints[]`
- `sources_checked[]`

Принципы:
- surface строится только из уже существующего `position_recovery`;
- не меняет execution / replay / incident path;
- не пишет в runtime artifacts;
- служит только для operator-facing guided recovery diagnostics;
- wizard не добавляет execution authority и не подменяет реальные recovery checks;
- UI использует только `snapshot.status.recovery_wizard`.

### Position Recovery Surface (v0.9.8)

Diagnostics-only (read-only; snapshot-only):
- в `snapshot.status` добавляется derived поле:
  - `position_recovery`

Минимальный контракт:
- `version`
- `status: EMPTY | RECOVERED | PARTIAL | INCONSISTENT | UNKNOWN`
- `recovery_source: SNAPSHOT | STATE | REPLAY | NONE`
- `positions_detected`
- `positions_recovered`
- `recovery_confidence: HIGH | MEDIUM | LOW`
- `inconsistencies[]`
- `warnings[]`
- `summary`
- `primary_reason_code`
- `recommended_operator_action`
- `sources_checked[]`

Принципы:
- surface строится только из уже существующих `cold_start_diagnostics`, `sim_positions_surface`, `replay_analysis`, `snapshot_artifact_status`, `state_artifact_status`;
- не меняет execution / replay / incident path;
- не пишет в runtime artifacts;
- служит только для operator-facing restart recovery diagnostics;
- расхождения recovery path должны surfaced как `INCONSISTENT` без silent fallback;
- UI использует только `snapshot.status.position_recovery`.

### REAL Strategy Operator Summary Surface (v1.0.37)

Diagnostics-only (read-only; snapshot-only):
- в `snapshot.status` добавляется derived поле:
  - `real_strategy_operator_summary`

Минимальный контракт:
- `version`
- `status: EMPTY | OK | ATTENTION`
- `instances_count`
- `attention_count`
- `safe_to_resume_count`
- `protection_alerts_count`
- `recovery_alerts_count`
- `summary`
- `recommended_operator_action`

Принципы:
- surface строится только из already-derived REAL strategy surfaces:
  - `real_strategy_instances`
  - `real_strategy_ownership`
  - `real_strategy_protection`
  - `real_strategy_recovery`
- surface не добавляет новый source of truth и не подменяет underlying surfaces;
- surface не меняет execution / replay / incident path;
- surface не пишет в runtime artifacts;
- surface существует только для operator-facing cohesion / triage;
- при наличии ownership / protection / recovery alerts summary обязан поднимать `status=ATTENTION`, а не скрывать проблему;
- UI использует только `snapshot.status.real_strategy_operator_summary`.

### REAL Strategy Recovery / Protection Hardening (v1.0.41)

Diagnostics-only (read-only; snapshot-only):

`real_strategy_recovery.items[]` дополнительно может публиковать:
- `snapshot_freshness_status`
- `snapshot_age_sec`
- `state_age_sec`
- `protective_status`
- `offline_protective_fill_detected`
- `triggered_protective_order_ids_count`

`real_strategy_protection.items[]` дополнительно может публиковать:
- `offline_protective_fill_detected`
- `triggered_protective_order_ids_count`

Принципы:
- recovery hardening не даёт execution authority;
- stale exchange snapshot должен surfaced как `RECONCILE_DATA_TOO_OLD`, а не silently приниматься;
- offline protective trigger должен surfaced как `PROTECTIVE_TRIGGERED_OFFLINE` /
  `TRIGGERED_OFFLINE`, а не теряться в generic `PARTIAL`;
- timeout cases должны surfaced явно:
  - `ENTRY_TIMEOUT`
  - `RECOVERY_TIMEOUT`
- UI использует только `snapshot.status.real_strategy_recovery` и
  `snapshot.status.real_strategy_protection`.

### REAL Strategy UI Completion Surfaces (v1.0.40)

Diagnostics-only (read-only; snapshot-only):
- в `snapshot.status` добавляются derived поля:
  - `real_strategy_operator_mode`
  - `real_strategy_triple`
  - `real_orphan_positions`
  - `real_strategy_manual_assets`
  - `real_strategy_ambiguous_ownership`
  - `portfolio_ownership_summary`

Минимальный контракт:
- `real_strategy_operator_mode`
  - `version`
  - `status: OBSERVE_ONLY | MANAGE_ONLY | AUTOTRADE`
  - `manage_only_enabled`
  - `autotrade_enabled`
  - `new_entries_allowed`
  - `allowed_actions[]`
  - `summary`
- `real_strategy_triple`
  - `version`
  - `status: EMPTY | OK | ATTENTION`
  - `items_count`
  - `items[]`
    - `strategy_id`
    - `instance_id`
    - `state`
    - `rocket_symbol`
    - `anchor_a_symbol`
    - `anchor_b_symbol`
    - `target_weights`
    - `allocated_qty`
    - `entry_order_prices`
    - `stop_orders_count`
    - `take_profit_orders_count`
    - `safe_to_resume`
- `real_orphan_positions`
  - `version`
  - `status: EMPTY | ATTENTION | SKIPPED | ERROR`
  - `items_count`
  - `items[]`
- `real_strategy_manual_assets`
  - `version`
  - `status: EMPTY | ATTENTION | SKIPPED | ERROR`
  - `items_count`
  - `items[]`
- `real_strategy_ambiguous_ownership`
  - `version`
  - `status: EMPTY | ATTENTION | SKIPPED | ERROR`
  - `items_count`
  - `items[]`
- `portfolio_ownership_summary`
  - `version`
  - `status: OK | ATTENTION | SKIPPED | ERROR`
  - `total_equity_usd`
  - `free_capital_usd`
  - `reserved_capital_usd`
  - `capital_by_strategy[]`
  - `strategy_owned_assets_count`
  - `manual_assets_count`
  - `orphan_assets_count`
  - `ambiguous_assets_count`
  - `service_assets_count`
  - `dust_assets_count`
  - `manage_only_enabled`
  - `autotrade_enabled`
  - `summary`

Принципы:
- surfaces строятся только из persisted strategy state, allocator reservations и already-derived real portfolio snapshot;
- surfaces не добавляют execution authority;
- surfaces не пишут в runtime artifacts;
- `real_strategy_operator_summary` может дополнительно публиковать:
  - `strategy_requires_attention`
  - `included_in_operator_attention`
  - `attention_source_scope`
  как read-only alignment bridge между strategy-level summary и operator attention;
- UI использует только эти `snapshot.status.*` surfaces.

### REAL Final Acceptance Surface (v1.0.46)

`snapshot.status.real_final_acceptance`

Назначение:
- показать, готова ли текущая bounded REAL stack к autonomous trading
  в рамках уже разрешённой single-strategy модели;
- сделать latency / overload / signaling / operator-mode readiness
  явной и explainable;
- закрыть release-acceptance контур линии 1.0.x без UI authority и без runtime mutation.

Поля:
- `version`
- `status` (`READY` / `ATTENTION` / `BLOCKED`)
- `release_line`
- `autonomous_trading_ready`
- `strategy_scope`
- `operator_mode`
- `execution_mode`
- `workflow_status`
- `execution_status`
- `operator_gate_ready`
- `risk_reason_code`
- `signaling_status`
- `top_strategy_id`
- `performance_status`
- `performance_checkpoint`
- `latency_decision`
- `latency_reason_code`
- `batching_mode`
- `cancel_replace_mode`
- `overload_protection_status`
- `primary_reason_code`
- `recommended_operator_action`
- `summary`
- `sources_checked[]`

Инварианты:
- surface остаётся read-only;
- не создаёт execution authority;
- не делает hidden batching;
- не делает hidden cancel/replace;
- использует только уже существующие snapshot/status surfaces.

### Performance Contracts Surface (v0.9.7)

Diagnostics-only (read-only; snapshot-only):
- в `snapshot.status` добавляется derived поле:
  - `performance_contracts`

Минимальный контракт:
- `version`
- `status: OK | ATTENTION | DEGRADED`
- `contract_mode: RUNTIME_ENFORCEMENT`
- `checkpoint: STABLE | SNAPSHOT_STALE | EXPLAIN_STALE | MONITORING_DEGRADED | MARKET_DATA_PARTIAL | ENFORCEMENT_UNOBSERVABLE`
- `requires_attention`
- `cold_start_budget_sec`
- `ram_budget_mb`
- `ui_fps_budget`
- `enforcement_status`
- `enforcement_status: ENFORCED | PARTIAL | UNOBSERVABLE`
- `cold_start_contract_ok`
- `memory_contract_ok`
- `ui_fps_contract_ok`
- `enforcement_summary`
- `summary`
- `primary_reason_code`
- `recommended_operator_action`
- `sources_checked[]`

Принципы:
- surface строится только из уже существующих `snapshot_freshness`, `explain_freshness`, `monitoring_state`, `market_chart_surface`;
- surface фиксирует operator-facing runtime enforcement verdict без side effects;
- текущая версия **не** подменяет отсутствующие RAM/FPS измерения фиктивными успешными значениями;
- если часть контрактов не наблюдаема через текущие read-only surfaces, это должно выражаться как `ATTENTION` / `ENFORCEMENT_UNOBSERVABLE`, а не как ложный `OK`;
- budgets (`cold start < 3s`, `RAM ≤ 200 MB`, `FPS ≥ 30`) остаются каноническими target-бюджетами стадии hardening;
- UI использует только `snapshot.status.performance_contracts` как read-only diagnostics.

### Monitoring State Surface

Diagnostics-only (read-only; snapshot-only):
- в `snapshot.status` добавляется derived поле:
  - `monitoring_state`

Минимальный контракт:
- `version`
- `status: OK | ATTENTION | DEGRADED | BLOCKED`
- `headline`
- `summary`
- `primary_reason_code`
- `recommended_operator_action`
- `snapshot_freshness`
- `explain_readiness`
- `explain_freshness`
- `notifications_highest_severity`
- `focus_areas[]`
- `requires_operator_attention`

Принципы:
- surface строится только из уже существующих `operator_status_overview`, `explain_readiness`, `explain_freshness`, `cold_start_diagnostics`, `incident_replay_readiness` и event-backed `notification_history`;
- не меняет execution / replay / incident path;
- не пишет в runtime artifacts;
- служит только для агрегированного operator-facing monitoring UX;
- UI использует только `snapshot.status.monitoring_state`.

### Centralized Observability Layer Surface

Diagnostics-only (read-only; snapshot-only):
- в `snapshot.status` добавляется derived поле:
  - `observability_layer`

Минимальный контракт:
- `version`
- `status: OK | ATTENTION | DEGRADED | BLOCKED`
- `headline`
- `summary`
- `primary_reason_code`
- `recommended_operator_action`
- `monitoring_status`
- `cold_start_status`
- `highest_notification_severity`
- `notifications_count`
- `activity_items_count`
- `incident_timeline_items`
- `recent_event_types[]`
- `recent_notification_codes[]`
- `focus_streams[]`
- `sources[]`

Принципы:
- surface строится только из уже существующих `monitoring_state`, `cold_start_diagnostics`, `activity_feed_surface`, `incident_timeline` и event-backed `notification_history` / `journal_tail`;
- не меняет execution / replay / incident path;
- не пишет в runtime artifacts;
- служит только для centralized observability / operator diagnostics UX;
- UI использует только `snapshot.status.observability_layer`.

### Operator Explain Completeness (v0.8.x)

Explain должен содержать:

signal reason
strategy selection reason
risk denial reason
position sizing reason
policy gate reason

UI может показывать сокращённую версию,
но полный explain сохраняется всегда.

---

## Decision History Retention

Система должна сохранять историю торговых решений,
включая неисполненные возможности и отклонённые сделки.

Однако retention может быть ограниченным.

Разрешённые модели хранения:

- bounded ring buffer
- retention window by time
- value-based retention

Value-based retention означает:

- более ценные для explain / diagnostics / learning записи сохраняются дольше
- менее ценные записи могут быть отброшены раньше

Trade history и критические diagnostic artifacts
не должны теряться из-за упрощённого UI-уровня отображения.

## Incident Mode

Incident Mode используется при:
- сбоях
- неожиданных результатах
- подозрении на некорректное поведение

В Incident Mode:
- сбор данных усиливается
- изменения поведения запрещены
- приоритет — анализ, не действие

---

## Replay

Replay — **ключевой диагностический инструмент**.

Replay позволяет:
- воспроизвести поведение системы
- сравнить версии
- доказать изменение или его отсутствие

Replay используется для:
- расследования инцидентов
- проверки behavior change
- подтверждения корректности решений

---

## Аудит и трассировка

Система обязана фиксировать:
- цепочки решений
- переходы состояний
- подтверждения человека

Аудит:
- не редактируется
- не “чистится”
- используется для ответственности

---

## Связь с UI

UI получает explainability из snapshot.status (read-only):
- policy_last_decision
- policy_trace_tail

Доступ к policy trace tail формализован действием READ_TRACE_TAIL (read-only).

UI:
- отображает данные наблюдаемости
- не интерпретирует причины
- не скрывает деградации

Observability не зависит от UI
и доступна в headless-режиме.

### Notification Routing (v0.8.x)

Notifications являются derived observability surface.

Категории:

system health
policy denial
SAFE / degradation
strategy events
trade events
operator hints

Допустимые sinks:

UI
external operator sink (Telegram)

External sinks не являются источником истины.

---

### Startup Log Surface (v0.8.x)

UI может показывать startup log:

- cold start проверки
- запуск модулей
- соединение с биржей
- readiness / blockers
- деградации

Для snapshot-first operator UX допустимо использовать derived cold-start surface:
- `cold_start_diagnostics.status`
- `cold_start_diagnostics.startup_path`
- `cold_start_diagnostics.summary`
- `cold_start_diagnostics.primary_reason_code`
- `cold_start_diagnostics.blockers`

Startup log не заменяет event storage.

## Ограничения

Observability & Diagnostics **НЕ МОГУТ**:
- изменять поведение системы
- обходить policy
- управлять REAL

Это слой наблюдения, а не управления.

---

## Изменения в наблюдаемости

Любые изменения:
- не должны ухудшать прозрачность
- не должны скрывать поведение
- не должны снижать воспроизводимость

Существенные изменения:
- требуют Governance Decision
- отражаются в этом документе

---

## Deterministic Decision Diagnostics

Decision layer должен быть диагностируемо детерминированным:

- одинаковые входные данные
- одинаковое внутреннее состояние
- отсутствие ошибок / внешних нарушений

должны приводить к одинаковому решению.

Если система обнаруживает внутреннюю логическую ошибку
или impossible state,
это должно быть отражено как:

- SAFE MODE
- diagnostic event
- explainable blocking reason

## Итог

Observability & Diagnostics существуют для того, чтобы:
- система была прозрачной
- ошибки были видны
- поведение было доказуемым
- ответственность была явной

> **Если систему нельзя расследовать —  
> ей нельзя доверять.**
