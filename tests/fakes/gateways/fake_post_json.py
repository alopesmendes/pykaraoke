class FakePostJson:
    """Stands in for `post_json`: records each call, and raises `failure` when it is given."""

    def __init__(self, failure: Exception | None = None):
        self.failure = failure
        self.calls: list[tuple[str, dict, dict]] = []

    def __call__(self, url, *, headers, body):
        self.calls.append((url, headers, body))
        if self.failure is not None:
            raise self.failure
