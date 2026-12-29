# 25: Error pages for an API that cannot answer

*What to learn from the outage pages (#61). Milestone 3.*

**Shipped:** when the API is asleep, down, unreachable or erroring, the person sees a clear page with a
retry and a return to where they were. Reads are retried silently; writes never are; an outage never
signs anyone out.
**Files:** `frontend/js/api.js`, `frontend/js/config.js`, `frontend/js/ui/feedback.js`,
`frontend/js/ui/layout.js`, `frontend/unavailable.html`, `frontend/js/pages/unavailable.js`,
`frontend/scripts/api.test.mjs`, `frontend/scripts/unavailable.test.mjs`

This feature is almost all JavaScript. The only backend piece it uses, `GET /health/`, already existed.

---

## Concepts

- **`fetch` rejects only when no answer arrives; a 503 resolves.** `res.ok` is false for a 5xx, and
  the promise still resolves. So "the server is down" must be read from `res.status`, while "no
  answer" is a rejected promise. `api.js` handles the two cases in different places.
- **`AbortController` for a timeout**: `setTimeout(() => controller.abort(), ms)` makes `fetch`
  reject with an `AbortError`. Clear the timer in `finally`, or it fires after the answer arrived.
- **Idempotent methods** (RFC 9110, section 9.2.2): a GET can be repeated safely. A PATCH that timed
  out may have been applied, so repeating it can apply it twice. That is why only GET is retried.
- **A distinct error class for a control-flow decision**: `RefreshRefused` means "end the session",
  a plain `ApiError` means "keep the session, show the outage". Matching on the class in `catch`
  keeps the two apart; matching on a message string would not.
- **Allowlist, not a parser, for `next`**: `safeNext` accepts only a known page name. A URL such as
  `https://evil.example` is refused, so `unavailable.html?next=` cannot send people elsewhere.
- **Dependency injection for timing**: `setTimings()` lets the tests use 0 ms delays. Without it the
  retry tests would wait 4 seconds each.

## Docs to read

- [ ] [MDN: AbortController](https://developer.mozilla.org/en-US/docs/Web/API/AbortController). The
  `signal` option of `fetch` and the `AbortError` it raises.
- [ ] [MDN: Navigator.onLine](https://developer.mozilla.org/en-US/docs/Web/API/Navigator/onLine). Why it
  is only a hint: "online" does not mean "the server is reachable".
- [ ] [RFC 9110, section 9.2.2: Idempotent Methods](https://www.rfc-editor.org/rfc/rfc9110#section-9.2.2).
  The reason a write is never retried.
- [ ] [MDN: 503 Service Unavailable](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Status/503).
  The meaning of 502, 503 and 504 that the classification relies on.
- [ ] [Django REST Framework: Exceptions](https://www.django-rest-framework.org/api-guide/exceptions/).
  For the open question below (a JSON 503 for a database outage).

## Hands-on

Do these without Claude.

- [ ] Open `frontend/unavailable.html?reason=down&next=events.html` through a local server. Read which
  section is shown and why the other three are hidden (`hidden` attribute, `data-reason`).
- [ ] In the browser's DevTools, set the network to Offline and open `events.html`. Find the request
  that failed and the `kind` it became (`ApiError`, `network`, `offline`).
- [ ] Set `RETRY_DELAYS_MS` in `config.js` to `[0, 0]`, then count the requests a page makes against
  a stopped server in the Network tab. Explain why a POST makes only one.
- [ ] Remove the `includes` check in `safeNext`, run `npm test`, and read which test fails and why.

## Quiz

1. Does `fetch` reject when the server answers `503 Service Unavailable`? Why does that matter here?
   <details><summary>Answer</summary>No. It resolves with `ok: false`. Only a failure to get an answer (or an abort) rejects, so `api.js` checks the status separately.</details>
2. Why is a PATCH never retried, even on a 503?
   <details><summary>Answer</summary>A lost answer may mean the write happened. Repeating a PATCH could apply it twice. Only GET is treated as safe to repeat.</details>
3. The refresh call answers 503. Are the tokens cleared?
   <details><summary>Answer</summary>No. Only a refresh answered 400 or 401 (`RefreshRefused`) ends the session. An outage keeps the tokens.</details>
4. Why does `safeNext` return a page name from an allowlist instead of checking that the URL is local?
   <details><summary>Answer</summary>An allowlist cannot be fooled by encodings or tricks like `//host`. It accepts only names it already knows.</details>
5. Why is the timeout timer cleared in a `finally` block?
   <details><summary>Answer</summary>So it cannot fire after the answer arrived, and so the slow-request counter is decremented on every path, including a thrown error.</details>

## Gotchas hit

- **The first test run failed on every test** → the test file imported `setTimings` and
  `setSlowRequestListener`, which did not exist yet → intended: the tests were written first to pin
  the behaviour, then the code was written to pass them.
- **A network error during a refresh signed the person out** → the old code treated any refresh
  failure as "end the session" → the refresh now ends the session only on a 400 or 401 (test:
  "a refresh that fails on the network keeps the tokens").
- **The `check-i18n` script warned about `error.unavailable` and `notice.waking`** → the keys are
  built at run time (`error.${kind}`) or sit in namespaces the scanner did not list → added to
  `NAMESPACES` and `DYNAMIC` in `scripts/check-i18n.mjs`.

## Still unclear

- **Where the "waking" timing comes from.** The 60 s, 4 s, 1 s and 3 s values are proposals. They
  need a measured cold start on dev before anyone trusts them.
- **Not done in #61:** the browser e2e (`unavailable.e2e.mjs`) covers 390px and 320px only, in French and one
  Japanese check; not 768px or 1280px, not dark mode, and not the slow-request notice. `verify.html` does not use
  the in-place panel. The panel keeps the header but not the scroll position: the body is hidden and shown again.
- **The database outage 503** is done in the backend: `adapters/inbound/api/exception_handler.py`, a
  DRF `EXCEPTION_HANDLER` that maps `OperationalError` to 503. Still unclear: whether a non-DRF view
  (the Django admin) still shows the HTML 500 page, which is expected.
- **Why `Retry-After` is not read.** No route sends a 429 yet, so the code does not handle it.
