# MontrixBot — UI Contract

## Статус документа
- Статус: CANONICAL
- Область: пользовательский интерфейс и взаимодействие человека с системой
- Тип: нормативный
- Уровень: изменяемый только через Governance Decision

---

## Назначение документа

Этот документ определяет **строгий контракт UI**:
- что UI может делать
- что UI не может делать
- как UI получает данные
- как UI участвует в принятии решений человеком

Документ **не описывает**:
- архитектуру системы (см. ARCHITECTURE.md)
- инварианты (см. INVARIANTS.md)
- продуктовую эволюцию (см. PRODUCT_ROADMAP.md)
- процесс изменений (см. GOVERNANCE.md)

---

## Базовый принцип UI

Нормативные ограничения роли UI и его полномочий
зафиксированы в **INVARIANTS.md** и не дублируются здесь.

В данном документе описывается контракт интерфейса
и формы взаимодействия человека с системой.

---

## I. Роль UI в системе

UI предназначен для:
- отображения состояния системы
- визуализации решений и причин
- ручного подтверждения разрешённых действий
- мониторинга и диагностики
- роли полноценного operator cockpit для first real product release

Ограничения и запреты роли UI
определены в **INVARIANTS.md**.

---

## II. Read-Only контракт

### II-1. UI read-only по умолчанию

Все данные, используемые UI:
- поступают через read-only интерфейсы
- являются снапшотами состояния

---

### II-2. Источник данных UI

- Единственный источник данных UI — **Core snapshots**
- UI не агрегирует собственное состояние
- UI не “исправляет” данные

Если данные отсутствуют или устарели:
- UI обязан это явно показать
- UI не делает предположений

---

## III. Explain & Reason Codes

### III-1. Explain обязателен

- UI должен уметь показать:
  - почему действие было выполнено
  - почему действие было запрещено
  - почему система находится в SAFE MODE
- Explain UI использует данные из snapshot.status:
  - policy_last_decision
  - policy_trace_tail
  - operator_explain_summary
  - real_operator_gate
  - real_risk_execution_gate
  - real_operator_workflow
  - real_intent_chain
  - real_execution_attempt
- Policy действие READ_TRACE_TAIL предназначено для read-only explainability (без доступа к CoreState).

---

### III-2. Нет UI-интерпретаций

- UI не интерпретирует причины
- UI отображает причины так, как они зафиксированы системой
- “Красивые объяснения” не заменяют точные

---

## IV. Ручные действия и подтверждения

### IV-1. Human-in-the-loop

UI может:
- инициировать **запрос** на действие
- показать параметры действия
- принять ручное подтверждение человека

Ограничения ручных действий и подтверждений
определены в **INVARIANTS.md**.

---

### IV-2. Manual Confirm Surface

- Подтверждение:
  - явно визуализируется
  - имеет понятные параметры
  - фиксируется диагностически
- Отмена подтверждения должна быть возможна

---

### Canonical Operator Screens (v0.8.x)

Допустимая структура UI:

Market
Trades
Strategies
Deposit & Risk
Journal
Settings

Главный экран показывает:

- состояние системы
- соединение с биржей
- SAFE / degraded status
- депозит
- открытые позиции
- последние уведомления

### Desktop Window Application (v0.8.30)

В рамках 0.8.x допустим отдельный desktop window application, если он:

- остаётся строго read-only;
- читает только runtime snapshot/status surfaces;
- использует read-only refresh/polling loop;
- desktop shell refresh/polling loop не должен выполнять destructive repaint toolbar / market strip / text panels, если effective snapshot-derived presentation не изменилась; stable snapshot/status content не должен вызывать visible flicker, partial repaint или принудительный scroll reset на каждом poll cycle;
- при notebook-based desktop layout refresh loop должен обновлять только активную вкладку; redraw невидимых вкладок на каждом poll cycle недопустим, а смена вкладки должна вызывать только локальный redraw выбранной вкладки;
- verbose diagnostic shell header может существовать как internal string contract, но не обязан участвовать в desktop layout, если он создаёт visual noise или layout jump для operator cockpit UX;
- notebook tab bar в desktop shell может быть compact/dense по padding и font-size, если это улучшает operator cockpit readability; selected tab не должен менять геометрию tab bar через visual expand/push эффекты при переключении вкладок;
- top toolbar в desktop shell может использовать deterministic fixed grouping вместо auto-wrap, если это улучшает cockpit readability; допустимы фиксированные строки `SIM/REAL/SAFE/ARMED/BLOCKERS` и `TF/MONITOR/SNAPSHOT/REAL/BALANCE`, а `SYMBOL` может быть перенесён в market strip как часть market-first layout;
- не пишет в runtime/state;
- не получает execution authority;
- использует canonical tabs/navigation:
  - `Market`
  - `Trades`
  - `Strategies`
  - `Deposit & Risk`
  - `Journal`
  - `Settings`

Дополнительно:
- UI style: `Futuristic Mission Control Dashboard (Dark Neon)` допустим как presentation-only слой;
- chart-first layout допустим только при чтении уже сформированного snapshot/status surface;
- desktop shell может рендерить read-only top control strip / operator toolbar, если все его значения вычислены только из уже существующих snapshot/status surfaces;
- такой toolbar может визуализировать display-only controls / state badges (`START`, `STOP`, `SYMBOL`, `TF`, `SAFE`, `ARMED`, `REAL`, `MONITOR`, `SNAPSHOT`, `BLOCKERS`, `BALANCE`) без прямого command dispatch из UI;
- canonical desktop tab может использовать multi-panel cockpit grid вместо одного монолитного text pane, если каждая панель остаётся snapshot/status-only и не получает execution authority;
- `Market` tab в 1.0.x может ко-локировать market chart, REAL positions, REAL trades, portfolio и operator overview как единый operator cockpit shell;
- desktop shell может дополнительно использовать chart-first Market emphasis: `Market Chart` получает primary visual area, а control surface / attention / REAL panels группируются как secondary operator blocks без изменения authority boundaries;
- compact START/STOP-centric top toolbar допустим как operator-first presentation pattern, если он остаётся strictly display-only и полностью вычисляется из snapshot/status surfaces;
- `BALANCE` badge в top toolbar допустим только как compact projection уже существующего `real_portfolio` surface (например, `USDT:1234|BNB:1.2|BTC:0.01` в узком strip-layout или более подробный формат в широком layout) без прямых UI network calls и без создания нового state authority;
- в wide/desktop layout `BALANCE` badge может использовать compact aggregated format `$TOTAL | USDT ... | BTC ... ($...) | BNB ... ($...) | +N ASSETS ($...)`, если:
  - `USDT` показывается всегда;
  - `BNB` показывается всегда;
  - `BTC` скрывается при нулевом total;
  - оставшиеся активы могут агрегироваться в `+N ASSETS ($...)`;
  - все USD valuation values уже пришли из snapshot/status (`real_portfolio.balances[].usd_value`), а не вычисляются UI через собственные network calls;
  - при наличии `real_portfolio.portfolio_total_usd_display` UI обязан использовать это snapshot-built поле как canonical TOTAL для compact balance badge вместо собственного повторного суммирования;
- desktop `Portfolio` panel может дополнительно отображать `real_portfolio.portfolio_total_usd_raw`, `real_portfolio.portfolio_total_usd_display`, `real_portfolio.fetched_at_utc`, `real_portfolio.fetch_latency_ms`, compact `balance_summary` projection и per-asset `real_portfolio.balances[].usd_value` как read-only summary/provenance metadata, если все эти значения уже присутствуют в snapshot/status или детерминированно выводятся только из уже существующего `real_portfolio` surface без прямых UI network calls и без создания нового authority path;
- desktop shell может запускаться из scripts-layer orchestrator, который **явно по флагу** периодически пересобирает snapshot artifacts для operator convenience; при этом сам UI всё равно остаётся strictly snapshot/status-only и не получает write/execution authority;
- canonical desktop entrypoint `python -m ui.app` может включать этот scripts-layer snapshot pump по умолчанию как operator convenience, если runtime writes остаются полностью вне UI layer и используются только для поддержания свежести snapshot/status surfaces;
- desktop shell обязан выбирать стартовую geometry в пределах доступного экрана/work area и может переносить top control strip / market strip на несколько строк, если это нужно для экранов уровня `1920x1080` при display scale `125%`; горизонтальный overflow badge-strip недопустим;
- terminal-style visual emphasis (monospace panel rendering, state-colored badges, stronger selected-tab emphasis) допустим как presentation-only слой, если не изменяет authority boundaries UI;
- compact market terminal strip допустим как отдельный read-only presentation layer над desktop tabs, если он полностью вычисляется из snapshot/status surfaces и не получает command authority;
- desktop shell может убирать декоративные presentation-only блоки с primary Market screen и переносить их в secondary tabs (например, Settings), если это снижает шум и усиливает operator signal hierarchy;
- desktop shell не должен принудительно сбрасывать вкладку пользователя на каждый refresh; initial auto-selection допустим только при boot / cold start;
- закрытие UI или недоступность GUI не влияет на исполнение системы;
- desktop shell не имеет права “исправлять” snapshot/status данные;
- desktop shell показывает уже существующие surfaces, а не создаёт новый state authority;
- в 1.0.x desktop shell должен быть доведён до полноценного operator cockpit для first real release, оставаясь snapshot/status-only и не получая direct execution authority.

UI также может отображать market chart surface как read-only diagnostics:
- `market_chart_surface.status`
- `market_chart_surface.symbol`
- `market_chart_surface.timeframe`
- `market_chart_surface.latest_price`
- `market_chart_surface.latest_close`
- `market_chart_surface.trend`
- `market_chart_surface.points_count`
- `market_chart_surface.points[]`
- `market_chart_surface.primary_reason_code`
- `market_chart_surface.recommended_operator_action`

Этот surface:
- не даёт UI authority;
- не изменяет runtime/state;
- не управляет execution / incident / replay pipeline;
- служит для chart-first / market-visual diagnostics UX и является обязательной частью operator cockpit в 1.0.x.
- desktop shell может дополнительно рендерить operator-facing empty/stale/degraded banner, вычисленный только из already-derived snapshot/status fields (`market_chart_surface.status`, `snapshot_freshness`, `monitoring_state.status`).
- для first real release UI contract допускает и требует product-grade presentation поверх этого surface: OHLC / timeframe switching / indicators / trade markers / entry-TP-SL overlays, если все данные приходят из snapshot/status или event-driven read-only surfaces.

UI также может отображать SIM paper-trading surfaces как read-only diagnostics:
- `sim_positions_surface.open_positions_count`
- `sim_positions_surface.gross_exposure`
- `sim_positions_surface.positions[]`
- `sim_trades_surface.trades_count`
- `sim_trades_surface.recent_trades[]`
- `sim_trades_surface.realized_pnl_closed_total`
- `sim_portfolio_surface.activity_state`
- `sim_portfolio_surface.operator_headline`
- `sim_portfolio_surface.operator_summary`
- `sim_portfolio_surface.open_positions_count`
- `sim_portfolio_surface.closed_trades_count`
- `sim_portfolio_surface.executions_count`
- `sim_portfolio_surface.gross_exposure`
- `sim_portfolio_surface.realized_pnl_closed_total`
- `sim_portfolio_surface.symbols_seen[]`
- `sim_portfolio_surface.warnings[]`

Эти surfaces:
- не дают UI authority;
- не изменяют runtime/state;
- не управляют execution / incident / replay pipeline;
- служат для operator-facing paper-trading observability UX поверх `SIM_*` telemetry.
- desktop shell может дополнительно рендерить operator-facing empty/partial/active banners, вычисленные только из `sim_*_surface.status` и `sim_portfolio_surface.activity_state`.
- для 1.0.x они также задают canonical product pattern для portfolio / trades / positions presentation, который затем должен быть зеркально доведён и для REAL operator cockpit поверх соответствующих REAL snapshot/status surfaces.

UI также может отображать REAL operator cockpit surfaces как read-only diagnostics:
- `real_positions_surface.open_positions_count`
- `real_positions_surface.positions[]`
- `real_trades_surface.trades_count`
- `real_trades_surface.recent_trades[]`
- `real_trades_surface.warnings[]`

Эти surfaces:
- не дают UI authority;
- не изменяют runtime/state;
- не управляют execution / incident / replay pipeline;
- служат для operator-facing REAL positions / trades observability UX поверх `REAL_EXECUTION_*` telemetry.
- desktop shell может дополнительно рендерить operator-facing empty/partial/active banners, вычисленные только из `real_*_surface.status`.
- для 1.0.x они являются обязательной частью REAL operator cockpit рядом с уже существующим `real_portfolio` surface.

UI также может отображать operator activity feed surface как read-only diagnostics:
- `activity_feed_surface.status`
- `activity_feed_surface.items_count`
- `activity_feed_surface.items[]`
- `activity_feed_surface.primary_reason_code`
- `activity_feed_surface.recommended_operator_action`

Этот surface:
- не даёт UI authority;
- не изменяет runtime/state;
- не управляет execution / incident / replay pipeline;
- служит только для operator-facing recent-activity / terminal UX поверх уже существующего event stream.

UI также может отображать signals / narrative explain surface как read-only diagnostics:
- `signals_explain_surface.status`
- `signals_explain_surface.market_status`
- `signals_explain_surface.market_trend`
- `signals_explain_surface.latest_price`
- `signals_explain_surface.sim_activity`
- `signals_explain_surface.recent_activity_events`
- `signals_explain_surface.narrative_summary`

Этот surface:
- не даёт UI authority;
- не изменяет runtime/state;
- не управляет execution / incident / replay pipeline;
- служит только для operator-facing explanation UX поверх уже существующих snapshot/status surfaces.

UI также может отображать operator attention surface как read-only diagnostics:
- `operator_attention_surface.status`
- `operator_attention_surface.focus_zone`
- `operator_attention_surface.priority`
- `operator_attention_surface.headline`
- `operator_attention_surface.why_now`
- `operator_attention_surface.attention_targets[]`
- `operator_attention_surface.navigation_hints[]`
- `operator_attention_surface.navigation_hints[].panel_key`
- `operator_attention_surface.navigation_hints[].tab_key`
- `operator_attention_surface.navigation_hints[].tab_name`
- `operator_attention_surface.primary_navigation_hint`
- `operator_attention_surface.primary_navigation_hint.panel_key`
- `operator_attention_surface.primary_navigation_hint.tab_key`
- `operator_attention_surface.primary_navigation_hint.tab_name`
- `operator_attention_surface.primary_reason_code`
- `operator_attention_surface.recommended_operator_action`

Этот surface:
- не даёт UI authority;
- не изменяет runtime/state;
- не управляет execution / incident / replay pipeline;
- служит только для operator-facing focus UX поверх уже существующих snapshot/status surfaces.
- desktop shell может дополнительно рендерить compact attention-strip / top-banner, вычисленный только из уже существующих `operator_attention_surface.*` полей.
- desktop shell header/top zone также может отражать shell-level focus (`priority`, `focus_zone`, `primary_reason_code`) поверх primary entry-point contract, оставаясь strictly snapshot/status-only.
- desktop shell также может auto-select the canonical tab named by `operator_attention_surface.primary_navigation_hint`, если hint ссылается на известный canonical tab; это presentation-only focus sync, а не execution authority и не runtime write.
- canonical navigation hints служат только для однозначного указания на устойчивую read-only панель desktop shell и не являются интерактивной командой; для устойчивости они обязаны нести стабильные `panel_key`, `tab_key` и `tab_name` помимо human-readable `panel_title`.
- если `real_operator_gate` / `real_intent_chain` указывают на активный operator-bound REAL workflow, desktop shell может поднимать `OPERATOR_HINTS`, `SYSTEM_STATUS_SUMMARY` и `EXPLAIN` как primary focus внутри `operator_attention_surface`, не получая execution authority и не изменяя runtime/state.
- canonical desktop shell обязан иметь shared read-only panel registry / primary entry-point contract, чтобы `panel_key` из status-layer однозначно указывал на primary tab/operator entry point even if the same panel is rendered in more than one place.
- finished desktop-shell UX в рамках 0.8.x может использовать attention-strip в `Market` tab как shell-level landing banner и `Operator Attention` в `Strategies` tab как explain-first focus bridge перед `operator_explain_summary` и детальным Explain panel.
- style completion для 0.8.x фиксируется как `Futuristic Mission Control Dashboard (Dark Neon)` в рамках text desktop shell: dark surface, neon frame emphasis, chart-first visual priority, operator-first hierarchy, theme banner в `Market` tab и явная индикация темы в desktop header.
- canonical theme tokens для text desktop shell: `BG_DARK`, `PANEL_NEON`, `ACCENT_CYAN`, `OK_GREEN`, `WARN_AMBER`, `BLOCK_RED`.

## V. Monitoring & Diagnostics

### V-1. Monitoring first-class

UI обязан:
- показывать текущее состояние системы
- показывать режимы деградации
- показывать SAFE MODE и причины

Контракт SAFE MODE (v0.5.1) приходит из `snapshot.status` (read-only):
- `safe_mode`
- `safe_mode_status`
- `safe_mode_reasons`
- `primary_reason_code`

SAFE MODE v2 (v0.6.23; diagnostics-only scaffold) приходит из `snapshot.status.safe_mode_v2` (read-only):
- `version`
- `status`
- `signals`
- `primary_reason`
- `primary_reason_code`
- `reason_priority_version`
- `reason_priority_inventory`
- `enforcement_preview` (preview-only; UI отображает как диагностику, без действий)

UI обязан отображать эти поля напрямую, без интерпретации и без “сглаживания”.

Дополнительно UI обязан уметь показывать:

- `safe_mode_trigger_source`
- `safe_mode_exit_block_reason`
- `restart_reconciliation_state`
- `restart_reconciliation_attempts`
- `restart_reconciliation_next_retry_at`

Эти поля также отображаются read-only и не создают UI authority.

Контракт Risk Limits (v0.5.2) приходит из `snapshot.status` (read-only):
- `risk_limits_contract` (версия и список лимитов/порогов)
- `risk_reason_registry` (версия и mapping `code -> description`)

UI:
- отображает эти поля как диагностический справочник;
- не делает выводов “разрешено/запрещено” на основании их наличия (в 0.5.x это контракт, не исполнение).

Контракт Data Staleness / Feed Latency (v0.5.3) приходит из `snapshot.status` (read-only):
- `data_staleness_sec`
- `feed_latency_ms`
- `risk_precheck` (dry-run): `{ version, ok, violations[] }`
- `risk_precheck_validation` (v0.5.8; diagnostics-only): `{ version, ok, issues[] }`
UI/SAFE MODE связь (v0.5.9):
- если `risk_precheck_validation.ok == false`, SAFE MODE считается `DEGRADED` и `safe_mode_reasons` содержит
  `RISK_PRECHECK_CONTRACT_INVALID` (diagnostics-only; не enforcement).

UI:
- показывает `violations[]` как диагностические причины деградации;
- ожидает, что при violations SAFE MODE будет `DEGRADED` и `safe_mode_reasons` будет содержать risk reason codes.

Агрегаты (v0.5.4):
- `risk_precheck_violation_count` — UI может показывать как “кол-во нарушений”.
- `safe_mode_reason_counts` — UI может показывать частотность причин, не изменяя/не интерпретируя смысл reason codes.

Execution-facing diagnostics (architectural contract):

UI также обязан уметь показывать как read-only surfaces:

- источник SAFE MODE:
  - `system`
  - `operator`
- причину, по которой выход из SAFE MODE заблокирован
- состояние reconciliation после рестарта:
  - `in_progress`
  - `failed`
  - `retrying`
  - `completed`
- судьбу recommendation signal:
  - `accepted`
  - `rejected`
  - `expired`
  - `ignored_for_entry`
  - `used_for_management`
- primary blocking reason сделки
- additional known reasons отказа сделки

UI отображает эти данные только как snapshot / event-driven diagnostics
и не превращает их в собственные решения UI.

Live Consistency Checker (v0.5.12; diagnostics-only):
- `live_consistency_check: { version, ok, issues[] }` — UI может показывать как “самопроверка согласованности”
  (OK/не OK) и список issues без интерпретации.

Severity/Primary (v0.5.5):
- `risk_precheck_severity` — UI может показывать как “уровень риска/деградации” (OK/WARN/HARD) без интерпретации.
- `safe_mode_primary_reason` — UI показывает как главную причину деградации (детерминированно выбранную системой).

Приоритет `safe_mode_primary_reason` фиксирован (v0.5.9) и может отображаться UI как “главная причина”:
1) `SNAPSHOT_INCOMPATIBLE`
2) `SNAPSHOT_CORRUPT`
3) `STATE_CORRUPT`
4) `STATE_INCOMPATIBLE`
5) `RISK_DATA_STALE`
6) `RISK_PRECHECK_CONTRACT_INVALID`
7) `RISK_FEED_LATENCY_HIGH`

UI также обязан уметь показывать execution-facing diagnostics как read-only surfaces:

- источник SAFE MODE:
  - system
  - operator
- причину, по которой выход из SAFE MODE заблокирован
- reconciliation state after restart:
  - in_progress
  - failed
  - retrying
  - completed
- судьбу recommendation signal:
  - accepted
  - rejected
  - expired
  - ignored_for_entry
  - used_for_management
- primary reason и additional known reasons отказа сделки

UI отображает эти данные как snapshot / event-driven diagnostics
и не интерпретирует их как собственное решение UI.

UI также может отображать incident / replay readiness surfaces как read-only diagnostics:
- `incident_replay_readiness.status`
- `incident_replay_readiness.summary`
- счётчики replay / compare / incident artifacts
- `latest_compare_report`
- `latest_incident`

Этот surface:
- не даёт UI authority;
- не запускает replay/incident mode;
- не изменяет runtime artifacts;
- служит только для операторской диагностики готовности к расследованию.

UI также может отображать cold start diagnostics surfaces как read-only diagnostics:
- `cold_start_diagnostics.status`
- `cold_start_diagnostics.startup_path`
- `cold_start_diagnostics.summary`
- `cold_start_diagnostics.primary_reason_code`
- `cold_start_diagnostics.blockers`

Этот surface:
- не даёт UI authority;
- не изменяет runtime/state;
- не заменяет event storage;
- служит только для операторской диагностики startup / restore / replay fallback.

UI также может отображать SAFE MODE explain surface как read-only diagnostics:
- `safe_mode_explain.status`
- `safe_mode_explain.summary`
- `safe_mode_explain.primary_reason_code`
- `safe_mode_explain.primary_reason_text`
- `safe_mode_explain.recommended_operator_action`
- `safe_mode_explain.reasons[]`

Этот surface:
- не даёт UI authority;
- не изменяет runtime/state;
- не интерпретирует причины вне snapshot/status;
- служит только для explain/diagnostics оператора.

UI также может отображать operator status overview surface как read-only diagnostics:
- `operator_status_overview.status`
- `operator_status_overview.focus_area`
- `operator_status_overview.summary`
- `operator_status_overview.headline`
- `operator_status_overview.primary_reason_code`
- `operator_status_overview.recommended_operator_action`
- `operator_status_overview.active_blockers[]`
- `operator_status_overview.requires_operator_attention`
- `operator_status_overview.snapshot_freshness`

Этот surface:
- не даёт UI authority;
- не изменяет runtime/state;
- не подменяет собой policy/explain surfaces;
- служит только для компактной операторской визуализации состояния системы.

UI также может отображать replay analysis surface как read-only diagnostics:
- `replay_analysis.status`
- `replay_analysis.replay_used`
- `replay_analysis.investigation_ready`
- `replay_analysis.summary`
- `replay_analysis.primary_reason_code`
- `replay_analysis.recommended_operator_action`
- `replay_analysis.latest_compare_status`
- `replay_analysis.latest_incident_status`
- `replay_analysis.latest_compare_diffs[]`

Этот surface:
- не даёт UI authority;
- не изменяет runtime/state;
- не управляет replay/incident pipeline;
- служит только для explain-first анализа replay path.

UI также может отображать incident mode surface как read-only diagnostics:
- `incident_mode.status`
- `incident_mode.active`
- `incident_mode.trigger`
- `incident_mode.summary`
- `incident_mode.primary_reason_code`
- `incident_mode.recommended_operator_action`
- `incident_mode.investigation_ready`
- `incident_mode.runtime_effect`

Этот surface:
- не даёт UI authority;
- не изменяет runtime/state;
- не запускает incident workflow и не меняет execution behaviour;
- явно показывает `runtime_effect = NONE`;
- служит только для explain-first investigation UX.

UI также может отображать incident timeline surface как read-only diagnostics:
- `incident_timeline.status`
- `incident_timeline.summary`
- `incident_timeline.primary_reason_code`
- `incident_timeline.recommended_operator_action`
- `incident_timeline.item_count`
- `incident_timeline.items[]`

Этот surface:
- не даёт UI authority;
- не изменяет runtime/state;
- не читает файлы напрямую и не управляет incident/replay pipeline;
- служит только для explain-first timeline UX расследования.

UI также может отображать explain consistency surface как read-only diagnostics:
- `explain_consistency.status`
- `explain_consistency.summary`
- `explain_consistency.primary_reason_code`
- `explain_consistency.recommended_operator_action`
- `explain_consistency.issue_count`
- `explain_consistency.issues[]`
- `explain_consistency.surfaces_checked[]`

Этот surface:
- не даёт UI authority;
- не изменяет runtime/state;
- не управляет execution / incident / replay pipeline;
- служит только для explain integrity / operator trust UX.

UI также может отображать invariant validation surface как read-only diagnostics:
- `invariant_validation.status`
- `invariant_validation.summary`
- `invariant_validation.primary_reason_code`
- `invariant_validation.recommended_operator_action`
- `invariant_validation.issue_count`
- `invariant_validation.violations[]`
- `invariant_validation.invariants_checked[]`

Этот surface:
- не даёт UI authority;
- не изменяет runtime/state;
- не управляет execution / incident / replay pipeline;
- служит только для read-only hardening / invariant diagnostics.

UI также может отображать REAL risk execution gate surface как read-only diagnostics:
- `real_risk_execution_gate.status`
- `real_risk_execution_gate.ready`
- `real_risk_execution_gate.summary`
- `real_risk_execution_gate.risk_reason_code`
- `real_risk_execution_gate.operator_gate_ready`
- `real_risk_execution_gate.blockers[]`
- `real_risk_execution_gate.actions[]`

Этот surface:
- не даёт UI authority;
- не исполняет REAL actions;
- не изменяет runtime/state;
- служит только для operator-facing explain / hardening.

UI также может отображать REAL operator workflow surface как read-only diagnostics:
- `real_operator_workflow.status`
- `real_operator_workflow.summary`
- `real_operator_workflow.intent_id`
- `real_operator_workflow.confirm_status`
- `real_operator_workflow.execution_permit.status`
- `real_operator_workflow.execution_permit_status`
- `real_operator_workflow.operator_gate_ready`
- `real_operator_workflow.risk_gate_ready`
- `real_operator_workflow.execution_status`
- `real_operator_workflow.last_step_type`
- `real_operator_workflow.blockers[]`
- `real_operator_workflow.next_action`
- `real_operator_workflow.sources[]`

Этот surface:
- не даёт UI authority;
- не исполняет REAL actions;
- не изменяет runtime/state;
- служит только для stabilized operator-facing workflow digest.

UI также может отображать behavior change control surface как read-only diagnostics:
- `real_behavior_change_control.status`
- `real_behavior_change_control.checkpoint`
- `real_behavior_change_control.requires_attention`
- `real_behavior_change_control.summary`
- `real_behavior_change_control.primary_reason_code`
- `real_behavior_change_control.recommended_operator_action`
- `real_behavior_change_control.sources_checked[]`

Этот surface:
- не даёт UI authority;
- не исполняет REAL actions;
- не изменяет runtime/state;
- служит только для behavioral drift / parity diagnostics.

UI также может отображать operator explain summary surface как read-only diagnostics:
- `operator_explain_summary.status`
- `operator_explain_summary.operator_priority`
- `operator_explain_summary.requires_attention`
- `operator_explain_summary.headline`
- `operator_explain_summary.summary`
- `operator_explain_summary.primary_reason_code`
- `operator_explain_summary.recommended_operator_action`
- `operator_explain_summary.workflow_status`
- `operator_explain_summary.workflow_stage`
- `operator_explain_summary.workflow_intent_id`
- `operator_explain_summary.workflow_execution_status`
- `operator_explain_summary.workflow_last_step_type`
- `operator_explain_summary.workflow_blockers[]`
- `operator_explain_summary.workflow_actions_preview[]`
- `operator_explain_summary.workflow_checkpoint`
- `operator_explain_summary.workflow_ready_for_execution`
- `operator_explain_summary.workflow_next_action`
- `operator_explain_summary.behavior_checkpoint`
- `operator_explain_summary.behavior_requires_attention`
- `operator_explain_summary.behavior_summary`
- `operator_explain_summary.sources[]`

Этот surface:
- не даёт UI authority;
- не изменяет runtime/state;
- не управляет execution / incident / replay pipeline;
- служит только для compact operator-facing explain UX.
- desktop shell Strategies tab может использовать `operator_attention_surface` как shell-level explain-first focus bridge и `operator_explain_summary` как explain-first entry digest перед детальным Explain panel, оставаясь строго read-only.
- desktop shell Strategies tab может дополнительно рендерить отдельный read-only panel `Strategy Intelligence`, если его содержимое строится только из `snapshot.status.strategy_intelligence` и не создаёт execution authority.
- desktop shell может давать per-panel inspect affordances `OPEN` / `COPY`, если они открывают или копируют уже отображённый read-only panel text без runtime/state writes и без side-effects вне локального clipboard/detail view.

UI также может отображать strategy intelligence surface как read-only diagnostics:
- `strategy_intelligence.version`
- `strategy_intelligence.status`
- `strategy_intelligence.outcomes_count`
- `strategy_intelligence.strategies_count`
- `strategy_intelligence.max_active_strategies`
- `strategy_intelligence.top_strategies[]`
- `strategy_intelligence.scores`
- `strategy_intelligence.selection_decisions[]`
- `strategy_intelligence.summary`

Этот surface:
- не даёт UI authority;
- не изменяет runtime/state;
- не запускает strategy selection execution path;
- служит только для operator-visible ranking / selection diagnostics.

UI также может отображать strategy signaling surface как read-only diagnostics:
- `strategy_signaling.version`
- `strategy_signaling.status`
- `strategy_signaling.signal_generation_mode`
- `strategy_signaling.feature_snapshot`
- `strategy_signaling.regime`
- `strategy_signaling.signals[]`
- `strategy_signaling.top_signal`
- `strategy_signaling.primary_reason_code`
- `strategy_signaling.recommended_operator_action`
- `strategy_signaling.summary`
- `strategy_signaling.sources_checked[]`

Этот surface:
- не даёт UI authority;
- не изменяет runtime/state;
- не пишет `real_strategy_signal`;
- не запускает execution path;
- служит только для operator-visible signaling diagnostics.

UI также может дополнительно рендерить отдельный read-only panel `Strategy Signaling`,
если его содержимое строится только из `snapshot.status.strategy_signaling`
и не создаёт execution authority.

UI также может отображать REAL final acceptance surface как read-only diagnostics:
- `real_final_acceptance.version`
- `real_final_acceptance.status`
- `real_final_acceptance.release_line`
- `real_final_acceptance.autonomous_trading_ready`
- `real_final_acceptance.strategy_scope`
- `real_final_acceptance.operator_mode`
- `real_final_acceptance.execution_mode`
- `real_final_acceptance.workflow_status`
- `real_final_acceptance.execution_status`
- `real_final_acceptance.operator_gate_ready`
- `real_final_acceptance.risk_reason_code`
- `real_final_acceptance.signaling_status`
- `real_final_acceptance.top_strategy_id`
- `real_final_acceptance.performance_status`
- `real_final_acceptance.performance_checkpoint`
- `real_final_acceptance.latency_decision`
- `real_final_acceptance.latency_reason_code`
- `real_final_acceptance.batching_mode`
- `real_final_acceptance.cancel_replace_mode`
- `real_final_acceptance.overload_protection_status`
- `real_final_acceptance.primary_reason_code`
- `real_final_acceptance.recommended_operator_action`
- `real_final_acceptance.summary`
- `real_final_acceptance.sources_checked[]`

Этот surface:
- не даёт UI authority;
- не изменяет runtime/state;
- не запускает execution path;
- не включает hidden batching;
- не включает hidden cancel/replace;
- служит только для operator-visible final acceptance diagnostics.

UI также может дополнительно рендерить отдельный read-only panel `REAL Final Acceptance`,
если его содержимое строится только из `snapshot.status.real_final_acceptance`
и не создаёт execution authority.

UI также может отображать explain readiness surface как read-only diagnostics:
- `explain_readiness.status`
- `explain_readiness.ready`
- `explain_readiness.coverage_ratio`
- `explain_readiness.missing_surfaces[]`
- `explain_readiness.summary`
- `explain_readiness.primary_reason_code`
- `explain_readiness.recommended_operator_action`
- `explain_readiness.surfaces_checked[]`

Этот surface:
- не даёт UI authority;
- не изменяет runtime/state;
- не управляет execution / incident / replay pipeline;
- служит только для readiness / operator trust UX.

UI также может отображать explain completeness surface как read-only diagnostics:
- `explain_completeness.status`
- `explain_completeness.coverage_ratio`
- `explain_completeness.missing_dimensions[]`
- `explain_completeness.summary`
- `explain_completeness.primary_reason_code`
- `explain_completeness.recommended_operator_action`
- `explain_completeness.dimensions_checked[]`

Этот surface:
- не даёт UI authority;
- не изменяет runtime/state;
- не управляет execution / incident / replay pipeline;
- служит только для completeness / operator trust UX.

UI также может отображать explain source matrix surface как read-only diagnostics:
- `explain_source_matrix.status`
- `explain_source_matrix.coverage_ratio`
- `explain_source_matrix.missing_sources[]`
- `explain_source_matrix.summary`
- `explain_source_matrix.primary_reason_code`
- `explain_source_matrix.recommended_operator_action`
- `explain_source_matrix.sources_checked[]`
- `explain_source_matrix.source_statuses{}`

Этот surface:
- не даёт UI authority;
- не изменяет runtime/state;
- не управляет execution / incident / replay pipeline;
- служит только для source provenance / operator trust UX.

UI также может отображать explain reason registry coverage surface как read-only diagnostics:
- `explain_reason_registry_coverage.status`
- `explain_reason_registry_coverage.coverage_ratio`
- `explain_reason_registry_coverage.missing_reason_codes[]`
- `explain_reason_registry_coverage.summary`
- `explain_reason_registry_coverage.primary_reason_code`
- `explain_reason_registry_coverage.recommended_operator_action`
- `explain_reason_registry_coverage.reason_codes_checked[]`
- `explain_reason_registry_coverage.covered_reason_codes[]`

Этот surface:
- не даёт UI authority;
- не изменяет runtime/state;
- не управляет execution / incident / replay pipeline;
- служит только для reason coverage / operator trust UX.

UI также может отображать explain freshness surface как read-only diagnostics:
- `explain_freshness.status`
- `explain_freshness.snapshot_age_sec`
- `explain_freshness.snapshot_age_bucket`
- `explain_freshness.latest_signal_age_sec`
- `explain_freshness.latest_signal_age_bucket`
- `explain_freshness.summary`
- `explain_freshness.primary_reason_code`
- `explain_freshness.recommended_operator_action`
- `explain_freshness.sources_checked[]`

Этот surface:
- не даёт UI authority;
- не изменяет runtime/state;
- не управляет execution / incident / replay pipeline;
- служит только для freshness / operator trust UX.

UI также может отображать recovery wizard surface как read-only diagnostics:
- `recovery_wizard.status`
- `recovery_wizard.wizard_step`
- `recovery_wizard.headline`
- `recovery_wizard.summary`
- `recovery_wizard.primary_reason_code`
- `recovery_wizard.recommended_operator_action`
- `recovery_wizard.next_steps[]`
- `recovery_wizard.navigation_hints[]`
- `recovery_wizard.sources_checked[]`

Этот surface:
- не даёт UI authority;
- не изменяет runtime/state;
- не инициирует execution;
- служит только для read-only guided recovery diagnostics.

UI также может отображать position recovery surface как read-only diagnostics:
- `position_recovery.status`
- `position_recovery.recovery_source`
- `position_recovery.positions_detected`
- `position_recovery.positions_recovered`
- `position_recovery.recovery_confidence`
- `position_recovery.inconsistencies[]`
- `position_recovery.warnings[]`
- `position_recovery.summary`
- `position_recovery.primary_reason_code`
- `position_recovery.recommended_operator_action`
- `position_recovery.sources_checked[]`

Этот surface:
- не даёт UI authority;
- не изменяет runtime/state;
- не инициирует execution;
- служит только для read-only restart recovery diagnostics.

UI также может отображать REAL strategy kernel surfaces как read-only diagnostics:

### `real_strategy_operator_mode`
- `real_strategy_operator_mode.status`
- `real_strategy_operator_mode.manage_only_enabled`
- `real_strategy_operator_mode.autotrade_enabled`
- `real_strategy_operator_mode.new_entries_allowed`
- `real_strategy_operator_mode.allowed_actions[]`
- `real_strategy_operator_mode.summary`

### `real_strategy_triple`
- `real_strategy_triple.status`
- `real_strategy_triple.items_count`
- `real_strategy_triple.summary`
- `real_strategy_triple.items[]`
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

### `real_orphan_positions`
- `real_orphan_positions.status`
- `real_orphan_positions.items_count`
- `real_orphan_positions.summary`
- `real_orphan_positions.items[]`

### `real_strategy_manual_assets`
- `real_strategy_manual_assets.status`
- `real_strategy_manual_assets.items_count`
- `real_strategy_manual_assets.summary`
- `real_strategy_manual_assets.items[]`

### `real_strategy_ambiguous_ownership`
- `real_strategy_ambiguous_ownership.status`
- `real_strategy_ambiguous_ownership.items_count`
- `real_strategy_ambiguous_ownership.summary`
- `real_strategy_ambiguous_ownership.items[]`

### `portfolio_ownership_summary`
- `portfolio_ownership_summary.status`
- `portfolio_ownership_summary.total_equity_usd`
- `portfolio_ownership_summary.free_capital_usd`
- `portfolio_ownership_summary.reserved_capital_usd`
- `portfolio_ownership_summary.capital_by_strategy[]`
- `portfolio_ownership_summary.strategy_owned_assets_count`
- `portfolio_ownership_summary.manual_assets_count`
- `portfolio_ownership_summary.orphan_assets_count`
- `portfolio_ownership_summary.ambiguous_assets_count`
- `portfolio_ownership_summary.service_assets_count`
- `portfolio_ownership_summary.dust_assets_count`
- `portfolio_ownership_summary.manage_only_enabled`
- `portfolio_ownership_summary.autotrade_enabled`
- `portfolio_ownership_summary.summary`

### `real_strategy_operator_summary`
- `real_strategy_operator_summary.status`
- `real_strategy_operator_summary.instances_count`
- `real_strategy_operator_summary.attention_count`
- `real_strategy_operator_summary.safe_to_resume_count`
- `real_strategy_operator_summary.protection_alerts_count`
- `real_strategy_operator_summary.recovery_alerts_count`
- `real_strategy_operator_summary.summary`
- `real_strategy_operator_summary.recommended_operator_action`
- `real_strategy_operator_summary.strategy_requires_attention`
- `real_strategy_operator_summary.included_in_operator_attention`
- `real_strategy_operator_summary.attention_source_scope`

### `real_strategy_instances`
- `real_strategy_instances.status`
- `real_strategy_instances.instances_count`
- `real_strategy_instances.summary`
- `real_strategy_instances.items[]`
  - `strategy_id`
  - `instance_id`
  - `state`
  - `symbols`
  - `owned_assets_count`
  - `owned_orders_count`
  - `protective_orders_count`
  - `owner_type`
  - `ownership_status`
  - `takeover_required`
  - `safe_to_resume`
  - `last_updated_utc`

### `real_strategy_ownership`
- `real_strategy_ownership.status`
- `real_strategy_ownership.items_count`
- `real_strategy_ownership.summary`
- `real_strategy_ownership.items[]`
  - `strategy_id`
  - `instance_id`
  - `owner_type`
  - `owner_strategy_id`
  - `owner_instance_id`
  - `ownership_status`
  - `takeover_required`
  - `details`

### `real_strategy_protection`
- `real_strategy_protection.status`
- `real_strategy_protection.items_count`
- `real_strategy_protection.summary`
- `real_strategy_protection.items[]`
  - `instance_id`
  - `strategy_id`
  - `state`
  - `protection_status`
  - `protective_orders_count`
  - `open_protective_orders_count`
  - `missing_protective_order_ids`
  - `real_strategy_protection.items[].offline_protective_fill_detected`
  - `real_strategy_protection.items[].triggered_protective_order_ids_count`
  - `recommended_action`

### `real_strategy_recovery`
- `real_strategy_recovery.status`
- `real_strategy_recovery.items_count`
- `real_strategy_recovery.summary`
- `real_strategy_recovery.items[]`
  - `instance_id`
  - `strategy_id`
  - `reconcile_status`
  - `safe_to_resume`
  - `owned_confidence`
  - `external_mutation_detected`
  - `recommended_action`
  - `real_strategy_recovery.items[].snapshot_freshness_status`
  - `real_strategy_recovery.items[].snapshot_age_sec`
  - `real_strategy_recovery.items[].state_age_sec`
  - `real_strategy_recovery.items[].protective_status`
  - `real_strategy_recovery.items[].offline_protective_fill_detected`
  - `real_strategy_recovery.items[].triggered_protective_order_ids_count`
  - `details`

Эти surfaces:
- не дают UI authority;
- не изменяют runtime/state;
- не инициируют execution;
- служат только для persisted strategy/recovery visibility в operator cockpit.

UI также может отображать performance contracts surface как read-only diagnostics:
- `performance_contracts.status`
- `performance_contracts.contract_mode`
- `performance_contracts.checkpoint`
- `performance_contracts.requires_attention`
- `performance_contracts.cold_start_budget_sec`
- `performance_contracts.ram_budget_mb`
- `performance_contracts.ui_fps_budget`
- `performance_contracts.enforcement_status`
- `performance_contracts.cold_start_contract_ok`
- `performance_contracts.memory_contract_ok`
- `performance_contracts.ui_fps_contract_ok`
- `performance_contracts.enforcement_summary`
- `performance_contracts.summary`
- `performance_contracts.primary_reason_code`
- `performance_contracts.recommended_operator_action`
- `performance_contracts.sources_checked[]`

Этот surface:
- не даёт UI authority;
- не изменяет runtime/state;
- не инициирует execution;
- служит только для read-only performance diagnostics scaffold поверх уже существующих monitoring/explain surfaces.

UI также может отображать monitoring state surface как read-only diagnostics:
- `monitoring_state.status`
- `monitoring_state.headline`
- `monitoring_state.summary`
- `monitoring_state.primary_reason_code`
- `monitoring_state.recommended_operator_action`
- `monitoring_state.snapshot_freshness`
- `monitoring_state.explain_readiness`
- `monitoring_state.explain_freshness`
- `monitoring_state.notifications_highest_severity`
- `monitoring_state.focus_areas[]`
- `monitoring_state.requires_operator_attention`

Этот surface:
- не даёт UI authority;
- не изменяет runtime/state;
- не управляет execution / incident / replay pipeline;
- служит только для агрегированного monitoring / operator-attention UX.

UI также может отображать centralized observability layer surface как read-only diagnostics:
- `observability_layer.status`
- `observability_layer.headline`
- `observability_layer.summary`
- `observability_layer.primary_reason_code`
- `observability_layer.recommended_operator_action`
- `observability_layer.monitoring_status`
- `observability_layer.cold_start_status`
- `observability_layer.highest_notification_severity`
- `observability_layer.notifications_count`
- `observability_layer.activity_items_count`
- `observability_layer.incident_timeline_items`
- `observability_layer.recent_event_types[]`
- `observability_layer.recent_notification_codes[]`
- `observability_layer.focus_streams[]`
- `observability_layer.sources[]`

Этот surface:
- не даёт UI authority;
- не изменяет runtime/state;
- не управляет execution / incident / replay pipeline;
- служит только для centralized observability / operator diagnostics UX.
- desktop shell Market tab может использовать `observability_layer` как read-only centralized observability digest между System Status Summary и Monitoring State.
---

### V-2. Диагностика не скрывается

- Ошибки и деградации:
  - не маскируются
  - не “сглаживаются”
  - не скрываются ради UX

Честность важнее комфорта.

---

### V-3. Ограничения отображения логов в UI

UI обязан:
- отображать диагностические сообщения **в пределах экрана**
- использовать короткие строки
- применять trimming / обрезку длинных сообщений
- применять throttling при высоком потоке событий

UI **не должен**:
- выводить сообщения, разрушающие layout
- допускать “вылазящие” за экран логи
- блокировать интерфейс из-за диагностики

Цель:
- сохранение читаемости
- честная, но контролируемая диагностика

---

### Pending Changes UX (v0.8.x)

Настройки изменяются в режиме pending.

Алгоритм:

edit setting
→ pending
→ Apply
→ setting becomes active

UI обязан показывать наличие несохранённых изменений.

---

## VI. Performance & Stability

### VI-1. UI не должен мешать системе

- UI не блокирует core/real
- UI не создаёт backpressure
- UI может быть отключён без остановки системы

---

### VI-2. Headless — допустимый режим

- Система обязана работать без UI
- UI не является обязательным компонентом исполнения

### VI-3 UI Session Restore (v0.8.x)

Допустимо сохранять состояние интерфейса:

- открытые вкладки
- выбранные инструменты
- zoom графиков
- layout интерфейса

Это не влияет на runtime state.

### VI-4 Desktop GUI Shell (v0.8.x)

Desktop GUI допустим как read-only presentation shell оператора.

Desktop GUI:

- читает только runtime-artifacts и snapshot/status surfaces;
- не имеет права менять runtime state;
- не имеет права инициировать execution, policy mutation или storage mutation;
- может поддерживать локальное UI session state вне runtime-artifacts;
- может обновляться polling/refresh-циклом, если цикл не создаёт side effects и не блокирует core/real.

Desktop GUI остаётся presentation-only consumer'ом наблюдаемости системы.

---

## VII. Ограничения UI

Полный перечень запрещённых практик
и ограничений роли UI
зафиксирован в **INVARIANTS.md**.

---

## VIII. Изменения UI-контракта

- Любые изменения роли UI:
  - требуют Governance Decision
  - должны быть отражены в этом документе
- UI не может “постепенно” брать на себя новые роли

---

## Итог

UI MontrixBot — это:
- прозрачное окно в систему
- интерфейс ответственности человека
- инструмент объяснимости

UI является интерфейсом объяснимости и ответственности человека.

---

## Appendix — UI Data Contract (Runtime)

UI работает **только** с read-only runtime-данными.

### Обязательные runtime-файлы

| Файл | Назначение |
|-----|-----------|
| status.json | Текущее состояние системы (schema-versioned; CoreSnapshot) |
| events.jsonl | Поток событий и причин |
| decisions.jsonl | Решения и отказы |
| trades.jsonl | Факты исполнения (если есть) |

Примечание по `status.json`:
- верхний уровень является schema-versioned (`schema_version`);
- UI должен игнорировать неизвестные поля и работать в read-only режиме;
- legacy snapshot без `schema_version` может встречаться (v0) и трактуется как совместимый после миграции (это ответственность runtime reader, не UI).
### Обязательные поля событий

- ts_utc — UTC-время события
- type — тип события
- reason_code — причина
- why_not — причина отказа (если применимо)
- source — SIM / REAL / POLICY
- correlation_id — связка событий

UI:
- не модифицирует данные
- не “лечит” пропуски
- отображает `why_not` без интерпретации
