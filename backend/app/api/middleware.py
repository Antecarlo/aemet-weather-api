"""Per-request context: a request ID on every log line and one summary line per request."""

import logging
import re
import time
from collections.abc import Awaitable, Callable
from uuid import uuid4

from fastapi import Request, Response

from app.core.logging import request_id

logger = logging.getLogger(__name__)

REQUEST_ID_HEADER = "X-Request-ID"
# A caller's ID is reused only if it is short and plain, so it cannot inject text into logs.
_SAFE_REQUEST_ID = re.compile(r"[A-Za-z0-9._-]{1,128}")


async def request_context(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    incoming = request.headers.get(REQUEST_ID_HEADER, "")
    current_id = incoming if _SAFE_REQUEST_ID.fullmatch(incoming) else uuid4().hex
    token = request_id.set(current_id)
    started = time.perf_counter()
    try:
        response = await call_next(request)
        response.headers[REQUEST_ID_HEADER] = current_id
        logger.info(
            "Request handled",
            extra={
                "method": request.method,
                # The path only: query strings are left out of the logs.
                "path": request.url.path,
                "status": response.status_code,
                "duration_ms": round((time.perf_counter() - started) * 1000),
            },
        )
        return response
    finally:
        request_id.reset(token)
