"""The log entry for a server error: enough to find the bug, nothing about the person.

Django's own formatting writes the request path and the exception message, and both can hold
personal data (a participant id, a pseudo in a database error). See docs/SECURITY.md.
"""

import logging
import traceback


class ErrorLogFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        request = getattr(record, "request", None)
        match = getattr(request, "resolver_match", None)
        lines = [
            f"{record.levelname} status={getattr(record, 'status_code', '-')}"
            f" method={getattr(request, 'method', '-')}"
            # The route is the pattern (`api/events/<uuid:event_id>/`), never the values.
            f" route={match.route if match else 'unresolved'}"
        ]
        error = record.exc_info[1] if record.exc_info else None
        seen: set[int] = set()
        while error is not None and id(error) not in seen:
            prefix = "caused by " if seen else ""
            seen.add(id(error))
            lines.append(f"{prefix}{type(error).__module__}.{type(error).__qualname__}")
            lines.extend(frame.rstrip() for frame in traceback.format_tb(error.__traceback__))
            error = error.__cause__ or (None if error.__suppress_context__ else error.__context__)
        return "\n".join(lines)
