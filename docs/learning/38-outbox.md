# 38: The outbox: send it once, later

*What to learn from sending changes after the fact. Milestone 3.*

**Shipped:** changes made while the server sleeps wait in the browser, then arrive once and in order
**Files:** `frontend/js/outbox.js`, `frontend/js/ui/outbox-strip.js`, `frontend/js/pages/event.js`, `frontend/js/pages/playlist.js`

---

## Concepts

- **Outbox pattern**: write down what you want to send, then send it. A crash between the two loses nothing. Back ends
  use the same pattern with a database table.
- **At-least-once delivery**: when an answer is lost, the sender cannot know whether the change arrived, so it sends it
  again. The receiver must cope with a repeat.
- **Idempotent request**: one that can be repeated with the same result. The `PATCH` of a sign-up is. A `POST` is
  not, so the database rule (one sign-up per person and event) makes the repeat fail with a 409.
- **Reading a 409**: on a first try it is a refusal. On a resend it can mean "already done", so the code looks at the
  current state.
- **Lock between tabs**: `navigator.locks.request(name, work)` runs one `work` at a time for the whole site. The
  browser releases it when the tab closes. It is the browser's version of `select_for_update()`.
- **Optimistic UI, honestly**: the page shows the change before the server agrees, and says so.

## Docs to read

- [ ] [MDN: Web Locks API](https://developer.mozilla.org/en-US/docs/Web/API/Web_Locks_API). When a lock is released
- [ ] [MDN: Idempotent](https://developer.mozilla.org/en-US/docs/Glossary/Idempotent). Which HTTP methods are, and why
- [ ] [MDN: `storage` event](https://developer.mozilla.org/en-US/docs/Web/API/Window/storage_event). Which tabs get it

## Hands-on

- [ ] Stop `make dev`, sign up to an event, and read `pykaraoke.outbox` in the Application tab. Start the server, and watch the change leave
- [ ] Do it again with two tabs open, and count the `POST` lines in the server's output
- [ ] Make `workedBefore` always return `false`, run `npm test` in `frontend/`, read which tests fail, and undo it

## Quiz

1. Why is `sent: true` saved before the request, and not after?
   <details><summary>Answer</summary>The page can close during the request. The next page must know that the change may have arrived.</details>
2. Why does a cancelled sign-up sometimes send nothing at all?
   <details><summary>Answer</summary>The sign-up never left the browser, so removing it from the queue is enough.</details>
3. Why does the queue stop on a 503 but not on a 403?
   <details><summary>Answer</summary>A 503 decides nothing, so the change must be tried again first, or the order breaks. A 403 is an answer.</details>
4. Why does a waiting sign-up show no placement?
   <details><summary>Answer</summary>The server decides it, with the time the request arrives. The browser cannot know it.</details>

## Gotchas hit

- **A sleeping server hid the sign-up button** → "not signed up" is a 404, and a 404 is not saved → the saved list of
  sign-ups answers the question.
- **The strip was empty after a page change** → it was drawn before the queue knew whose changes to show → start the
  queue first.

- **One account's change could be sent by another** → the page read "who is signed in" after waiting for the profile, and
  someone else could sign in meanwhile → the owner is read as the page loads, and checked again before each request.
- **Damaged storage could break every page** → stored data is input like any other → anything that is not a known
  change is ignored.

## Still unclear

- Whether iPhone keeps a lock when a tab is frozen in the background while it is sending.
