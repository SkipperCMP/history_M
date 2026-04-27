from __future__ import annotations

import argparse
import json

from bootstrap.wiring import build_core_services
from bootstrap.app_context import build_app_context


def _cmd_status(runtime_root: str) -> int:
    services = build_core_services(runtime_root=runtime_root)
    ctx = build_app_context(services)
    snap = ctx.status.snapshot()
    print(json.dumps(snap.to_dict(), ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    p = argparse.ArgumentParser(
        prog="remote_command",
        description="0.6.0: Remote command interface (read-only by default).",
    )
    p.add_argument("--runtime-root", required=True)

    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="Print snapshot.status as JSON (read-only).")

    args = p.parse_args()

    if args.cmd == "status":
        return _cmd_status(args.runtime_root)

    raise SystemExit("unknown command")


if __name__ == "__main__":
    raise SystemExit(main())