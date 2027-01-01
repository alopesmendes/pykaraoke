# 31: Playing a song's YouTube video from its row

*What to learn from a frontend feature with no bundler, a logic layer that runs without a DOM, and an external player. Milestone 3.*

**Shipped:** the play control on a playlist row opens the official YouTube player under that row. One song plays at a time, and an unplayable song shows a message on its row.
**Files:** `frontend/js/ui/song-player.js`, `frontend/js/ui/youtube-driver.js`, `frontend/js/pages/playlist.js`, `frontend/scripts/player.test.mjs`, `frontend/locales/fr.json`, `frontend/locales/ja.json`, `frontend/css/components.css`

---

## Concepts

- **Dependency injection of the driver**: `createSongPlayer(driver)` receives its player as an object with `load`, `pause`, `resume` and `stop`. The rules (one song at a time, pause and resume, invalid links) live in a file with no DOM and no network, so `node --test` runs them. The browser-only driver is passed in from `playlist.js`.
- **Module-level promise as a one-time load**: `apiReady ??= new Promise(...)` runs the right side once. Every later call gets the same promise, so the YouTube script is added to the page once, however many songs are played.
- **Stale async work**: `load` awaits the API, so a `stop` or a newer `load` can happen while it waits. A `token` counter, checked after the `await`, cancels the older load. Without it, a player would be built into a row that is no longer active.
- **No bundler**: the browser loads ES modules straight from the page. Imports are relative paths with the `.js` extension, and tests import the same files with `await import(...)`. A new file is live as soon as it is in the folder.
- **Policy choice, embed not extract**: the server never fetches a YouTube video. The browser loads YouTube's own player, which is the allowed way to play it. Downloading the audio would break YouTube's terms and stop whenever YouTube changed its format.

## Docs to read

- [ ] [YouTube IFrame Player API, reference](https://developers.google.com/youtube/iframe_api_reference). `new YT.Player`, `playerVars`, the `onStateChange` values and `destroy()`.
- [ ] [MDN: Dynamic `import()` and module scripts](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Statements/import). Why the frontend works without a bundler.
- [ ] [MDN: Autoplay guide for media and Web Audio](https://developer.mozilla.org/en-US/docs/Web/Media/Guides/Autoplay). Why a sound-playing video must start from a click.
- [ ] [Node.js: `node:test`](https://nodejs.org/api/test.html). The runner used by `frontend/scripts`.

## Hands-on

Do these in this repo, without Claude.

- [ ] Run `npm test` from `frontend/` and find where `player.test.mjs` is listed. Remove it from the list, run again, and say what changes in the count.
- [ ] In `song-player.js`, delete the `driver.stop()` before `driver.load()` in `press`. Which test fails, and why does the failure explain what `stop` is for?
- [ ] Open a playlist with two songs in the browser, press play on one and then the other. Watch the network tab: when is `iframe_api` loaded, and how many times?

## Quiz

Answer from memory. Open the answer only after committing to one.

1. Why are the "one song at a time" rules in `song-player.js`, and not in `youtube-driver.js`?
   <details><summary>Answer</summary>The controller has no DOM and no network, so node tests can check it. The driver needs a browser and the YouTube script, so node cannot load it.</details>
2. `videoIdFromUrl('https://example.com/watch?v=abc123')` returns `null`. Why check the host, when the server already refuses non-YouTube links?
   <details><summary>Answer</summary>The client should not trust a stored value to be correct. A link from another site with a `v=` parameter would otherwise be sent to the YouTube player.</details>
3. In the test, `loadLang('ja')` does not fetch `ja.json` again. Why?
   <details><summary>Answer</summary>`ensure()` imports a locale only when `messages[lang]` is empty. `setMessages` had already filled it.</details>
4. What does `apiReady ??= new Promise(...)` do the second time `loadApi()` is called?
   <details><summary>Answer</summary>The right side is not evaluated. The existing promise is returned, so the script is added once.</details>
5. Why does `load` check `token` after `await loadApi()`?
   <details><summary>Answer</summary>A `stop` or a newer `load` during the wait must cancel this one. Otherwise it builds a player into a row that is no longer the active one.</details>

## Gotchas hit

- **`make check` was green, but the new `.mjs` tests did not run** → `make check` only runs `pytest`, and `npm test` has an explicit file list in `frontend/package.json` → added `scripts/player.test.mjs` to that list. Check the list whenever a new test file is added.
- **No `pause` icon** → `js/icons.js` is a map of names to SVG parts, with no fallback → added `pause` next to `play`.
- **The tile became a `<button>`, and the browser's default border and padding showed** → a `span` had no button styles → `border: 0; padding: 0` on `button.song-row__tile`.
- **A first version loaded the API script only inside `load`** → the first press waited for the network, which can block autoplay → the script now loads when the driver is created, so a press rarely waits.

## Still unclear

- The YouTube driver was **not run in a real browser**. Autoplay with sound may still be blocked if the API is not ready on press. Check this in the browser before relying on it.
- `window.onYouTubeIframeAPIReady` is a global hook. Another script that sets it would break the first load. Why it is safe here, and how to avoid the hook, is not settled.
- `import ... with { type: 'json' }` in `js/i18n.js` (import attributes): the syntax works on Node 20 and in the browser, but the rules for which browsers need which version are not understood yet.
