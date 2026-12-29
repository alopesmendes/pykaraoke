# 26: Production error logs

*What to learn from logging server errors in production. Milestone 3.*

**Shipped:** a 500 or 503 now writes one safe entry to the hosting logs.
**Files:** `pykaraoke/settings/prod.py`, `adapters/outbound/observability/error_log_formatter.py`

---

## Concepts

- **Django's default logging**: the console handler only works with `DEBUG=True`. With `DEBUG=False`,
  errors go by email to `ADMINS`. An empty list means they go nowhere.
- **Logger, handler, formatter**: the logger (`django.request`) receives the record, the handler says
  where it goes (stderr), the formatter says what it looks like.
- **The `()` key in `dictConfig`**: builds your own class from its dotted path.
- **Exception chain**: `__cause__` is set by `raise ... from`, `__context__` by raising inside `except`,
  and `__suppress_context__` hides the second.
- **Personal data in errors**: the message and the path carry values. The route pattern and the stack
  frames do not.

## Docs to read

- [ ] [Logging](https://docs.djangoproject.com/en/6.1/topics/logging/). Loggers, handlers, formatters
- [ ] [Django's logging reference](https://docs.djangoproject.com/en/6.1/ref/logging/). Defaults and `django.request`
- [ ] [traceback](https://docs.python.org/3/library/traceback.html). What `format_tb` returns

## Hands-on

- [ ] Empty `LOGGING` in `prod.py`, run `uv run pytest tests/adapters/inbound/api/test_settings.py`
      and read which test fails, and why
- [ ] In the formatter, add `str(error)` to the entry and see which test catches the leak
- [ ] Explain why a 404 writes nothing with `level: "ERROR"`

## Quiz

1. `DEBUG=False`, no `LOGGING`, a view raises. Where does the traceback go?
   <details><summary>Answer</summary>Nowhere here: only to `ADMINS` by email, and the list is empty.</details>
2. Why log `resolver_match.route` and not `request.path`?
   <details><summary>Answer</summary>The route is the pattern. The path holds the real ids.</details>
3. Why not use the default formatter with `exc_info`?
   <details><summary>Answer</summary>It prints the exception message, which can quote a database value.</details>
4. Why does local development keep Django's defaults?
   <details><summary>Answer</summary>The full message is useful there and the data is not real users'.</details>

## Gotchas hit

- **A 500 in production left no log at all** → the default console handler needs `DEBUG=True` → an
  explicit handler on `django.request`.

## Still unclear

- Whether the hosting platform keeps its own request log, with full paths, and for how long.
