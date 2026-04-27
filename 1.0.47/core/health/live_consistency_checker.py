from __future__ import annotations

from dataclasses import dataclass
from typing import Any


LIVE_CONSISTENCY_CHECK_VERSION_V1 = 1


@dataclass(frozen=True)
class ConsistencyIssue:
    code: str
    message: str
    path: str | None = None

    def to_dict(self) -> dict:
        d = {
            "code": str(self.code),
            "message": str(self.message),
        }
        if self.path is not None:
            d["path"] = str(self.path)
        return d


def run_live_consistency_check_v1(status: dict[str, Any]) -> dict:
    """Run a deterministic, diagnostics-only consistency check over snapshot.status.

    Contract:
      {
        "version": 1,
        "ok": bool,
        "issues": [ {"code": str, "message": str, "path"?: str } ... ],
      }

    Notes:
    - Pure read-only.
    - Must be deterministic for the replay window.
    - Must not depend on wall-clock time.
    """

    issues: list[ConsistencyIssue] = []

    def _add(code: str, message: str, path: str | None = None) -> None:
        issues.append(ConsistencyIssue(code=code, message=message, path=path))

    # Basic required keys (minimal; do not over-constrain).
    if not isinstance(status.get("now_utc"), str) or not status.get("now_utc"):
        _add("MISSING_NOW_UTC", "snapshot.status.now_utc must be a non-empty string", "now_utc")

    if not isinstance(status.get("status_payload_version"), str) or not status.get("status_payload_version"):
        _add(
            "MISSING_STATUS_PAYLOAD_VERSION",
            "snapshot.status.status_payload_version must be a non-empty string",
            "status_payload_version",
        )

    # 0.5.x: risk_precheck and its derived aggregates must be self-consistent.
    rp = status.get("risk_precheck")
    if rp is not None:
        if not isinstance(rp, dict):
            _add("RISK_PRECHECK_BAD_TYPE", "risk_precheck must be a dict", "risk_precheck")
        else:
            vios = rp.get("violations")
            if vios is not None and not isinstance(vios, list):
                _add("RISK_PRECHECK_VIOLATIONS_BAD_TYPE", "risk_precheck.violations must be a list", "risk_precheck.violations")
            vio_count = status.get("risk_precheck_violation_count")
            if isinstance(vios, list):
                try:
                    vio_count_int = int(vio_count)
                except Exception:
                    _add(
                        "RISK_PRECHECK_VIOLATION_COUNT_BAD_TYPE",
                        "risk_precheck_violation_count must be an int",
                        "risk_precheck_violation_count",
                    )
                else:
                    if vio_count_int != len(vios):
                        _add(
                            "RISK_PRECHECK_VIOLATION_COUNT_MISMATCH",
                            f"risk_precheck_violation_count={vio_count_int} but len(violations)={len(vios)}",
                            "risk_precheck_violation_count",
                        )

    # 0.5.8: risk_precheck_validation must be coherent.
    rpv = status.get("risk_precheck_validation")
    if rpv is not None:
        if not isinstance(rpv, dict):
            _add("RISK_PRECHECK_VALIDATION_BAD_TYPE", "risk_precheck_validation must be a dict", "risk_precheck_validation")
        else:
            ok = rpv.get("ok")
            if not isinstance(ok, bool):
                _add("RISK_PRECHECK_VALIDATION_OK_BAD_TYPE", "risk_precheck_validation.ok must be bool", "risk_precheck_validation.ok")
            issues_list = rpv.get("issues")
            if issues_list is not None and not isinstance(issues_list, list):
                _add(
                    "RISK_PRECHECK_VALIDATION_ISSUES_BAD_TYPE",
                    "risk_precheck_validation.issues must be a list",
                    "risk_precheck_validation.issues",
                )

    out = {
        "version": int(LIVE_CONSISTENCY_CHECK_VERSION_V1),
        "ok": bool(len(issues) == 0),
        "issues": [x.to_dict() for x in issues],
    }
    return out