# SSOT — MontrixBot v1.0.47
Дата фиксации: 2026-03-29
Статус документа: канонический SSOT
---
## Статус
Архитектурное правило: SSOT фиксирует только ближайшую стадию roadmap.
Функциональность следующих стадий описывается как контекст, но не как Next.
- Активная стадия: 🚧 1.0.x — First Real Product Release Line
- Предыдущая стадия (завершена): 🧪 0.9.x — Product Hardening
- Бизнес-логики (product-grade): ограниченная; допускается одна REAL-стратегия `rocket_2_anchors` в controlled/autotrade режиме при сохранении observability-first и fail-closed discipline.
- Реальное исполнение (REAL): gated и fail-closed по умолчанию; в рамках стадии 1.0.x допускаются controlled REAL trading и bounded autotrading для одной REAL-стратегии. В версии v1.0.3 system-initiated execution path разрешён только для `rocket_2_anchors` при `MB_REAL_AUTOTRADE_ENABLED=1`, `MB_REAL_ARMED=1`, policy/risk allow и exec_token=true. Unattended multi-strategy execution запрещён.
---

## Гарантии этой версии
- система остаётся полностью детерминированной
- UI остаётся read-only (execution через intent только)
- snapshot / status / event surfaces являются единственным источником правды
- отсутствуют silent decisions
- поведение системы наблюдаемо и объяснимо (explain-first)
- сохраняется строгая изоляция слоёв (core / sim / real / ui)
---

## Назначение SSOT v1.0.47
- фиксирует Portfolio panel compact balance summary hotfix: desktop `Portfolio` panel теперь показывает compact `balance_summary`, детерминированно выведенный только из already-existing `snapshot.status.real_portfolio`.
- фиксирует read-only portfolio visibility hardening: per-asset строки `balances[]` теперь могут явно показывать `usd_value`, если этот snapshot-built valuation уже присутствует в `real_portfolio`.
- фиксирует authority boundary v1.0.47: patch не добавляет UI network calls, write authority, execution authority или новый non-snapshot data path; top `BALANCE` badge и `Portfolio` panel остаются согласованными projection-слоями поверх одного и того же snapshot surface.
- v1.0.47 является release-acceptance hotfix в линии 1.0.x после завершения плана `8 патчей = 100%`.
---

## Next
**Стадия:** 🚧 1.0.x — First Real Product Release Line
Цель: доведение системы до первого минимального real-money релиза в рамках линии 1.0.x (не обязательно версия 1.0.0).
Фокус стадии:
✅ DONE v1.0.47 - Portfolio panel compact balance summary hotfix — desktop `Portfolio` panel теперь показывает snapshot-derived compact `balance_summary` и per-asset `usd_value`, что выравнивает operator-visible portfolio panel с canonical top `BALANCE` badge без добавления UI network/write authority
✅ DONE v1.0.45 - ML / Signaling Foundation v1 — в `real/` добавлены `strategy_features`, `strategy_regime`, `strategy_signal_scoring`, `strategy_signaling`, а `snapshot.status.strategy_signaling` теперь публикует deterministic regime-aware signaling diagnostics без изменения execution / recovery / allocator authority
✅ DONE v1.0.44 - Desktop panel inspection hardening v1 — desktop shell панели получили read-only `OPEN` / `COPY`, а вкладка `Strategies` теперь явно показывает `Strategy Intelligence`, что делает длинные snapshot-derived surfaces операторски проверяемыми без изменения execution authority
✅ DONE v1.0.43 - Strategy Intelligence Layer v1 — в `real/` добавлены `strategy_outcomes`, `strategy_scoring`, `strategy_ranking`, `strategy_selection`, а `snapshot.status.strategy_intelligence` теперь публикует deterministic top-strategy ranking и bounded selection decisions без изменения execution / recovery / allocator authority
✅ DONE v1.0.42 - Archive / Allocator / Final Base Acceptance v1 — persisted REAL strategy state разделён на active/archive, terminal instances автоматически архивируются, allocator reservation одного `instance_id` стал upsert-операцией, а reuse того же `instance_id` для другой стратегии fail-closed отклоняется через `RESERVE_INSTANCE_STRATEGY_MISMATCH`
✅ DONE v1.0.41 - Recovery / Protective / Offline Hardening v1 — recovery/reconcile path теперь fail-closed surfaced stale/offline/timeout scenarios через `ENTRY_TIMEOUT`, `RECOVERY_TIMEOUT`, `RECONCILE_DATA_TOO_OLD`, `PROTECTIVE_TRIGGERED_OFFLINE`, а recovery/protection surfaces публикуют hardening fields `snapshot_freshness_status`, `snapshot_age_sec`, `state_age_sec`, `offline_protective_fill_detected`, `triggered_protective_order_ids_count`
✅ DONE v1.0.40 - Operator / Snapshot / UI Completion v1 — snapshot/status теперь публикует `real_strategy_operator_mode`, `real_strategy_triple`, `real_orphan_positions`, `real_strategy_manual_assets`, `real_strategy_ambiguous_ownership`, `portfolio_ownership_summary`, а `real_strategy_operator_summary` дополнительно показывает strategy/operator-attention alignment bridge
✅ DONE v1.0.39 - Rocket+2Anchors Full Decomposition v1 — strategy-specific sizing / recovery / events вынесены в отдельные модули `rocket2_anchor_sizing`, `rocket2_anchor_recovery`, `rocket2_anchor_events`, а `rocket2_anchor_handler` теперь остаётся orchestration-only слоем поверх foundation v1
✅ DONE v1.0.38 - Generic REAL Foundation v1 — в `real/` введены отдельные foundation-модули sizing / order-planning / protection / events / locks / allocator / state-migrations, а `RealIntent` получил first-class correlation fields и persisted strategy state теперь проходит explicit compatibility gate при загрузке
- Текущий согласованный план 8/8 завершён полностью; линия 1.0.x переведена в release-acceptance / operator-rollout mode.
- Новые roadmap patches в рамках этого SSOT не определяются; дальнейшие изменения допускаются только как отдельный следующий план или как явные hotfix-патчи с новой версией.
✅ DONE v1.0.37 - REAL Strategy Operator Summary surface v1 — snapshot/status теперь публикует aggregated read-only `real_strategy_operator_summary`, а live dashboard и вкладка `Strategies` показывают `REAL Strategy Summary` как operator-facing cohesion block поверх already-existing REAL strategy detail surfaces
✅ DONE v1.0.36 - desktop Strategies wiring for existing REAL Strategy surfaces — вкладка `Strategies` теперь явно публикует `REAL Strategy Instances`, `REAL Strategy Ownership`, `REAL Strategy Protection`, `REAL Strategy Recovery`, которые уже были реализованы на уровне snapshot/renderers, но не были подключены в desktop UI
✅ DONE v1.0.35 - protective-order linkage v1 + protective-missing reconcile classification — `StrategyInstanceState` расширен `protective_orders[]`, `rocket_2_anchors` handler seed-ит STOP/TP linkage per leg, snapshot/UI публикуют read-only `real_strategy_protection`, а reconcile fail-closed помечает `PROTECTIVE_MISSING` и `RESTORE_PROTECTION`, если позиция есть без active protection
✅ DONE v1.0.34 - ownership layer v1 + persisted ownership barrier — `StrategyInstanceState` расширен ownership block, `rocket_2_anchors` handler seed-ит strategy ownership, snapshot/UI публикуют read-only ownership visibility, а continuation lifecycle больше не проходит к execution без подтверждённого ownership или explicit takeover
✅ DONE v1.0.33 - persisted reconcile barrier in execution path — continuation lifecycle (`MANAGE` / `RESTORE` / `REPLACE` / `CLOSE`) теперь не может пройти к execution, если persisted recovery не подтверждает `safe_to_resume=true` и `reconcile_status=OK`; execution-request telemetry публикует reconcile gate truth как operator-visible diagnostics
✅ DONE v1.0.32 - reconcile engine v1 (detect + classify + persist) — generic REAL recovery engine теперь умеет строить persisted `StrategyRecoveryView` из exchange snapshot и сохранять reconcile outcome обратно в `StrategyInstanceState`; snapshot/UI продолжают показывать read-only recovery truth без corrective trading actions
✅ DONE v1.0.31 - persisted recovery metadata + REAL strategy kernel visibility — `StrategyInstanceState` расширен recovery block, `rocket_2_anchors` handler seed-ит recovery=PENDING, а snapshot/UI публикуют read-only surfaces `real_strategy_instances` и `real_strategy_recovery` для operator-facing visibility без execution authority
✅ DONE v1.0.30 - legacy producer cleanup + execution-permit contract sync — удалён дублирующий legacy basename `real/rocket_2_anchors_strategy.py`, legacy/tests переведены на стабильный wrapper `real/strategies/rocket_2_anchors_strategy.py`, а runner test синхронизирован с обязательным `runtime/execute/<intent_id>.json` execution-permit token
✅ DONE v1.0.29 - strategy-specific `rocket_2_anchors` layer (FSM contract + instance-aware handler + registry-based runner integration) — введён отдельный stateful handler для `rocket_2_anchors`, intent production теперь несёт `instance_id/origin_state/target_state/client_order_id_prefix`, а runner вызывает strategy handler через registry без прямой жёсткой сцепки
✅ DONE v1.0.28 - generic REAL strategy foundation (instance/runtime/state-store/registry/exchange-snapshot/recovery + recovery-facing adapter API) — в `real/` выделен базовый stateful strategy kernel для 1.0.x и расширен `BinanceSpotAdapter` методами recovery/readback без ослабления SAFE/fail-closed discipline
✅ DONE v1.0.1 - controlled реальные торги (operator-controlled, fail-closed) — REAL executor supports controlled live-submit path via Binance Spot while preserving skeleton path and fail-closed gates
✅ DONE v1.0.3 - bounded autotrading для одной real стратегии (system-initiated, deny-by-default вне explicit allow) — bounded autotrade path enabled only for `rocket_2_anchors` with explicit autotrade flag, policy/risk gates and exec_token
✅ DONE v1.0.5 - полноценная UI-наблюдаемость и operator cockpit (UI остаётся read-only относительно runtime/state и direct execution side-effects) — desktop shell upgraded from monolithic diagnostic text panes to a chart-first operator cockpit grid with a read-only control surface, Market-centered REAL positions/trades/portfolio visibility, and snapshot-only panel composition
✅ DONE v1.0.7 - визуальный operator cockpit UI pass (tabs / badges / terminal-style panels / stable selected tab on refresh) — desktop shell upgraded to a more trading-terminal presentation with stronger visual hierarchy and no forced tab reset after refresh
✅ DONE v1.0.8 - modern trading terminal pass (compact market strip / market-first cockpit / reduced text density on primary screen / stronger operator signal hierarchy) — desktop shell now exposes a dedicated market terminal strip, removes decorative theme noise from the primary Market screen, and strengthens terminal-style market focus without changing execution or runtime authority
✅ DONE v1.0.6 - упрощение control-surface (SIM Start/Stop и REAL Start/Stop как основные) — desktop cockpit surface and top toolbar now prioritize trading-bot style START/STOP controls, market/runtime badges, and chart-first operator hierarchy while preserving read-only authority boundaries
✅ DONE v1.0.9 - двойное подтверждение REAL-режима — operator-visible dual-confirm contract is now explicit in snapshot.status workflow surfaces (`confirm_status` + `execution_permit_status`) and missing execution-permit is reported as `WAIT_EXECUTE_PERMIT` / `EXECUTE_PERMIT_MISSING`
✅ DONE v1.0.4 - таблицы позиций / сделок (UI) — event-backed `real_positions_surface` / `real_trades_surface` rendered in live dashboard as read-only REAL cockpit panels
✅ DONE v1.0.10 - terminal-first read-only account balance check (`USDT` / `BNB` / `BTC`) через существующий operator CLI — `exchange_connection_wizard_cli.py` now supports gated `--balances` output and terminal-readable balance block without changing UI/runtime authority
✅ DONE v1.0.11 - persistent read-only real account balance in desktop top control strip (`USDT: ... | BNB: ... | BTC: ...`) + local `.env` support for operator keys — UI now renders compact balance from `snapshot.status.real_portfolio`, while explicit operator paths can load local `.env` without changing execution authority
✅ DONE v1.0.12 - explicit desktop snapshot pump for continuous live balance visibility + Windows-safe dotenv snapshot test cleanup — `scripts.ui_live --desktop --snapshot-loop-ms ...` now keeps snapshot/status fresh from scripts layer without giving UI write authority, docs include an explicit `.env` operator recipe, and the Windows cleanup failure in the dotenv snapshot test is fixed
✅ DONE v1.0.13 - dotenv isolation hotfix for bootstrap/tests + compact narrow-screen balance badge — local `.env` no longer leaks through global `build_core_services(...)`, explicit snapshot/operator paths still support `.env`, test isolation is restored, and the desktop top strip now uses a compact balance badge that fits narrow screens better
✅ DONE v1.0.14 - broader dotenv contamination fix for direct `build_snapshot(...)` calls — snapshot builder now uses explicit opt-in `load_local_env=True` only for operator entrypoints, restoring full test isolation even when a real `.env` is present in the project root
✅ DONE v1.0.15 - residual test-suite shell ENV hardening for SAFE/SIM expectations — snapshot and real intent runner tests now pin their own SAFE baseline explicitly instead of depending on ambient operator shell variables
✅ DONE v1.0.16 - read-only provenance/freshness diagnostics for real portfolio snapshot + desktop Portfolio panel — `snapshot.status.real_portfolio` now carries `fetched_at_utc` and `fetch_latency_ms`, and the desktop Portfolio panel renders these snapshot-only fields for operator trust without adding UI writes or direct network calls
✅ DONE v1.0.17 - desktop shell screen-fit hardening for `1920x1080` / `125%` display-scale screens — desktop startup geometry is now constrained to the available screen/work area, top control strip and market strip wrap to multiple rows when needed, and the desktop header adapts to window width without changing UI authority boundaries
✅ DONE v1.0.18 - desktop shell startup hotfix for wrapped toolbar / market strip render loops — badge label/value rendering is now performed inside the correct inner loop for each wrapped row item, eliminating the startup crash on `python -m ui.app` after v1.0.17 screen-fit changes
✅ DONE v1.0.20 - desktop shell first-paint stabilization for startup UX — desktop window now stays hidden until the first full `_refresh()` and layout pass complete, reducing placeholder / partial-toolbar startup artifacts during `python -m ui.app`
✅ DONE v1.0.21 - desktop shell stable refresh rendering without destructive repaint on unchanged data — refresh loop now skips toolbar / market strip rebuilds and text-panel rewrites when effective snapshot-derived presentation has not changed, eliminating recurring flicker and partial repaint artifacts on every poll cycle
✅ DONE v1.0.22 - desktop shell active-tab-only redraw + hidden verbose header — verbose top header is removed from desktop layout, refresh renders only the active notebook tab, and tab changes trigger immediate redraw only for the selected tab, eliminating remaining jump/flicker during poll refresh and tab switching
✅ DONE v1.0.23 - desktop shell compact/stable notebook tab bar — notebook tabs now use compact padding/font and no longer use selected expand-map, producing a denser tab bar and eliminating selected-tab geometry jump during tab switching
✅ DONE v1.0.24 - desktop shell deterministic fixed top-strip grouping — top toolbar now renders in two fixed rows (`SIM/REAL/SAFE/ARMED/BLOCKERS` then `TF/MONITOR/SNAPSHOT/REAL/BALANCE`), while `SYMBOL` is moved to the market strip row to preserve a stable market-first cockpit layout
✅ DONE v1.0.25 - canonical desktop entrypoint `python -m ui.app` now keeps snapshot/status fresh for live balances — `ui.app.main()` enables the scripts-layer desktop snapshot pump by default (`snapshot_loop_ms=2000`), so REAL portfolio balances refresh automatically after BUY/SELL without giving the UI any write authority
✅ DONE v1.0.26 - compact aggregated live balance badge with TOTAL / BTC / BNB USD projections — `real_portfolio.balances[]` now carries snapshot-built `usd_value` where available, and the desktop `BALANCE` badge renders `$TOTAL | USDT | BTC (if >0) | BNB (always) | +N ASSETS ($...)` without adding any UI-layer network authority
✅ DONE v1.0.27 - snapshot-built REAL portfolio USD totals (`raw` + `display`) for canonical balance rendering —  `real_portfolio` now carries `portfolio_total_usd_raw` and `portfolio_total_usd_display`; desktop `BALANCE` badge prefers snapshot-built `portfolio_total_usd_display`, and desktop `Portfolio` panel may show both totals without adding UI authority
- полная реализация одной боевой real стратегии Strategy: Rocket + 2 Anchors из документа STRATEGY_CATALOG.md со всеми ее настройками и параметрами.
- SAFE / Kill-Switch / Rollback
- explain и replay (explain-first)
- live monitoring (read-only sync)
- explain-driven decision analysis
- свечной график (OHLC), таймфреймы: Tick / 1m / 5m / 15m / 1h / 3h
- EMA20 / EMA50, RSI, MACD
- toast-уведомления в UI
- portfolio dashboard (единый экран)
- PnL-графики
- подсветка сделок на графике
- линии Entry / TP / SL (UI-only)
- first manual REAL micro-trade rollout with operator-visible live workflow digest and minimum-size USDT execution (следующий рабочий шаг после v1.0.5)

Определение минимального real-money релиза (1.0.x):
- система способна выполнять реальные сделки на бирже через REAL execution path
- допускается bounded autotrading для одной REAL-стратегии
- execution остаётся fail-closed и проходит policy / risk gates
- оператор может остановить execution через Kill-Switch / rollback surfaces
- все решения объяснимы через explain
- состояние воспроизводимо через replay
- восстановление после рестарта не приводит к рассинхронизации состояния
- UI обеспечивает полноценную операторскую наблюдаемость: portfolio / positions / trades / chart / notifications / workflow digest

Не входит в требования первого релиза:
- multi-strategy
- неограниченная автономность без operator guard rails
- масштабирование и оптимизация
- расширение продуктового scope вне одной стратегии

---

## История версий (компактно)

### v1.0.x — First Real Product Release Line
- v1.0.47 — Portfolio panel compact balance summary hotfix: desktop `Portfolio` panel now renders a canonical snapshot-derived `balance_summary` plus per-asset `usd_value` when already present in `real_portfolio`, aligning the panel with the top `BALANCE` badge without adding UI network calls, write paths, or execution authority.
- v1.0.46 — Latency / Final Acceptance v1: introduced `core/health/real_final_acceptance.py` and the read-only `snapshot.status.real_final_acceptance` surface; the single-strategy REAL stack now publishes explicit final readiness across latency, overload protection, serial batching, and explicit cancel/replace mode without changing execution, recovery, or allocator authority.
- v1.0.45 — ML / Signaling Foundation v1: introduced deterministic signaling foundation modules (`strategy_features`, `strategy_regime`, `strategy_signal_scoring`, `strategy_signaling`); `snapshot.status.strategy_signaling` now publishes read-only regime-aware signaling diagnostics without writing `real_strategy_signal` and without changing execution, recovery, or allocator authority.
- v1.0.42 — Archive / Allocator / Final Base Acceptance v1: persisted REAL strategy state is split into active and archive storage domains; terminal instances are automatically archived, allocator reservations become single-instance upserts, and reuse of the same `instance_id` across different strategies is rejected via `RESERVE_INSTANCE_STRATEGY_MISMATCH`, without adding UI or execution authority.
- v1.0.41 — Recovery / Protective / Offline Hardening v1: recovery/reconcile now fail-closed surfaces stale exchange snapshots, timeout scenarios, and offline protective triggers via `ENTRY_TIMEOUT`, `RECOVERY_TIMEOUT`, `RECONCILE_DATA_TOO_OLD`, and `PROTECTIVE_TRIGGERED_OFFLINE`; recovery/protection snapshot surfaces expose additional hardening fields without adding execution authority or runtime mutation.
- v1.0.40 — Operator / Snapshot / UI Completion v1: snapshot/status now publishes `real_strategy_operator_mode`, `real_strategy_triple`, `real_orphan_positions`, `real_strategy_manual_assets`, `real_strategy_ambiguous_ownership`, and `portfolio_ownership_summary`; live dashboard and desktop shell render these read-only operator surfaces, while `real_strategy_operator_summary` also exposes strategy/operator-attention alignment fields without adding execution authority or runtime mutation.
- v1.0.39 — Rocket+2Anchors Full Decomposition v1: extracted strategy-specific sizing, recovery, and events helpers into dedicated `real/strategies/rocket2_anchor_*` modules; `rocket2_anchor_handler` now acts as orchestration-only glue over foundation v1 while preserving the stable thin-wrapper import path and not adding UI or execution authority.
- v1.0.38 — Generic REAL Foundation v1: introduced dedicated generic modules for sizing, order planning, protection, strategy events, instance locks, capital reservation, and state migrations; `RealIntent` now carries first-class strategy correlation fields, and persisted strategy state loads through an explicit compatibility gate without adding UI or execution authority.
- v1.0.37 — REAL Strategy Operator Summary surface v1: snapshot/status now publishes aggregated read-only `real_strategy_operator_summary`, and both live dashboard and desktop `Strategies` tab render `REAL Strategy Summary` as an operator-facing cohesion block above the existing detail panels without adding execution authority or backend mutation.
- v1.0.36 — desktop Strategies wiring for existing REAL Strategy surfaces: desktop shell now renders `real_strategy_instances`, `real_strategy_ownership`, `real_strategy_protection`, and `real_strategy_recovery` inside the `Strategies` tab using already-existing read-only snapshot/render layers, without adding execution authority or backend behavior changes.
- v1.0.35 — protective-order linkage v1 + protective-missing reconcile classification: generic REAL kernel now stores first-class persisted `protective_orders[]` in `StrategyInstanceState`, seeds STOP/TP linkage for `rocket_2_anchors`, publishes read-only `real_strategy_protection` in snapshot/UI, and marks `PROTECTIVE_MISSING` / `RESTORE_PROTECTION` in reconcile when a protected active position exists without active protective orders.
- v1.0.34 — ownership layer v1 + persisted ownership barrier: generic REAL kernel now stores first-class persisted ownership metadata in `StrategyInstanceState`, seeds strategy ownership for `rocket_2_anchors`, publishes read-only ownership visibility in snapshot/UI, and blocks continuation execution with `REAL_OWNERSHIP_REQUIRED` unless the current strategy instance is the confirmed owner or explicit takeover is requested.
- v1.0.33 — persisted reconcile barrier in execution path: generic REAL intent runner now treats persisted recovery readiness as a fail-closed execution gate for strategy-instance continuation actions, emits `REAL_RECONCILE_REQUIRED` when reconcile truth is not ready, and publishes reconcile gate diagnostics in execution-request telemetry without adding corrective trading authority.
- v1.0.32 — reconcile engine v1 (detect + classify + persist): generic REAL recovery engine now converts exchange-backed reconcile results into persisted `StrategyRecoveryView`, stores them back into `StrategyInstanceState`, introduces first-class reconcile outcomes (`OK` / `PARTIAL` / `DIVERGED` / `EXTERNAL_MUTATION` / `UNSAFE`), and keeps snapshot/UI strictly read-only without corrective trading actions.
- v1.0.31 — persisted recovery metadata + REAL strategy kernel visibility: `StrategyInstanceState` now carries optional read-only recovery metadata, `rocket_2_anchors` seeds `recovery=PENDING` for new persisted instances, and snapshot/UI publish `real_strategy_instances` + `real_strategy_recovery` as operator-facing read-only surfaces without adding execution authority.
- v1.0.30 — legacy producer cleanup + execution-permit contract sync: removed duplicate filename `real/rocket_2_anchors_strategy.py`, kept `real/strategies/rocket_2_anchors_strategy.py` as the stable compatibility wrapper/import path, and updated legacy runner coverage so human execution lifecycle tests create both confirm token and mandatory execution-permit token in line with the current REAL contract.
- v1.0.27 — snapshot-built REAL portfolio USD totals: `snapshot.status.real_portfolio` now carries `portfolio_total_usd_raw` and `portfolio_total_usd_display` in addition to per-asset `balances[].usd_value`; desktop `BALANCE` badge prefers the snapshot-built display total, and desktop `Portfolio` panel can render both totals as read-only summary metadata without recomputing canonical TOTAL in the UI layer.
- v1.0.26 — compact aggregated live balance badge: snapshot-built `real_portfolio.balances[]` can now include per-asset `usd_value`, and the desktop top `BALANCE` badge renders `$TOTAL | USDT | BTC (if >0) | BNB (always) | +N ASSETS ($...)` with aggregation for remaining assets while preserving read-only / snapshot-only UI authority boundaries.
- v1.0.25 — canonical desktop entrypoint live snapshot freshness: `python -m ui.app` now enables the scripts-layer desktop snapshot pump by default (`snapshot_loop_ms=2000`), so live REAL portfolio balances are periodically rebuilt into `snapshot.status.real_portfolio` and become visible in the read-only desktop UI after BUY/SELL without changing UI authority boundaries.
- v1.0.24 — desktop shell deterministic fixed top-strip layout: the top toolbar no longer relies on auto-wrap and is now rendered in two fixed rows (`SIM/REAL/SAFE/ARMED/BLOCKERS`, then `TF/MONITOR/SNAPSHOT/REAL/BALANCE`), while `SYMBOL` is moved into the market strip to preserve a stable market-first cockpit layout; this eliminates floating badge order without changing read-only / snapshot-only UI authority boundaries.
- v1.0.23 — desktop shell compact/stable notebook tabs: tab style now uses denser padding and a more compact font, and selected-tab geometry no longer expands on selection; this aligns the tab bar with the compact terminal-style cockpit UX and eliminates selected-tab size jump during tab switching while preserving read-only / snapshot-only UI authority boundaries.
- v1.0.22 — desktop shell active-tab-only rendering: verbose top header is removed from desktop layout, refresh renders only the active notebook tab, and notebook tab changes trigger immediate redraw only for the selected tab, eliminating remaining jump/flicker during poll refresh and tab switching while preserving read-only / snapshot-only UI authority boundaries.
- v1.0.21 — desktop shell stable refresh rendering: refresh loop no longer performs destructive repaint of toolbar / market strip / text panels when effective snapshot-derived presentation is unchanged; panel text updates are diff-aware and preserve scroll position, eliminating recurring flicker and partial repaint artifacts on every poll cycle while preserving read-only / snapshot-only UI authority boundaries.
- v1.0.20 — desktop shell first-paint stabilization: the window is withheld from presentation until the first full `_refresh()` and layout pass complete, reducing placeholder / partial-toolbar startup artifacts while preserving read-only / snapshot-only UI authority boundaries.
- v1.0.18 — desktop shell startup hotfix after screen-fit hardening: toolbar and market-strip badge label/value rendering now happens inside the correct wrapped row item loop, preventing `python -m ui.app` from crashing during the first refresh on wrapped layouts while preserving read-only / snapshot-only UI authority boundaries.
- v1.0.17 — desktop shell screen-fit hardening: the read-only desktop window now chooses startup geometry from the available screen/work area instead of using one fixed size, wraps dense top control strip / market strip badges across multiple rows when necessary, and adapts the desktop header to window width so the operator shell fits `1920x1080` / `125%` scale screens without adding UI writes or execution authority.
- v1.0.16 — real portfolio provenance/freshness diagnostics: `scripts.build_snapshot` now records `fetched_at_utc` and `fetch_latency_ms` inside snapshot-only `real_portfolio`, desktop Portfolio panel renders those fields for operator trust, canonical docs document the contract, and regression gates cover snapshot/UI/docs behavior; no UI networking, no execution authority changes.
- v1.0.15 — residual test-suite shell ENV hardening: tests that assert SIM/SAFE snapshot semantics and SAFE_MODE_OBSERVABILITY_ONLY execution behavior now explicitly pin their expected SAFE baseline instead of inheriting operator shell variables; production behavior remains unchanged.
- v1.0.14 — broader dotenv contamination fix for snapshot builder: direct calls to `build_snapshot(...)` no longer auto-load local `.env`; dotenv loading is now an explicit opt-in (`load_local_env=True`) reserved for operator entrypoints such as `scripts.build_snapshot` CLI and desktop snapshot loop, which restores full test isolation even when a real `.env` exists in the project root.
- v1.0.13 — dotenv isolation hotfix + compact top-strip balance badge: local `.env` loading is no longer performed in global bootstrap/service construction, but remains available in explicit operator paths such as `scripts.build_snapshot` and the exchange wizard CLI; this restores test isolation and default SIM/SAFE expectations while keeping real balance fetch working for operator flows; the desktop balance badge is compacted and moved earlier in the strip so it fits narrow screens better.
- v1.0.12 — explicit desktop snapshot pump + Windows-safe dotenv test cleanup: `scripts.ui_live` now supports an explicit `--snapshot-loop-ms` desktop launcher mode that periodically rebuilds snapshot artifacts from scripts layer while keeping the UI itself snapshot-only/read-only; canonical docs now include a concrete `.env` creation/launch recipe for live balance visibility; the Windows cleanup failure in the dotenv snapshot test is fixed without changing production behavior.
- v1.0.11 — persistent read-only UI balance strip + local `.env` support: desktop top control strip now renders compact `USDT / BNB / BTC` balance from `snapshot.status.real_portfolio`, local untracked `.env` can supply Binance keys to bootstrap/wizard paths without overriding explicit ENV, and the related live-balance import gap in `scripts/build_snapshot.py` is fixed; no UI direct networking, no execution authority changes.
- v1.0.10 — terminal-first read-only account balance check: extended the existing exchange connection wizard with gated `--balances` support for selected assets (`USDT` / `BNB` / `BTC` by default), added terminal-readable balance output alongside the JSON report, preserved deny-by-default REAL network gates, and documented the operator CLI balance surface in canonical docs.
- v1.0.9 — operator-visible dual confirmation for REAL path: `real_operator_workflow` now explicitly reports both `confirm_status` and `execution_permit_status`, exposes `WAIT_EXECUTE_PERMIT` / `EXECUTE_PERMIT_MISSING` when the second human approval artifact is absent, and keeps the UI/explain path strictly read-only while documenting the dual-confirm contract in canonical docs.
- v1.0.8 — modern trading terminal pass: added a dedicated market terminal strip above the notebook, moved the mission-control theme banner out of the primary Market screen into Settings, and tightened the Market tab into a more signal-first terminal layout; no execution, policy, or runtime-write changes.
- v1.0.7 — visual operator cockpit UI pass: strengthened tab/toolbar presentation, added state-aware visual emphasis for control badges, switched desktop panels to terminal-style monospace rendering, and preserved the user-selected tab across refresh cycles; no execution, policy, or runtime-write changes.
- v1.0.6 — operator cockpit UI pass: refined the read-only desktop cockpit into a more trading-bot oriented shell with chart-first Market emphasis, compact START/STOP-centric control presentation, market-first panel ordering, and a Market-specific grid layout that gives the chart primary visual weight; no execution, policy, or runtime-write changes.
- v1.0.5 — operator cockpit parity for desktop shell: the read-only desktop UI now exposes a dedicated operator control surface, multi-panel cockpit grid layout, Market-centered REAL positions/trades/portfolio visibility, and snapshot-only cockpit composition aligned with first-live operator workflow expectations; no runtime writes, no execution authority added.
- v1.0.4 — REAL cockpit parity for positions/trades: StatusService now derives read-only `real_positions_surface` and `real_trades_surface` from existing event-backed `REAL_EXECUTION_REQUESTED / REAL_EXECUTION_DECIDED` telemetry, renders them in live dashboard as operator-facing REAL cockpit panels, documents the contracts in canonical docs, and adds regression gates in existing tests; no runtime writes, no execution impact.
- v1.0.3 — bounded autotrade enablement for `rocket_2_anchors`: policy and executor now allow a system-initiated REAL execution path only for the single allowed REAL strategy, only when explicit autotrade enablement is present, while preserving SAFE / PANIC / arming / policy / risk / exec-token fail-closed gates; intent-runner now emits system execution attempts for the bounded autotrade path and carries execution risk reason from snapshot/status surfaces.
- v1.0.2 — documentation alignment for first real product loop: 1.0.x is now explicitly documented as the line for one-strategy bounded autotrading plus full operator cockpit, while preserving fail-closed / deny-by-default semantics, explain / replay obligations, and read-only UI authority boundaries.
- v1.0.1 — controlled live REAL executor activation: `real.executor` now accepts controlled REAL modes (`skeleton`, `binance_spot`), preserves PANIC/SAFE/arming/manual-confirm/exec-token/policy/risk fail-closed gates, converts minimal OPEN/CLOSE order params into Binance Spot order payloads, performs gated live submit through `BinanceSpotAdapter`, and reports explicit execution reason codes (`REAL_ORDER_PAYLOAD_INVALID`, `REAL_EXCHANGE_CONFIG_MISSING`, `REAL_EXCHANGE_SUBMIT_FAILED`, `REAL_LIVE_ORDER_SUBMITTED`); snapshot/operator gate now treats `binance_spot` as a controlled REAL mode and recommends it as the operator target mode; no auto-trading, no UI writes.

### v0.9.x — Product Hardening
- v0.9.9 — recovery wizard (minimal guided flow): StatusService now derives read-only `recovery_wizard` strictly from `position_recovery`, exposing deterministic operator guidance (`wizard_step`, `next_steps`, `navigation_hints`) for restart recovery without adding execution authority or runtime writes.
- v0.9.8 — position recovery after restart: StatusService now derives read-only `position_recovery` from existing `cold_start_diagnostics`, `sim_positions_surface`, `replay_analysis`, `snapshot_artifact_status` and `state_artifact_status`, making restart recovery status/operator action explicit without changing execution or runtime state; no runtime writes, no execution impact.
- v0.9.7 — performance contracts runtime enforcement: `performance_contracts` now exposes deterministic runtime-enforcement verdict fields (`enforcement_status`, `cold_start_contract_ok`, `memory_contract_ok`, `ui_fps_contract_ok`, `enforcement_summary`) and explicitly treats unobservable RAM/FPS contracts as attention-worthy instead of silently reporting success; read-only only, no runtime writes, no execution impact.
- v0.9.6 — performance contracts diagnostics scaffold: StatusService now derives read-only `performance_contracts` over `snapshot_freshness`, `explain_freshness`, `monitoring_state` and `market_chart_surface`; the surface exposes canonical target budgets (`cold_start_budget_sec=3`, `ram_budget_mb=200`, `ui_fps_budget=30`) together with deterministic checkpoint/status for operator-facing hardening diagnostics; no runtime writes, no execution impact, no fake RAM/FPS measurements.
- v0.9.5 — behavior change control: StatusService now derives read-only `real_behavior_change_control` over replay/explain/workflow surfaces and extends `operator_explain_summary` with deterministic `behavior_checkpoint`, `behavior_requires_attention` and `behavior_summary` fields so behavioral drift is explicit and operator-visible; no runtime writes, no execution impact.
- v0.9.4 — operator workflow stabilization: snapshot now derives read-only `real_operator_workflow` over `real_operator_gate`, `real_risk_execution_gate`, `real_intent_chain` and `real_execution_attempt`; `operator_explain_summary` now exposes deterministic `workflow_checkpoint`, `workflow_ready_for_execution` and `workflow_next_action` fields for a stabilized operator-facing REAL workflow digest; no runtime writes, no execution impact.
- v0.9.3 — full risk execution gate: REAL skeleton execution now has an explicit risk deny-path (`unknown risk reason` and `non-RISK_OK` both deny execution), snapshot derives read-only `real_risk_execution_gate`, and `StatusService` surfaces its blockers as `REAL_RISK_GATE_*` notifications; no runtime writes, no network side-effects added.
- v0.9.2 — invariant validation + no silent decisions: `StatusService` now derives read-only `snapshot.status.invariant_validation` over artifact reason visibility and operator-facing reason/code presence, and `monitoring_state` elevates invariant violations instead of allowing silent degraded diagnostics; no runtime writes, no execution impact.
- v0.9.1 — state schema compatibility hardening: `runtime/state.json` now distinguishes `INCOMPATIBLE` from ordinary corruption, `FileRuntimeIO` exposes explainable state compatibility diagnostics (`state_reject_reason`, `state_observed_schema_version`, `state_supported_schema_version`), and `StatusService` surfaces deterministic `STATE_INCOMPATIBLE` / replay-compatible diagnostics via `snapshot.status`; no runtime writes, no execution impact.
- v0.9.0 — stage transition to Product Hardening: SSOT and roadmap switched the active stage to `0.9.x`, 0.8.x is фиксирована как завершённая, and the current `Next` is now the hardening track; no runtime writes, no execution impact.

### v0.8.x — Observability & Explain
- v0.8.48 — UI style completion: finalized the read-only desktop-shell visual contract as `Futuristic Mission Control Dashboard (Dark Neon)` for the text Mission Control implementation, including explicit theme identity in the desktop header, a dedicated `Mission Control Theme` banner in `Market`, canonical theme tokens (`BG_DARK`, `PANEL_NEON`, `ACCENT_CYAN`, `OK_GREEN`, `WARN_AMBER`, `BLOCK_RED`), and chart-first / operator-first mission-control hierarchy documented and regression-tested; no runtime writes, no execution impact.
- v0.8.47 — full desktop UI completion: the read-only desktop shell now renders shell-level attention/top-banner UX in the finished desktop flow, reflects shell focus (`priority / focus_zone / primary_reason_code`) in the desktop header, uses Attention Strip as the Market landing banner, and uses Operator Attention as the explain-first focus bridge in Strategies before `operator_explain_summary` and the detailed Explain panel; no runtime writes, no execution impact.
- v0.8.46 — centralized observability layer: added derived `snapshot.status.observability_layer` as a compact centralized observability digest over already-existing `monitoring_state`, `cold_start_diagnostics`, `activity_feed_surface`, `incident_timeline`, and event-backed `notification_history` / `journal_tail`; rendered it in live dashboard and the desktop-shell Market tab between System Status Summary and Monitoring State; no runtime writes, no execution impact.
- v0.8.45 — explain UI hardening: `operator_explain_summary` now carries a compact REAL workflow digest (`intent -> confirm/gate -> execution`) derived only from existing snapshot/status surfaces (`real_operator_gate`, `real_intent_chain`, `real_execution_attempt`); the desktop shell Strategies tab now renders Operator Explain Summary before the detailed Explain panel as an explain-first entry digest; no runtime writes, no execution impact.
- v0.8.44 — desktop-shell primary entrypoint / focus sync: the read-only desktop shell now resolves `snapshot.status.operator_attention_surface.primary_navigation_hint` into a canonical primary entrypoint, reflects it in the shell header, and auto-selects the matching canonical tab when valid; deterministic fallback remains `Market -> Operator Status Overview`, no runtime writes, no execution impact.
- v0.8.43 — canonical desktop panel registry alignment: introduced a shared read-only desktop panel registry in `contracts/ui_navigation.py`, extended `snapshot.status.operator_attention_surface.navigation_hints[]` and `primary_navigation_hint` with canonical `tab_key` / `tab_name`, aligned StatusService and desktop-shell placement on the same registry, documented the primary entry-point contract in canonical docs, and added regression gates in status/UI/docs tests; no runtime writes, no execution impact.
- v0.8.42 — StatusService derive-pipeline hardening: consolidated the repeated enriched-snapshot apply-path in `core/status_service.py` into one canonical internal helper used by snapshot, incompatible-snapshot, state-restored and replay startup paths; public snapshot/status contracts unchanged, no runtime writes, no execution impact.
- v0.8.41 — REAL operator workflow focus in attention surface: extended `snapshot.status.operator_attention_surface` to elevate operator-bound REAL workflow when `real_operator_gate` / `real_intent_chain` indicate an active intent requiring confirmation or gate review, pointed canonical attention targets to read-only `Operator Hints`, `System Status Summary` and `Explain`, documented the REAL-focus contract in canonical docs, and added regression gates in status/UI/docs tests; no runtime writes, no execution impact.
- v0.8.40 — Canonical panel-key navigation identity: extended `snapshot.status.operator_attention_surface.navigation_hints[]` and `primary_navigation_hint` with stable `panel_key` in addition to `target` and `panel_title`, rendered the richer hints in read-only `Operator Attention` and `Attention Strip` panels, documented the panel-key contract in canonical docs, and added regression gates in status/UI/docs tests; no runtime writes, no execution impact.
- v0.8.39 — Canonical attention-target mapping / navigation hints: extended `snapshot.status.operator_attention_surface` with stable `navigation_hints[]` and `primary_navigation_hint`, rendered those hints in read-only `Operator Attention` and `Attention Strip` panels, documented the canonical mapping contract in docs, and added regression gates in snapshot/UI/docs tests; no runtime writes, no execution impact.
- v0.8.38 — Path-creation rule clarified in canonical docs/governance: creating new directories/modules/files is allowed when it reflects a real architectural responsibility, is explicitly justified, does not violate layer boundaries, and does not create file-fragmentation; hypothetical new paths remain prohibited; docs regression gate updated.
- v0.8.38 — Attention strip / top-banner hardening: rendered a compact read-only desktop-shell entry banner from existing `snapshot.status.operator_attention_surface`, documented the banner contract usage in canonical docs, and added regression gates in UI/docs tests; no runtime writes, no execution impact.
- v0.8.37 — Operator attention surface: derived `snapshot.status.operator_attention_surface` from already-derived snapshot/status surfaces (`monitoring_state`, `operator_status_overview`, `operator_explain_summary`, `market_chart_surface`, `sim_portfolio_surface`, `activity_feed_surface`, `signals_explain_surface`), rendered it as a read-only `Operator Attention` panel in live dashboard, documented the contract in canonical docs, and added regression gates in snapshot/UI/docs tests; no runtime writes, no execution impact.
- v0.8.37 — Architectural cohesion rule in canonical docs/governance: fixed the rule that files must stay architecturally whole, natural sub-responsibilities should be extracted explicitly, and both god-files and file-fragmentation are prohibited; added docs regression gate; no runtime writes, no execution impact.
- v0.8.36 — Signals / narrative explain surface: derived `snapshot.status.signals_explain_surface` from already-derived operator surfaces (`market_chart_surface`, `sim_portfolio_surface`, `activity_feed_surface`), rendered it as a read-only `Signals / Explain` panel in live dashboard, documented the contract in canonical docs, and added regression gates in snapshot/UI/docs tests; no runtime writes, no execution impact.
- v0.8.35 — Operator activity feed surface + terminal-style layout polish: derived `snapshot.status.activity_feed_surface` from recent operator-relevant events (`SYSTEM_BOOT`, `SIM_OBSERVATION`, `SIM_ORDER`, `SIM_EXECUTION`, `SIM_POSITION`), rendered it as a read-only `Recent Activity` panel in live dashboard, documented the contract in canonical docs, and added regression gates in snapshot/UI/docs tests; no runtime writes, no execution impact.
- v0.8.34 — Desktop shell hardening for empty/stale/degraded market + SIM surfaces: rendered richer operator-facing banners in live dashboard using only existing snapshot/status fields (`market_chart_surface.status`, `snapshot_freshness`, `monitoring_state.status`, `sim_*_surface.status`, `sim_portfolio_surface.activity_state`); documented the read-only rendering rules in docs and added regression gates in existing tests; no runtime writes, no execution impact.
- v0.8.33 — Operator UX hardening for SIM paper-trading observability: added derived read-only fields `activity_state`, `operator_headline`, and `operator_summary` to `snapshot.status.sim_portfolio_surface`; rendered them in live dashboard / desktop shell, documented the UX-only contract extension in docs, and added regression gates in existing tests; no runtime writes, no execution impact.
- v0.8.32 — SIM paper-trading observability surfaces: derived `snapshot.status.sim_positions_surface`, `snapshot.status.sim_trades_surface`, and `snapshot.status.sim_portfolio_surface` from existing event-backed `SIM_ORDER / SIM_EXECUTION / SIM_POSITION` telemetry in StatusService; rendered them in desktop shell/live dashboard, documented the read-only contracts in docs, and added regression gates in existing tests; no runtime writes, no execution impact.
- v0.8.31 — Chart-first Market surface/layout: derived `snapshot.status.market_chart_surface` from event-backed `SIM_OBSERVATION` data in StatusService, rendered it as the first Market panel in desktop shell/live dashboard, documented the canonical read-only contract in docs, and added regression gates in existing tests; no runtime writes, no execution impact.
- v0.8.30 — UI visual style terminology clarified in roadmap/SSOT: generic `dark theme` replaced with `Futuristic Mission Control Dashboard (Dark Neon)` to lock the intended operator-facing observability aesthetic without changing runtime, contracts, or UI behavior.
- v0.8.30 — Read-only desktop window shell: replaced obsolete `ui/app.py` skeleton with a real desktop window application over runtime snapshot/status surfaces only; added refresh loop, canonical tabs/navigation, dark theme, `--desktop` launcher path in `scripts/ui_live.py`, and UI entrypoint tests; no runtime writes, no execution impact.
- v0.8.29 — Canonical docs sync for `monitoring_state`: fixed drift between SSOT/code/UI/tests and canonical docs by documenting `snapshot.status.monitoring_state` in `docs/OBSERVABILITY_AND_DIAGNOSTICS.md` and `docs/UI_CONTRACT.md`; added docs test-gate in existing `tests/test_docs_audit.py`; read-only, docs-only, no execution impact.
- v0.8.28 — Monitoring state notification source fix: `snapshot.status.monitoring_state.notifications_highest_severity` now rolls up from event-backed `notification_history` instead of derived status `notifications`; read-only, snapshot-only, no execution impact. SSOT 0.8.x status markers also aligned with already implemented observability/explain surfaces.
- v0.8.27 — Monitoring state notification rollup fix: `snapshot.status.monitoring_state.notifications_highest_severity` now excludes synthetic `REAL_GATE_*` notifications derived from `real_operator_gate.blockers`; read-only, snapshot-only, no execution impact. SSOT 0.8.x status markers also aligned with already implemented observability/explain surfaces.
- v0.8.26 — Monitoring state primary-reason precedence fix: in degraded operator scenarios, `snapshot.status.monitoring_state.primary_reason_code` now follows `operator_status_overview.primary_reason_code` before notification-derived codes; read-only, snapshot-only, no execution impact.
- v0.8.25 — Monitoring state surface in StatusService + live dashboard: derived `snapshot.status.monitoring_state` from existing operator/explain/freshness/notification diagnostics; read-only, snapshot-only, no execution impact; provides aggregated operator-facing monitoring rollup.
- v0.8.24 — Journal search/export surface in StatusService + live dashboard: derived `snapshot.status.journal_export` from `journal_tail` and added UI-only `journal_search_query` over visible journal fields; read-only, snapshot-only, no execution impact.
- v0.8.23 — Explain freshness surface in StatusService + live dashboard: derived `snapshot.status.explain_freshness` from snapshot freshness, latest explain-driving signal recency, and `explain_readiness`; read-only, snapshot-only, no execution impact; provides operator-facing freshness diagnostics for explain trust.
- v0.8.22 — Explain reason registry coverage surface in StatusService + live dashboard: derived `snapshot.status.explain_reason_registry_coverage` from snapshot-facing explain inputs and `policy_reason_registry`; read-only, snapshot-only, no execution impact; provides operator-facing coverage diagnostics for explain-related reason codes.
- v0.8.21 — Explain source matrix surface in StatusService + live dashboard: derived `snapshot.status.explain_source_matrix` from existing explain/diagnostics surfaces; read-only, snapshot-only, no execution impact; provides operator-facing source provenance and source-status mapping for the explain stack.
- v0.8.20 — Explain completeness surface in StatusService + live dashboard: derived `snapshot.status.explain_completeness` from existing explain inputs (`explain_readiness`, `sim_strategy_tail`, `risk_precheck`, `risk_precheck_validation`, `risk_precheck_severity`, `policy_last_decision`, `policy_reason_registry`); read-only, snapshot-only, no execution impact; validates operator explain completeness dimensions (`signal_reason`, `strategy_selection_reason`, `risk_denial_reason`, `position_sizing_reason`, `policy_gate_reason`).
- v0.8.19 — Explain readiness surface in StatusService + live dashboard: derived `snapshot.status.explain_readiness` from existing diagnostics surfaces (`safe_mode_explain`, `cold_start_diagnostics`, `incident_replay_readiness`, `operator_status_overview`, `replay_analysis`, `incident_mode`, `incident_timeline`, `explain_consistency`, `operator_explain_summary`); read-only, snapshot-only, no execution impact.
- v0.8.18 — Operator explain summary surface in StatusService + live dashboard: derived `snapshot.status.operator_explain_summary` from existing diagnostics surfaces (`operator_status_overview`, `replay_analysis`, `incident_mode`, `incident_timeline`, `explain_consistency`); read-only, snapshot-only, no execution impact.
- v0.8.17 — Explain consistency surface in StatusService + live dashboard: derived `snapshot.status.explain_consistency` from existing diagnostics surfaces (`safe_mode_explain`, `operator_status_overview`, `incident_replay_readiness`, `replay_analysis`, `incident_mode`, `incident_timeline`); read-only, snapshot-only, no execution impact.
- v0.8.16 — Incident timeline surface in StatusService + live dashboard: derived `snapshot.status.incident_timeline` from existing diagnostics surfaces (`incident_replay_readiness`, `replay_analysis`, `incident_mode`); read-only, snapshot-only, no execution impact.
- v0.8.15 — Incident mode surface in StatusService + live dashboard: derived `snapshot.status.incident_mode` from existing diagnostics surfaces (`replay_analysis`, `operator_status_overview`); read-only, snapshot-only, explicit `runtime_effect = NONE`, no execution impact.
- v0.8.14 — Replay analysis surface in StatusService + live dashboard: derived `snapshot.status.replay_analysis` from existing diagnostics surfaces (`incident_replay_readiness`, `cold_start_diagnostics`, `operator_status_overview`); read-only, snapshot-only, no execution impact.
- v0.8.13 — Operator status overview surface in StatusService + live dashboard: derived `snapshot.status.operator_status_overview` from existing diagnostics surfaces (`safe_mode_explain`, `cold_start_diagnostics`, `incident_replay_readiness`, `real_operator_gate`, `snapshot_freshness`); read-only, snapshot-only, no execution impact.
- v0.8.12 — SAFE MODE explain diagnostics surface in StatusService + live dashboard: derived `snapshot.status.safe_mode_explain` from existing `safe_mode_v2` + `policy_reason_registry`; read-only, snapshot-only, no execution impact.
- v0.8.11 — Cold Start diagnostics surface in StatusService + live dashboard: derived `snapshot.status.cold_start_diagnostics` from existing status/reason_code; read-only, snapshot-only, no execution impact.
- v0.8.10 — Incident / Replay readiness surface in StatusService + live dashboard: derived `snapshot.status.incident_replay_readiness` from runtime replay/incident artifacts; read-only, snapshot-only, no execution impact.
- v0.8.9 — Explain/Journal reason-code bridge in live dashboard: journal rows enriched from `snapshot.status.policy_reason_registry` by `reason_code` (read-only; snapshot-only).
- v0.8.8 — Journal filtering in live dashboard: `journal_min_severity`, `journal_event_type_filter`, `journal_max_items` (read-only; snapshot-only).
- v0.8.7 — human-readable Journal tail: derived `snapshot.status.journal_tail` from events storage + Journal panel in live dashboard (read-only).
- v0.8.6 — System Status Summary panel в live dashboard: compact operator summary (safe_mode / armed / panic_stop / snapshot_age / blockers / ready), snapshot-only.
- v0.8.5 — Operator Hints panel в live dashboard: summary + blockers + actions из snapshot.status.real_operator_gate (read-only).
- v0.8.4 — UI Notifications panel: текущие уведомления + история, фильтры (min severity + code allowlist) в live dashboard (read-only).
- v0.8.3 — canonical docs sync: зафиксированы signal model, REAL bounded decision logic, one-position-per-instrument contract, SAFE MODE semantics, restart reconciliation, capital/arbitration model, decision history retention, deterministic decision principle и UTC time model.
- v0.8.3 — hotfix tests: SYSTEM_BOOT test event updated to satisfy Event.from_dict schema (correlation_id whitelist + payload v1).
- v0.8.2 — hotfix tests: notification history test no longer depends on missing SystemCorrelationId member.
- v0.8.1 — derived notification history (`notification_history[]`) из events.jsonl (read-only) в StatusService.
- v0.8.0 — snapshot freshness (`snapshot_age_*`) + derived notifications surface (`notifications[]`) в StatusService (read-only).

### v0.7.x — One Real Strategy → переход к Observability
- v0.7.30 — SSOT hardening: восстановлен строгий заголовок `## Next` (процессный anti-degradation gate).
- v0.7.29 — refactor: вынесена проверка policy REAL_EXECUTE в real.enforcement (executor больше не импортирует policy напрямую); GateDecision оживлён и может нести policy_details (поведение не менялось).
- v0.7.28 — SSOT очищен: Next описывает только ближайшую стадию 0.8.x; будущие задачи вынесены в “Контекст (не план)”.
- v0.7.27 — snapshot-only статус последней попытки REAL execution (`real_execution_attempt`).
- v0.7.26 — `real_operator_gate.actions[]` — машиночитаемые операторские действия.
- v0.7.25 — `real_operator_gate.summary` — компактная подсказка “что делать дальше”.
- v0.7.24 — стабилизация теста Explain Panel (`blockers_detail`).
- v0.7.23 — explain-полировка: `blockers_detail` формат `CODE(SEVERITY, ...)`.
- v0.7.22 — schema hardening `real_operator_gate`: `schema_version`, `blockers[].severity`.
- v0.7.21 — агрегированный флаг готовности `real_operator_gate.ready`.
- v0.7.20 — нормализованный список блокеров `real_operator_gate.blockers[]`.
- v0.7.19 — snapshot-only операторская поверхность готовности `real_operator_gate`.
- v0.7.18 — operator policy preview (`real_safety_summary.operator_preview`).
- v0.7.17 — тест-гейт: `would_block` отражает deny-by-default.
- v0.7.16 — fix enforcement leakage (`would_block` рассчитывается от policy.allowed).
- v0.7.15 — deterministic explain: сортировка events перед snapshot.
- v0.7.14 — SAFE-first: violations в risk_precheck ⇒ SAFE MODE.
- v0.7.13 — SAFE-first: отсутствующий status ⇒ SAFE MODE.
- v0.7.12 — обновлён тест skeleton executor (`exec_token` contract).
- v0.7.11 — execution-permit token (`runtime/execute/<intent_id>.json`).
- v0.7.10 — UI Explain Panel разделён на REAL / SIM секции.
- v0.7.9 — explain REAL intent chain (`snapshot.status.real_intent_chain`).
- v0.7.8 — lifecycle событий REAL execution (`REQUESTED / DECIDED`).
- v0.7.7 — intent_runner scaffold (produce → evaluate → events).
- v0.7.6 — событие `REAL_INTENT_CONFIRMED`.
- v0.7.5 — manual confirm token (`runtime/confirm/<intent_id>.json`).
- v0.7.4 — стратегия scaffold Rocket + 2 Anchors (producer).
- v0.7.3 — SAFE MODE derivation из snapshot.status.
- v0.7.2 — hard gate: одна REAL стратегия (`rocket_2_anchors`).
- v0.7.1 — lifecycle события `REAL_INTENT_CREATED / EVALUATED`.
- v0.7.0 — intent-loop scaffold (`RealIntent`, `IntentEvaluation`).
---
### v0.6.x — Execution & Market Realism (diagnostics-first)
- v0.6.23 — SAFE MODE v2 scaffold + enforcement preview.
- v0.6.22 — soak harness (`soak_sim_1h.py`).
- v0.6.21 — staleness protection scaffold.
- v0.6.20 — TP/SL gap diagnostics scaffold.
- v0.6.19 — `mode_consistency.top_reason`.
- v0.6.18 — priority inventory для mode_consistency.
- v0.6.17 — schema hardening `mode_consistency.reasons[]`.
- v0.6.16 — `top_priority` explain surface.
- v0.6.15 — deterministic ordering reasons.
- v0.6.14 — explain polish mode_consistency.
- v0.6.13 — hotfix тестов snapshot.
- v0.6.12 — `mode_consistency` diagnostics.
- v0.6.11 — runtime/execution modes diagnostics.
- v0.6.10 — `violations_echo` в latency summary.
- v0.6.9 — latency threshold explain fields.
- v0.6.8 — усилен тест согласованности latency summary.
- v0.6.7 — агрегат `market_latency_summary`.
- v0.6.6 — market-based latency/staleness metrics.
- v0.6.5 — exchange connection wizard CLI.
- v0.6.4 — fee asset auto top-up workflow.
- v0.6.3 — `real_portfolio` snapshot surface.
- v0.6.2 — Binance filter validation (minQty/minNotional).
- v0.6.1 — Binance Spot adapter module.
- v0.6.0 — REAL executor skeleton (gated).
---
### v0.5.x — Safety & Risk
- v0.5.17 — стадия 0.5.x официально закрыта.
- v0.5.16 — Safety Trace Hardening.
- v0.5.15 — Graceful Shutdown protocol.
- v0.5.13 — robustness contracts/events (`Event.from_dict`).
- v0.5.12 — Live Consistency Checker.
- v0.5.11 — rate-limit + retry policy.
- v0.5.10 — panic-stop executor diagnostics.
- v0.5.9 — contract validation ⇒ SAFE MODE.
- v0.5.8 — risk_precheck contract validation.
- v0.5.7 — SAFE MODE priority rules.
- v0.5.6 — SAFE MODE doc sync.
- v0.5.5 — risk severity + primary reason.
- v0.5.4 — risk/safe-mode агрегаты.
- v0.5.3 — data staleness + feed latency diagnostics.
- v0.5.2 — risk limits contract.
- v0.5.1 — SAFE MODE contract surface.
- v0.5.0 — старт стадии Safety & Risk.
---
### v0.4.x — Replay & Determinism
- v0.4.13 — snapshot future-schema compatibility guard.
- v0.4.12 — snapshot schema migrations.
- v0.4.11 — trade sessions manifest.
- v0.4.10 — replay clock.
- v0.4.9 — incident mode artifacts.
- v0.4.8 — decision trace normalization fix.
- v0.4.7 — replay compare tool.
- v0.4.6 — decision trace artifact.
- v0.4.5 — replay runner.
- v0.4.4 — replay event stream artifacts.
- v0.4.3 — regression determinism gate.
- v0.4.2 — deterministic SIM execution.
- v0.4.1 — replay spec + replay_hash contract.
---
### v0.3.x — Strategy Sandbox (SIM)
- SIM execution engine (market/limit).
- TPSL: TP/SL, trailing, dynamic.
- SIM telemetry (`SIM_ORDER`, `SIM_EXECUTION`, `SIM_POSITION`).
- Strategy Sandbox framework.
- Demo стратегия `rocket_2_anchors_sim`.
- SIM fidelity levels (low/medium/high).
- ScoutNotes advisor layer.
- Fake market ticks + EMA / Volume indicators.
- SIM autoloop и self-quality metrics.
---
### v0.2.x — Policy & Permissions
- Capability Matrix v1 (deny-by-default).
- Explicit Allow sandbox (`READ_SNAPSHOT`).
- Policy explainability (`READ_TRACE_TAIL`).
- Snapshot-only decision model.
- Explain limit gate.
- SAFE_HARD_LOCK и priority resolver.
---
### v0.1.x — Core State & Time
- CoreState schema v1.
- snapshot/state runtime architecture.
- deterministic replay contract (`replay_hash`).
- freeze CoreState schema.
---
### v0.0.x — Project Zero
- базовый каркас системы.
- канонические контракты событий и snapshot/state.
- SIM и UI read-only foundation.
---
> Инвариант SSOT: любые изменения после фиксации версии допустимы только через новую версию (semver) с обновлением SSOT.md.