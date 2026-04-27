from __future__ import annotations

import argparse
import json
import time

from scripts.build_snapshot import build_snapshot


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description="MontrixBot soak harness (long-run). Diagnostics-only; no enforcement."
    )
    p.add_argument(
        "--runtime-root",
        default="runtime",
        help="Path to runtime artifacts root (writes snapshots/status artifacts).",
    )
    p.add_argument(
        "--seconds",
        type=int,
        default=3600,
        help="Total soak duration in seconds (default: 3600 = 1h).",
    )
    p.add_argument(
        "--interval-sec",
        type=float,
        default=5.0,
        help="Delay between iterations (seconds).",
    )
    p.add_argument(
        "--events-limit",
        type=int,
        default=200,
        help="Recent events limit to replay per snapshot build.",
    )
    p.add_argument(
        "--max-iterations",
        type=int,
        default=0,
        help="Optional cap for iterations (0 = unlimited until seconds elapsed).",
    )
    p.add_argument(
        "--dry-run",
        action="store_true",
        help="Print planned config and exit 0 (used by tests/CI).",
    )
    args = p.parse_args(argv)

    cfg = {
        "runtime_root": args.runtime_root,
        "seconds": args.seconds,
        "interval_sec": args.interval_sec,
        "events_limit": args.events_limit,
        "max_iterations": args.max_iterations,
        "dry_run": bool(args.dry_run),
    }

    if args.dry_run:
        print("DRY RUN: soak harness config")
        print(json.dumps(cfg, indent=2, sort_keys=True))
        return 0

    if args.seconds <= 0:
        raise SystemExit("--seconds must be > 0")

    t0 = time.monotonic()
    deadline = t0 + float(args.seconds)

    it = 0
    builds_ok = 0
    last_path = None

    print("Soak started:")
    print(json.dumps(cfg, indent=2, sort_keys=True))

    while True:
        now = time.monotonic()
        if now >= deadline:
            break
        if args.max_iterations and it >= args.max_iterations:
            break

        it += 1
        iter_t0 = time.monotonic()
        last_path = build_snapshot(runtime_root=args.runtime_root, events_limit=args.events_limit)
        iter_dt = time.monotonic() - iter_t0
        builds_ok += 1

        elapsed = time.monotonic() - t0
        left = max(0.0, deadline - time.monotonic())
        print(
            f"[soak] iter={it} build_dt={iter_dt:.3f}s elapsed={elapsed:.1f}s left={left:.1f}s last={last_path}"
        )

        if args.interval_sec > 0:
            # Keep the harness gentle: do not busy-loop.
            time.sleep(float(args.interval_sec))

    total = time.monotonic() - t0
    print(f"Soak finished: iters={it} builds_ok={builds_ok} total={total:.1f}s last={last_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())