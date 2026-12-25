import json
import logging
from collections.abc import Iterator
from typing import Literal

import pytest

from app.core.logging import JsonFormatter, configure_logging, request_id


def _record(**extra: object) -> logging.LogRecord:
    record = logging.LogRecord(
        "app.test", logging.WARNING, __file__, 1, "Hello %s", ("AEMET",), None
    )
    record.__dict__.update(extra)
    return record


def test_json_lines_carry_the_message_and_the_context_fields() -> None:
    entry = json.loads(JsonFormatter().format(_record(station_id="89064", request_id="abc")))

    assert entry["message"] == "Hello AEMET"
    assert entry["level"] == "WARNING"
    assert entry["logger"] == "app.test"
    assert entry["station_id"] == "89064"
    assert entry["request_id"] == "abc"
    assert entry["timestamp"].endswith("+00:00")


def test_json_lines_include_the_exception() -> None:
    record = _record()
    error = ValueError("boom")
    record.exc_info = (ValueError, error, None)

    entry = json.loads(JsonFormatter().format(record))

    assert "ValueError: boom" in entry["exception"]


@pytest.fixture
def restore_root_handlers() -> Iterator[None]:
    # The test installs handlers on stdout capture that ends with it; later tests must not log
    # to a closed stream.
    root = logging.getLogger()
    saved = list(root.handlers)
    yield
    root.handlers = saved


@pytest.mark.usefixtures("restore_root_handlers")
@pytest.mark.parametrize("log_format", ["json", "text"])
def test_configuring_again_adds_no_handler_and_lines_carry_the_request_id(
    log_format: Literal["json", "text"], capsys: pytest.CaptureFixture[str]
) -> None:
    configure_logging("INFO", log_format)
    handlers = len(logging.getLogger().handlers)
    configure_logging("INFO", log_format)

    token = request_id.set("req-1")
    logging.getLogger("app.test").info("handled")
    request_id.reset(token)

    assert len(logging.getLogger().handlers) == handlers
    assert "req-1" in capsys.readouterr().out


@pytest.mark.usefixtures("restore_root_handlers")
@pytest.mark.parametrize(("level", "httpx_level"), [("INFO", "WARNING"), ("DEBUG", "DEBUG")])
def test_httpx_request_lines_only_show_when_debugging(level: str, httpx_level: str) -> None:
    configure_logging(level, "json")

    effective = logging.getLogger("httpx").getEffectiveLevel()

    assert logging.getLevelName(effective) == httpx_level
