import logging
import sys
from types import SimpleNamespace

from adapters.outbound.observability.error_log_formatter import ErrorLogFormatter

ROUTE = "api/admin/participants/<uuid:participant_id>/"
REQUEST = SimpleNamespace(method="DELETE", resolver_match=SimpleNamespace(route=ROUTE))


# Built here so the source lines a traceback quotes do not hold the values.
ADDRESS = "@".join(["marie", "example.com"])
NAME = " ".join(["Marie", "Curie"])


def fail() -> None:
    try:
        raise KeyError(ADDRESS)
    except KeyError as cause:
        raise RuntimeError(f"no account for {NAME}") from cause


def formatted(**extra) -> str:
    try:
        fail()
    except RuntimeError:
        exc_info = sys.exc_info()
    record = logging.makeLogRecord(
        {
            "levelname": "ERROR",
            "msg": "%s: %s",
            "args": ("Internal Server Error", "/path/with/an-id/"),
            **extra,
        }
    )
    record.exc_info = exc_info
    return ErrorLogFormatter().format(record)


def test_the_entry_names_the_status_the_method_and_the_route() -> None:
    first_line = formatted(status_code=500, request=REQUEST).splitlines()[0]

    assert first_line == f"ERROR status=500 method=DELETE route={ROUTE}"


def test_the_entry_names_each_error_of_the_chain_and_where_it_was_raised() -> None:
    entry = formatted(status_code=500, request=REQUEST)

    assert "builtins.RuntimeError" in entry
    assert "caused by builtins.KeyError" in entry
    assert "in fail" in entry


def test_the_error_message_and_the_path_are_never_written() -> None:
    entry = formatted(status_code=500, request=REQUEST)

    assert ADDRESS not in entry
    assert NAME not in entry
    assert "an-id" not in entry


def test_a_request_that_matched_no_route_is_written_as_unresolved() -> None:
    request = SimpleNamespace(method="GET", resolver_match=None)

    assert "route=unresolved" in formatted(status_code=500, request=request)
