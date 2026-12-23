"""The only place that sends a JSON POST to an outside service. Both code senders use it.

The address is a fixed https one chosen by the calling module, never typed by a person. Any
answer other than 2xx raises, and the answer body is never read or kept: it could echo the contact.
"""

import json
from collections.abc import Callable
from urllib.request import Request, urlopen

TIMEOUT_SECONDS = 5

PostJson = Callable[..., None]


def post_json(url: str, *, headers: dict[str, str], body: dict[str, object]) -> None:
    request = Request(  # noqa: S310  (fixed https host)
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={**headers, "Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=TIMEOUT_SECONDS):  # noqa: S310  # nosec B310
        pass
