from __future__ import annotations

import argparse
import threading
import time
from pathlib import Path

from bootstrap.wiring import build_core_services
from contracts.snapshots import CoreSnapshot
from core.status_service import StatusService
from ui.widgets.explain_panel import render_explain_panel
from ui.widgets.health_panel import render_health_panel
from ui.widgets.live_dashboard import render_live_dashboard


def render_live_ui_from_snapshot(
    snap: CoreSnapshot,
    *,
    mode: str = "both",
    fmt: str = "text",
    limit: int | None = None,
    strategy: str | None = None,
    notes_min_severity: str = "INFO",
    notes_limit: int = 20,
    notes_history_limit: int = 30,
    notes_code_filter: str | None = None,
) -> str:
    """
    Read-only rendering selector.
    Source of truth: snapshot only (snap.status).
    """
    explain_max_tail_items = 10
    explain_max_line_len = 180
    explain_max_total_lines = 80
    if limit is not None:
        if limit < 1:
            raise ValueError("--limit must be >= 1")
        explain_max_tail_items = int(limit)
        explain_max_total_lines = int(limit) * 8
    if mode == "health":
        return render_health_panel(snap)

    if mode == "explain":
        if fmt == "json":
            import json

            st = snap.status or {}
            if not isinstance(st, dict):
                st = {}

            if limit is not None or (isinstance(strategy, str) and strategy.strip()):
                st2 = dict(st)

                tail = st2.get("policy_trace_tail")
                if isinstance(tail, list) and limit is not None:
                    st2["policy_trace_tail"] = tail[-explain_max_tail_items:]

                sim_tail = st2.get("sim_strategy_tail")
                if isinstance(sim_tail, list):
                    sim_tail2 = sim_tail
                    if isinstance(strategy, str) and strategy.strip():
                        sid = strategy.strip()
                        sim_tail2 = [
                            x
                            for x in sim_tail2
                            if isinstance(x, dict)
                            and isinstance((x.get("payload") or {}), dict)
                            and (x.get("payload") or {}).get("strategy_id") == sid
                        ]
                    if limit is not None:
                        sim_tail2 = sim_tail2[-explain_max_tail_items:]
                    st2["sim_strategy_tail"] = sim_tail2

                st = st2

            return json.dumps(st, ensure_ascii=False, indent=2) + "\n"
        return render_explain_panel(
            snap,
            strategy_id=strategy,
            max_tail_items=explain_max_tail_items,
            max_line_len=explain_max_line_len,
            max_total_lines=explain_max_total_lines,
        )

    return render_live_dashboard(
        snap,
        strategy=strategy,
        explain_max_tail_items=explain_max_tail_items,
        explain_max_line_len=explain_max_line_len,
        explain_max_total_lines=explain_max_total_lines,
        notifications_min_severity=notes_min_severity,
        notifications_max_items=notes_limit,
        notifications_history_max_items=notes_history_limit,
        notifications_code_filter=notes_code_filter,
    )


def _snapshot_or_placeholder(status: StatusService) -> CoreSnapshot:
    res = status.get_latest_snapshot()
    snap = res.snapshot
    if snap is None:
        return CoreSnapshot(ts_utc="", status={"reason_code": res.reason_code})
    return snap


def render_live_ui(
    runtime_root: str,
    *,
    mode: str = "both",
    fmt: str = "text",
    limit: int | None = None,
    strategy: str | None = None,
    notes_min_severity: str = "INFO",
    notes_limit: int = 20,
    notes_history_limit: int = 30,
    notes_code_filter: str | None = None,
) -> str:
    """
    Build CoreServices (bootstrap) and render a combined read-only Live UI view.

    IMPORTANT:
    - UI layer remains read-only.
    - This module lives in scripts/ so it can import bootstrap wiring safely.
    """
    services = build_core_services(runtime_root=runtime_root)
    status = StatusService(services)
    snap = _snapshot_or_placeholder(status)

    return render_live_ui_from_snapshot(
        snap,
        mode=mode,
        fmt=fmt,
        limit=limit,
        strategy=strategy,
        notes_min_severity=notes_min_severity,
        notes_limit=notes_limit,
        notes_history_limit=notes_history_limit,
        notes_code_filter=notes_code_filter,
    )


def _start_snapshot_loop(*, runtime_root: str, interval_ms: int, events_limit: int) -> None:
    """
    Explicit scripts-layer snapshot pump for desktop mode.

    Important:
    - UI itself remains snapshot/status-only
    - runtime writes happen only in scripts layer
    - disabled by default; operator must enable explicitly
    """
    from scripts.build_snapshot import build_snapshot

    interval_sec = max(0.25, float(interval_ms) / 1000.0)

    def _worker() -> None:
        while True:
            try:
                build_snapshot(runtime_root, events_limit=events_limit, load_local_env=True)
            except Exception:
                pass
            time.sleep(interval_sec)

    threading.Thread(
        target=_worker,
        name="montrixbot-desktop-snapshot-loop",
        daemon=True,
    ).start()


def launch_desktop_ui(
    runtime_root: str,
    *,
    refresh_ms: int = 2000,
    strategy: str | None = None,
    notes_min_severity: str = "INFO",
    notes_limit: int = 20,
    notes_history_limit: int = 30,
    notes_code_filter: str | None = None,
    snapshot_loop_ms: int | None = None,
    snapshot_events_limit: int = 200,
) -> None:
    """
    Launch the 0.9.x read-only desktop window shell.

    Source of truth:
    - UI reads runtime snapshot/status surfaces only
    - UI itself performs no writes
    - no execution authority

    Optional operator convenience:
    - an explicit scripts-layer snapshot loop may be enabled for desktop mode
    - this keeps UI snapshot-only while letting the launcher refresh runtime/status.json
    - disabled by default
    """
    from ui.app import launch_desktop_window

    if snapshot_loop_ms is not None and int(snapshot_loop_ms) > 0:
        _start_snapshot_loop(
            runtime_root=runtime_root,
            interval_ms=int(snapshot_loop_ms),
            events_limit=int(snapshot_events_limit),
        )

    services = build_core_services(runtime_root=runtime_root)
    status = StatusService(services)

    def _snapshot_provider() -> CoreSnapshot:
        return _snapshot_or_placeholder(status)

    launch_desktop_window(
        _snapshot_provider,
        runtime_root=runtime_root,
        refresh_ms=refresh_ms,
        strategy=strategy,
        notes_min_severity=notes_min_severity,
        notes_limit=notes_limit,
        notes_history_limit=notes_history_limit,
        notes_code_filter=notes_code_filter,
    )


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description="MontrixBot live UI (read-only)")
    p.add_argument(
        "--runtime-root",
        default=str(Path("runtime")),
        help="Path to runtime root (default: ./runtime)",
    )

    g = p.add_mutually_exclusive_group()
    g.add_argument("--health-only", action="store_true", help="Render Health only")
    g.add_argument("--explain-only", action="store_true", help="Render Explain only")
    g.add_argument("--both", action="store_true", help="Render Health + Explain (default)")
    g.add_argument("--desktop", action="store_true", help="Launch desktop window shell (read-only)")
    p.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Limit Explain output: tail items and total lines gate (tail=N, lines=N*8). Applies to --explain-only and --both.",
    )
    p.add_argument(
        "--format",
        choices=["text", "json"],
        default="text",
        help="Output format (only affects --explain-only): text (default) or json (snapshot.status only)",
    )
    p.add_argument(
        "--strategy",
        default="",
        help="Read-only strategy filter for Explain/SIM tail (e.g. 'heartbeat'). Does not run strategies; only filters snapshot.status view.",
    )

    p.add_argument(
        "--notes-min-severity",
        choices=["INFO", "WARN", "BLOCK"],
        default="INFO",
        help="Notifications filter: minimum severity to show (default: INFO)",
    )
    p.add_argument(
        "--notes-limit",
        type=int,
        default=20,
        help="Notifications: max current items to show (default: 20)",
    )
    p.add_argument(
        "--notes-history-limit",
        type=int,
        default=30,
        help="Notifications: max history items (tail) to show (default: 30)",
    )
    p.add_argument(
        "--notes-code-filter",
        default="",
        help="Notifications filter: comma-separated allowlist of codes (e.g. 'SNAPSHOT_STALE,SAFE_MODE_DEGRADED')",
    )
    p.add_argument(
        "--refresh-ms",
        type=int,
        default=2000,
        help="Desktop mode refresh interval in milliseconds (default: 2000)",
    )
    p.add_argument(
        "--snapshot-loop-ms",
        type=int,
        default=0,
        help="Desktop-only: explicitly run a scripts-layer snapshot rebuild loop every N ms (default: disabled). Keeps UI snapshot-only but refreshes runtime/status.json in the launcher path.",
    )
    p.add_argument(
        "--snapshot-events-limit",
        type=int,
        default=200,
        help="Desktop-only: events_limit for the explicit snapshot loop (default: 200).",
    )

    args = p.parse_args(argv)

    mode = "both"
    if args.health_only:
        mode = "health"
    elif args.explain_only:
        mode = "explain"

    strategy = args.strategy.strip() or None
    notes_code_filter = args.notes_code_filter.strip() or None

    if args.desktop:
        desktop_kwargs = {
            "refresh_ms": args.refresh_ms,
            "strategy": strategy,
            "notes_min_severity": args.notes_min_severity,
            "notes_limit": args.notes_limit,
            "notes_history_limit": args.notes_history_limit,
            "notes_code_filter": notes_code_filter,
        }
        if int(args.snapshot_loop_ms) > 0:
            desktop_kwargs["snapshot_loop_ms"] = int(args.snapshot_loop_ms)
            desktop_kwargs["snapshot_events_limit"] = int(args.snapshot_events_limit)

        launch_desktop_ui(
            args.runtime_root,
            **desktop_kwargs,
        )
        return

    print(
        render_live_ui(
            args.runtime_root,
            mode=mode,
            fmt=args.format,
            limit=args.limit,
            strategy=strategy,
            notes_min_severity=args.notes_min_severity,
            notes_limit=args.notes_limit,
            notes_history_limit=args.notes_history_limit,
            notes_code_filter=notes_code_filter,
        )
    )


if __name__ == "__main__":
    main()