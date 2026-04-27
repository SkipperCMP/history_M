from __future__ import annotations
from contracts.real import ExecutionRequest

class ConfirmService:
    def build_request(self, *, command_id: str, action: str, params: dict, reason_code: str) -> ExecutionRequest:
        # NOTE: initiator is always human in UI surface
        from datetime import datetime, timezone
        ts = datetime.now(timezone.utc).isoformat()
        return ExecutionRequest(ts_utc=ts, command_id=command_id, initiator="human", action=action, params=params, reason_code=reason_code)
