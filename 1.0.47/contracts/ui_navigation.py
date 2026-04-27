from __future__ import annotations

CANONICAL_DESKTOP_TABS: tuple[dict[str, str], ...] = (
    {"tab_key": "market", "tab_name": "Market"},
    {"tab_key": "trades", "tab_name": "Trades"},
    {"tab_key": "strategies", "tab_name": "Strategies"},
    {"tab_key": "deposit_risk", "tab_name": "Deposit & Risk"},
    {"tab_key": "journal", "tab_name": "Journal"},
    {"tab_key": "settings", "tab_name": "Settings"},
)

CANONICAL_DESKTOP_PANEL_REGISTRY: dict[str, dict[str, str]] = {
    "market_chart": {"tab_key": "market", "tab_name": "Market", "panel_title": "Market Chart"},
    "operator_status_overview": {"tab_key": "market", "tab_name": "Market", "panel_title": "Operator Status Overview"},
    "system_status_summary": {"tab_key": "market", "tab_name": "Market", "panel_title": "System Status Summary"},
    "monitoring_state": {"tab_key": "market", "tab_name": "Market", "panel_title": "Monitoring State"},
    "observability_layer": {"tab_key": "market", "tab_name": "Market", "panel_title": "Observability Layer"},
    "sim_positions": {"tab_key": "trades", "tab_name": "Trades", "panel_title": "SIM Positions"},
    "sim_trades": {"tab_key": "trades", "tab_name": "Trades", "panel_title": "SIM Trades"},
    "incident_replay": {"tab_key": "trades", "tab_name": "Trades", "panel_title": "Incident / Replay"},
    "notifications": {"tab_key": "trades", "tab_name": "Trades", "panel_title": "Notifications"},
    "operator_hints": {"tab_key": "trades", "tab_name": "Trades", "panel_title": "Operator Hints"},
    "portfolio": {"tab_key": "trades", "tab_name": "Trades", "panel_title": "Portfolio"},
    "safe_mode_explain": {"tab_key": "strategies", "tab_name": "Strategies", "panel_title": "SAFE MODE Explain"},
    "explain": {"tab_key": "strategies", "tab_name": "Strategies", "panel_title": "Explain"},
    "strategy_intelligence": {"tab_key": "strategies", "tab_name": "Strategies", "panel_title": "Strategy Intelligence"},
    "strategy_signaling": {"tab_key": "strategies", "tab_name": "Strategies", "panel_title": "Strategy Signaling"},
    "real_final_acceptance": {"tab_key": "strategies", "tab_name": "Strategies", "panel_title": "REAL Final Acceptance"},
    "sim_portfolio": {"tab_key": "deposit_risk", "tab_name": "Deposit & Risk", "panel_title": "SIM Portfolio"},
    "health": {"tab_key": "deposit_risk", "tab_name": "Deposit & Risk", "panel_title": "Health"},
    "journal": {"tab_key": "journal", "tab_name": "Journal", "panel_title": "Journal"},
}

TARGET_TO_DESKTOP_PANEL_KEY: dict[str, str] = {
    "MARKET_CHART": "market_chart",
    "SIM_PORTFOLIO": "sim_portfolio",
    "SIM_POSITIONS": "sim_positions",
    "SIM_TRADES": "sim_trades",
    "RECENT_ACTIVITY": "journal",
    "SIGNALS_EXPLAIN": "explain",
    "OPERATOR_ATTENTION": "operator_status_overview",
    "OPERATOR_STATUS_OVERVIEW": "operator_status_overview",
    "SYSTEM_STATUS_SUMMARY": "system_status_summary",
    "SAFE_MODE_EXPLAIN": "safe_mode_explain",
    "COLD_START": "system_status_summary",
    "REPLAY_ANALYSIS": "incident_replay",
    "INCIDENT_MODE": "incident_replay",
    "INCIDENT_TIMELINE": "incident_replay",
    "EXPLAIN_CONSISTENCY": "explain",
    "OPERATOR_EXPLAIN_SUMMARY": "explain",
    "EXPLAIN_READINESS": "explain",
    "EXPLAIN_COMPLETENESS": "explain",
    "EXPLAIN_SOURCE_MATRIX": "explain",
    "EXPLAIN_REASON_REGISTRY_COVERAGE": "explain",
    "EXPLAIN_FRESHNESS": "explain",
    "MONITORING_STATE": "monitoring_state",
    "OBSERVABILITY_LAYER": "observability_layer",
    "HEALTH": "health",
    "NOTIFICATIONS": "notifications",
    "OPERATOR_HINTS": "operator_hints",
    "JOURNAL": "journal",
    "INCIDENT_REPLAY": "incident_replay",
    "PORTFOLIO": "portfolio",
    "EXPLAIN": "explain",
    "STRATEGY_INTELLIGENCE": "strategy_intelligence",
    "STRATEGY_SIGNALING": "strategy_signaling",
    "REAL_FINAL_ACCEPTANCE": "real_final_acceptance",
}


def get_canonical_desktop_tabs() -> list[dict[str, str]]:
    return [dict(item) for item in CANONICAL_DESKTOP_TABS]


def get_canonical_desktop_panel_registry() -> dict[str, dict[str, str]]:
    return {key: dict(value) for key, value in CANONICAL_DESKTOP_PANEL_REGISTRY.items()}


def build_operator_navigation_hint(target: str) -> dict[str, str]:
    target_s = str(target or "-")
    panel_key = str(TARGET_TO_DESKTOP_PANEL_KEY.get(target_s) or target_s.lower() or "-")
    entry = CANONICAL_DESKTOP_PANEL_REGISTRY.get(panel_key) or {}

    panel_title = str(entry.get("panel_title") or target_s)
    tab_key = str(entry.get("tab_key") or "-")
    tab_name = str(entry.get("tab_name") or "-")

    return {
        "target": target_s,
        "panel_key": panel_key,
        "tab_key": tab_key,
        "tab_name": tab_name,
        "panel_title": panel_title,
    }