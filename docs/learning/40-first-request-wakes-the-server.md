# 40: The first real request wakes the server

*What to learn from a health check that blocked every page. Milestone 3.*

**Shipped:** no page depends on `/health/` any more, and sign-in keeps trying for 120 s while the server wakes
**Files:** `frontend/js/api.js`, `frontend/js/pages/sign-in.js`, `frontend/js/ui/feedback.js`, `frontend/scripts/offline.e2e.mjs`

---

## Concepts

- **Content blockers match addresses**: a blocker refuses a call by its URL, before it leaves the computer. The server
  never sees it, and `fetch` only says "Failed to fetch", as for a lost network. Only the Console names the blocker.
- **A check in front of the work is one more thing that can fail**: when `/health/` failed, the API was fine and nothing
  was sent. The real request is the better check: its answer is the one you need.
- **Idempotent request**: sending it twice has the same effect as once. A GET is. Sign-in is close enough to be sent
  again. A sign-up is not: its second try would answer "pseudo already taken".
- **A 401 is an answer**: it refuses the person, but proves that the server is awake.
- **Sharing one promise**: the requests that wait hold the same promise (`waking`) as the one that went first.

## Docs to read

- [ ] [MDN: Idempotent](https://developer.mozilla.org/en-US/docs/Glossary/Idempotent). Which HTTP methods can be sent again
- [ ] [MDN: `fetch()` exceptions](https://developer.mozilla.org/en-US/docs/Web/API/Window/fetch#exceptions). Why a 401 does not throw, and a blocked call does
- [ ] [MDN: `Promise.prototype.finally()`](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Promise/finally). How `waking` is set back to `null`

## Hands-on

- [ ] In the Network tab, block `*/health/*`, then sign in on your local site: it works
- [ ] In the Console, run `localStorage.removeItem('pykaraoke.lastAnswer')`, reload `events.html`, and see which request goes first
- [ ] Remove `repeatable: true` from `sign-in.js`, run `node scripts/offline.e2e.mjs` in `frontend/`, read the failures, and undo it

## Quiz

1. Why does a sign-up wait for a read, when a sign-in goes first?
   <details><summary>Answer</summary>The first request may be sent again. A second sign-up could be refused because the first one worked.</details>
2. Why is a token renewal never the first request?
   <details><summary>Answer</summary>A refresh token works once. If its answer were lost, the new tokens would be lost too, and the session would end.</details>
3. Why did `/health/` work in its own tab and not from the site?
   <details><summary>Answer</summary>The blocker refuses calls that a page makes to another site. Opening the address yourself is not such a call.</details>
4. What tells the API's own 429 from Render's?
   <details><summary>Answer</summary>The API's has a `code` in its body. Without one, the server is still waking.</details>

## Gotchas hit

- **Every test was green and no page worked with a blocker** → the mock always answered `/health/` → the mock now refuses it, as
  a blocker does, and a check counts the calls to it.
- **The first suspects were CORS and Render** → the server answered 200 to `curl` and to a clean Chrome → the error name
  in the Console gave the cause in one line. Ask for it first.
- **A browser test failed with "Invalid video id"** → `Network.enable` had been removed, so `setBlockedURLs` did nothing
  and the real YouTube player loaded → enable it once, at the start.

## Still unclear

- How Render answers a browser during a real wake-up: held until ready, or refused without CORS headers. Both are handled.
