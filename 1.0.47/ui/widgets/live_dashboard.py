from __future__ import annotations

from contracts.snapshots import CoreSnapshot
from ui.widgets.health_panel import render_health_panel
from ui.widgets.portfolio_panel import render_portfolio_panel
from ui.widgets.explain_panel import render_explain_panel


def _fmt(v: object, default: str = "n/a") -> str:
    if v is None:
        return default
    try:
        s = str(v)
    except Exception:
        return default
    return s if s else default


def _trim(s: str, max_len: int = 160) -> str:
    if not isinstance(s, str):
        s = str(s)
    if len(s) <= max_len:
        return s
    return s[: max_len - 1] + "…"


def _sev_rank(sev: str) -> int:
    # Higher is more severe.
    s = str(sev).upper().strip()
    if s == "BLOCK":
        return 30
    if s == "WARN":
        return 20
    return 10


def render_operator_control_surface(snap: CoreSnapshot) -> str:
    """
    Render a read-only operator control surface summary from snapshot.status.

    Contract:
    - presentation-only
    - snapshot/status-only
    - no runtime writes
    - no command dispatch from UI
    """
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    mc = st.get("market_chart_surface") or {}
    if not isinstance(mc, dict):
        mc = {}

    gate = st.get("real_operator_gate") or {}
    if not isinstance(gate, dict):
        gate = {}

    monitoring = st.get("monitoring_state") or {}
    if not isinstance(monitoring, dict):
        monitoring = {}

    blockers = gate.get("blockers") or {}
    if not isinstance(blockers, list):
        blockers = []

    blocker_codes = [
        str(item.get("code"))
        for item in blockers
        if isinstance(item, dict) and item.get("code")
    ]

    points = mc.get("points") or []
    if not isinstance(points, list):
        points = []

    has_ohlc = any(
        isinstance(pt, dict)
        and any(pt.get(key) is not None for key in ("open", "high", "low", "close"))
        for pt in points
    )

    lines: list[str] = []
    lines.append("=== MontrixBot :: Operator Control Surface (read-only) ===")
    lines.append("control_cluster:             [SIM START] [SIM STOP] [REAL START] [REAL STOP] (display-only)")
    lines.append("")
    lines.append("--- Market Focus ---")
    lines.append(f"symbol:                      {_fmt(mc.get('symbol'))}")
    lines.append(f"timeframe:                   {_fmt(mc.get('timeframe'))}")
    lines.append(f"trend:                       {_fmt(mc.get('trend'))}")
    lines.append(f"chart_mode:                  {'OHLC' if has_ohlc else 'PRICE_ONLY'} / {_fmt(mc.get('status'))}")
    lines.append("")
    lines.append("--- Runtime / Gate ---")
    lines.append(f"safe_mode:                   {_fmt(st.get('safe_mode_status'))}")
    lines.append(f"armed:                       {'ON' if bool(gate.get('armed')) else 'OFF'}")
    lines.append(f"real_mode:                   {_fmt(gate.get('real_mode'))}")
    lines.append(f"gate_ready:                  {'YES' if bool(gate.get('ready')) else 'NO'}")
    lines.append(f"panic_stop:                  {'ON' if bool(gate.get('panic_stop')) else 'OFF'}")
    lines.append("")
    lines.append("--- Visibility ---")
    lines.append(f"snapshot_freshness:          {_fmt(st.get('snapshot_freshness'))}")
    lines.append(f"monitoring:                  {_fmt(monitoring.get('status'))}")
    lines.append(f"blockers:                    {', '.join(blocker_codes) if blocker_codes else '-'}")
    lines.append("authority_boundary:          display-only operator cockpit surface; execution remains external/policy-gated")
    return "\n".join(lines) + "\n"
    
    
def render_market_chart_panel(snap: CoreSnapshot) -> str:
    """
    Render a read-only Market chart panel from snapshot.status.

    Source of truth: snapshot only (snap.status.market_chart_surface).
    No filesystem access here, no writes, no side effects.
    """
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    mc = st.get("market_chart_surface") or {}
    if not isinstance(mc, dict):
        mc = {}

    status = _fmt(mc.get("status"))
    symbol = _fmt(mc.get("symbol"))
    timeframe = _fmt(mc.get("timeframe"))
    latest_price = _fmt(mc.get("latest_price"))
    latest_close = _fmt(mc.get("latest_close"))
    trend = _fmt(mc.get("trend"))
    points_count = _fmt(mc.get("points_count"), default="0")
    primary_reason_code = _fmt(mc.get("primary_reason_code"))
    recommended_operator_action = _fmt(mc.get("recommended_operator_action"))
    summary = _fmt(mc.get("summary"))
    snapshot_freshness = _fmt(st.get("snapshot_freshness"))

    monitoring_state = st.get("monitoring_state") or {}
    if not isinstance(monitoring_state, dict):
        monitoring_state = {}
    monitoring_status = _fmt(monitoring_state.get("status"))

    market_operator_state = "ACTIVE_MARKET"
    market_operator_note = "Market diagnostics are ready for operator review."
    if status == "EMPTY":
        market_operator_state = "EMPTY_MARKET"
        market_operator_note = "No market observations yet — wait for SIM_OBSERVATION before trusting chart diagnostics."
    elif snapshot_freshness == "STALE":
        market_operator_state = "STALE_MARKET"
        market_operator_note = "Snapshot is stale — treat market chart as lagging diagnostics until freshness recovers."
    elif monitoring_status in {"DEGRADED", "BLOCKED"}:
        market_operator_state = "DEGRADED_MARKET"
        market_operator_note = "Monitoring is degraded — review market diagnostics together with system status before operator action."
    elif status == "PARTIAL":
        market_operator_state = "PARTIAL_MARKET"
        market_operator_note = "OHLC data is partial — use price-only market diagnostics carefully."

    points = mc.get("points") or []
    if not isinstance(points, list):
        points = []
    points = points[-8:]

    lines: list[str] = []
    lines.append("=== MontrixBot :: Market Chart (read-only) ===")
    lines.append(f"status:                      {status}")
    lines.append(f"symbol:                      {symbol}")
    lines.append(f"timeframe:                   {timeframe}")
    lines.append(f"latest_price:                {latest_price}")
    lines.append(f"latest_close:                {latest_close}")
    lines.append(f"trend:                       {trend}")
    lines.append(f"points_count:                {points_count}")
    lines.append(f"primary_reason_code:         {primary_reason_code}")
    lines.append(f"recommended_operator_action: {recommended_operator_action}")
    lines.append(f"summary:                     {summary}")
    lines.append(f"operator_state:              {market_operator_state}")
    lines.append(f"operator_note:               {market_operator_note}")
    if points:
        lines.append("points_tail:")
        for pt in points:
            if not isinstance(pt, dict):
                continue
            ts = _fmt(pt.get("ts_utc"), default="")
            close = _fmt(pt.get("close"))
            price = _fmt(pt.get("price"))
            tf = _fmt(pt.get("timeframe"))
            lines.append(f"- {ts} tf={tf} price={price} close={close}")
    else:
        lines.append("points_tail:                 (no market observations)")
    return "\n".join(lines) + "\n"
    

def render_real_strategy_operator_mode_panel(snap: CoreSnapshot) -> str:
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    surf = st.get("real_strategy_operator_mode") or {}
    if not isinstance(surf, dict):
        surf = {}

    allowed_actions = surf.get("allowed_actions") or []
    if not isinstance(allowed_actions, list):
        allowed_actions = []
    allowed_actions_s = ",".join([str(x) for x in allowed_actions if str(x).strip()]) or "-"

    lines: list[str] = []
    lines.append("=== MontrixBot :: REAL Strategy Operator Mode (read-only) ===")
    lines.append(f"status:                      {_fmt(surf.get('status'))}")
    lines.append(f"manage_only_enabled:         {_fmt(surf.get('manage_only_enabled'))}")
    lines.append(f"autotrade_enabled:           {_fmt(surf.get('autotrade_enabled'))}")
    lines.append(f"new_entries_allowed:         {_fmt(surf.get('new_entries_allowed'))}")
    lines.append(f"allowed_actions:             {allowed_actions_s}")
    lines.append(f"summary:                     {_fmt(surf.get('summary'))}")
    return "\n".join(lines) + "\n"


def render_real_strategy_triple_panel(snap: CoreSnapshot) -> str:
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    surf = st.get("real_strategy_triple") or {}
    if not isinstance(surf, dict):
        surf = {}

    items = surf.get("items") or []
    if not isinstance(items, list):
        items = []

    lines: list[str] = []
    lines.append("=== MontrixBot :: REAL Strategy Triple (read-only) ===")
    lines.append(f"status:                      {_fmt(surf.get('status'))}")
    lines.append(f"items_count:                 {_fmt(surf.get('items_count'), default='0')}")
    lines.append(f"summary:                     {_fmt(surf.get('summary'))}")
    if items:
        lines.append("items:")
        for item in items:
            if not isinstance(item, dict):
                continue
            lines.append(
                "- "
                f"strategy_id={_fmt(item.get('strategy_id'))} "
                f"instance_id={_fmt(item.get('instance_id'))} "
                f"state={_fmt(item.get('state'))} "
                f"rocket_symbol={_fmt(item.get('rocket_symbol'))} "
                f"anchor_a_symbol={_fmt(item.get('anchor_a_symbol'))} "
                f"anchor_b_symbol={_fmt(item.get('anchor_b_symbol'))} "
                f"stop_orders_count={_fmt(item.get('stop_orders_count'))} "
                f"take_profit_orders_count={_fmt(item.get('take_profit_orders_count'))} "
                f"safe_to_resume={_fmt(item.get('safe_to_resume'))}"
            )
    else:
        lines.append("items:                       (no REAL strategy triple items)")
    return "\n".join(lines) + "\n"


def render_real_orphan_positions_panel(snap: CoreSnapshot) -> str:
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    surf = st.get("real_orphan_positions") or {}
    if not isinstance(surf, dict):
        surf = {}

    items = surf.get("items") or []
    if not isinstance(items, list):
        items = []

    lines: list[str] = []
    lines.append("=== MontrixBot :: REAL Orphan Positions (read-only) ===")
    lines.append(f"status:                      {_fmt(surf.get('status'))}")
    lines.append(f"items_count:                 {_fmt(surf.get('items_count'), default='0')}")
    lines.append(f"summary:                     {_fmt(surf.get('summary'))}")
    if items:
        lines.append("items:")
        for item in items:
            if not isinstance(item, dict):
                continue
            lines.append(
                "- "
                f"asset={_fmt(item.get('asset'))} "
                f"free={_fmt(item.get('free'))} "
                f"locked={_fmt(item.get('locked'))} "
                f"usd_value={_fmt(item.get('usd_value'))} "
                f"possible_reason={_fmt(item.get('possible_reason'))}"
            )
    else:
        lines.append("items:                       (no REAL orphan positions)")
    return "\n".join(lines) + "\n"


def render_real_strategy_manual_assets_panel(snap: CoreSnapshot) -> str:
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    surf = st.get("real_strategy_manual_assets") or {}
    if not isinstance(surf, dict):
        surf = {}

    items = surf.get("items") or []
    if not isinstance(items, list):
        items = []

    lines: list[str] = []
    lines.append("=== MontrixBot :: REAL Strategy Manual Assets (read-only) ===")
    lines.append(f"status:                      {_fmt(surf.get('status'))}")
    lines.append(f"items_count:                 {_fmt(surf.get('items_count'), default='0')}")
    lines.append(f"summary:                     {_fmt(surf.get('summary'))}")
    if items:
        lines.append("items:")
        for item in items:
            if not isinstance(item, dict):
                continue
            lines.append(
                "- "
                f"asset={_fmt(item.get('asset'))} "
                f"free={_fmt(item.get('free'))} "
                f"locked={_fmt(item.get('locked'))} "
                f"usd_value={_fmt(item.get('usd_value'))} "
                f"classification={_fmt(item.get('classification'))}"
            )
    else:
        lines.append("items:                       (no REAL manual/unclaimed assets)")
    return "\n".join(lines) + "\n"


def render_real_strategy_ambiguous_ownership_panel(snap: CoreSnapshot) -> str:
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    surf = st.get("real_strategy_ambiguous_ownership") or {}
    if not isinstance(surf, dict):
        surf = {}

    items = surf.get("items") or []
    if not isinstance(items, list):
        items = []

    lines: list[str] = []
    lines.append("=== MontrixBot :: REAL Strategy Ambiguous Ownership (read-only) ===")
    lines.append(f"status:                      {_fmt(surf.get('status'))}")
    lines.append(f"items_count:                 {_fmt(surf.get('items_count'), default='0')}")
    lines.append(f"summary:                     {_fmt(surf.get('summary'))}")
    if items:
        lines.append("items:")
        for item in items:
            if not isinstance(item, dict):
                continue
            claimed_by = item.get("claimed_by") or []
            if not isinstance(claimed_by, list):
                claimed_by = []
            claims = []
            for claim in claimed_by:
                if isinstance(claim, dict):
                    claims.append(
                        f"{_fmt(claim.get('strategy_id'))}:{_fmt(claim.get('instance_id'))}"
                    )
            lines.append(
                "- "
                f"asset={_fmt(item.get('asset'))} "
                f"usd_value={_fmt(item.get('usd_value'))} "
                f"claimed_by={','.join(claims) or '-'}"
            )
    else:
        lines.append("items:                       (no REAL ambiguous ownership items)")
    return "\n".join(lines) + "\n"


def render_portfolio_ownership_summary_panel(snap: CoreSnapshot) -> str:
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    surf = st.get("portfolio_ownership_summary") or {}
    if not isinstance(surf, dict):
        surf = {}

    items = surf.get("capital_by_strategy") or []
    if not isinstance(items, list):
        items = []

    lines: list[str] = []
    lines.append("=== MontrixBot :: Portfolio Ownership Summary (read-only) ===")
    lines.append(f"status:                      {_fmt(surf.get('status'))}")
    lines.append(f"total_equity_usd:            {_fmt(surf.get('total_equity_usd'))}")
    lines.append(f"free_capital_usd:            {_fmt(surf.get('free_capital_usd'))}")
    lines.append(f"reserved_capital_usd:        {_fmt(surf.get('reserved_capital_usd'))}")
    lines.append(f"strategy_owned_assets_count: {_fmt(surf.get('strategy_owned_assets_count'), default='0')}")
    lines.append(f"manual_assets_count:         {_fmt(surf.get('manual_assets_count'), default='0')}")
    lines.append(f"orphan_assets_count:         {_fmt(surf.get('orphan_assets_count'), default='0')}")
    lines.append(f"ambiguous_assets_count:      {_fmt(surf.get('ambiguous_assets_count'), default='0')}")
    lines.append(f"service_assets_count:        {_fmt(surf.get('service_assets_count'), default='0')}")
    lines.append(f"dust_assets_count:           {_fmt(surf.get('dust_assets_count'), default='0')}")
    lines.append(f"manage_only_enabled:         {_fmt(surf.get('manage_only_enabled'))}")
    lines.append(f"autotrade_enabled:           {_fmt(surf.get('autotrade_enabled'))}")
    lines.append(f"summary:                     {_fmt(surf.get('summary'))}")
    if items:
        lines.append("capital_by_strategy:")
        for item in items:
            if not isinstance(item, dict):
                continue
            lines.append(
                "- "
                f"strategy_id={_fmt(item.get('strategy_id'))} "
                f"reserved_capital_usd={_fmt(item.get('reserved_capital_usd'))} "
                f"instances_count={_fmt(item.get('instances_count'))}"
            )
    else:
        lines.append("capital_by_strategy:         (none)")
    return "\n".join(lines) + "\n"


def render_real_strategy_operator_summary_panel(snap: CoreSnapshot) -> str:
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    surf = st.get("real_strategy_operator_summary") or {}
    if not isinstance(surf, dict):
        surf = {}

    status = _fmt(surf.get("status"))
    instances_count = _fmt(surf.get("instances_count"), default="0")
    attention_count = _fmt(surf.get("attention_count"), default="0")
    safe_to_resume_count = _fmt(surf.get("safe_to_resume_count"), default="0")
    protection_alerts_count = _fmt(surf.get("protection_alerts_count"), default="0")
    recovery_alerts_count = _fmt(surf.get("recovery_alerts_count"), default="0")
    summary = _fmt(surf.get("summary"))
    recommended_operator_action = _fmt(surf.get("recommended_operator_action"))
    strategy_requires_attention = _fmt(surf.get("strategy_requires_attention"))
    included_in_operator_attention = _fmt(surf.get("included_in_operator_attention"))
    attention_source_scope = _fmt(surf.get("attention_source_scope"))

    lines: list[str] = []
    lines.append("=== MontrixBot :: REAL Strategy Operator Summary (read-only) ===")
    lines.append(f"status:                      {status}")
    lines.append(f"instances_count:             {instances_count}")
    lines.append(f"attention_count:             {attention_count}")
    lines.append(f"safe_to_resume_count:        {safe_to_resume_count}")
    lines.append(f"protection_alerts_count:     {protection_alerts_count}")
    lines.append(f"recovery_alerts_count:       {recovery_alerts_count}")
    lines.append(f"strategy_requires_attention: {strategy_requires_attention}")
    lines.append(f"included_in_operator_attention: {included_in_operator_attention}")
    lines.append(f"attention_source_scope:      {attention_source_scope}")
    lines.append(f"summary:                     {summary}")
    lines.append(f"recommended_operator_action: {recommended_operator_action}")
    return "\n".join(lines) + "\n"


def render_strategy_intelligence_panel(snap: CoreSnapshot) -> str:
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    surf = st.get("strategy_intelligence") or {}
    if not isinstance(surf, dict):
        surf = {}

    top_strategies = surf.get("top_strategies") or []
    if not isinstance(top_strategies, list):
        top_strategies = []

    scores = surf.get("scores") or {}
    if not isinstance(scores, dict):
        scores = {}

    selection_decisions = surf.get("selection_decisions") or []
    if not isinstance(selection_decisions, list):
        selection_decisions = []

    lines: list[str] = []
    lines.append("=== MontrixBot :: Strategy Intelligence (read-only) ===")
    lines.append(f"status:                      {_fmt(surf.get('status'))}")
    lines.append(f"version:                     {_fmt(surf.get('version'))}")
    lines.append(f"outcomes_count:              {_fmt(surf.get('outcomes_count'), default='0')}")
    lines.append(f"strategies_count:            {_fmt(surf.get('strategies_count'), default='0')}")
    lines.append(f"max_active_strategies:       {_fmt(surf.get('max_active_strategies'), default='0')}")
    lines.append(f"summary:                     {_fmt(surf.get('summary'))}")

    if top_strategies:
        lines.append("top_strategies:")
        for item in top_strategies:
            if not isinstance(item, dict):
                continue
            lines.append(
                "- "
                f"rank={_fmt(item.get('rank'))} "
                f"strategy_id={_fmt(item.get('strategy_id'))} "
                f"score={_fmt(item.get('score'))} "
                f"outcomes_count={_fmt(item.get('outcomes_count'))} "
                f"win_rate={_fmt(item.get('win_rate'))} "
                f"avg_pnl={_fmt(item.get('avg_pnl'))} "
                f"max_drawdown={_fmt(item.get('max_drawdown'))} "
                f"risk_adjusted_return={_fmt(item.get('risk_adjusted_return'))}"
            )
    else:
        lines.append("top_strategies:              (no ranked strategies)")

    if scores:
        lines.append("scores:")
        for strategy_id in sorted(scores.keys(), key=str):
            item = scores.get(strategy_id)
            if not isinstance(item, dict):
                continue
            lines.append(
                "- "
                f"strategy_id={_fmt(strategy_id)} "
                f"score={_fmt(item.get('score'))} "
                f"outcomes_count={_fmt(item.get('outcomes_count'))} "
                f"win_rate={_fmt(item.get('win_rate'))} "
                f"avg_pnl={_fmt(item.get('avg_pnl'))} "
                f"max_drawdown={_fmt(item.get('max_drawdown'))}"
            )
    else:
        lines.append("scores:                      (none)")

    if selection_decisions:
        lines.append("selection_decisions:")
        for item in selection_decisions:
            if not isinstance(item, dict):
                continue
            lines.append(
                "- "
                f"strategy_id={_fmt(item.get('strategy_id'))} "
                f"decision={_fmt(item.get('decision'))} "
                f"reason_code={_fmt(item.get('reason_code'))} "
                f"rank={_fmt(item.get('rank'))} "
                f"score={_fmt(item.get('score'))}"
            )
    else:
        lines.append("selection_decisions:         (none)")
    return "\n".join(lines) + "\n"


def render_strategy_signaling_panel(snap: CoreSnapshot) -> str:
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    surf = st.get("strategy_signaling") or {}
    if not isinstance(surf, dict):
        surf = {}

    feature_snapshot = surf.get("feature_snapshot") or {}
    if not isinstance(feature_snapshot, dict):
        feature_snapshot = {}

    regime = surf.get("regime") or {}
    if not isinstance(regime, dict):
        regime = {}

    top_signal = surf.get("top_signal") or {}
    if not isinstance(top_signal, dict):
        top_signal = {}

    signals = surf.get("signals") or []
    if not isinstance(signals, list):
        signals = []

    sources_checked = surf.get("sources_checked") or []
    if not isinstance(sources_checked, list):
        sources_checked = []

    lines: list[str] = []
    lines.append("=== MontrixBot :: Strategy Signaling (read-only) ===")
    lines.append(f"status:                      {_fmt(surf.get('status'))}")
    lines.append(f"version:                     {_fmt(surf.get('version'))}")
    lines.append(f"signal_generation_mode:      {_fmt(surf.get('signal_generation_mode'))}")
    lines.append(f"primary_reason_code:         {_fmt(surf.get('primary_reason_code'))}")
    lines.append(f"recommended_operator_action: {_fmt(surf.get('recommended_operator_action'))}")
    lines.append(f"summary:                     {_fmt(surf.get('summary'))}")
    lines.append(f"regime:                      {_fmt(regime.get('regime'))}")
    lines.append(f"regime_confidence:           {_fmt(regime.get('confidence'))}")
    lines.append(f"regime_reason_code:          {_fmt(regime.get('reason_code'))}")
    lines.append(f"top_strategy_id:             {_fmt(feature_snapshot.get('top_strategy_id'))}")
    lines.append(f"top_strategy_score:          {_fmt(feature_snapshot.get('top_strategy_score'))}")
    lines.append(f"market_trend:                {_fmt(feature_snapshot.get('market_trend'))}")
    lines.append(f"price_return_pct:            {_fmt(feature_snapshot.get('price_return_pct'))}")
    lines.append(f"price_range_pct:             {_fmt(feature_snapshot.get('price_range_pct'))}")

    if top_signal:
        lines.append("top_signal:")
        lines.append(
            "- "
            f"strategy_id={_fmt(top_signal.get('strategy_id'))} "
            f"signal_bias={_fmt(top_signal.get('signal_bias'))} "
            f"signal_confidence={_fmt(top_signal.get('signal_confidence'))} "
            f"signal_strength={_fmt(top_signal.get('signal_strength'))} "
            f"recommended_action={_fmt(top_signal.get('recommended_action'))} "
            f"selection_decision={_fmt(top_signal.get('selection_decision'))}"
        )
    else:
        lines.append("top_signal:                  (none)")

    if signals:
        lines.append("signals:")
        for item in signals:
            if not isinstance(item, dict):
                continue
            lines.append(
                "- "
                f"strategy_id={_fmt(item.get('strategy_id'))} "
                f"signal_bias={_fmt(item.get('signal_bias'))} "
                f"signal_confidence={_fmt(item.get('signal_confidence'))} "
                f"signal_strength={_fmt(item.get('signal_strength'))} "
                f"recommended_action={_fmt(item.get('recommended_action'))} "
                f"reason_code={_fmt(item.get('reason_code'))}"
            )
    else:
        lines.append("signals:                     (none)")

    lines.append(
        "sources_checked:             "
        + (", ".join(str(x) for x in sources_checked) if sources_checked else "-")
    )
    return "\n".join(lines) + "\n"


def render_real_final_acceptance_panel(snap: CoreSnapshot) -> str:
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    surf = st.get("real_final_acceptance") or {}
    if not isinstance(surf, dict):
        surf = {}

    sources_checked = surf.get("sources_checked") or []
    if not isinstance(sources_checked, list):
        sources_checked = []

    lines: list[str] = []
    lines.append("=== MontrixBot :: REAL Final Acceptance (read-only) ===")
    lines.append(f"status:                      {_fmt(surf.get('status'))}")
    lines.append(f"version:                     {_fmt(surf.get('version'))}")
    lines.append(f"release_line:                {_fmt(surf.get('release_line'))}")
    lines.append(f"autonomous_trading_ready:    {_fmt(surf.get('autonomous_trading_ready'))}")
    lines.append(f"strategy_scope:              {_fmt(surf.get('strategy_scope'))}")
    lines.append(f"operator_mode:               {_fmt(surf.get('operator_mode'))}")
    lines.append(f"execution_mode:              {_fmt(surf.get('execution_mode'))}")
    lines.append(f"workflow_status:             {_fmt(surf.get('workflow_status'))}")
    lines.append(f"execution_status:            {_fmt(surf.get('execution_status'))}")
    lines.append(f"operator_gate_ready:         {_fmt(surf.get('operator_gate_ready'))}")
    lines.append(f"risk_reason_code:            {_fmt(surf.get('risk_reason_code'))}")
    lines.append(f"signaling_status:            {_fmt(surf.get('signaling_status'))}")
    lines.append(f"top_strategy_id:             {_fmt(surf.get('top_strategy_id'))}")
    lines.append(f"performance_status:          {_fmt(surf.get('performance_status'))}")
    lines.append(f"performance_checkpoint:      {_fmt(surf.get('performance_checkpoint'))}")
    lines.append(f"latency_decision:            {_fmt(surf.get('latency_decision'))}")
    lines.append(f"latency_reason_code:         {_fmt(surf.get('latency_reason_code'))}")
    lines.append(f"batching_mode:               {_fmt(surf.get('batching_mode'))}")
    lines.append(f"cancel_replace_mode:         {_fmt(surf.get('cancel_replace_mode'))}")
    lines.append(f"overload_protection_status:  {_fmt(surf.get('overload_protection_status'))}")
    lines.append(f"primary_reason_code:         {_fmt(surf.get('primary_reason_code'))}")
    lines.append(f"recommended_operator_action: {_fmt(surf.get('recommended_operator_action'))}")
    lines.append(f"summary:                     {_fmt(surf.get('summary'))}")
    lines.append(
        "sources_checked:             "
        + (", ".join(str(x) for x in sources_checked) if sources_checked else "-")
    )
    return "\n".join(lines) + "\n"


def render_real_strategy_instances_panel(snap: CoreSnapshot) -> str:
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    surf = st.get("real_strategy_instances") or {}
    if not isinstance(surf, dict):
        surf = {}

    status = _fmt(surf.get("status"))
    instances_count = _fmt(surf.get("instances_count"), default="0")
    summary = _fmt(surf.get("summary"))
    items = surf.get("items") or []
    if not isinstance(items, list):
        items = []

    lines: list[str] = []
    lines.append("=== MontrixBot :: REAL Strategy Instances (read-only) ===")
    lines.append(f"status:                      {status}")
    lines.append(f"instances_count:             {instances_count}")
    lines.append(f"summary:                     {summary}")
    if items:
        lines.append("items:")
        for item in items:
            if not isinstance(item, dict):
                continue
            has_ownership_fields = any(
                key in item for key in ("owner_type", "ownership_status", "takeover_required")
            )

            base_line = (
                "- "
                f"strategy_id={_fmt(item.get('strategy_id'))} "
                f"instance_id={_fmt(item.get('instance_id'))} "
                f"state={_fmt(item.get('state'))} "
            )

            if has_ownership_fields:
                base_line += (
                    f"owner_type={_fmt(item.get('owner_type'))} "
                    f"ownership_status={_fmt(item.get('ownership_status'))} "
                    f"takeover_required={_fmt(item.get('takeover_required'))} "
                )

            base_line += (
                f"safe_to_resume={_fmt(item.get('safe_to_resume'))} "
                f"owned_assets_count={_fmt(item.get('owned_assets_count'))} "
                f"owned_orders_count={_fmt(item.get('owned_orders_count'))}"
            )

            if "protective_orders_count" in item:
                base_line += f" protective_orders_count={_fmt(item.get('protective_orders_count'))}"

            lines.append(base_line)
    else:
        lines.append("items:                       (no persisted REAL strategy instances)")
    return "\n".join(lines) + "\n"


def render_real_strategy_ownership_panel(snap: CoreSnapshot) -> str:
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    surf = st.get("real_strategy_ownership") or {}
    if not isinstance(surf, dict):
        surf = {}

    status = _fmt(surf.get("status"))
    items_count = _fmt(surf.get("items_count"), default="0")
    summary = _fmt(surf.get("summary"))
    items = surf.get("items") or []
    if not isinstance(items, list):
        items = []

    lines: list[str] = []
    lines.append("=== MontrixBot :: REAL Strategy Ownership (read-only) ===")
    lines.append(f"status:                      {status}")
    lines.append(f"items_count:                 {items_count}")
    lines.append(f"summary:                     {summary}")
    if items:
        lines.append("items:")
        for item in items:
            if not isinstance(item, dict):
                continue
            lines.append(
                "- "
                f"strategy_id={_fmt(item.get('strategy_id'))} "
                f"instance_id={_fmt(item.get('instance_id'))} "
                f"owner_type={_fmt(item.get('owner_type'))} "
                f"ownership_status={_fmt(item.get('ownership_status'))} "
                f"takeover_required={_fmt(item.get('takeover_required'))} "
                f"owner_strategy_id={_fmt(item.get('owner_strategy_id'))} "
                f"owner_instance_id={_fmt(item.get('owner_instance_id'))}"
            )
    else:
        lines.append("items:                       (no REAL strategy ownership items)")
    return "\n".join(lines) + "\n"


def render_real_strategy_protection_panel(snap: CoreSnapshot) -> str:
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    surf = st.get("real_strategy_protection") or {}
    if not isinstance(surf, dict):
        surf = {}

    status = _fmt(surf.get("status"))
    items_count = _fmt(surf.get("items_count"), default="0")
    summary = _fmt(surf.get("summary"))
    items = surf.get("items") or []
    if not isinstance(items, list):
        items = []

    lines: list[str] = []
    lines.append("=== MontrixBot :: REAL Strategy Protection (read-only) ===")
    lines.append(f"status:                      {status}")
    lines.append(f"items_count:                 {items_count}")
    lines.append(f"summary:                     {summary}")
    if items:
        lines.append("items:")
        for item in items:
            if not isinstance(item, dict):
                continue
            lines.append(
                "- "
                f"strategy_id={_fmt(item.get('strategy_id'))} "
                f"instance_id={_fmt(item.get('instance_id'))} "
                f"state={_fmt(item.get('state'))} "
                f"protection_status={_fmt(item.get('protection_status'))} "
                f"protective_orders_count={_fmt(item.get('protective_orders_count'))} "
                f"open_protective_orders_count={_fmt(item.get('open_protective_orders_count'))} "
                f"offline_protective_fill_detected={_fmt(item.get('offline_protective_fill_detected'))} "
                f"triggered_protective_order_ids_count={_fmt(item.get('triggered_protective_order_ids_count'))} "
                f"recommended_action={_fmt(item.get('recommended_action'))}"
            )
    else:
        lines.append("items:                       (no REAL strategy protection items)")
    return "\n".join(lines) + "\n"
    
    
def render_real_strategy_recovery_panel(snap: CoreSnapshot) -> str:
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    surf = st.get("real_strategy_recovery") or {}
    if not isinstance(surf, dict):
        surf = {}

    status = _fmt(surf.get("status"))
    items_count = _fmt(surf.get("items_count"), default="0")
    summary = _fmt(surf.get("summary"))
    items = surf.get("items") or []
    if not isinstance(items, list):
        items = []

    lines: list[str] = []
    lines.append("=== MontrixBot :: REAL Strategy Recovery (read-only) ===")
    lines.append(f"status:                      {status}")
    lines.append(f"items_count:                 {items_count}")
    lines.append(f"summary:                     {summary}")
    if items:
        lines.append("items:")
        for item in items:
            if not isinstance(item, dict):
                continue
            lines.append(
                "- "
                f"strategy_id={_fmt(item.get('strategy_id'))} "
                f"instance_id={_fmt(item.get('instance_id'))} "
                f"reconcile_status={_fmt(item.get('reconcile_status'))} "
                f"safe_to_resume={_fmt(item.get('safe_to_resume'))} "
                f"owned_confidence={_fmt(item.get('owned_confidence'))} "
                f"external_mutation_detected={_fmt(item.get('external_mutation_detected'))} "
                f"snapshot_freshness_status={_fmt(item.get('snapshot_freshness_status'))} "
                f"snapshot_age_sec={_fmt(item.get('snapshot_age_sec'))} "
                f"state_age_sec={_fmt(item.get('state_age_sec'))} "
                f"protective_status={_fmt(item.get('protective_status'))} "
                f"offline_protective_fill_detected={_fmt(item.get('offline_protective_fill_detected'))} "
                f"triggered_protective_order_ids_count={_fmt(item.get('triggered_protective_order_ids_count'))} "
                f"recommended_action={_fmt(item.get('recommended_action'))}"
            )
    else:
        lines.append("items:                       (no REAL strategy recovery items)")
    return "\n".join(lines) + "\n"
    
    
def render_sim_positions_panel(snap: CoreSnapshot) -> str:
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    surf = st.get("sim_positions_surface") or {}
    if not isinstance(surf, dict):
        surf = {}

    status = _fmt(surf.get("status"))
    open_positions_count = _fmt(surf.get("open_positions_count"), default="0")
    gross_exposure = _fmt(surf.get("gross_exposure"), default="0.0")
    primary_reason_code = _fmt(surf.get("primary_reason_code"))
    recommended_operator_action = _fmt(surf.get("recommended_operator_action"))
    summary = _fmt(surf.get("summary"))

    positions_operator_state = "ACTIVE_SIM_POSITIONS"
    positions_operator_note = "Open simulated positions are present."
    if status == "EMPTY":
        positions_operator_state = "EMPTY_SIM_POSITIONS"
        positions_operator_note = "No open simulated positions right now."
    elif status == "PARTIAL":
        positions_operator_state = "PARTIAL_SIM_POSITIONS"
        positions_operator_note = "SIM position telemetry is partial — inspect recent SIM events before trusting this panel."

    positions = surf.get("positions") or []
    if not isinstance(positions, list):
        positions = []

    lines: list[str] = []
    lines.append("=== MontrixBot :: SIM Positions (read-only) ===")
    lines.append(f"status:                      {status}")
    lines.append(f"open_positions_count:        {open_positions_count}")
    lines.append(f"gross_exposure:              {gross_exposure}")
    lines.append(f"primary_reason_code:         {primary_reason_code}")
    lines.append(f"recommended_operator_action: {recommended_operator_action}")
    lines.append(f"summary:                     {summary}")
    lines.append(f"operator_state:              {positions_operator_state}")
    lines.append(f"operator_note:               {positions_operator_note}")
    if positions:
        lines.append("positions:")
        for item in positions:
            if not isinstance(item, dict):
                continue
            lines.append(
                "- "
                f"{_fmt(item.get('symbol'))} "
                f"state={_fmt(item.get('state'))} "
                f"qty={_fmt(item.get('qty'))} "
                f"avg_price={_fmt(item.get('avg_price'))} "
                f"gross_exposure={_fmt(item.get('gross_exposure'))}"
            )
    else:
        lines.append("positions:                   (no open simulated positions)")
    return "\n".join(lines) + "\n"


def render_sim_trades_panel(snap: CoreSnapshot) -> str:
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    surf = st.get("sim_trades_surface") or {}
    if not isinstance(surf, dict):
        surf = {}

    status = _fmt(surf.get("status"))
    trades_count = _fmt(surf.get("trades_count"), default="0")
    realized_pnl_closed_total = _fmt(surf.get("realized_pnl_closed_total"), default="0.0")
    primary_reason_code = _fmt(surf.get("primary_reason_code"))
    recommended_operator_action = _fmt(surf.get("recommended_operator_action"))
    summary = _fmt(surf.get("summary"))

    trades_operator_state = "ACTIVE_SIM_TRADES"
    trades_operator_note = "Closed simulated trades are available for operator review."
    if status == "EMPTY":
        trades_operator_state = "EMPTY_SIM_TRADES"
        trades_operator_note = "No closed simulated trades yet."
    elif status == "PARTIAL":
        trades_operator_state = "PARTIAL_SIM_TRADES"
        trades_operator_note = "SIM trade telemetry is partial — inspect recent SIM events before trusting this panel."

    recent_trades = surf.get("recent_trades") or []
    if not isinstance(recent_trades, list):
        recent_trades = []

    lines: list[str] = []
    lines.append("=== MontrixBot :: SIM Trades (read-only) ===")
    lines.append(f"status:                      {status}")
    lines.append(f"trades_count:                {trades_count}")
    lines.append(f"realized_pnl_closed_total:   {realized_pnl_closed_total}")
    lines.append(f"primary_reason_code:         {primary_reason_code}")
    lines.append(f"recommended_operator_action: {recommended_operator_action}")
    lines.append(f"summary:                     {summary}")
    lines.append(f"operator_state:              {trades_operator_state}")
    lines.append(f"operator_note:               {trades_operator_note}")
    if recent_trades:
        lines.append("recent_trades:")
        for item in recent_trades:
            if not isinstance(item, dict):
                continue
            lines.append(
                "- "
                f"{_fmt(item.get('symbol'))} "
                f"pnl={_fmt(item.get('realized_pnl'))} "
                f"closed_by={_fmt(item.get('closed_by'))} "
                f"start={_fmt(item.get('ts_start_utc'))} "
                f"end={_fmt(item.get('ts_end_utc'))}"
            )
    else:
        lines.append("recent_trades:               (no closed simulated trades)")
    return "\n".join(lines) + "\n"


def render_real_positions_panel(snap: CoreSnapshot) -> str:
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    surf = st.get("real_positions_surface") or {}
    if not isinstance(surf, dict):
        surf = {}

    status = _fmt(surf.get("status"))
    open_positions_count = _fmt(surf.get("open_positions_count"), default="0")
    primary_reason_code = _fmt(surf.get("primary_reason_code"))
    recommended_operator_action = _fmt(surf.get("recommended_operator_action"))
    summary = _fmt(surf.get("summary"))

    operator_state = "ACTIVE_REAL_POSITIONS"
    operator_note = "Accepted REAL executions imply open positions for operator review."
    if status == "EMPTY":
        operator_state = "EMPTY_REAL_POSITIONS"
        operator_note = "No open REAL positions are visible yet."
    elif status == "PARTIAL":
        operator_state = "PARTIAL_REAL_POSITIONS"
        operator_note = "REAL position telemetry is partial — inspect execution request/decision artifacts before trusting this panel."

    positions = surf.get("positions") or []
    if not isinstance(positions, list):
        positions = []

    lines: list[str] = []
    lines.append("=== MontrixBot :: REAL Positions (read-only) ===")
    lines.append(f"status:                      {status}")
    lines.append(f"open_positions_count:        {open_positions_count}")
    lines.append(f"primary_reason_code:         {primary_reason_code}")
    lines.append(f"recommended_operator_action: {recommended_operator_action}")
    lines.append(f"summary:                     {summary}")
    lines.append(f"operator_state:              {operator_state}")
    lines.append(f"operator_note:               {operator_note}")
    if positions:
        lines.append("positions:")
        for item in positions:
            if not isinstance(item, dict):
                continue
            lines.append(
                "- "
                f"{_fmt(item.get('symbol'))} "
                f"net_qty={_fmt(item.get('net_qty'))} "
                f"buy_qty={_fmt(item.get('buy_qty'))} "
                f"sell_qty={_fmt(item.get('sell_qty'))} "
                f"last_trade={_fmt(item.get('last_trade_ts_utc'))}"
            )
    else:
        lines.append("positions:                   (no open REAL positions)")
    return "\n".join(lines) + "\n"


def render_real_trades_panel(snap: CoreSnapshot) -> str:
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    surf = st.get("real_trades_surface") or {}
    if not isinstance(surf, dict):
        surf = {}

    status = _fmt(surf.get("status"))
    trades_count = _fmt(surf.get("trades_count"), default="0")
    primary_reason_code = _fmt(surf.get("primary_reason_code"))
    recommended_operator_action = _fmt(surf.get("recommended_operator_action"))
    summary = _fmt(surf.get("summary"))

    operator_state = "ACTIVE_REAL_TRADES"
    operator_note = "Accepted REAL execution attempts are available for operator review."
    if status == "EMPTY":
        operator_state = "EMPTY_REAL_TRADES"
        operator_note = "No accepted REAL execution attempts yet."
    elif status == "PARTIAL":
        operator_state = "PARTIAL_REAL_TRADES"
        operator_note = "REAL trade telemetry is partial — inspect execution request/decision artifacts before trusting this panel."

    recent_trades = surf.get("recent_trades") or []
    if not isinstance(recent_trades, list):
        recent_trades = []

    lines: list[str] = []
    lines.append("=== MontrixBot :: REAL Trades (read-only) ===")
    lines.append(f"status:                      {status}")
    lines.append(f"trades_count:                {trades_count}")
    lines.append(f"primary_reason_code:         {primary_reason_code}")
    lines.append(f"recommended_operator_action: {recommended_operator_action}")
    lines.append(f"summary:                     {summary}")
    lines.append(f"operator_state:              {operator_state}")
    lines.append(f"operator_note:               {operator_note}")
    if recent_trades:
        lines.append("recent_trades:")
        for item in recent_trades:
            if not isinstance(item, dict):
                continue
            lines.append(
                "- "
                f"{_fmt(item.get('symbol'))} "
                f"action={_fmt(item.get('action'))} "
                f"side={_fmt(item.get('side'))} "
                f"qty={_fmt(item.get('quantity'))} "
                f"mode={_fmt(item.get('mode'))} "
                f"reason={_fmt(item.get('reason_code'))}"
            )
    else:
        lines.append("recent_trades:               (no accepted REAL execution attempts)")
    return "\n".join(lines) + "\n"


def render_sim_portfolio_panel(snap: CoreSnapshot) -> str:
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    surf = st.get("sim_portfolio_surface") or {}
    if not isinstance(surf, dict):
        surf = {}

    status = _fmt(surf.get("status"))
    activity_state = _fmt(surf.get("activity_state"))
    operator_headline = _fmt(surf.get("operator_headline"))
    operator_summary = _fmt(surf.get("operator_summary"))
    open_positions_count = _fmt(surf.get("open_positions_count"), default="0")
    closed_trades_count = _fmt(surf.get("closed_trades_count"), default="0")
    executions_count = _fmt(surf.get("executions_count"), default="0")
    gross_exposure = _fmt(surf.get("gross_exposure"), default="0.0")
    realized_pnl_closed_total = _fmt(surf.get("realized_pnl_closed_total"), default="0.0")
    primary_reason_code = _fmt(surf.get("primary_reason_code"))
    recommended_operator_action = _fmt(surf.get("recommended_operator_action"))
    summary = _fmt(surf.get("summary"))

    symbols_seen = surf.get("symbols_seen") or []
    if not isinstance(symbols_seen, list):
        symbols_seen = []
    symbols_seen_s = ", ".join([str(x) for x in symbols_seen if isinstance(x, str) and x]) or "-"

    warnings = surf.get("warnings") or []
    if not isinstance(warnings, list):
        warnings = []
    warnings_s = ", ".join([str(x) for x in warnings if isinstance(x, str) and x]) or "-"

    portfolio_operator_state = "IDLE_SIM_PORTFOLIO"
    portfolio_operator_note = "SIM paper-trading is idle; no operator action is implied."
    if status == "PARTIAL":
        portfolio_operator_state = "PARTIAL_SIM_PORTFOLIO"
        portfolio_operator_note = "SIM portfolio telemetry is partial — inspect recent SIM events before trusting this panel."
    elif activity_state == "OPEN_POSITIONS":
        portfolio_operator_state = "OPEN_POSITIONS_SIM_PORTFOLIO"
        portfolio_operator_note = "Open simulated positions are active; review exposure and recent trades together."
    elif activity_state == "ACTIVE":
        portfolio_operator_state = "ACTIVE_SIM_PORTFOLIO"
        portfolio_operator_note = "Recent simulated trading activity is available even though no open positions remain."

    lines: list[str] = []
    lines.append("=== MontrixBot :: SIM Portfolio (read-only) ===")
    lines.append(f"status:                      {status}")
    lines.append(f"activity_state:              {activity_state}")
    lines.append(f"headline:                    {operator_headline}")
    lines.append(f"operator_summary:            {operator_summary}")
    lines.append(f"operator_state:              {portfolio_operator_state}")
    lines.append(f"operator_note:               {portfolio_operator_note}")
    lines.append(f"open_positions_count:        {open_positions_count}")
    lines.append(f"closed_trades_count:         {closed_trades_count}")
    lines.append(f"executions_count:            {executions_count}")
    lines.append(f"gross_exposure:              {gross_exposure}")
    lines.append(f"realized_pnl_closed_total:   {realized_pnl_closed_total}")
    lines.append(f"symbols_seen:                {symbols_seen_s}")
    lines.append(f"warnings:                    {warnings_s}")
    lines.append(f"primary_reason_code:         {primary_reason_code}")
    lines.append(f"recommended_operator_action: {recommended_operator_action}")
    lines.append(f"summary:                     {summary}")
    return "\n".join(lines) + "\n"


def render_activity_feed_panel(snap: CoreSnapshot) -> str:
    """
    Render a read-only Recent Activity panel from snapshot.status.

    Source of truth: snapshot only (snap.status.activity_feed_surface).
    No filesystem access here, no writes, no side effects.
    """
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    surf = st.get("activity_feed_surface") or {}
    if not isinstance(surf, dict):
        surf = {}

    status = _fmt(surf.get("status"))
    items_count = _fmt(surf.get("items_count"), default="0")
    primary_reason_code = _fmt(surf.get("primary_reason_code"))
    recommended_operator_action = _fmt(surf.get("recommended_operator_action"))
    summary = _fmt(surf.get("summary"))

    items = surf.get("items") or []
    if not isinstance(items, list):
        items = []

    lines: list[str] = []
    lines.append("=== MontrixBot :: Recent Activity (read-only) ===")
    lines.append(f"status:                      {status}")
    lines.append(f"items_count:                 {items_count}")
    lines.append(f"primary_reason_code:         {primary_reason_code}")
    lines.append(f"recommended_operator_action: {recommended_operator_action}")
    lines.append(f"summary:                     {summary}")
    if items:
        lines.append("items:")
        for item in items:
            if not isinstance(item, dict):
                continue
            lines.append(
                "- "
                f"{_fmt(item.get('ts_utc'), default='')} "
                f"event={_fmt(item.get('event_type'))} "
                f"reason={_fmt(item.get('reason_code'))} "
                f"source={_fmt(item.get('source'))} "
                f"summary={_fmt(item.get('summary'))}"
            )
    else:
        lines.append("items:                       (no recent operator activity)")
    return "\n".join(lines) + "\n"
    

def render_signals_explain_panel(snap: CoreSnapshot) -> str:
    """
    Render a read-only Signals / Explain panel from snapshot.status.

    Source of truth: snapshot only (snap.status.signals_explain_surface).
    No filesystem access here, no writes, no side effects.
    """
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    surf = st.get("signals_explain_surface") or {}
    if not isinstance(surf, dict):
        surf = {}

    status = _fmt(surf.get("status"))
    market_status = _fmt(surf.get("market_status"))
    market_trend = _fmt(surf.get("market_trend"))
    latest_price = _fmt(surf.get("latest_price"))
    sim_activity = _fmt(surf.get("sim_activity"))
    recent_activity_events = _fmt(surf.get("recent_activity_events"), default="0")
    narrative_summary = _fmt(surf.get("narrative_summary"))
    primary_reason_code = _fmt(surf.get("primary_reason_code"))
    recommended_operator_action = _fmt(surf.get("recommended_operator_action"))

    lines: list[str] = []
    lines.append("=== MontrixBot :: Signals / Explain (read-only) ===")
    lines.append(f"status:                      {status}")
    lines.append(f"market_status:               {market_status}")
    lines.append(f"market_trend:                {market_trend}")
    lines.append(f"latest_price:                {latest_price}")
    lines.append(f"sim_activity:                {sim_activity}")
    lines.append(f"recent_activity_events:      {recent_activity_events}")
    lines.append(f"primary_reason_code:         {primary_reason_code}")
    lines.append(f"recommended_operator_action: {recommended_operator_action}")
    lines.append(f"narrative_summary:           {narrative_summary}")
    return "\n".join(lines) + "\n"
    
    
def render_operator_attention_panel(snap: CoreSnapshot) -> str:
    """
    Render a read-only Operator Attention panel from snapshot.status.

    Source of truth: snapshot only (snap.status.operator_attention_surface).
    No filesystem access here, no writes, no side effects.
    """
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    surf = st.get("operator_attention_surface") or {}
    if not isinstance(surf, dict):
        surf = {}

    status = _fmt(surf.get("status"))
    focus_zone = _fmt(surf.get("focus_zone"))
    priority = _fmt(surf.get("priority"))
    headline = _fmt(surf.get("headline"))
    why_now = _fmt(surf.get("why_now"))
    primary_reason_code = _fmt(surf.get("primary_reason_code"))
    recommended_operator_action = _fmt(surf.get("recommended_operator_action"))
    summary = _fmt(surf.get("summary"))

    attention_targets = surf.get("attention_targets") or []
    if not isinstance(attention_targets, list):
        attention_targets = []
    attention_targets_s = ", ".join([str(x) for x in attention_targets if isinstance(x, str) and x]) or "-"

    navigation_hints = surf.get("navigation_hints") or []
    if not isinstance(navigation_hints, list):
        navigation_hints = []
    navigation_hint_parts: list[str] = []
    for item in navigation_hints:
        if not isinstance(item, dict):
            continue
        target = str(item.get("target") or "")
        panel_key = str(item.get("panel_key") or "")
        tab_name = str(item.get("tab_name") or "")
        panel_title = str(item.get("panel_title") or "")
        if target and panel_key and tab_name and panel_title:
            navigation_hint_parts.append(f"{target} -> {panel_key} -> {tab_name} -> {panel_title}")
        elif target and panel_key and panel_title:
            navigation_hint_parts.append(f"{target} -> {panel_key} -> {panel_title}")
        elif target and panel_title:
            navigation_hint_parts.append(f"{target} -> {panel_title}")
    navigation_hints_s = " | ".join(navigation_hint_parts) or "-"

    sources_checked = surf.get("sources_checked") or []
    if not isinstance(sources_checked, list):
        sources_checked = []
    sources_checked_s = ", ".join([str(x) for x in sources_checked if isinstance(x, str) and x]) or "-"

    lines: list[str] = []
    lines.append("=== MontrixBot :: Operator Attention (read-only) ===")
    lines.append(f"status:                      {status}")
    lines.append(f"focus_zone:                  {focus_zone}")
    lines.append(f"priority:                    {priority}")
    lines.append(f"headline:                    {headline}")
    lines.append(f"why_now:                     {why_now}")
    lines.append(f"primary_reason_code:         {primary_reason_code}")
    lines.append(f"attention_targets:           {attention_targets_s}")
    lines.append(f"navigation_hints:            {navigation_hints_s}")
    lines.append(f"sources_checked:             {sources_checked_s}")
    lines.append(f"recommended_operator_action: {recommended_operator_action}")
    lines.append(f"summary:                     {summary}")
    return "\n".join(lines) + "\n"


def render_operator_attention_strip(snap: CoreSnapshot) -> str:
    """
    Render a compact read-only attention strip from snapshot.status.

    Source of truth: snapshot only (snap.status.operator_attention_surface).
    No filesystem access here, no writes, no side effects.
    """
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    surf = st.get("operator_attention_surface") or {}
    if not isinstance(surf, dict):
        surf = {}

    focus_zone = _fmt(surf.get("focus_zone"))
    priority = _fmt(surf.get("priority"))
    headline = _fmt(surf.get("headline"))
    primary_reason_code = _fmt(surf.get("primary_reason_code"))
    recommended_operator_action = _fmt(surf.get("recommended_operator_action"))

    attention_targets = surf.get("attention_targets") or []
    if not isinstance(attention_targets, list):
        attention_targets = []
    first_target = "-"
    for item in attention_targets:
        if isinstance(item, str) and item:
            first_target = item
            break

    primary_navigation_hint = surf.get("primary_navigation_hint") or {}
    if not isinstance(primary_navigation_hint, dict):
        primary_navigation_hint = {}
    primary_navigation_target = _fmt(primary_navigation_hint.get("target"))
    primary_navigation_panel_key = _fmt(primary_navigation_hint.get("panel_key"))
    primary_navigation_tab_name = _fmt(primary_navigation_hint.get("tab_name"))
    primary_navigation_panel_title = _fmt(primary_navigation_hint.get("panel_title"))
    if primary_navigation_panel_key != "-" and primary_navigation_tab_name != "-":
        primary_navigation_hint_s = (
            f"{primary_navigation_target} -> {primary_navigation_panel_key} -> "
            f"{primary_navigation_tab_name} -> {primary_navigation_panel_title}"
        )
    elif primary_navigation_panel_key != "-":
        primary_navigation_hint_s = (
            f"{primary_navigation_target} -> {primary_navigation_panel_key} -> {primary_navigation_panel_title}"
        )
    else:
        primary_navigation_hint_s = f"{primary_navigation_target} -> {primary_navigation_panel_title}"

    lines: list[str] = []
    lines.append("=== MontrixBot :: Attention Strip (read-only) ===")
    lines.append(f"focus_zone:                  {focus_zone}")
    lines.append(f"priority:                    {priority}")
    lines.append(f"headline:                    {headline}")
    lines.append(f"primary_reason_code:         {primary_reason_code}")
    lines.append(f"primary_target:              {first_target}")
    lines.append(f"primary_navigation_hint:     {primary_navigation_hint_s}")
    lines.append(f"recommended_operator_action: {recommended_operator_action}")
    return "\n".join(lines) + "\n"


def render_operator_status_overview_panel(snap: CoreSnapshot) -> str:
    """
    Render a read-only operator-facing system overview from snapshot.status.

    Source of truth: snapshot only (snap.status.operator_status_overview).
    No filesystem access here, no writes, no side effects.
    """
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    ovs = st.get("operator_status_overview") or {}
    if not isinstance(ovs, dict):
        ovs = {}

    status = _fmt(ovs.get("status"))
    focus_area = _fmt(ovs.get("focus_area"))
    summary = _fmt(ovs.get("summary"))
    headline = _fmt(ovs.get("headline"))
    primary_reason_code = _fmt(ovs.get("primary_reason_code"))
    recommended_operator_action = _fmt(ovs.get("recommended_operator_action"))
    requires_operator_attention = _fmt(ovs.get("requires_operator_attention"))
    snapshot_freshness = _fmt(ovs.get("snapshot_freshness"))

    active_blockers = ovs.get("active_blockers") or []
    if not isinstance(active_blockers, list):
        active_blockers = []
    blockers_s = ", ".join([str(x) for x in active_blockers if isinstance(x, str) and x]) or "-"

    lines: list[str] = []
    lines.append("=== MontrixBot :: Operator Status Overview (read-only) ===")
    lines.append(f"status:                      {status}")
    lines.append(f"focus_area:                  {focus_area}")
    lines.append(f"headline:                    {headline}")
    lines.append(f"primary_reason_code:         {primary_reason_code}")
    lines.append(f"recommended_operator_action: {recommended_operator_action}")
    lines.append(f"requires_operator_attention: {requires_operator_attention}")
    lines.append(f"snapshot_freshness:          {snapshot_freshness}")
    lines.append(f"active_blockers:             {blockers_s}")
    lines.append(f"summary:                     {summary}")
    return "\n".join(lines) + "\n"


def render_system_status_summary_panel(snap: CoreSnapshot) -> str:
    """
    Render a compact read-only operator summary from snapshot.status.

    Source of truth:
      - snapshot.status
      - snapshot.status.real_operator_gate

    No policy/runtime imports, no writes, no side effects.
    """
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    rog = st.get("real_operator_gate") or {}
    if not isinstance(rog, dict):
        rog = {}

    safe_mode = _fmt(st.get("safe_mode_status"))
    if safe_mode == "n/a":
        safe_mode = _fmt(st.get("safe_mode"))

    snapshot_age_sec = _fmt(st.get("snapshot_age_sec"))
    snapshot_freshness = _fmt(st.get("snapshot_freshness"))
    if snapshot_freshness == "n/a":
        snapshot_freshness = _fmt(st.get("snapshot_freshness_status"))

    ready = _fmt(rog.get("ready"))
    armed = _fmt(rog.get("armed"))
    panic_stop = _fmt(rog.get("panic_stop"))
    real_mode = _fmt(rog.get("real_mode"))
    blockers = rog.get("blockers") or []
    if not isinstance(blockers, list):
        blockers = []

    blocker_codes: list[str] = []
    for b in blockers:
        if not isinstance(b, dict):
            continue
        code = b.get("code")
        if isinstance(code, str) and code:
            blocker_codes.append(code)

    lines: list[str] = []
    lines.append("=== MontrixBot :: System Status Summary (read-only) ===")
    lines.append(f"safe_mode:         {safe_mode}")
    lines.append(f"snapshot_age_sec:  {snapshot_age_sec}")
    lines.append(f"snapshot_fresh:    {snapshot_freshness}")
    lines.append(f"operator_ready:    {ready}")
    lines.append(f"real_armed:        {armed}")
    lines.append(f"panic_stop:        {panic_stop}")
    lines.append(f"real_mode:         {real_mode}")
    if blocker_codes:
        lines.append(f"active_blockers:   {', '.join(blocker_codes)}")
    else:
        lines.append("active_blockers:   -")
    return "\n".join(lines) + "\n"


def render_notifications_panel(
    snap: CoreSnapshot,
    *,
    min_severity: str = "INFO",
    max_items: int = 20,
    history_max_items: int = 30,
    code_filter: str | None = None,
) -> str:
    """
    Render a read-only Notifications panel from a CoreSnapshot.

    Source of truth: snapshot only (snap.status).
    This surface is produced by StatusService (derived notifications + optional history).

    Filtering contract (UI-only, no side effects):
      - min_severity: INFO | WARN | BLOCK
      - code_filter: optional comma-separated allowlist of codes
    """
    st = snap.status or {}

    notes = st.get("notifications") or []
    if not isinstance(notes, list):
        notes = []

    hist = st.get("notification_history") or []
    if not isinstance(hist, list):
        hist = []

    allow: set[str] | None = None
    if isinstance(code_filter, str) and code_filter.strip():
        allow = {x.strip() for x in code_filter.split(",") if x.strip()}
        if not allow:
            allow = None

    min_rank = _sev_rank(min_severity)

    def _passes(code: str, sev: str) -> bool:
        if _sev_rank(sev) < min_rank:
            return False
        if allow is not None and str(code) not in allow:
            return False
        return True

    cur: list[dict] = []
    for n in notes:
        if not isinstance(n, dict):
            continue
        code = n.get("code")
        sev = n.get("severity")
        if not isinstance(code, str) or not code:
            continue
        if not isinstance(sev, str) or not sev:
            sev = "INFO"
        if not _passes(code, sev):
            continue
        cur.append(n)

    cur.sort(key=lambda x: (-_sev_rank(_fmt(x.get("severity"), default="INFO")), _fmt(x.get("code"))))

    if max_items < 1:
        max_items = 1
    cur = cur[: int(max_items)]

    hist2: list[dict] = []
    for h in hist:
        if not isinstance(h, dict):
            continue
        code = h.get("code")
        sev = h.get("severity")
        if not isinstance(code, str) or not code:
            continue
        if not isinstance(sev, str) or not sev:
            sev = "INFO"
        if not _passes(code, sev):
            continue
        hist2.append(h)

    if history_max_items < 1:
        history_max_items = 1
    hist2 = hist2[-int(history_max_items) :]

    lines: list[str] = []
    lines.append("=== MontrixBot :: Notifications (read-only) ===")
    lines.append(
        f"filter: min_severity={str(min_severity).upper().strip() or 'INFO'}"
        + (f" codes={','.join(sorted(allow))}" if allow else "")
    )
    lines.append(f"current: {len(cur)} (showing up to {int(max_items)})")

    if cur:
        for n in cur:
            code = _fmt(n.get("code"))
            sev = _fmt(n.get("severity"), default="INFO").upper()
            msg = _trim(_fmt(n.get("message"), default=""), max_len=200)
            lines.append(f"- [{sev}] {code}: {msg}")
    else:
        lines.append("- (no notifications)")

    if hist2:
        lines.append("")
        lines.append(f"history: {len(hist2)} (tail)")
        for h in hist2:
            ts = _fmt(h.get("ts_utc"), default="")
            code = _fmt(h.get("code"))
            sev = _fmt(h.get("severity"), default="INFO").upper()
            msg = _trim(_fmt(h.get("message"), default=""), max_len=180)
            if ts and ts != "n/a":
                lines.append(f"- {ts} [{sev}] {code}: {msg}")
            else:
                lines.append(f"- [{sev}] {code}: {msg}")

    return "\n".join(lines) + "\n"


def render_operator_hints_panel(snap: CoreSnapshot) -> str:
    """
    Render a read-only Operator Hints panel from snapshot.status.real_operator_gate.

    Source of truth: snapshot only.
    No policy/runtime imports, no execution side effects.
    """
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    rog = st.get("real_operator_gate") or {}
    if not isinstance(rog, dict):
        rog = {}

    summary = _fmt(rog.get("summary"), default="")
    ready = _fmt(rog.get("ready"))
    intent_id = _fmt(rog.get("intent_id"))
    actions = rog.get("actions") or []
    if not isinstance(actions, list):
        actions = []
    blockers = rog.get("blockers") or []
    if not isinstance(blockers, list):
        blockers = []

    lines: list[str] = []
    lines.append("=== MontrixBot :: Operator Hints (read-only) ===")
    lines.append(f"ready: {ready}")
    lines.append(f"intent_id: {intent_id}")

    if summary and summary != "n/a":
        lines.append(f"summary: {summary}")
    else:
        lines.append("summary: (none)")

    blocker_codes: list[str] = []
    for b in blockers:
        if not isinstance(b, dict):
            continue
        code = b.get("code")
        if isinstance(code, str) and code:
            blocker_codes.append(code)

    if blocker_codes:
        lines.append(f"blockers: {', '.join(blocker_codes)}")
    else:
        lines.append("blockers: -")

    if actions:
        lines.append("actions:")
        for a in actions:
            if not isinstance(a, dict):
                lines.append(f"- {_trim(str(a), max_len=160)}")
                continue

            code = _fmt(a.get("code"))
            if code == "SET_ENV":
                lines.append(
                    f"- SET_ENV {_fmt(a.get('key'))}={_fmt(a.get('value'))}"
                )
            elif code == "CREATE_CONFIRM":
                lines.append(f"- CREATE_CONFIRM {_fmt(a.get('path'))}")
            elif code == "CHECK_POLICY":
                lines.append(f"- CHECK_POLICY reason_code={_fmt(a.get('reason_code'))}")
            else:
                parts: list[str] = [code]
                for k in sorted(a.keys()):
                    if k == "code":
                        continue
                    parts.append(f"{k}={_fmt(a.get(k))}")
                lines.append(f"- {' '.join(parts)}")
    else:
        lines.append("actions: (none)")

    return "\n".join(lines) + "\n"


def render_journal_panel(
    snap: CoreSnapshot,
    *,
    min_severity: str = "INFO",
    max_items: int = 20,
    event_type_filter: str | None = None,
    search_query: str | None = None,
) -> str:
    """
    Render a human-readable Journal tail from snapshot.status.

    Source of truth: snapshot only (snap.status.journal_tail).
    No policy/runtime imports, no writes, no side effects.

    Filtering contract (UI-only, no side effects):
      - min_severity: INFO | WARN | BLOCK
      - event_type_filter: optional comma-separated allowlist of event types
      - search_query: optional case-insensitive substring over visible journal fields

    Export bridge (snapshot-only, no side effects):
      - expose availability of snap.status.journal_export

    Explain bridge (UI-only, no side effects):
      - enrich journal rows with reason descriptions from
        snap.status.policy_reason_registry.codes[reason_code]
    """
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    tail = st.get("journal_tail") or []
    if not isinstance(tail, list):
        tail = []

    export_surface = st.get("journal_export") or {}
    if not isinstance(export_surface, dict):
        export_surface = {}

    registry = st.get("policy_reason_registry") or {}
    if not isinstance(registry, dict):
        registry = {}
    reason_codes = registry.get("codes") or {}
    if not isinstance(reason_codes, dict):
        reason_codes = {}

    allow: set[str] | None = None
    if isinstance(event_type_filter, str) and event_type_filter.strip():
        allow = {x.strip() for x in event_type_filter.split(",") if x.strip()}
        if not allow:
            allow = None

    query = ""
    if isinstance(search_query, str) and search_query.strip():
        query = search_query.strip().lower()

    min_rank = _sev_rank(min_severity)

    filtered: list[dict] = []
    for entry in tail:
        if not isinstance(entry, dict):
            continue
        sev = _fmt(entry.get("severity"), default="INFO").upper()
        event_type = _fmt(entry.get("event_type"), default="")
        if _sev_rank(sev) < min_rank:
            continue
        if allow is not None and event_type not in allow:
            continue
        if query:
            details = entry.get("details")
            haystack_parts = [
                _fmt(entry.get("ts_utc"), default=""),
                sev,
                event_type,
                _fmt(entry.get("reason_code"), default=""),
                _fmt(entry.get("source"), default=""),
                _fmt(entry.get("summary"), default=""),
            ]
            if isinstance(details, dict):
                for k in sorted(details.keys()):
                    haystack_parts.append(_fmt(k, default=""))
                    haystack_parts.append(_fmt(details.get(k), default=""))
            haystack = " ".join(x for x in haystack_parts if x and x != "n/a").lower()
            if query not in haystack:
                continue
        filtered.append(entry)

    if max_items < 1:
        max_items = 1
    filtered = filtered[-int(max_items):]

    lines: list[str] = []
    lines.append("=== MontrixBot :: Journal (read-only) ===")
    lines.append(
        f"filter: min_severity={str(min_severity).upper().strip() or 'INFO'}"
        + (f" event_types={','.join(sorted(allow))}" if allow else "")
        + (f" search={query}" if query else "")
    )
    lines.append(f"entries: {len(filtered)} (tail)")

    export_format = _fmt(export_surface.get("format"), default="")
    export_entries = _fmt(export_surface.get("entries"), default="")
    export_body = _fmt(export_surface.get("body"), default="")
    if export_format and export_format != "n/a":
        lines.append(
            f"export: ready format={export_format} entries={export_entries or '0'} body={'yes' if export_body and export_body != 'n/a' else 'no'}"
        )

    if not filtered:
        lines.append("- (no journal entries)")
        return "\n".join(lines) + "\n"

    for entry in filtered:
        ts = _fmt(entry.get("ts_utc"), default="")
        sev = _fmt(entry.get("severity"), default="INFO").upper()
        event_type = _fmt(entry.get("event_type"))
        summary = _trim(_fmt(entry.get("summary"), default=""), max_len=180)
        reason_code = _fmt(entry.get("reason_code"), default="")
        source = _fmt(entry.get("source"), default="")
        reason_help = ""
        if reason_code and reason_code != "n/a":
            desc = _fmt(reason_codes.get(reason_code), default="")
            if desc and desc != "n/a":
                reason_help = _trim(desc, max_len=140)

        head = f"- {ts} [{sev}] {event_type}: {summary}" if ts and ts != "n/a" else f"- [{sev}] {event_type}: {summary}"
        meta: list[str] = []
        if reason_code and reason_code != "n/a":
            meta.append(f"reason={reason_code}")
        if source and source != "n/a":
            meta.append(f"source={source}")
        if meta:
            head += f" ({', '.join(meta)})"
        if reason_help:
            head += f" -> explain: {reason_help}"
        lines.append(head)

    return "\n".join(lines) + "\n"


def render_safe_mode_explain_panel(snap: CoreSnapshot) -> str:
    """
    Render a read-only SAFE MODE explain panel from snapshot.status.

    Source of truth: snapshot only (snap.status.safe_mode_explain).
    No filesystem access here, no writes, no side effects.
    """
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    smx = st.get("safe_mode_explain") or {}
    if not isinstance(smx, dict):
        smx = {}

    status = _fmt(smx.get("status"))
    summary = _fmt(smx.get("summary"))
    primary_reason_code = _fmt(smx.get("primary_reason_code"))
    primary_reason_text = _fmt(smx.get("primary_reason_text"))
    recommended_operator_action = _fmt(smx.get("recommended_operator_action"))

    reasons = smx.get("reasons") or []
    if not isinstance(reasons, list):
        reasons = []

    reason_lines: list[str] = []
    for item in reasons:
        if not isinstance(item, dict):
            continue
        code = _fmt(item.get("code"), default="")
        if not code:
            continue
        text = _fmt(item.get("text"))
        severity = _fmt(item.get("severity"))
        count = _fmt(item.get("count"))
        priority = _fmt(item.get("priority"))
        reason_lines.append(
            f"{code} severity={severity} count={count} priority={priority} text={text}"
        )

    lines: list[str] = []
    lines.append("=== MontrixBot :: SAFE MODE Explain (read-only) ===")
    lines.append(f"status:                     {status}")
    lines.append(f"summary:                    {summary}")
    lines.append(f"primary_reason_code:        {primary_reason_code}")
    lines.append(f"primary_reason_text:        {primary_reason_text}")
    lines.append(f"recommended_operator_action:{recommended_operator_action}")
    if reason_lines:
        lines.append("reasons:")
        for line in reason_lines:
            lines.append(f"- {line}")
    else:
        lines.append("reasons:                    -")
    return "\n".join(lines) + "\n"


def render_cold_start_panel(snap: CoreSnapshot) -> str:
    """
    Render a read-only Cold Start panel from snapshot.status.

    Source of truth: snapshot only (snap.status.cold_start_diagnostics).
    No filesystem access here, no writes, no side effects.
    """
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    cs = st.get("cold_start_diagnostics") or {}
    if not isinstance(cs, dict):
        cs = {}

    status = _fmt(cs.get("status"))
    startup_path = _fmt(cs.get("startup_path"))
    summary = _fmt(cs.get("summary"))
    primary_reason_code = _fmt(cs.get("primary_reason_code"))
    snapshot_present = _fmt(cs.get("snapshot_present"))
    state_present = _fmt(cs.get("state_present"))
    replay_used = _fmt(cs.get("replay_used"))
    snapshot_artifact_status = _fmt(cs.get("snapshot_artifact_status"))
    state_artifact_status = _fmt(cs.get("state_artifact_status"))

    blockers = cs.get("blockers") or []
    if not isinstance(blockers, list):
        blockers = []
    blockers_s = ", ".join([str(x) for x in blockers if isinstance(x, str) and x]) or "-"

    lines: list[str] = []
    lines.append("=== MontrixBot :: Cold Start (read-only) ===")
    lines.append(f"status:                   {status}")
    lines.append(f"startup_path:             {startup_path}")
    lines.append(f"summary:                  {summary}")
    lines.append(f"primary_reason_code:      {primary_reason_code}")
    lines.append(f"snapshot_present:         {snapshot_present}")
    lines.append(f"state_present:            {state_present}")
    lines.append(f"replay_used:              {replay_used}")
    lines.append(f"snapshot_artifact_status: {snapshot_artifact_status}")
    lines.append(f"state_artifact_status:    {state_artifact_status}")
    lines.append(f"blockers:                 {blockers_s}")
    return "\n".join(lines) + "\n"


def render_replay_analysis_panel(snap: CoreSnapshot) -> str:
    """
    Render a read-only Replay Analysis panel from snapshot.status.

    Source of truth: snapshot only (snap.status.replay_analysis).
    No filesystem access here, no writes, no side effects.
    """
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    ra = st.get("replay_analysis") or {}
    if not isinstance(ra, dict):
        ra = {}

    status = _fmt(ra.get("status"))
    replay_used = _fmt(ra.get("replay_used"))
    investigation_ready = _fmt(ra.get("investigation_ready"))
    summary = _fmt(ra.get("summary"))
    primary_reason_code = _fmt(ra.get("primary_reason_code"))
    recommended_operator_action = _fmt(ra.get("recommended_operator_action"))
    latest_compare_status = _fmt(ra.get("latest_compare_status"))
    latest_incident_status = _fmt(ra.get("latest_incident_status"))

    diffs = ra.get("latest_compare_diffs") or []
    if not isinstance(diffs, list):
        diffs = []
    diffs_s = ", ".join([str(x) for x in diffs if isinstance(x, str) and x]) or "-"

    lines: list[str] = []
    lines.append("=== MontrixBot :: Replay Analysis (read-only) ===")
    lines.append(f"status:                      {status}")
    lines.append(f"replay_used:                 {replay_used}")
    lines.append(f"investigation_ready:         {investigation_ready}")
    lines.append(f"primary_reason_code:         {primary_reason_code}")
    lines.append(f"latest_compare_status:       {latest_compare_status}")
    lines.append(f"latest_incident_status:      {latest_incident_status}")
    lines.append(f"latest_compare_diffs:        {diffs_s}")
    lines.append(f"recommended_operator_action: {recommended_operator_action}")
    lines.append(f"summary:                     {summary}")
    return "\n".join(lines) + "\n"


def render_incident_mode_panel(snap: CoreSnapshot) -> str:
    """
    Render a read-only Incident Mode panel from snapshot.status.

    Source of truth: snapshot only (snap.status.incident_mode).
    No filesystem access here, no writes, no side effects.
    """
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    im = st.get("incident_mode") or {}
    if not isinstance(im, dict):
        im = {}

    status = _fmt(im.get("status"))
    active = _fmt(im.get("active"))
    trigger = _fmt(im.get("trigger"))
    summary = _fmt(im.get("summary"))
    primary_reason_code = _fmt(im.get("primary_reason_code"))
    recommended_operator_action = _fmt(im.get("recommended_operator_action"))
    investigation_ready = _fmt(im.get("investigation_ready"))
    runtime_effect = _fmt(im.get("runtime_effect"))

    lines: list[str] = []
    lines.append("=== MontrixBot :: Incident Mode (read-only) ===")
    lines.append(f"status:                      {status}")
    lines.append(f"active:                      {active}")
    lines.append(f"trigger:                     {trigger}")
    lines.append(f"primary_reason_code:         {primary_reason_code}")
    lines.append(f"investigation_ready:         {investigation_ready}")
    lines.append(f"runtime_effect:              {runtime_effect}")
    lines.append(f"recommended_operator_action: {recommended_operator_action}")
    lines.append(f"summary:                     {summary}")
    return "\n".join(lines) + "\n"


def render_incident_timeline_panel(snap: CoreSnapshot) -> str:
    """
    Render a read-only Incident Timeline panel from snapshot.status.

    Source of truth: snapshot only (snap.status.incident_timeline).
    No filesystem access here, no writes, no side effects.
    """
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    it = st.get("incident_timeline") or {}
    if not isinstance(it, dict):
        it = {}

    status = _fmt(it.get("status"))
    item_count = _fmt(it.get("item_count"))
    summary = _fmt(it.get("summary"))
    primary_reason_code = _fmt(it.get("primary_reason_code"))
    recommended_operator_action = _fmt(it.get("recommended_operator_action"))

    items = it.get("items") or []
    if not isinstance(items, list):
        items = []

    lines: list[str] = []
    lines.append("=== MontrixBot :: Incident Timeline (read-only) ===")
    lines.append(f"status:                      {status}")
    lines.append(f"item_count:                  {item_count}")
    lines.append(f"primary_reason_code:         {primary_reason_code}")
    lines.append(f"recommended_operator_action: {recommended_operator_action}")
    lines.append(f"summary:                     {summary}")
    if items:
        lines.append("items:")
        for item in items:
            if not isinstance(item, dict):
                lines.append(f"- {_fmt(item)}")
                continue
            kind = _fmt(item.get("kind"), default="-")
            ts_utc = _fmt(item.get("ts_utc"), default="-")
            item_status = _fmt(item.get("status"), default="-")
            title = _fmt(item.get("title"), default="-")
            details = _fmt(item.get("details"), default="-")
            lines.append(
                f"- [{kind}] {ts_utc} status={item_status} title={title} details={details}"
            )
    else:
        lines.append("items: -")
    return "\n".join(lines) + "\n"


def render_explain_consistency_panel(snap: CoreSnapshot) -> str:
    """
    Render a read-only Explain Consistency panel from snapshot.status.

    Source of truth: snapshot only (snap.status.explain_consistency).
    No filesystem access here, no writes, no side effects.
    """
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    ec = st.get("explain_consistency") or {}
    if not isinstance(ec, dict):
        ec = {}

    status = _fmt(ec.get("status"))
    summary = _fmt(ec.get("summary"))
    primary_reason_code = _fmt(ec.get("primary_reason_code"))
    recommended_operator_action = _fmt(ec.get("recommended_operator_action"))
    issue_count = _fmt(ec.get("issue_count"))

    issues = ec.get("issues") or []
    if not isinstance(issues, list):
        issues = []
    issues_s = ", ".join([str(x) for x in issues if isinstance(x, str) and x]) or "-"

    surfaces_checked = ec.get("surfaces_checked") or []
    if not isinstance(surfaces_checked, list):
        surfaces_checked = []
    surfaces_checked_s = ", ".join([str(x) for x in surfaces_checked if isinstance(x, str) and x]) or "-"

    lines: list[str] = []
    lines.append("=== MontrixBot :: Explain Consistency (read-only) ===")
    lines.append(f"status:                      {status}")
    lines.append(f"issue_count:                 {issue_count}")
    lines.append(f"primary_reason_code:         {primary_reason_code}")
    lines.append(f"issues:                      {issues_s}")
    lines.append(f"surfaces_checked:            {surfaces_checked_s}")
    lines.append(f"recommended_operator_action: {recommended_operator_action}")
    lines.append(f"summary:                     {summary}")
    return "\n".join(lines) + "\n"


def render_operator_explain_summary_panel(snap: CoreSnapshot) -> str:
    """
    Render a read-only Operator Explain Summary panel from snapshot.status.

    Source of truth: snapshot only (snap.status.operator_explain_summary).
    No filesystem access here, no writes, no side effects.
    """
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    oes = st.get("operator_explain_summary") or {}
    if not isinstance(oes, dict):
        oes = {}

    status = _fmt(oes.get("status"))
    operator_priority = _fmt(oes.get("operator_priority"))
    requires_attention = _fmt(oes.get("requires_attention"))
    headline = _fmt(oes.get("headline"))
    summary = _fmt(oes.get("summary"))
    primary_reason_code = _fmt(oes.get("primary_reason_code"))
    recommended_operator_action = _fmt(oes.get("recommended_operator_action"))
    workflow_status = _fmt(oes.get("workflow_status"))
    workflow_stage = _fmt(oes.get("workflow_stage"))
    workflow_intent_id = _fmt(oes.get("workflow_intent_id"))
    workflow_execution_status = _fmt(oes.get("workflow_execution_status"))
    workflow_last_step_type = _fmt(oes.get("workflow_last_step_type"))

    workflow_blockers = oes.get("workflow_blockers") or []
    if not isinstance(workflow_blockers, list):
        workflow_blockers = []
    workflow_blockers_s = ", ".join([str(x) for x in workflow_blockers if isinstance(x, str) and x]) or "-"

    workflow_actions_preview = oes.get("workflow_actions_preview") or []
    if not isinstance(workflow_actions_preview, list):
        workflow_actions_preview = []
    workflow_actions_s = " | ".join([str(x) for x in workflow_actions_preview if isinstance(x, str) and x]) or "-"

    workflow_checkpoint = _fmt(oes.get("workflow_checkpoint"))
    workflow_ready_for_execution = _fmt(oes.get("workflow_ready_for_execution"))
    workflow_next_action = _fmt(oes.get("workflow_next_action"))
    behavior_checkpoint = _fmt(oes.get("behavior_checkpoint"))
    behavior_requires_attention = _fmt(oes.get("behavior_requires_attention"))
    behavior_summary = _fmt(oes.get("behavior_summary"))

    sources = oes.get("sources") or []
    if not isinstance(sources, list):
        sources = []
    sources_s = ", ".join([str(x) for x in sources if isinstance(x, str) and x]) or "-"

    lines: list[str] = []
    lines.append("=== MontrixBot :: Operator Explain Summary (read-only) ===")
    lines.append(f"status:                      {status}")
    lines.append(f"operator_priority:           {operator_priority}")
    lines.append(f"requires_attention:          {requires_attention}")
    lines.append(f"headline:                    {headline}")
    lines.append(f"primary_reason_code:         {primary_reason_code}")
    lines.append(f"workflow_status:             {workflow_status}")
    lines.append(f"workflow_stage:              {workflow_stage}")
    lines.append(f"workflow_intent_id:          {workflow_intent_id}")
    lines.append(f"workflow_execution_status:   {workflow_execution_status}")
    lines.append(f"workflow_last_step_type:     {workflow_last_step_type}")
    lines.append(f"workflow_blockers:           {workflow_blockers_s}")
    lines.append(f"workflow_actions_preview:    {workflow_actions_s}")
    lines.append(f"workflow_checkpoint:         {workflow_checkpoint}")
    lines.append(f"workflow_ready_for_execution:{workflow_ready_for_execution}")
    lines.append(f"workflow_next_action:        {workflow_next_action}")
    lines.append(f"behavior_checkpoint:         {behavior_checkpoint}")
    lines.append(f"behavior_requires_attention: {behavior_requires_attention}")
    lines.append(f"behavior_summary:            {behavior_summary}")
    lines.append(f"sources:                     {sources_s}")
    lines.append(f"recommended_operator_action: {recommended_operator_action}")
    lines.append(f"summary:                     {summary}")
    return "\n".join(lines) + "\n"


def render_explain_readiness_panel(snap: CoreSnapshot) -> str:
    """
    Render a read-only Explain Readiness panel from snapshot.status.

    Source of truth: snapshot only (snap.status.explain_readiness).
    No filesystem access here, no writes, no side effects.
    """
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    er = st.get("explain_readiness") or {}
    if not isinstance(er, dict):
        er = {}

    status = _fmt(er.get("status"))
    ready = _fmt(er.get("ready"))
    coverage_ratio = _fmt(er.get("coverage_ratio"))
    summary = _fmt(er.get("summary"))
    primary_reason_code = _fmt(er.get("primary_reason_code"))
    recommended_operator_action = _fmt(er.get("recommended_operator_action"))

    missing_surfaces = er.get("missing_surfaces") or []
    if not isinstance(missing_surfaces, list):
        missing_surfaces = []
    missing_surfaces_s = ", ".join([str(x) for x in missing_surfaces if isinstance(x, str) and x]) or "-"

    surfaces_checked = er.get("surfaces_checked") or []
    if not isinstance(surfaces_checked, list):
        surfaces_checked = []
    surfaces_checked_s = ", ".join([str(x) for x in surfaces_checked if isinstance(x, str) and x]) or "-"

    lines: list[str] = []
    lines.append("=== MontrixBot :: Explain Readiness (read-only) ===")
    lines.append(f"status:                      {status}")
    lines.append(f"ready:                       {ready}")
    lines.append(f"coverage_ratio:              {coverage_ratio}")
    lines.append(f"primary_reason_code:         {primary_reason_code}")
    lines.append(f"missing_surfaces:            {missing_surfaces_s}")
    lines.append(f"surfaces_checked:            {surfaces_checked_s}")
    lines.append(f"recommended_operator_action: {recommended_operator_action}")
    lines.append(f"summary:                     {summary}")
    return "\n".join(lines) + "\n"


def render_explain_completeness_panel(snap: CoreSnapshot) -> str:
    """
    Render a read-only explain completeness panel from snapshot.status.

    Source of truth: snapshot only (snap.status.explain_completeness).
    No filesystem access here, no writes, no side effects.
    """
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    ec = st.get("explain_completeness") or {}
    if not isinstance(ec, dict):
        ec = {}

    status = _fmt(ec.get("status"))
    coverage_ratio = _fmt(ec.get("coverage_ratio"))
    summary = _fmt(ec.get("summary"))
    primary_reason_code = _fmt(ec.get("primary_reason_code"))
    recommended_operator_action = _fmt(ec.get("recommended_operator_action"))

    missing_dimensions = ec.get("missing_dimensions") or []
    if not isinstance(missing_dimensions, list):
        missing_dimensions = []
    missing_s = ", ".join([str(x) for x in missing_dimensions if isinstance(x, str) and x]) or "-"

    dimensions_checked = ec.get("dimensions_checked") or []
    if not isinstance(dimensions_checked, list):
        dimensions_checked = []
    checked_s = ", ".join([str(x) for x in dimensions_checked if isinstance(x, str) and x]) or "-"

    lines: list[str] = []
    lines.append("=== MontrixBot :: Explain Completeness (read-only) ===")
    lines.append(f"status:                      {status}")
    lines.append(f"coverage_ratio:              {coverage_ratio}")
    lines.append(f"primary_reason_code:         {primary_reason_code}")
    lines.append(f"missing_dimensions:          {missing_s}")
    lines.append(f"dimensions_checked:          {checked_s}")
    lines.append(f"recommended_operator_action: {recommended_operator_action}")
    lines.append(f"summary:                     {summary}")
    return "\n".join(lines) + "\n"
    
    
def render_explain_source_matrix_panel(snap: CoreSnapshot) -> str:
    """
    Render a read-only explain source matrix panel from snapshot.status.

    Source of truth: snapshot only (snap.status.explain_source_matrix).
    No filesystem access here, no writes, no side effects.
    """
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    esm = st.get("explain_source_matrix") or {}
    if not isinstance(esm, dict):
        esm = {}

    status = _fmt(esm.get("status"))
    coverage_ratio = _fmt(esm.get("coverage_ratio"))
    summary = _fmt(esm.get("summary"))
    primary_reason_code = _fmt(esm.get("primary_reason_code"))
    recommended_operator_action = _fmt(esm.get("recommended_operator_action"))

    missing_sources = esm.get("missing_sources") or []
    if not isinstance(missing_sources, list):
        missing_sources = []
    missing_sources_s = ", ".join(
        [str(x) for x in missing_sources if isinstance(x, str) and x]
    ) or "-"

    sources_checked = esm.get("sources_checked") or []
    if not isinstance(sources_checked, list):
        sources_checked = []
    sources_checked_s = ", ".join(
        [str(x) for x in sources_checked if isinstance(x, str) and x]
    ) or "-"

    source_statuses = esm.get("source_statuses") or {}
    if not isinstance(source_statuses, dict):
        source_statuses = {}

    ordered_pairs: list[str] = []
    for name in sources_checked:
        ordered_pairs.append(f"{name}={_fmt(source_statuses.get(name))}")
    source_statuses_s = ", ".join(ordered_pairs) or "-"

    lines: list[str] = []
    lines.append("=== MontrixBot :: Explain Source Matrix (read-only) ===")
    lines.append(f"status:                      {status}")
    lines.append(f"coverage_ratio:              {coverage_ratio}")
    lines.append(f"primary_reason_code:         {primary_reason_code}")
    lines.append(f"missing_sources:             {missing_sources_s}")
    lines.append(f"sources_checked:             {sources_checked_s}")
    lines.append(f"source_statuses:             {source_statuses_s}")
    lines.append(f"recommended_operator_action: {recommended_operator_action}")
    lines.append(f"summary:                     {summary}")
    return "\n".join(lines) + "\n"


def render_explain_reason_registry_coverage_panel(snap: CoreSnapshot) -> str:
    """
    Render a read-only explain reason registry coverage panel from snapshot.status.

    Source of truth: snapshot only (snap.status.explain_reason_registry_coverage).
    No filesystem access here, no writes, no side effects.
    """
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    ergc = st.get("explain_reason_registry_coverage") or {}
    if not isinstance(ergc, dict):
        ergc = {}

    status = _fmt(ergc.get("status"))
    coverage_ratio = _fmt(ergc.get("coverage_ratio"))
    summary = _fmt(ergc.get("summary"))
    primary_reason_code = _fmt(ergc.get("primary_reason_code"))
    recommended_operator_action = _fmt(ergc.get("recommended_operator_action"))

    missing_reason_codes = ergc.get("missing_reason_codes") or []
    if not isinstance(missing_reason_codes, list):
        missing_reason_codes = []
    missing_reason_codes_s = ", ".join(
        [str(x) for x in missing_reason_codes if isinstance(x, str) and x]
    ) or "-"

    reason_codes_checked = ergc.get("reason_codes_checked") or []
    if not isinstance(reason_codes_checked, list):
        reason_codes_checked = []
    reason_codes_checked_s = ", ".join(
        [str(x) for x in reason_codes_checked if isinstance(x, str) and x]
    ) or "-"

    covered_reason_codes = ergc.get("covered_reason_codes") or []
    if not isinstance(covered_reason_codes, list):
        covered_reason_codes = []
    covered_reason_codes_s = ", ".join(
        [str(x) for x in covered_reason_codes if isinstance(x, str) and x]
    ) or "-"

    lines: list[str] = []
    lines.append("=== MontrixBot :: Explain Reason Registry Coverage (read-only) ===")
    lines.append(f"status:                      {status}")
    lines.append(f"coverage_ratio:              {coverage_ratio}")
    lines.append(f"primary_reason_code:         {primary_reason_code}")
    lines.append(f"missing_reason_codes:        {missing_reason_codes_s}")
    lines.append(f"reason_codes_checked:        {reason_codes_checked_s}")
    lines.append(f"covered_reason_codes:        {covered_reason_codes_s}")
    lines.append(f"recommended_operator_action: {recommended_operator_action}")
    lines.append(f"summary:                     {summary}")
    return "\n".join(lines) + "\n"
    

def render_explain_freshness_panel(snap: CoreSnapshot) -> str:
    """
    Render a read-only explain freshness panel from snapshot.status.

    Source of truth: snapshot only (snap.status.explain_freshness).
    No filesystem access here, no writes, no side effects.
    """
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    ef = st.get("explain_freshness") or {}
    if not isinstance(ef, dict):
        ef = {}

    status = _fmt(ef.get("status"))
    snapshot_age_sec = _fmt(ef.get("snapshot_age_sec"))
    snapshot_age_bucket = _fmt(ef.get("snapshot_age_bucket"))
    latest_signal_age_sec = _fmt(ef.get("latest_signal_age_sec"))
    latest_signal_age_bucket = _fmt(ef.get("latest_signal_age_bucket"))
    summary = _fmt(ef.get("summary"))
    primary_reason_code = _fmt(ef.get("primary_reason_code"))
    recommended_operator_action = _fmt(ef.get("recommended_operator_action"))

    sources_checked = ef.get("sources_checked") or []
    if not isinstance(sources_checked, list):
        sources_checked = []
    sources_checked_s = ", ".join(
        [str(x) for x in sources_checked if isinstance(x, str) and x]
    ) or "-"

    lines: list[str] = []
    lines.append("=== MontrixBot :: Explain Freshness (read-only) ===")
    lines.append(f"status:                      {status}")
    lines.append(f"snapshot_age_sec:            {snapshot_age_sec}")
    lines.append(f"snapshot_age_bucket:         {snapshot_age_bucket}")
    lines.append(f"latest_signal_age_sec:       {latest_signal_age_sec}")
    lines.append(f"latest_signal_age_bucket:    {latest_signal_age_bucket}")
    lines.append(f"primary_reason_code:         {primary_reason_code}")
    lines.append(f"sources_checked:             {sources_checked_s}")
    lines.append(f"recommended_operator_action: {recommended_operator_action}")
    lines.append(f"summary:                     {summary}")
    return "\n".join(lines) + "\n"
    
    
def render_observability_layer_panel(snap: CoreSnapshot) -> str:
    """
    Render a read-only centralized observability layer panel from snapshot.status.

    Source of truth: snapshot only (snap.status.observability_layer).
    No filesystem access here, no writes, no side effects.
    """
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    surf = st.get("observability_layer") or {}
    if not isinstance(surf, dict):
        surf = {}

    status = _fmt(surf.get("status"))
    headline = _fmt(surf.get("headline"))
    summary = _fmt(surf.get("summary"))
    primary_reason_code = _fmt(surf.get("primary_reason_code"))
    recommended_operator_action = _fmt(surf.get("recommended_operator_action"))
    monitoring_status = _fmt(surf.get("monitoring_status"))
    cold_start_status = _fmt(surf.get("cold_start_status"))
    highest_notification_severity = _fmt(surf.get("highest_notification_severity"))
    notifications_count = _fmt(surf.get("notifications_count"), default="0")
    activity_items_count = _fmt(surf.get("activity_items_count"), default="0")
    incident_timeline_items = _fmt(surf.get("incident_timeline_items"), default="0")

    recent_event_types = surf.get("recent_event_types") or []
    if not isinstance(recent_event_types, list):
        recent_event_types = []
    recent_event_types_s = ", ".join([str(x) for x in recent_event_types if isinstance(x, str) and x]) or "-"

    recent_notification_codes = surf.get("recent_notification_codes") or []
    if not isinstance(recent_notification_codes, list):
        recent_notification_codes = []
    recent_notification_codes_s = ", ".join([str(x) for x in recent_notification_codes if isinstance(x, str) and x]) or "-"

    focus_streams = surf.get("focus_streams") or []
    if not isinstance(focus_streams, list):
        focus_streams = []
    focus_streams_s = ", ".join([str(x) for x in focus_streams if isinstance(x, str) and x]) or "-"

    sources = surf.get("sources") or []
    if not isinstance(sources, list):
        sources = []
    sources_s = ", ".join([str(x) for x in sources if isinstance(x, str) and x]) or "-"

    lines: list[str] = []
    lines.append("=== MontrixBot :: Observability Layer (read-only) ===")
    lines.append(f"status:                      {status}")
    lines.append(f"headline:                    {headline}")
    lines.append(f"primary_reason_code:         {primary_reason_code}")
    lines.append(f"monitoring_status:           {monitoring_status}")
    lines.append(f"cold_start_status:           {cold_start_status}")
    lines.append(f"highest_notification_severity: {highest_notification_severity}")
    lines.append(f"notifications_count:         {notifications_count}")
    lines.append(f"activity_items_count:        {activity_items_count}")
    lines.append(f"incident_timeline_items:     {incident_timeline_items}")
    lines.append(f"recent_event_types:          {recent_event_types_s}")
    lines.append(f"recent_notification_codes:   {recent_notification_codes_s}")
    lines.append(f"focus_streams:               {focus_streams_s}")
    lines.append(f"sources:                     {sources_s}")
    lines.append(f"recommended_operator_action: {recommended_operator_action}")
    lines.append(f"summary:                     {summary}")
    return "\n".join(lines) + "\n"


def render_monitoring_state_panel(snap: CoreSnapshot) -> str:
    """
    Render a read-only monitoring state panel from snapshot.status.

    Source of truth: snapshot only (snap.status.monitoring_state).
    No filesystem access here, no writes, no side effects.
    """
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    ms = st.get("monitoring_state") or {}
    if not isinstance(ms, dict):
        ms = {}

    status = _fmt(ms.get("status"))
    headline = _fmt(ms.get("headline"))
    summary = _fmt(ms.get("summary"))
    primary_reason_code = _fmt(ms.get("primary_reason_code"))
    recommended_operator_action = _fmt(ms.get("recommended_operator_action"))
    snapshot_freshness = _fmt(ms.get("snapshot_freshness"))
    explain_readiness = _fmt(ms.get("explain_readiness"))
    explain_freshness = _fmt(ms.get("explain_freshness"))
    notifications_highest_severity = _fmt(ms.get("notifications_highest_severity"))
    requires_operator_attention = _fmt(ms.get("requires_operator_attention"))

    focus_areas = ms.get("focus_areas") or []
    if not isinstance(focus_areas, list):
        focus_areas = []
    focus_areas_s = ", ".join([str(x) for x in focus_areas if isinstance(x, str) and x]) or "-"

    lines: list[str] = []
    lines.append("=== MontrixBot :: Monitoring State (read-only) ===")
    lines.append(f"status:                      {status}")
    lines.append(f"headline:                    {headline}")
    lines.append(f"primary_reason_code:         {primary_reason_code}")
    lines.append(f"snapshot_freshness:          {snapshot_freshness}")
    lines.append(f"explain_readiness:           {explain_readiness}")
    lines.append(f"explain_freshness:           {explain_freshness}")
    lines.append(f"notifications_highest_severity: {notifications_highest_severity}")
    lines.append(f"requires_operator_attention: {requires_operator_attention}")
    lines.append(f"focus_areas:                 {focus_areas_s}")
    lines.append(f"recommended_operator_action: {recommended_operator_action}")
    lines.append(f"summary:                     {summary}")
    return "\n".join(lines) + "\n"


def render_recovery_wizard_panel(snap: CoreSnapshot) -> str:
    """
    Render a read-only recovery wizard panel from snapshot.status.

    Source of truth: snapshot only (snap.status.recovery_wizard).
    No filesystem access here, no writes, no side effects.
    """
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    surf = st.get("recovery_wizard") or {}
    if not isinstance(surf, dict):
        surf = {}

    status = _fmt(surf.get("status"))
    wizard_step = _fmt(surf.get("wizard_step"))
    headline = _fmt(surf.get("headline"))
    primary_reason_code = _fmt(surf.get("primary_reason_code"))
    recommended_operator_action = _fmt(surf.get("recommended_operator_action"))
    summary = _fmt(surf.get("summary"))

    next_steps = surf.get("next_steps") or []
    if not isinstance(next_steps, list):
        next_steps = []
    next_steps_s = " | ".join([str(x) for x in next_steps if isinstance(x, str) and x]) or "-"

    navigation_hints = surf.get("navigation_hints") or []
    if not isinstance(navigation_hints, list):
        navigation_hints = []
    navigation_hints_s = ", ".join([str(x) for x in navigation_hints if isinstance(x, str) and x]) or "-"

    sources_checked = surf.get("sources_checked") or []
    if not isinstance(sources_checked, list):
        sources_checked = []
    sources_checked_s = ", ".join([str(x) for x in sources_checked if isinstance(x, str) and x]) or "-"

    lines: list[str] = []
    lines.append("=== MontrixBot :: Recovery Wizard (read-only) ===")
    lines.append(f"status:                      {status}")
    lines.append(f"wizard_step:                 {wizard_step}")
    lines.append(f"headline:                    {headline}")
    lines.append(f"next_steps:                  {next_steps_s}")
    lines.append(f"navigation_hints:            {navigation_hints_s}")
    lines.append(f"primary_reason_code:         {primary_reason_code}")
    lines.append(f"sources_checked:             {sources_checked_s}")
    lines.append(f"recommended_operator_action: {recommended_operator_action}")
    lines.append(f"summary:                     {summary}")
    return "\n".join(lines) + "\n"


def render_position_recovery_panel(snap: CoreSnapshot) -> str:
    """
    Render a read-only position recovery panel from snapshot.status.

    Source of truth: snapshot only (snap.status.position_recovery).
    No filesystem access here, no writes, no side effects.
    """
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    surf = st.get("position_recovery") or {}
    if not isinstance(surf, dict):
        surf = {}

    status = _fmt(surf.get("status"))
    recovery_source = _fmt(surf.get("recovery_source"))
    positions_detected = _fmt(surf.get("positions_detected"))
    positions_recovered = _fmt(surf.get("positions_recovered"))
    recovery_confidence = _fmt(surf.get("recovery_confidence"))
    primary_reason_code = _fmt(surf.get("primary_reason_code"))
    recommended_operator_action = _fmt(surf.get("recommended_operator_action"))
    summary = _fmt(surf.get("summary"))

    inconsistencies = surf.get("inconsistencies") or []
    if not isinstance(inconsistencies, list):
        inconsistencies = []
    inconsistencies_s = ", ".join([str(x) for x in inconsistencies if isinstance(x, str) and x]) or "-"

    warnings = surf.get("warnings") or []
    if not isinstance(warnings, list):
        warnings = []
    warnings_s = ", ".join([str(x) for x in warnings if isinstance(x, str) and x]) or "-"

    sources_checked = surf.get("sources_checked") or []
    if not isinstance(sources_checked, list):
        sources_checked = []
    sources_checked_s = ", ".join([str(x) for x in sources_checked if isinstance(x, str) and x]) or "-"

    lines: list[str] = []
    lines.append("=== MontrixBot :: Position Recovery (read-only) ===")
    lines.append(f"status:                      {status}")
    lines.append(f"recovery_source:             {recovery_source}")
    lines.append(f"positions_detected:          {positions_detected}")
    lines.append(f"positions_recovered:         {positions_recovered}")
    lines.append(f"recovery_confidence:         {recovery_confidence}")
    lines.append(f"inconsistencies:             {inconsistencies_s}")
    lines.append(f"warnings:                    {warnings_s}")
    lines.append(f"primary_reason_code:         {primary_reason_code}")
    lines.append(f"sources_checked:             {sources_checked_s}")
    lines.append(f"recommended_operator_action: {recommended_operator_action}")
    lines.append(f"summary:                     {summary}")
    return "\n".join(lines) + "\n"


def render_performance_contracts_panel(snap: CoreSnapshot) -> str:
    """
    Render a read-only performance contracts panel from snapshot.status.

    Source of truth: snapshot only (snap.status.performance_contracts).
    No filesystem access here, no writes, no side effects.
    """
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    surf = st.get("performance_contracts") or {}
    if not isinstance(surf, dict):
        surf = {}

    status = _fmt(surf.get("status"))
    contract_mode = _fmt(surf.get("contract_mode"))
    checkpoint = _fmt(surf.get("checkpoint"))
    requires_attention = _fmt(surf.get("requires_attention"))
    cold_start_budget_sec = _fmt(surf.get("cold_start_budget_sec"))
    ram_budget_mb = _fmt(surf.get("ram_budget_mb"))
    ui_fps_budget = _fmt(surf.get("ui_fps_budget"))
    enforcement_status = _fmt(surf.get("enforcement_status"))
    cold_start_contract_ok = _fmt(surf.get("cold_start_contract_ok"))
    memory_contract_ok = _fmt(surf.get("memory_contract_ok"))
    ui_fps_contract_ok = _fmt(surf.get("ui_fps_contract_ok"))
    enforcement_summary = _fmt(surf.get("enforcement_summary"))
    summary = _fmt(surf.get("summary"))
    primary_reason_code = _fmt(surf.get("primary_reason_code"))
    recommended_operator_action = _fmt(surf.get("recommended_operator_action"))

    sources_checked = surf.get("sources_checked") or []
    if not isinstance(sources_checked, list):
        sources_checked = []
    sources_checked_s = ", ".join([str(x) for x in sources_checked if isinstance(x, str) and x]) or "-"

    lines: list[str] = []
    lines.append("=== MontrixBot :: Performance Contracts (read-only) ===")
    lines.append(f"status:                      {status}")
    lines.append(f"contract_mode:               {contract_mode}")
    lines.append(f"checkpoint:                  {checkpoint}")
    lines.append(f"requires_attention:          {requires_attention}")
    lines.append(f"cold_start_budget_sec:       {cold_start_budget_sec}")
    lines.append(f"ram_budget_mb:               {ram_budget_mb}")
    lines.append(f"ui_fps_budget:               {ui_fps_budget}")
    lines.append(f"enforcement_status:          {enforcement_status}")
    lines.append(f"cold_start_contract_ok:      {cold_start_contract_ok}")
    lines.append(f"memory_contract_ok:          {memory_contract_ok}")
    lines.append(f"ui_fps_contract_ok:          {ui_fps_contract_ok}")
    lines.append(f"enforcement_summary:         {enforcement_summary}")
    lines.append(f"primary_reason_code:         {primary_reason_code}")
    lines.append(f"sources_checked:             {sources_checked_s}")
    lines.append(f"recommended_operator_action: {recommended_operator_action}")
    lines.append(f"summary:                     {summary}")
    return "\n".join(lines) + "\n"

def render_incident_replay_panel(snap: CoreSnapshot) -> str:
    """
    Render a read-only Incident / Replay panel from snapshot.status.

    Source of truth: snapshot only (snap.status.incident_replay_readiness).
    No filesystem access here, no writes, no side effects.
    """
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    irr = st.get("incident_replay_readiness") or {}
    if not isinstance(irr, dict):
        irr = {}

    status = _fmt(irr.get("status"))
    summary = _fmt(irr.get("summary"))
    replays_dir_exists = _fmt(irr.get("replays_dir_exists"))
    incidents_dir_exists = _fmt(irr.get("incidents_dir_exists"))

    replay_meta_count = _fmt(irr.get("replay_meta_count"))
    replay_events_count = _fmt(irr.get("replay_events_count"))
    decision_trace_count = _fmt(irr.get("decision_trace_count"))
    compare_report_count = _fmt(irr.get("compare_report_count"))
    incident_count = _fmt(irr.get("incident_count"))

    latest_compare = irr.get("latest_compare_report") or {}
    if not isinstance(latest_compare, dict):
        latest_compare = {}

    latest_incident = irr.get("latest_incident") or {}
    if not isinstance(latest_incident, dict):
        latest_incident = {}

    compare_name = _fmt(latest_compare.get("name"), default="-")
    compare_status = _fmt(latest_compare.get("status"), default="-")
    compare_at = _fmt(latest_compare.get("compared_at_utc"), default="-")
    compare_diffs = latest_compare.get("diffs") or []
    if not isinstance(compare_diffs, list):
        compare_diffs = []
    compare_diffs_s = ", ".join([str(x) for x in compare_diffs if isinstance(x, str) and x]) or "-"

    incident_name = _fmt(latest_incident.get("name"), default="-")
    incident_kind = _fmt(latest_incident.get("incident_kind"), default="-")
    incident_status = _fmt(latest_incident.get("status"), default="-")
    incident_at = _fmt(latest_incident.get("created_at_utc"), default="-")

    lines: list[str] = []
    lines.append("=== MontrixBot :: Incident / Replay (read-only) ===")
    lines.append(f"status:              {status}")
    lines.append(f"summary:             {summary}")
    lines.append(f"replays_dir_exists:  {replays_dir_exists}")
    lines.append(f"incidents_dir_exists:{incidents_dir_exists}")
    lines.append(
        f"artifacts:           meta={replay_meta_count} events={replay_events_count} "
        f"trace={decision_trace_count} compare={compare_report_count} incidents={incident_count}"
    )
    lines.append(
        f"latest_compare:      {compare_name} status={compare_status} at={compare_at} diffs={compare_diffs_s}"
    )
    lines.append(
        f"latest_incident:     {incident_name} kind={incident_kind} status={incident_status} at={incident_at}"
    )
    return "\n".join(lines) + "\n"


def render_live_dashboard(
    snap: CoreSnapshot,
    *,
    strategy: str | None = None,
    explain_max_tail_items: int = 10,
    explain_max_line_len: int = 180,
    explain_max_total_lines: int = 80,
    notifications_min_severity: str = "INFO",
    notifications_max_items: int = 20,
    notifications_history_max_items: int = 30,
    notifications_code_filter: str | None = None,
    journal_min_severity: str = "INFO",
    journal_max_items: int = 20,
    journal_event_type_filter: str | None = None,
    journal_search_query: str | None = None,
) -> str:
    """
    Combined read-only live UI view:
    Attention Strip + Operator Status Overview + System Status Summary + SAFE MODE Explain + Cold Start
    + Replay Analysis + Incident Mode + Incident Timeline + Explain Consistency + Operator Explain Summary + Explain Readiness + Explain Completeness + Explain Source Matrix + Explain Reason Registry Coverage + Explain Freshness + Monitoring State + Operator Attention + Health + Notifications + Operator Hints + Journal
    + Incident / Replay + Portfolio + Explain.

    Source of truth: snapshot only (snap.status).
    No policy imports here (UI_CONTRACT).
    """
    lines: list[str] = []
    lines.append("=== MontrixBot :: Live UI (read-only) ===")
    lines.append("")

    lines.append("### Attention Strip")
    lines.append(render_operator_attention_strip(snap).rstrip())
    lines.append("")

    lines.append("### Market Chart")
    lines.append(render_market_chart_panel(snap).rstrip())
    lines.append("")

    lines.append("### SIM Portfolio")
    lines.append(render_sim_portfolio_panel(snap).rstrip())
    lines.append("")

    lines.append("### SIM Positions")
    lines.append(render_sim_positions_panel(snap).rstrip())
    lines.append("")

    lines.append("### SIM Trades")
    lines.append(render_sim_trades_panel(snap).rstrip())
    lines.append("")

    lines.append("### Recent Activity")
    lines.append(render_activity_feed_panel(snap).rstrip())
    lines.append("")

    lines.append("### REAL Strategy Operator Mode")
    lines.append(render_real_strategy_operator_mode_panel(snap).rstrip())
    lines.append("")

    lines.append("### REAL Strategy Summary")
    lines.append(render_real_strategy_operator_summary_panel(snap).rstrip())
    lines.append("")

    lines.append("### Strategy Intelligence")
    lines.append(render_strategy_intelligence_panel(snap).rstrip())
    lines.append("")

    lines.append("### Strategy Signaling")
    lines.append(render_strategy_signaling_panel(snap).rstrip())
    lines.append("")

    lines.append("### REAL Final Acceptance")
    lines.append(render_real_final_acceptance_panel(snap).rstrip())
    lines.append("")

    lines.append("### REAL Strategy Triple")
    lines.append(render_real_strategy_triple_panel(snap).rstrip())
    lines.append("")

    lines.append("### REAL Strategy Instances")
    lines.append(render_real_strategy_instances_panel(snap).rstrip())
    lines.append("")

    lines.append("### REAL Strategy Ownership")
    lines.append(render_real_strategy_ownership_panel(snap).rstrip())
    lines.append("")

    lines.append("### REAL Strategy Protection")
    lines.append(render_real_strategy_protection_panel(snap).rstrip())
    lines.append("")

    lines.append("### REAL Strategy Recovery")
    lines.append(render_real_strategy_recovery_panel(snap).rstrip())
    lines.append("")

    lines.append("### REAL Orphan Positions")
    lines.append(render_real_orphan_positions_panel(snap).rstrip())
    lines.append("")

    lines.append("### REAL Strategy Manual Assets")
    lines.append(render_real_strategy_manual_assets_panel(snap).rstrip())
    lines.append("")

    lines.append("### REAL Strategy Ambiguous Ownership")
    lines.append(render_real_strategy_ambiguous_ownership_panel(snap).rstrip())
    lines.append("")

    lines.append("### Portfolio Ownership Summary")
    lines.append(render_portfolio_ownership_summary_panel(snap).rstrip())
    lines.append("")

    lines.append("### Signals / Explain")
    lines.append(render_signals_explain_panel(snap).rstrip())
    lines.append("")

    lines.append("### Operator Attention")
    lines.append(render_operator_attention_panel(snap).rstrip())
    lines.append("")

    lines.append("### Operator Status Overview")
    lines.append(render_operator_status_overview_panel(snap).rstrip())
    lines.append("")

    lines.append("### System Status Summary")
    lines.append(render_system_status_summary_panel(snap).rstrip())
    lines.append("")

    lines.append("### SAFE MODE Explain")
    lines.append(render_safe_mode_explain_panel(snap).rstrip())
    lines.append("")

    lines.append("### Cold Start")
    lines.append(render_cold_start_panel(snap).rstrip())
    lines.append("")

    lines.append("### Replay Analysis")
    lines.append(render_replay_analysis_panel(snap).rstrip())
    lines.append("")

    lines.append("### Incident Mode")
    lines.append(render_incident_mode_panel(snap).rstrip())
    lines.append("")

    lines.append("### Incident Timeline")
    lines.append(render_incident_timeline_panel(snap).rstrip())
    lines.append("")

    lines.append("### Explain Consistency")
    lines.append(render_explain_consistency_panel(snap).rstrip())
    lines.append("")

    lines.append("### Operator Explain Summary")
    lines.append(render_operator_explain_summary_panel(snap).rstrip())
    lines.append("")

    lines.append("### Explain Readiness")
    lines.append(render_explain_readiness_panel(snap).rstrip())
    lines.append("")

    lines.append("### Explain Completeness")
    lines.append(render_explain_completeness_panel(snap).rstrip())
    lines.append("")

    lines.append("### Explain Source Matrix")
    lines.append(render_explain_source_matrix_panel(snap).rstrip())
    lines.append("")

    lines.append("### Explain Reason Registry Coverage")
    lines.append(render_explain_reason_registry_coverage_panel(snap).rstrip())
    lines.append("")

    lines.append("### Explain Freshness")
    lines.append(render_explain_freshness_panel(snap).rstrip())
    lines.append("")

    lines.append("### Observability Layer")
    lines.append(render_observability_layer_panel(snap).rstrip())
    lines.append("")

    lines.append("### Monitoring State")
    lines.append(render_monitoring_state_panel(snap).rstrip())
    lines.append("")

    lines.append("### Performance Contracts")
    lines.append(render_performance_contracts_panel(snap).rstrip())
    lines.append("")

    lines.append("### Position Recovery")
    lines.append(render_position_recovery_panel(snap).rstrip())
    lines.append("")

    lines.append("### Recovery Wizard")
    lines.append(render_recovery_wizard_panel(snap).rstrip())
    lines.append("")

    lines.append("### Health")
    lines.append(render_health_panel(snap).rstrip())
    lines.append("")

    lines.append("### Notifications")
    lines.append(
        render_notifications_panel(
            snap,
            min_severity=notifications_min_severity,
            max_items=notifications_max_items,
            history_max_items=notifications_history_max_items,
            code_filter=notifications_code_filter,
        ).rstrip()
    )
    lines.append("")

    lines.append("### Operator Hints")
    lines.append(render_operator_hints_panel(snap).rstrip())
    lines.append("")

    lines.append("### Journal")
    lines.append(
        render_journal_panel(
            snap,
            min_severity=journal_min_severity,
            max_items=journal_max_items,
            event_type_filter=journal_event_type_filter,
            search_query=journal_search_query,
        ).rstrip()
    )
    lines.append("")

    lines.append("### Incident / Replay")
    lines.append(render_incident_replay_panel(snap).rstrip())
    lines.append("")

    lines.append("### Portfolio")
    lines.append(render_portfolio_panel(snap).rstrip())
    lines.append("")

    lines.append("### REAL Positions")
    lines.append(render_real_positions_panel(snap).rstrip())
    lines.append("")

    lines.append("### REAL Trades")
    lines.append(render_real_trades_panel(snap).rstrip())
    lines.append("")

    lines.append("### Explain")
    lines.append(
        render_explain_panel(
            snap,
            strategy_id=strategy,
            max_tail_items=explain_max_tail_items,
            max_line_len=explain_max_line_len,
            max_total_lines=explain_max_total_lines,
        ).rstrip()
    )
    lines.append("")

    return "\n".join(lines) + "\n"