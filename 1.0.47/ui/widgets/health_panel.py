from __future__ import annotations

from contracts.snapshots import CoreSnapshot


def _fmt(v: object, default: str = "n/a") -> str:
    if v is None:
        return default
    try:
        s = str(v)
    except Exception:
        return default
    return s if s else default


def _trim(s: str, max_len: int = 120) -> str:
    if not isinstance(s, str):
        s = str(s)
    if len(s) <= max_len:
        return s
    return s[: max_len - 1] + "…"


def _policy_reason_desc(st: dict, reason_code: str) -> str:
    reg = st.get("policy_reason_registry") or {}
    if not isinstance(reg, dict):
        return "n/a"
    codes = reg.get("codes") or {}
    if not isinstance(codes, dict):
        return "n/a"
    raw = codes.get(str(reason_code))
    if raw is None:
        return "n/a"
    return _trim(str(raw), max_len=140)

def _state_badge(st: dict) -> str:
    """
    UI contract: explicit STATE badge for diagnostics.

    Prefer canonical state_artifact_status; otherwise derive from reason_code
    in placeholder snapshots (NO_STATE / CORRUPT_STATE).
    """
    raw = st.get("state_artifact_status")
    if isinstance(raw, str) and raw in {"OK", "MISSING", "CORRUPT"}:
        return raw

    # Placeholder snapshot path: scripts/ui_live_health may provide only reason_code.
    rc = st.get("reason_code")
    if rc == "NO_STATE":
        return "MISSING"
    if rc == "CORRUPT_STATE":
        return "CORRUPT"

    if isinstance(raw, str) and raw:
        return "UNKNOWN"
    return "MISSING"

def render_health_panel(snap: CoreSnapshot) -> str:
    """Render a read-only 'Health' panel from a CoreSnapshot.

    UI remains strictly read-only: this function only formats data for display.
    """
    st = snap.status or {}

    state_artifact_status = _fmt(st.get("state_artifact_status"))
    state_badge = _state_badge(st)
    now_utc = _fmt(st.get("now_utc"))
    clock_source = _fmt(st.get("clock_source"))
    runtime_mode = _fmt(st.get("runtime_mode"))
    execution_mode = _fmt(st.get("execution_mode"))
    system_boot_mode = _fmt(st.get("system_boot_mode"))
    mode_consistency = st.get("mode_consistency") or {}
    if not isinstance(mode_consistency, dict):
        mode_consistency = {}
    mc_decision = _fmt(mode_consistency.get("decision"))
    mc_reasons = mode_consistency.get("reasons") or []
    if not isinstance(mc_reasons, list):
        mc_reasons = []
    mc_count = _fmt(len(mc_reasons))

    mc_top = ""
    mc_top_detail = ""
    mc_top_prio = ""

    # 0.6.19: prefer explicit top_reason; fallback to legacy fields for backward compatibility.
    tr = mode_consistency.get("top_reason")
    if isinstance(tr, dict):
        mc_top = _fmt(tr.get("code"))
        mc_top_detail = _trim(_fmt(tr.get("detail"), default=""), max_len=80)
        mc_top_prio = _fmt(tr.get("priority"))
    else:
        mc_top_prio = _fmt(mode_consistency.get("top_priority"))
        if mc_reasons and isinstance(mc_reasons[0], dict):
            mc_top = _fmt(mc_reasons[0].get("code"))
            mc_top_detail = _trim(_fmt(mc_reasons[0].get("detail"), default=""), max_len=80)

    gap_diagnostics = st.get("gap_diagnostics") or {}
    if not isinstance(gap_diagnostics, dict):
        gap_diagnostics = {}
    gd_risk = _fmt(gap_diagnostics.get("risk_hint"))
    gd_tp = _fmt(gap_diagnostics.get("tp_orders"))
    gd_sl = _fmt(gap_diagnostics.get("sl_orders"))
    gd_src = _fmt(gap_diagnostics.get("source"))

    staleness_protection = st.get("staleness_protection") or {}
    if not isinstance(staleness_protection, dict):
        staleness_protection = {}
    sp_decision = _fmt(staleness_protection.get("decision"))
    sp_obs = _fmt(staleness_protection.get("observed_sec"))
    sp_thr = staleness_protection.get("threshold_sec") or {}
    if not isinstance(sp_thr, dict):
        sp_thr = {}
    sp_thr_hard = _fmt(sp_thr.get("hard"))
    sp_src = _fmt(staleness_protection.get("observed_source"))
    safe_mode_v2 = st.get("safe_mode_v2") or {}
    if not isinstance(safe_mode_v2, dict):
        safe_mode_v2 = {}
    sm2_ver = _fmt(safe_mode_v2.get("version"))
    sm2_status = _fmt(safe_mode_v2.get("status"))
    sm2_primary = _fmt(safe_mode_v2.get("primary_reason"))
    sm2_sig = safe_mode_v2.get("signals")
    sm2_sig_n = _fmt(len(sm2_sig)) if isinstance(sm2_sig, list) else "0"
    events_count = _fmt(st.get("events_count"))
    market_last_tick_ts_utc = _fmt(st.get("market_last_tick_ts_utc"))
    market_data_staleness_sec = _fmt(st.get("market_data_staleness_sec"))
    market_feed_latency_ms = _fmt(st.get("market_feed_latency_ms"))
    market_latency_summary = st.get("market_latency_summary") or {}
    if not isinstance(market_latency_summary, dict):
        market_latency_summary = {}
    mls_decision = _fmt(market_latency_summary.get("decision"))
    mls_reason = _fmt(market_latency_summary.get("reason_code"))
    mls_measured = market_latency_summary.get("measured") or {}
    if not isinstance(mls_measured, dict):
        mls_measured = {}
    mls_source = _fmt(mls_measured.get("source"))
    mls_violations = market_latency_summary.get("violations") or []
    if not isinstance(mls_violations, list):
        mls_violations = []
    mls_vcount = _fmt(len(mls_violations))

    mls_thr = market_latency_summary.get("threshold") or {}
    if not isinstance(mls_thr, dict):
        mls_thr = {}
    mls_thr_hard = mls_thr.get("hard") or {}
    if not isinstance(mls_thr_hard, dict):
        mls_thr_hard = {}
    mls_thr_lat_hard = _fmt(mls_thr_hard.get("market_feed_latency_ms"))
    mls_thr_st_hard = _fmt(mls_thr_hard.get("market_data_staleness_sec"))
    
    policy_last = st.get("policy_last_decision") or {}
    if not isinstance(policy_last, dict):
        policy_last = {}

    policy_decision = _fmt(policy_last.get("decision"))
    policy_reason_code = _fmt(policy_last.get("reason_code"))
    policy_reason_desc = _policy_reason_desc(st, policy_reason_code)

    policy_trace_tail = st.get("policy_trace_tail") or []
    if not isinstance(policy_trace_tail, list):
        policy_trace_tail = []

    state = st.get("state") or {}
    if not isinstance(state, dict):
        state = {}

    boot_count = _fmt(state.get("boot_count"))
    last_boot_ts_utc = _fmt(state.get("last_boot_ts_utc"))
    last_boot_mode = _fmt(state.get("last_boot_mode"))
    last_runtime_root_hash = _fmt(state.get("last_runtime_root_hash"))
    clock_mode = _fmt(state.get("clock_mode"))
    now_source = _fmt(state.get("now_source"))
    replay_hash = _fmt(state.get("replay_hash"))
    time_bucket_kind = _fmt(state.get("time_bucket_kind"))
    time_bucket_start_ts_utc = _fmt(state.get("time_bucket_start_ts_utc"))
    time_bucket_ticks_seen = _fmt(state.get("time_bucket_ticks_seen"))
    sim_ticks_seen = _fmt(state.get("sim_ticks_seen"))
    last_sim_tick_ts_utc = _fmt(state.get("last_sim_tick_ts_utc"))
    last_sim_tick_kind = _fmt(state.get("last_sim_tick_kind"))

    obs_window_status = _fmt(state.get("obs_window_status"))
    obs_window_opened_ts_utc = _fmt(state.get("obs_window_opened_ts_utc"))
    obs_window_last_tick_ts_utc = _fmt(state.get("obs_window_last_tick_ts_utc"))
    obs_window_last_tick_kind = _fmt(state.get("obs_window_last_tick_kind"))
    obs_window_ticks_seen = _fmt(state.get("obs_window_ticks_seen"))

    lines = [
        "=== MontrixBot :: Health ===",
        f"snapshot.ts_utc: {snap.ts_utc}",
        f"now_utc:         {now_utc}",
        f"clock_source:    {clock_source}",
        f"mode:            runtime={runtime_mode} exec={execution_mode} boot={system_boot_mode}",
        f"mode_consistency:{mc_decision} reasons={mc_count} top={mc_top} prio={mc_top_prio} detail={mc_top_detail}",
        f"gap_diag:        risk={gd_risk} tp={gd_tp} sl={gd_sl} src={gd_src}",
        f"staleness_prot:  {sp_decision} obs={sp_obs} hard_thr={sp_thr_hard} src={sp_src}",
        f"safe_mode_v2:    v={sm2_ver} status={sm2_status} primary={sm2_primary} signals={sm2_sig_n}",
        f"STATE:           {state_badge}",
        f"state_status:    {state_artifact_status}",
        f"events_count:    {events_count}",
        f"market_last_tick_ts_utc: {market_last_tick_ts_utc}",
        f"market_staleness_sec:    {market_data_staleness_sec}",
        f"market_latency_ms:       {market_feed_latency_ms}",
        f"market_latency_summary:  {mls_decision} source={mls_source} reason={mls_reason} violations={mls_vcount} hard_thr(st/lat)={mls_thr_st_hard}/{mls_thr_lat_hard}",
        "",
        "--- CoreState ---",
        f"boot_count:               {boot_count}",
        f"last_boot_ts_utc:         {last_boot_ts_utc}",
        f"last_boot_mode:           {last_boot_mode}",
        f"last_runtime_root_hash:   {last_runtime_root_hash}",
        f"clock_mode:               {clock_mode}",
        f"now_source:               {now_source}",
        f"replay_hash:              {replay_hash}",
        f"time_bucket_kind:         {time_bucket_kind}",
        f"time_bucket_start_ts_utc: {time_bucket_start_ts_utc}",
        f"time_bucket_ticks_seen:   {time_bucket_ticks_seen}",
        f"sim_ticks_seen:           {sim_ticks_seen}",
        f"last_sim_tick_ts_utc:     {last_sim_tick_ts_utc}",
        f"last_sim_tick_kind:       {last_sim_tick_kind}",
        "",
        "--- ObservationWindow v1 ---",
        f"obs_window_status:        {obs_window_status}",
        f"obs_window_opened_ts_utc: {obs_window_opened_ts_utc}",
        f"obs_window_last_tick_ts_utc:{obs_window_last_tick_ts_utc}",
        f"obs_window_last_tick_kind:{obs_window_last_tick_kind}",
        f"obs_window_ticks_seen:    {obs_window_ticks_seen}",
        "",
        "--- Policy (from snapshot.status) ---",
        f"policy_last_decision:     {policy_decision}",
        f"policy_reason_code:       {policy_reason_code}",
        f"policy_reason:            {policy_reason_desc}",
    ]

    if policy_trace_tail:
        lines.append("")
        lines.append("--- Policy trace tail (last 5) ---")
        tail = policy_trace_tail[-5:]
        for item in tail:
            if not isinstance(item, dict):
                lines.append(_trim(str(item), max_len=160))
                continue
            a = _trim(_fmt(item.get("action")), max_len=32)
            i = _trim(_fmt(item.get("initiator")), max_len=24)
            d = _trim(_fmt(item.get("decision")), max_len=8)
            rc = _trim(_fmt(item.get("reason_code")), max_len=48)
            desc = _policy_reason_desc(st, rc)
            lines.append(f"- {a} / {i}: {d} {rc} — {desc}")
    return "\n".join(lines) + "\n"
