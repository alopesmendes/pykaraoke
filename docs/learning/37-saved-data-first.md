# 37: Saved data first

*What to learn from showing old data while the server wakes up. Milestone 3.*

**Shipped:** participant pages show their last known data at once, then the live data; one health check wakes the server
**Files:** `frontend/js/api.js`, `frontend/js/data-cache.js`, `frontend/js/ui/saved-view.js`, `frontend/js/ui/layout.js`

---

## Concepts

- **Stale-while-revalidate**: show the copy you have, ask for a fresh one, replace it. The page is never blank, and
  the price is that it can be wrong for a moment, so it says how old it is.
- **One shared promise**: `waking ??= ...` keeps the running check in a variable. Ten callers await the same
  promise, so the server gets one request and not ten.
- **Allow-list**: the cache names what it may keep. With a block-list, a new admin route would be saved by default.
- **Cache invalidation**: a change makes saved reads wrong. `eraseAfterWrite` removes exactly those.
- **Race between a read and a write**: a read that starts before a change can answer after it, with the old
  value. A counter of changes tells that the answer is out of date.
- **Passing the getter in**: `read(get)` runs the same code on saved data and on the API. It is the same idea as a use
  case that receives its ports.

- **Check again after an `await`**: a sign-out can happen while the refresh is on its way. The code compares the
  session before and after the wait, and drops the answer if it changed.

## Docs to read

- [ ] [MDN: `localStorage`](https://developer.mozilla.org/en-US/docs/Web/API/Window/localStorage). Who can read it, and when `setItem` throws
- [ ] [MDN: `Cache-Control`](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Cache-Control). What `no-store` covers, and what it does not
- [ ] [web.dev: stale-while-revalidate](https://web.dev/articles/stale-while-revalidate). The same idea in HTTP

## Hands-on

- [ ] Open `events.html`, then read the `pykaraoke.saved:` keys in the browser's Application tab. Find the full name (you must not)
- [ ] Stop `make dev`, reload the page, and read what the date line says
- [ ] Remove the `if (!unsaved)` test in `event.js`, run `node scripts/offline.e2e.mjs` in `frontend/`, read the failure, and undo it

## Quiz

1. Why does the token renewal also wait for the health check?
   <details><summary>Answer</summary>The refresh token works once. If the server used it and the answer was lost, the session would end.</details>
2. The API sends `no-store`. Why is the data in the browser anyway?
   <details><summary>Answer</summary>`no-store` governs the HTTP cache. `localStorage` is written by our own code, on purpose.</details>
3. What tells Render's 429 from the API's own?
   <details><summary>Answer</summary>The API's always has a `code` in its body. Render's has none.</details>
4. Why does a playing song go on when the live data arrives?
   <details><summary>Answer</summary>The song list is drawn again only when its JSON differs from the list on screen.</details>

## Gotchas hit

- **A browser test passed by reading the page that was leaving** → the same address was opened twice, and the check ran
  before the new page loaded → mark the old document and wait for the mark to go.
- **The playlist page loaded with no script at all in the test** → blocking `*youtube*` also blocked our own
  `youtube-driver.js` → block `*://www.youtube.com/*`.
- **Showing the page sooner opened a race** → a click left the page while its refresh token was being exchanged, and the
  new one was lost → links wait for the renewal.
- **A full storage broke the request** → the time of the last answer was written without a `try` → a failed write is ignored.

## Still unclear

- How a browser sees Render's own 429 in real life. It may have no CORS headers, and then looks like a network error.
