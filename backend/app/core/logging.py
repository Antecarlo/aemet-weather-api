"""Structured logs: one JSON object per line, each carrying the current request ID."""

import json
import logging
import sys
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Literal, TextIO

# Set per request by the middleware; read by every log line written while handling it.
request_id: ContextVar[str] = ContextVar("request_id", default="-")

# Attributes every LogRecord has; anything else on a record came from `extra=` and is context.
_STANDARD_ATTRIBUTES = frozenset(logging.LogRecord("", 0, "", 0, "", None, None).__dict__) | {
    "message",
    "asctime",
}
_TEXT_FORMAT = "%(asctime)s %(levelname)s %(name)s [%(request_id)s] %(message)s"


class _RequestIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id.get()
        return True


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry: dict[str, object] = {
            "timestamp": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        entry |= {k: v for k, v in record.__dict__.items() if k not in _STANDARD_ATTRIBUTES}
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(entry, default=str)


class _AppHandler(logging.StreamHandler[TextIO]):
    """Marks the handler this module installs, so configuring again replaces only it."""


def configure_logging(level: str, log_format: Literal["json", "text"]) -> None:
    handler = _AppHandler(sys.stdout)
    handler.addFilter(_RequestIdFilter())
    handler.setFormatter(
        JsonFormatter() if log_format == "json" else logging.Formatter(_TEXT_FORMAT)
    )
    root = logging.getLogger()
    # Configuring again (e.g. one app per test) must not stack handlers, nor remove handlers
    # that others, such as pytest, have added.
    for previous in [h for h in root.handlers if isinstance(h, _AppHandler)]:
        root.removeHandler(previous)
    root.addHandler(handler)
    root.setLevel(level)
    # Requests are logged by our own middleware, with the request ID; uvicorn's access log
    # would only duplicate them.
    logging.getLogger("uvicorn.access").disabled = True
    # Each AEMET month already gets one structured line from our client; httpx's line per HTTP
    # call only repeats it, so it is kept for DEBUG, when every call matters.
    logging.getLogger("httpx").setLevel(logging.NOTSET if level == "DEBUG" else logging.WARNING)
