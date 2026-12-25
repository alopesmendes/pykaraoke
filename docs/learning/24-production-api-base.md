# 24: Production API base for the static site

*What to learn from the production sign-up fix (#66). Milestone 3.*

**Shipped:** the production static site (`pykaraoke-web.onrender.com`) calls `https://pykaraoke-prod.onrender.com` instead of `http://localhost:8000`.
**Files:** `frontend/js/config.js`, `frontend/scripts/config.test.mjs`, `frontend/package.json`, `docs/FRONTEND.md`, `frontend/README.md`, `CHANGELOG.md`

---

## Concepts

- **A host-to-config map**: the same static files run on every host, so the page picks its backend from
  `location.hostname`. A host missing from the map silently falls back to localhost, which is what broke sign-up.
- **`Object.hasOwn` vs `??` on a plain object**: `API_BY_HOST[hostname] ?? fallback` also finds inherited
  keys such as `constructor`. `Object.hasOwn(map, key)` only accepts keys the map really has.
- **Pure function for testability**: `apiBaseFor(hostname)` takes its input as an argument. The old code read
  `globalThis.location` at import time, so a test could not choose the host. Same pattern as `previewEnabled`.
- **One map, two jobs**: `previewEnabled()` refuses preview on any host listed in `API_BY_HOST`. Adding the
  production host also keeps the sample-data mode off in production, with no second list to maintain.
- **CORS between two sites**: the static site (`pykaraoke-web`) and the API (`pykaraoke-prod`) are different
  origins. The browser only lets the call through if the API lists the static site in `CORS_ALLOWED_ORIGINS`.

## Docs to read

- [ ] [MDN: `Object.hasOwn()`](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Object/hasOwn). Why it is safer than `in` or `??` for lookups in a map.
- [ ] [MDN: Same-origin policy and CORS](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CORS). Why a static site on one origin needs an allowed origin to call an API on another.
- [ ] [Node.js: `node:test`](https://nodejs.org/api/test.html). The test runner used by `npm test`, with no extra dependency.

## Hands-on

Do these in this repo, without Claude.

- [ ] In `frontend/`, run `node -e "import('./js/config.js').then(m => console.log(m.apiBaseFor('constructor')))"`. Explain why the answer is `http://localhost:8000` and not a function.
- [ ] Add a third host to `API_BY_HOST`, run `npm test`, and watch the config test fail. Then remove it.
- [ ] Open the production sign-up page, open DevTools, Network, and read the request URL after submitting the form.

## Quiz

Answer from memory. Open the answer only after committing to one.

1. Why does `config.js` export `apiBaseFor(hostname)` instead of only `API_BASE`?
   <details><summary>Answer</summary>So a test can pass any hostname. `API_BASE` is computed once at import time from the real browser location.</details>
2. What happens to a deployed static host that is missing from `API_BY_HOST`?
   <details><summary>Answer</summary>It falls back to `http://localhost:8000`, so its API calls fail for every visitor.</details>
3. Why does adding the production host to the map also turn preview off there?
   <details><summary>Answer</summary>`previewEnabled()` returns false for any hostname that is a key of `API_BY_HOST`.</details>
4. The API answers a preflight with no `Access-Control-Allow-Origin` for the static site. What does the user see?
   <details><summary>Answer</summary>The browser blocks the response, so the page shows a network error even though the server handled the request.</details>

## Gotchas hit

- **Sign-up says "Connexion impossible" only on the production static site** → the static site was missing from `API_BY_HOST`, so it fell back to `http://localhost:8000` → add the production host to the map.
- **The production API worked when opened directly** → the API was fine; the bug was in the static files, which Render environment variables cannot change → fix the frontend code, not Render.
- **`sed -i` failed on macOS** → BSD `sed` needs an argument after `-i` (`sed -i ''`) → use the Edit tool for small changes.

## Still unclear

- How Render serves the static site and whether the same files are rebuilt per environment. Right now the host map decides it at runtime.
