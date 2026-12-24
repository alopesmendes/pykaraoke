"""The real post_json against a local server: what it sends, and what counts as a failure."""

import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.error import HTTPError

import pytest

from adapters.outbound.external.json_post import post_json

BODY = {"to": "someone"}
HEADERS = {"api-key": "secret-key"}


class Recorder(BaseHTTPRequestHandler):
    """Answers each path from `answers`, and remembers what it received."""

    answers: dict[str, tuple[int, str | None]] = {}
    seen: list[tuple[str, str | None]] = []

    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        self.answer()

    # urllib turns a redirected POST into a GET, so a GET must be recorded as well.
    def do_GET(self):
        self.answer()

    def answer(self):
        Recorder.seen.append((self.path, self.headers.get("api-key")))
        status, location = Recorder.answers[self.path]
        self.send_response(status)
        if location:
            self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *_args):
        pass


@pytest.fixture
def server():
    Recorder.seen = []
    httpd = HTTPServer(("127.0.0.1", 0), Recorder)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_port}"
    httpd.shutdown()
    httpd.server_close()


def test_a_2xx_answer_is_a_success(server):
    Recorder.answers = {"/ok": (201, None)}

    post_json(f"{server}/ok", headers=HEADERS, body=BODY)

    assert Recorder.seen == [("/ok", "secret-key")]


def test_a_4xx_answer_raises(server):
    Recorder.answers = {"/no": (401, None)}

    with pytest.raises(HTTPError):
        post_json(f"{server}/no", headers=HEADERS, body=BODY)


@pytest.mark.parametrize("status", [301, 302, 303, 307])
def test_a_redirect_is_a_failure_and_the_key_is_not_sent_on(server, status):
    Recorder.answers = {"/moved": (status, "/elsewhere"), "/elsewhere": (200, None)}

    with pytest.raises(HTTPError):
        post_json(f"{server}/moved", headers=HEADERS, body=BODY)

    assert [path for path, _key in Recorder.seen] == ["/moved"]
