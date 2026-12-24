"""The only place that sends a JSON POST to an outside service. Both code senders use it.

The address is a fixed https one chosen by the calling module, never typed by a person. Any
answer other than 2xx raises, a redirect included. The answer body is never read or kept: it
could echo the contact.
"""

import json
from collections.abc import Callable
from urllib.request import HTTPRedirectHandler, Request, build_opener

TIMEOUT_SECONDS = 5


class _NoRedirect(HTTPRedirectHandler):
    """urllib would send the headers, API key included, to the host a 3xx names. Refuse instead."""

    def redirect_request(self, *_args, **_kwargs):
        return None


_OPENER = build_opener(_NoRedirect)

PostJson = Callable[..., None]


def post_json(url: str, *, headers: dict[str, str], body: dict[str, object]) -> None:
    request = Request(  # noqa: S310  (fixed https host)
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={**headers, "Content-Type": "application/json"},
        method="POST",
    )
    with _OPENER.open(request, timeout=TIMEOUT_SECONDS):  # nosec B310
        pass
