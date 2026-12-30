"""Optional synchronous Django view. Map the ready function in your URLconf."""

import atexit
from threading import Lock

from django.http import HttpRequest, JsonResponse

from oracle_db_helper import OracleDbHelper

from .database import configured_helper

_lock = Lock()
_db: OracleDbHelper | None = None


def get_db() -> OracleDbHelper:
    """Create one helper on the first request in each worker."""
    global _db
    with _lock:
        if _db is None:
            _db = configured_helper()
            atexit.register(_db.close)
        return _db


def ready(request: HttpRequest) -> JsonResponse:
    """Check the worker's Oracle pool without exposing driver diagnostics."""
    healthy = get_db().health_check().healthy
    return JsonResponse({"ready": healthy}, status=200 if healthy else 503)
