from __future__ import annotations

from dataclasses import dataclass

from core.services import CoreServices
from core.status_service import StatusService


@dataclass(frozen=True)
class AppContext:
    services: CoreServices
    status: StatusService


def build_app_context(services: CoreServices) -> AppContext:
    return AppContext(services=services, status=StatusService(services))
