from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description="Create deterministic manual execution-permit token for an intent (0.7.11)."
    )
    p.add_argument("--runtime-root", default="runtime", help="Runtime artifacts root.")
    p.add_argument("--intent-id", required=True, help="Intent id to permit for execution attempt.")
    p.add_argument("--actor", default="human", help="Actor label (default: human).")
    p.add_argument(
        "--ts-utc",
        default="",
        help="Timestamp UTC (ISO). Default: now.",
    )
    p.add_argument(
        "--allow",
        default="true",
        help="Permit flag (true/false). Default: true.",
    )
    args = p.parse_args(argv)

    ts_utc = args.ts_utc.strip() or datetime.now(timezone.utc).isoformat()
    runtime_root = Path(args.runtime_root)
    exec_dir = runtime_root / "execute"
    exec_dir.mkdir(parents=True, exist_ok=True)

    allow = str(args.allow).strip().lower() in {"1", "true", "yes", "on"}

    token_path = exec_dir / f"{args.intent_id}.json"
    payload = {
        "intent_id": str(args.intent_id),
        "actor": str(args.actor),
        "ts_utc": str(ts_utc),
        "allow": bool(allow),
    }
    token_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"[execute] wrote {token_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())