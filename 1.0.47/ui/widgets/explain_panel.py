from __future__ import annotations

from typing import Any, Dict, List

from contracts.snapshots import CoreSnapshot


def _fmt(v: object, default: str = "n/a") -> str:
    if v is None:
        return default
    try:
        s = str(v)
    except Exception:
        return default
    return s if s else default


def _trim(s: str, max_len: int) -> str:
    if not isinstance(s, str):
        s = str(s)
    if len(s) <= max_len:
        return s
    return s[: max_len - 1] + "…"


def _policy_reason_desc(status: Dict[str, Any], reason_code: str) -> str:
    reg = status.get("policy_reason_registry") or {}
    if not isinstance(reg, dict):
        return "n/a"
    codes = reg.get("codes") or {}
    if not isinstance(codes, dict):
        return "n/a"
    raw = codes.get(str(reason_code))
    if raw is None:
        return "n/a"
    return _trim(str(raw), max_len=140)


def render_explain_panel(
    snap: CoreSnapshot,
    *,
    strategy_id: str | None = None,
    max_tail_items: int = 10,
    max_line_len: int = 180,
    max_total_lines: int = 80,
) -> str:
    """
    Read-only Explain panel based solely on snapshot.status.
    Must NOT import policy layer.
    """
    st = snap.status or {}
    if not isinstance(st, dict):
        st = {}

    policy_last = st.get("policy_last_decision") or {}
    if not isinstance(policy_last, dict):
        policy_last = {}

    decision = _fmt(policy_last.get("decision"))
    reason_code = _fmt(policy_last.get("reason_code"))
    reason_desc = _policy_reason_desc(st, reason_code)

    reg = st.get("policy_reason_registry") or {}
    if not isinstance(reg, dict):
        reg = {}
    reg_version = _fmt(reg.get("version"))
    reg_codes = reg.get("codes") or {}
    if not isinstance(reg_codes, dict):
        reg_codes = {}

    tail = st.get("policy_trace_tail") or []
    if not isinstance(tail, list):
        tail = []

    shown = tail[-max_tail_items:] if tail else []

    lines: List[str] = []
    lines.append("=== MontrixBot :: Explain (read-only) ===")
    lines.append(f"snapshot.ts_utc: { _fmt(getattr(snap, 'ts_utc', None)) }")
    lines.append("")
    lines.append("--- Policy (from snapshot.status) ---")
    lines.append(f"policy_last_decision: {decision}")
    lines.append(f"policy_reason_code:   {reason_code}")
    lines.append(f"policy_reason:        {reason_desc}")
    lines.append(f"policy_registry_ver:  {reg_version}")
    lines.append(f"policy_registry_size: {len(reg_codes)}")
    # 0.3.9: Policy & Permissions MVP (read-only observability).
    pm = st.get("policy_mvp") or {}
    if isinstance(pm, dict):
        pv = _fmt(pm.get("version"))
        decisions = pm.get("decisions") or []
        if isinstance(decisions, list) and decisions:
            lines.append(f"policy_mvp_ver:     {pv}")
            # Deterministic compact ordering (no '-' prefix to avoid tail-item heuristics).
            safe = [d for d in decisions if isinstance(d, dict)]
            safe.sort(key=lambda d: (_fmt(d.get("scope")), _fmt(d.get("action"))))
            for d in safe[:12]:
                lines.append(
                    _trim(
                        f"policy_mvp: scope={_fmt(d.get('scope'))} action={_fmt(d.get('action'))} "
                        f"decision={_fmt(d.get('decision'))} reason={_fmt(d.get('reason_code'))}"
                        f"{(' would_block=' + _fmt(d.get('would_block'))) if ('would_block' in d) else ''}",
                        max_line_len,
                    )
                )
        else:
            lines.append(f"policy_mvp_ver:     {pv}")
            lines.append("policy_mvp: (empty)")

    lines.append("")
    lines.append("=== REAL (execution & policy) ===")

    # 0.3.10: REAL safety summary (soft enforcement preview; no blocking).
    rs = st.get("real_safety_summary") or {}
    if isinstance(rs, dict) and rs:
        lines.append(
            _trim(
                f"real_safety_v{_fmt(rs.get('version'))}: would_block={_fmt(rs.get('would_block'))} "
                f"decision={_fmt(rs.get('decision'))} reason={_fmt(rs.get('reason_code'))}",
                max_line_len,
            )
        )

        # 0.7.18: operator-boundary preview (initiator=human, armed+manual_confirm).
        op = rs.get("operator_preview") or {}
        if isinstance(op, dict) and op:
            lines.append(
                _trim(
                    f"real_safety_operator: would_block={_fmt(op.get('would_block'))} "
                    f"decision={_fmt(op.get('decision'))} reason={_fmt(op.get('reason_code'))}",
                    max_line_len,
                )
            )

    # 0.7.23: Operator readiness surface (snapshot-only).
    rog = st.get("real_operator_gate") or {}
    if isinstance(rog, dict) and rog:
        c = rog.get("confirm") or {}
        if not isinstance(c, dict):
            c = {}
        b = rog.get("blockers") or []
        if not isinstance(b, list):
            b = []

        b_codes: list[str] = []
        b_detail_parts: list[str] = []
        for it in b:
            if not isinstance(it, dict):
                continue
            code = it.get("code")
            if not isinstance(code, str) or not code:
                continue
            b_codes.append(code)

            sev = it.get("severity")
            sev_s = str(sev) if isinstance(sev, str) and sev else ""
            details = it.get("details") or {}
            if not isinstance(details, dict):
                details = {}

            extras: list[str] = []
            if code == "REAL_MODE_NOT_CONTROLLED_REAL":
                if "real_mode" in details:
                    extras.append(f"real_mode={details.get('real_mode')}")
                if "expected" in details:
                    extras.append(f"expected={details.get('expected')}")
            elif code == "POLICY_WOULD_BLOCK":
                if "reason_code" in details:
                    extras.append(f"reason_code={details.get('reason_code')}")
            elif code == "CONFIRM_MISSING":
                if "intent_id" in details:
                    extras.append(f"intent_id={details.get('intent_id')}")

            inner: list[str] = []
            if sev_s:
                inner.append(sev_s)
            if extras:
                inner.extend(extras)

            if inner:
                b_detail_parts.append(f"{code}({', '.join(inner)})")
            else:
                b_detail_parts.append(code)

        blockers_str = ",".join(b_codes) if b_codes else "-"
        blockers_detail_str = ";".join(b_detail_parts) if b_detail_parts else "-"

        lines.append(
            _trim(
                f"real_operator_gate: schema_v={_fmt(rog.get('schema_version'))} ready={_fmt(rog.get('ready'))} summary={_fmt(rog.get('summary'))} armed={_fmt(rog.get('armed'))} safe_mode={_fmt(rog.get('safe_mode'))} "
                f"panic_stop={_fmt(rog.get('panic_stop'))} mode={_fmt(rog.get('real_mode'))} "
                f"intent_id={_fmt(rog.get('intent_id'))} confirm={_fmt(c.get('status'))} source={_fmt(c.get('source'))} "
                f"blockers={_fmt(blockers_str)} blockers_detail={_fmt(blockers_detail_str)}",
                max_line_len,
            )
        )

    # 0.7.27: last execution attempt status (snapshot-only).
    rea = st.get("real_execution_attempt") or {}
    if isinstance(rea, dict) and rea:
        lines.append(
            _trim(
                f"real_execution_attempt_v{_fmt(rea.get('version'))}: status={_fmt(rea.get('status'))} "
                f"decision={_fmt(rea.get('decision'))} reason={_fmt(rea.get('reason_code'))} "
                f"intent_id={_fmt(rea.get('intent_id'))} command_id={_fmt(rea.get('command_id'))} ts={_fmt(rea.get('ts_utc'))}",
                max_line_len,
            )
        )

    # 0.9.4: stabilized REAL operator workflow digest (snapshot-only).
    row = st.get("real_operator_workflow") or {}
    if isinstance(row, dict) and row:
        blockers = row.get("blockers") or []
        if not isinstance(blockers, list):
            blockers = []
        blockers_str = ",".join([str(x) for x in blockers if isinstance(x, str) and x]) or "-"
        lines.append(
            _trim(
                f"real_operator_workflow_v{_fmt(row.get('version'))}: status={_fmt(row.get('status'))} intent_id={_fmt(row.get('intent_id'))} confirm={_fmt(row.get('confirm_status'))} exec_permit={_fmt(row.get('execution_permit_status'))} operator_gate_ready={_fmt(row.get('operator_gate_ready'))} risk_gate_ready={_fmt(row.get('risk_gate_ready'))} execution_status={_fmt(row.get('execution_status'))} blockers={_fmt(blockers_str)} next_action={_fmt(row.get('next_action'))}",
                max_line_len,
            )
        )

    # 0.9.5: behavior change control (snapshot-only).
    bcc = st.get("real_behavior_change_control") or {}
    if isinstance(bcc, dict) and bcc:
        lines.append(
            _trim(
                f"real_behavior_change_control_v{_fmt(bcc.get('version'))}: status={_fmt(bcc.get('status'))} checkpoint={_fmt(bcc.get('checkpoint'))} reason={_fmt(bcc.get('primary_reason_code'))} summary={_fmt(bcc.get('summary'))}",
                max_line_len,
            )
        )

    # 0.9.7: performance contracts runtime enforcement (snapshot-only).
    pc = st.get("performance_contracts") or {}
    if isinstance(pc, dict) and pc:
        lines.append(
            _trim(
                f"performance_contracts_v{_fmt(pc.get('version'))}: status={_fmt(pc.get('status'))} checkpoint={_fmt(pc.get('checkpoint'))} mode={_fmt(pc.get('contract_mode'))} enforcement={_fmt(pc.get('enforcement_status'))} reason={_fmt(pc.get('primary_reason_code'))} summary={_fmt(pc.get('summary'))}",
                max_line_len,
            )
        )

    # 0.9.8: position recovery after restart (snapshot-only).
    pr = st.get("position_recovery") or {}
    if isinstance(pr, dict) and pr:
        lines.append(
            _trim(
                f"position_recovery_v{_fmt(pr.get('version'))}: status={_fmt(pr.get('status'))} source={_fmt(pr.get('recovery_source'))} detected={_fmt(pr.get('positions_detected'))} recovered={_fmt(pr.get('positions_recovered'))} confidence={_fmt(pr.get('recovery_confidence'))} reason={_fmt(pr.get('primary_reason_code'))} summary={_fmt(pr.get('summary'))}",
                max_line_len,
            )
        )

    # 0.9.9: recovery wizard (snapshot-only).
    rw = st.get("recovery_wizard") or {}
    if isinstance(rw, dict) and rw:
        lines.append(
            _trim(
                f"recovery_wizard_v{_fmt(rw.get('version'))}: step={_fmt(rw.get('wizard_step'))} status={_fmt(rw.get('status'))} reason={_fmt(rw.get('primary_reason_code'))} summary={_fmt(rw.get('summary'))}",
                max_line_len,
            )
        )

    # 0.7.9: REAL explain chain (intent → execution attempt; snapshot-only).
    ric = st.get("real_intent_chain") or {}
    if isinstance(ric, dict) and ric:
        lines.append("")
        lines.append("--- REAL intent chain (from snapshot.status) ---")
        lines.append(f"real_intent_chain_status: {_fmt(ric.get('status'))}")
        lines.append(f"intent_id: {_fmt(ric.get('intent_id'))}")

        steps = ric.get("steps") or []
        if not isinstance(steps, list):
            steps = []

        shown_steps = steps[-max_tail_items:] if steps else []
        lines.append(f"steps_total: {len(steps)}")
        lines.append(f"steps_shown: {len(shown_steps)} (last {max_tail_items})")

        if shown_steps:
            for s in shown_steps:
                if not isinstance(s, dict):
                    lines.append(_trim(str(s), max_line_len))
                    continue
                t = _trim(_fmt(s.get("type")), 36)
                rc = _trim(_fmt(s.get("reason_code")), 64)
                ts = _trim(_fmt(s.get("ts_utc")), 32)
                note = _trim(_fmt(s.get("note"), default=""), 140)
                line = f"- {t}: {rc} @ {ts}"
                if note and note != "n/a":
                    line = f"{line} — {note}"
                lines.append(_trim(line, max_line_len))

    lines.append("")

    lines.append("--- Policy trace tail (compact) ---")
    lines.append(f"items_total: {len(tail)}")
    lines.append(f"items_shown: {len(shown)} (last {max_tail_items})")

    if shown:
        for item in shown:
            if not isinstance(item, dict):
                lines.append(_trim(str(item), max_line_len))
                continue
            a = _trim(_fmt(item.get("action")), 32)
            i = _trim(_fmt(item.get("initiator")), 24)
            d = _trim(_fmt(item.get("decision")), 8)
            rc = _trim(_fmt(item.get("reason_code")), 64)
            desc = _policy_reason_desc(st, rc)
            line = f"- {a} / {i}: {d} {rc} — {desc}"
            lines.append(_trim(line, max_line_len))
    else:
        lines.append("(empty)")

    sim_tail = st.get("sim_strategy_tail") or []
    if not isinstance(sim_tail, list):
        sim_tail = []

    sim_stats = st.get("sim_strategy_stats") or {}
    if not isinstance(sim_stats, dict):
        sim_stats = {}
    sim_total = sim_stats.get("total")
    sim_total_i = int(sim_total) if isinstance(sim_total, int) else 0
    sim_by = sim_stats.get("by_strategy") or {}
    if not isinstance(sim_by, dict):
        sim_by = {}

    # Filter by strategy_id (UI read-only selection).
    strategy_id_norm = None
    if isinstance(strategy_id, str) and strategy_id.strip():
        strategy_id_norm = strategy_id.strip()

    def _tail_sid(item: object) -> str:
        if not isinstance(item, dict):
            return "n/a"
        payload = item.get("payload") or {}
        if not isinstance(payload, dict):
            return "n/a"
        sid = payload.get("strategy_id")
        return sid if isinstance(sid, str) and sid else "n/a"

    if strategy_id_norm is None:
        sim_tail_filtered = list(sim_tail)
    else:
        sim_tail_filtered = [x for x in sim_tail if _tail_sid(x) == strategy_id_norm]

    shown_sim = sim_tail_filtered[-max_tail_items:] if sim_tail_filtered else []

    tail_total = len(sim_tail)
    tail_filtered_total = len(sim_tail_filtered)

    # "session" counts are derived from build_snapshot events window (events_limit).
    # Fallback: if stats are missing/zero but tail is non-empty, use tail-based counts to avoid confusing UI.
    session_total = sim_total_i if sim_total_i > 0 else tail_total
    if strategy_id_norm is not None:
        v = sim_by.get(strategy_id_norm, 0)
        v_i = int(v) if isinstance(v, int) else 0
        session_filtered = v_i if v_i > 0 else tail_filtered_total
    else:
        session_filtered = session_total

    lines.append("")
    lines.append("=== SIM (analytics) ===")
    lines.append("--- SIM Strategy Sandbox (from snapshot.status) ---")
    lines.append(f"selected_strategy: { _fmt(strategy_id_norm, default='(all)') }")
    # 0.3.7: Strategy Sandbox — read-only params (snapshot-only).
    params_blob = st.get("sim_strategy_params") or {}
    if not isinstance(params_blob, dict):
        params_blob = {}
    params_strategies = params_blob.get("strategies") or {}
    if not isinstance(params_strategies, dict):
        params_strategies = {}

    if strategy_id_norm is not None and strategy_id_norm in params_strategies:
        raw_params = params_strategies.get(strategy_id_norm) or []
        if not isinstance(raw_params, list):
            raw_params = []
        lines.append(f"strategy_params: {strategy_id_norm} (v{_fmt(params_blob.get('version'))})")
        if raw_params:
            for p in raw_params:
                if not isinstance(p, dict):
                    continue
                k = _trim(_fmt(p.get("key")), 48)
                dv = _trim(_fmt(p.get("default")), 48)
                tp = _trim(_fmt(p.get("type")), 16)
                unit = _trim(_fmt(p.get("unit")), 12)
                u = f" [{unit}]" if unit != "n/a" else ""
                lines.append(_trim(f"param: {k} = {dv} ({tp}){u}", max_line_len))
        else:
            lines.append("strategy_params: (empty)")
    elif strategy_id_norm is None and params_strategies:
        # Compact index when no strategy selected.
        lines.append(f"strategy_params_index: v{_fmt(params_blob.get('version'))}")
        for sid in sorted(params_strategies.keys()):
            raw_params = params_strategies.get(sid) or []
            n = len(raw_params) if isinstance(raw_params, list) else 0
            lines.append(_trim(f"strategy: {sid} params={n}", max_line_len))
    lines.append(f"proposals_session_total: {session_total}")
    lines.append(f"proposals_session_selected: {session_filtered}")
    lines.append(f"tail_items_total: {tail_total}")
    lines.append(f"tail_items_selected_total: {tail_filtered_total}")
    lines.append(f"items_shown: {len(shown_sim)} (last {max_tail_items})")
    by_action = sim_stats.get("by_action") or {}
    if not isinstance(by_action, dict):
        by_action = {}
    by_symbol = sim_stats.get("by_symbol") or {}
    if not isinstance(by_symbol, dict):
        by_symbol = {}

    if by_action:
        parts = [f"{k}:{int(by_action[k])}" for k in sorted(by_action.keys())]
        lines.append(f"by_action: {', '.join(parts)}")
    else:
        lines.append("by_action: (empty)")

    if by_symbol:
        parts = [f"{k}:{int(by_symbol[k])}" for k in sorted(by_symbol.keys())]
        lines.append(f"by_symbol: {', '.join(parts)}")
    else:
        lines.append("by_symbol: (empty)")

    # 0.3.8: SIM self-quality metrics (snapshot-only).
    q = st.get("sim_strategy_quality") or {}
    if not isinstance(q, dict):
        q = {}
    qv = q.get("version")
    if q:
        lines.append(
            _trim(
                f"quality_v{_fmt(qv)}: bad_payload={_fmt(q.get('bad_payload'))}, "
                f"missing_strategy_id={_fmt(q.get('missing_strategy_id'))}, "
                f"missing_action={_fmt(q.get('missing_action'))}, "
                f"missing_symbol={_fmt(q.get('missing_symbol'))}, "
                f"unknown_strategy_id={_fmt(q.get('unknown_strategy_id'))}",
                max_line_len,
            )
        )

    if shown_sim:
        for item in shown_sim:
            if not isinstance(item, dict):
                lines.append(_trim(str(item), max_line_len))
                continue
            ts = _trim(_fmt(item.get("ts_utc")), 32)
            rc = _trim(_fmt(item.get("reason_code")), 64)
            payload = item.get("payload") or {}
            if not isinstance(payload, dict):
                payload = {}
            sid = _trim(_fmt(payload.get("strategy_id")), 24)
            act = _trim(_fmt(payload.get("action")), 24)
            sym = _trim(_fmt(payload.get("symbol")), 16)
            line = f"- {ts}: {sid} {sym} {act} {rc}"
            lines.append(_trim(line, max_line_len))
    else:
        lines.append("(empty)")

    # Hard line-gate to keep UI stable and predictable.
    if len(lines) > max_total_lines:
        head = lines[: max_total_lines - 1]
        head.append("… (truncated)")
        lines = head

    return "\n".join(lines) + "\n"
