# 17: Static frontend (HTML, CSS, ES modules)

*What to learn from the static frontend in `frontend/`. Milestone 3.*

**Shipped:** a no-build site (Material 3, French and Japanese) that calls the JSON API with a JWT.
**Files:** `frontend/js/api.js`, `frontend/js/ui.js`, `frontend/js/config.js`, `frontend/js/pages/admin-events.js`, `frontend/scripts/make-tokens.mjs`, `frontend/css/tokens.css`

---

## Concepts

- **ES modules in the browser**: `import`/`export` and top-level `await` run with no bundler. Paths resolve from the *importing file*, and script `src` resolves from the *page*.
- **CORS vs CSRF**: CORS decides whether a browser shows a cross-origin response (`CORS_ALLOWED_ORIGINS`, the frontend's URL). `CSRF_TRUSTED_ORIGINS` guards cookie-based form POSTs. A Bearer-token API needs the first, not the second.
- **`event.currentTarget` lifetime**: the browser clears it once the handler's synchronous part ends, so it is `null` after the first `await`.
- **Design tokens as generated CSS**: `make-tokens.mjs` writes `tokens.css` once; roles come from the design system file, the library is only the fallback. A 4.5:1 contrast check runs on each pair.
- **Safe DOM building**: `textContent` and `createElement`, never `innerHTML`, so API data cannot inject markup.
- **Static hosting config**: `config.js` picks the API by `location.hostname`, because a static site has no environment variables.

## Docs to read

- [ ] [MDN: JavaScript modules](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide/Modules). Relative paths, top-level `await`.
- [ ] [MDN: Event.currentTarget](https://developer.mozilla.org/en-US/docs/Web/API/Event/currentTarget). Why it is null after an `await`.
- [ ] [MDN: CORS](https://developer.mozilla.org/en-US/docs/Web/HTTP/CORS). What the browser enforces, and who sets the headers.
- [ ] [Django: CSRF trusted origins](https://docs.djangoproject.com/en/6.1/ref/settings/#csrf-trusted-origins). Why it is not the CORS setting.
- [ ] [Render: Static Sites](https://render.com/docs/static-sites). Root and Publish Directory.

## Hands-on

- [ ] In `admin-events.js`, change `form.reset()` back to `event.currentTarget.reset()`, create an event, and read the error in the console. Then restore it.
- [ ] Remove your frontend origin from `CORS_ALLOWED_ORIGINS`, reload the site and read the browser's CORS error. Then restore it.
- [ ] Break a script `src` in one HTML page and run `npm test` in `frontend/`. Which test fails, and why?
- [ ] Run `node scripts/make-tokens.mjs` twice and `git diff frontend/css/tokens.css`. Explain why it is empty.
- [ ] Open `config.js` and open the site from `localhost`. Which API does it call, and why?

## Quiz

1. Why does a handler that runs `await api(...)` then `event.currentTarget.reset()` throw?
   <details><summary>Answer</summary>The browser sets `currentTarget` to null when dispatch ends. The code after the first `await` runs later, so it is null. Save the element in a variable first.</details>
2. The event was created but an error showed. Where did the exception happen?
   <details><summary>Answer</summary>After the POST succeeded, in `reset()`. The `catch` around both calls showed a generic error for a failure that came after the success.</details>
3. Which setting lets the browser show API responses to the frontend: CORS or CSRF?
   <details><summary>Answer</summary>`CORS_ALLOWED_ORIGINS`, holding the frontend's origin. CSRF protects cookie sessions, which this JWT API does not use.</details>
4. Why can `API_BASE` not come from a Render environment variable?
   <details><summary>Answer</summary>The static site has no build step and the browser cannot read server variables, so the value is in `config.js`.</details>
5. A page in `admin/` loads `js/pages/x.js`. Why does it 404?
   <details><summary>Answer</summary>`src` resolves from the page's folder, so it looks in `admin/js/`. It needs `../js/pages/x.js`.</details>

## Gotchas hit

- **Admin pages did nothing** → script `src` was `js/pages/...` inside `admin/` → `../js/pages/...`, plus `paths.test.mjs` to guard it.
- **Error shown after creating an event** → `event.currentTarget` is null after `await` → keep the form in a variable.
- **`npm test` crashed after `config.js` used `location`** → Node has no `location` → `globalThis.location?.hostname`.
- **I said only password length was checked** → the domain enforces five rules → the frontend checklist and docs were corrected.
- **Sign-in card overflowed at 375px** → headless Chrome's 500px minimum window → test through an iframe; also set `minmax(0,1fr)`.
- **Link colour rule silently missing** → a chained shell command skipped the append → found by a screenshot.

## Still unclear

- How the silent JWT refresh in `api.js` behaves when two requests get a 401 at once.
- Why `localStorage` tokens are readable by any script, and the trade-off against cookies (`docs/SECURITY.md`).
- JSON locale imports with `with { type: 'json' }`: browser support and what replaces them.
- The Japanese strings were not reviewed by a native speaker.
